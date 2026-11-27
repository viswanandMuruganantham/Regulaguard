"""
Business logic. Framework-independent so it can be tested without FastAPI.
Every state-changing function writes to the append-only audit log.
"""
import base64
import hashlib
import hmac
import io
import json
import os
import secrets
import time
from datetime import date, datetime, timezone

from .db import jload
from .engine.extraction import extract_obligations
from .engine.analysis import map_obligation, assess, action_title, answer_question
from .engine.rules import PRIORITY_FROM_SEVERITY, TOPICS

SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
TOKEN_TTL = 60 * 60 * 12
REVIEWER_ROLES = {"Compliance Officer", "Administrator"}
FINDING_STATUSES = ["Compliant", "Partially Compliant", "Non-Compliant", "Not Assessed"]
SEVERITIES = ["Critical", "High", "Medium", "Low"]
ACTION_STATUSES = ["Awaiting Approval", "Open", "In Progress", "Blocked", "Completed", "Cancelled"]
PRIORITIES = ["Critical", "High", "Medium", "Low"]


class ServiceError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


# ------------------------------------------------------------------ auth
def hash_password(password: str, salt: str = None) -> str:
    salt = salt or secrets.token_hex(8)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, _ = stored.split("$", 1)
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)


def make_token(user_id: str) -> str:
    exp = int(time.time()) + TOKEN_TTL
    payload = f"{user_id}:{exp}"
    sig = hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return base64.urlsafe_b64encode(f"{payload}:{sig}".encode()).decode()


def read_token(token: str):
    try:
        user_id, exp, sig = base64.urlsafe_b64decode(token.encode()).decode().split(":")
    except Exception:
        return None
    expected = hmac.new(SECRET_KEY.encode(), f"{user_id}:{exp}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected) or int(exp) < time.time():
        return None
    return user_id


def login(db, email: str, password: str):
    u = db.one("SELECT * FROM users WHERE lower(email) = ?", ((email or "").strip().lower(),))
    if not u or not verify_password(password or "", u["password_hash"]):
        raise ServiceError("Email or password is incorrect.", 401)
    audit(db, u, "User signed in", u["id"], None, None, f"{u['name']} signed in")
    return {"token": make_token(u["id"]), "user": public_user(u)}


def public_user(u):
    return {k: u[k] for k in ("id", "name", "email", "role", "department")}


def user_by_id(db, user_id):
    return db.one("SELECT * FROM users WHERE id = ?", (user_id,))


# ------------------------------------------------------------------ audit + settings
def _val(v):
    if v is None:
        return None
    return v if isinstance(v, str) else json.dumps(v, default=str)


def audit(db, user, action, record_id, previous, new, description):
    name = user["name"] if isinstance(user, dict) else (user or "System")
    db.insert("audit_logs", {
        "id": db.next_id("EVT", 5), "ts": now_iso(), "user_name": name, "action": action,
        "record_id": record_id, "previous_value": _val(previous), "new_value": _val(new),
        "description": description,
    })


def get_settings(db):
    rows = db.all("SELECT key, value FROM settings")
    s = {r["key"]: r["value"] for r in rows}
    s.setdefault("reference_date", date.today().isoformat())
    s.setdefault("organisation_name", "Demo Bank Ltd")
    return s


def reference_date(db) -> date:
    try:
        return date.fromisoformat(get_settings(db)["reference_date"])
    except ValueError:
        return date.today()


def update_settings(db, data: dict, user):
    allowed = {"reference_date", "organisation_name"}
    before = get_settings(db)
    for k, v in data.items():
        if k not in allowed:
            continue
        if k == "reference_date":
            try:
                date.fromisoformat(v)
            except (TypeError, ValueError):
                raise ServiceError("Reference date must be in YYYY-MM-DD format.", 422)
        if db.one("SELECT key FROM settings WHERE key = ?", (k,)):
            db.execute("UPDATE settings SET value = ? WHERE key = ?", (v, k))
        else:
            db.insert("settings", {"key": k, "value": v})
    after = get_settings(db)
    audit(db, user, "Settings changed", "settings", before, after, "Workspace settings updated")
    return after


# ------------------------------------------------------------------ PDF parsing
MAX_UPLOAD_BYTES = 15 * 1024 * 1024


def pdf_to_pages(data: bytes):
    """Extract text per page. PyMuPDF is the primary parser; pypdf is a fallback."""
    if not data.startswith(b"%PDF"):
        raise ServiceError("The file is not a valid PDF (missing PDF header).", 422)
    try:
        import fitz  # PyMuPDF
        with fitz.open(stream=data, filetype="pdf") as doc:
            return [(i + 1, page.get_text("text")) for i, page in enumerate(doc)]
    except ImportError:
        pass
    except Exception as exc:
        raise ServiceError(f"The PDF could not be read: {exc}", 422)
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return [(i + 1, p.extract_text() or "") for i, p in enumerate(reader.pages)]
    except Exception as exc:
        raise ServiceError(f"The PDF could not be read: {exc}", 422)


# ------------------------------------------------------------------ helpers
def _policies(db):
    rows = db.all("SELECT * FROM policies ORDER BY id")
    for r in rows:
        r["sections"] = jload(r["sections"], [])
        r["control_refs"] = jload(r["control_refs"], [])
        r["keywords"] = jload(r["keywords"], [])
    return rows


def _controls(db):
    rows = db.all("SELECT * FROM controls ORDER BY id")
    for r in rows:
        r["keywords"] = jload(r["keywords"], [])
    return rows


def _obligation(db, obl_id):
    o = db.one("SELECT * FROM obligations WHERE id = ?", (obl_id,))
    if not o:
        raise ServiceError(f"Obligation {obl_id} not found.", 404)
    o["confidence_breakdown"] = jload(o["confidence_breakdown"], [])
    return o


def _finding_row(r):
    for k in ("affected_policies", "affected_controls", "missing_controls"):
        r[k] = jload(r.get(k), [])
    return r


# ------------------------------------------------------------------ pipeline
def create_document(db, meta: dict, pages, user, filename=None, is_demo=False):
    for f in ("title", "regulator"):
        if not (meta.get(f) or "").strip():
            raise ServiceError(f"'{f}' is required.", 422)
    doc_id = db.next_id("DOC", 3)
    db.insert("regulatory_documents", {
        "id": doc_id, "title": meta["title"].strip(), "regulator": meta["regulator"].strip(),
        "reference_no": (meta.get("reference_no") or "").strip() or "Not provided",
        "publication_date": meta.get("publication_date") or None,
        "effective_date": meta.get("effective_date") or None,
        "doc_type": meta.get("doc_type") or "Circular",
        "status": "Uploaded", "is_demo": 1 if is_demo else 0,
        "source_note": "Synthetic demo text - not an official regulation" if is_demo else "Uploaded source document; text preserved as extracted",
        "filename": filename, "page_count": len(pages),
        "uploaded_by": user["name"] if isinstance(user, dict) else user, "created_at": now_iso(),
    })
    for page_no, text in pages:
        db.insert("document_pages", {"id": db.next_id("PG", 5), "document_id": doc_id, "page_no": page_no, "text": text})
    audit(db, user, "Document uploaded", doc_id, None, {"title": meta["title"], "pages": len(pages), "file": filename},
          f"{meta['regulator']} document '{meta['title']}' added ({len(pages)} pages)")
    return doc_id


def process_document(db, doc_id, user):
    doc = db.one("SELECT * FROM regulatory_documents WHERE id = ?", (doc_id,))
    if not doc:
        raise ServiceError("Document not found.", 404)
    pages = [(p["page_no"], p["text"]) for p in db.all(
        "SELECT page_no, text FROM document_pages WHERE document_id = ? ORDER BY page_no", (doc_id,))]
    if not any((t or "").strip() for _, t in pages):
        db.update("regulatory_documents", "id", doc_id, {"status": "No extractable text"})
        audit(db, user, "Document processed", doc_id, None, {"status": "No extractable text"},
              "No text layer found; scanned PDFs need OCR before processing")
        return {"document_id": doc_id, "obligations": 0, "findings": 0, "actions": 0,
                "message": "No extractable text was found in this PDF. Scanned images need OCR first."}
    existing = db.scalar("SELECT COUNT(*) AS n FROM obligations WHERE document_id = ?", (doc_id,))
    if existing:
        raise ServiceError("This document has already been processed.", 409)

    extracted = extract_obligations(pages, doc["title"], doc["regulator"])
    policies, controls = _policies(db), _controls(db)
    ref = reference_date(db)
    n_find = n_act = 0
    for ob in extracted:
        obl_id = db.next_id("OBL", 4)
        row = dict(ob, id=obl_id, document_id=doc_id, effective_date=doc["effective_date"],
                   is_demo=doc["is_demo"], created_at=now_iso())
        db.insert("obligations", row)
        audit(db, user, "Obligation extracted", obl_id, None,
              {"clause": ob["clause_no"], "page": ob["page_no"], "confidence": ob["confidence"]},
              f"{doc['regulator']} clause {ob['clause_no']} (p.{ob['page_no']}): {ob['required_action'][:90]}")
        f_id, a_id = _map_and_assess(db, row, policies, controls, ref, user)
        n_find += 1
        n_act += 1 if a_id else 0
    db.update("regulatory_documents", "id", doc_id, {"status": "Processed", "processed_at": now_iso()})
    audit(db, user, "Document processed", doc_id, {"status": doc["status"]}, {"status": "Processed", "obligations": len(extracted)},
          f"Extraction complete: {len(extracted)} obligations, {n_find} findings, {n_act} draft actions")
    return {"document_id": doc_id, "obligations": len(extracted), "findings": n_find, "actions": n_act,
            "message": f"Extracted {len(extracted)} obligations and created {n_find} findings for officer review."}


def _map_and_assess(db, obl, policies, controls, ref, user, keep_manual=False):
    mappings, missing = map_obligation(obl, policies, controls)
    if not keep_manual:
        for m in mappings:
            db.insert("mappings", {"id": db.next_id("MAP", 5), "obligation_id": obl["id"], "target_type": m["target_type"],
                                   "target_id": m["target_id"], "score": m["score"], "method": "auto",
                                   "rationale": m["rationale"], "created_by": "Mapping engine", "created_at": now_iso()})
        audit(db, user, "Policy mapped", obl["id"], None,
              [f"{m['target_id']} ({m['score']:.2f})" for m in mappings],
              f"Auto-mapped to {sum(1 for m in mappings if m['target_type']=='policy')} policies and "
              f"{sum(1 for m in mappings if m['target_type']=='control')} controls")
    return _create_finding(db, obl, missing, ref, user)


def _current_mapping_state(db, obl):
    maps = db.all("SELECT * FROM mappings WHERE obligation_id = ?", (obl["id"],))
    ctrl_map = {c["id"]: c for c in _controls(db)}
    pol_ids = [m["target_id"] for m in maps if m["target_type"] == "policy"]
    mapped_controls = [ctrl_map[m["target_id"]] for m in maps if m["target_type"] == "control" and m["target_id"] in ctrl_map]
    scores = [m["score"] or 0 for m in maps]
    return pol_ids, mapped_controls, scores


def _create_finding(db, obl, missing, ref, user):
    pol_ids, mapped_controls, scores = _current_mapping_state(db, obl)
    result = assess(obl, mapped_controls, pol_ids, missing, ref, scores)
    f_id = db.next_id("FND", 4)
    db.insert("compliance_findings", {
        "id": f_id, "obligation_id": obl["id"], "status": result["status"], "severity": result["severity"],
        "confidence": result["confidence"], "gap_description": result["gap_description"],
        "recommendation": result["recommendation"], "interpretation": obl["interpretation"],
        "affected_policies": pol_ids, "affected_controls": [c["id"] for c in mapped_controls],
        "missing_controls": missing, "owner": obl["owner"], "department": obl["department"],
        "due_date": result["due_date"], "review_status": "Pending", "was_edited": 0, "version": 1,
        "created_at": now_iso(), "updated_at": now_iso(),
    })
    audit(db, user, "Gap identified", f_id, None, {"status": result["status"], "severity": result["severity"]},
          f"{obl['id']}: {result['status']} ({result['severity']}) - sent for officer review")
    a_id = None
    if result["status"] in ("Partially Compliant", "Non-Compliant"):
        a_id = db.next_id("TSK", 4)
        db.insert("action_items", {
            "id": a_id, "finding_id": f_id, "obligation_id": obl["id"], "clause_no": obl["clause_no"],
            "title": action_title(obl, result), "description": result["recommendation"],
            "owner": obl["owner"], "department": obl["department"],
            "priority": PRIORITY_FROM_SEVERITY[result["severity"]], "due_date": result["due_date"],
            "status": "Awaiting Approval", "progress": 0, "evidence": "", "created_by": "Action engine",
            "created_at": now_iso(), "updated_at": now_iso(),
        })
        audit(db, user, "Task created", a_id, None, {"owner": obl["owner"], "due": result["due_date"]},
              f"Draft remediation task for {f_id}; activates when the finding is approved")
    return f_id, a_id


# ------------------------------------------------------------------ queries
def list_documents(db):
    docs = db.all("SELECT * FROM regulatory_documents ORDER BY publication_date DESC, id DESC")
    counts = {r["document_id"]: r["n"] for r in db.all(
        "SELECT document_id, COUNT(*) AS n FROM obligations GROUP BY document_id")}
    for d in docs:
        d["obligation_count"] = counts.get(d["id"], 0)
    return docs


def get_document(db, doc_id):
    d = db.one("SELECT * FROM regulatory_documents WHERE id = ?", (doc_id,))
    if not d:
        raise ServiceError("Document not found.", 404)
    d["pages"] = db.all("SELECT page_no, text FROM document_pages WHERE document_id = ? ORDER BY page_no", (doc_id,))
    d["obligations"] = db.all(
        "SELECT id, clause_no, page_no, source_text, required_action, risk_level, confidence FROM obligations "
        "WHERE document_id = ? ORDER BY id", (doc_id,))
    d["obligation_count"] = len(d["obligations"])
    return d


def list_obligations(db, regulator=None, risk=None, q=None, document_id=None):
    sql = "SELECT * FROM obligations WHERE 1=1"
    params = []
    if regulator:
        sql += " AND regulator = ?"; params.append(regulator)
    if risk:
        sql += " AND risk_level = ?"; params.append(risk)
    if document_id:
        sql += " AND document_id = ?"; params.append(document_id)
    if q:
        sql += " AND (lower(source_text) LIKE ? OR lower(required_action) LIKE ? OR lower(id) LIKE ?)"
        like = f"%{q.lower()}%"; params += [like, like, like]
    rows = db.all(sql + " ORDER BY id", params)
    for r in rows:
        r["confidence_breakdown"] = jload(r["confidence_breakdown"], [])
    return rows


def get_obligation(db, obl_id):
    o = _obligation(db, obl_id)
    o["mappings"] = mappings_for(db, obl_id)
    f = db.one("SELECT * FROM compliance_findings WHERE obligation_id = ? ORDER BY id DESC", (obl_id,))
    o["finding"] = _finding_row(f) if f else None
    o["topic_label"] = TOPICS.get(o["topic"], {}).get("label")
    return o


def update_obligation(db, obl_id, data, user):
    o = _obligation(db, obl_id)
    allowed = ["interpretation", "required_action", "department", "owner", "deadline", "risk_level"]
    changes = {k: data[k] for k in allowed if k in data and data[k] != o.get(k)}
    if "risk_level" in changes and changes["risk_level"] not in SEVERITIES:
        raise ServiceError("Invalid risk level.", 422)
    if not changes:
        return get_obligation(db, obl_id)
    db.update("obligations", "id", obl_id, changes)
    audit(db, user, "Obligation edited", obl_id, {k: o[k] for k in changes}, changes, "Obligation details updated")
    return get_obligation(db, obl_id)


def mappings_for(db, obl_id):
    rows = db.all("SELECT * FROM mappings WHERE obligation_id = ? ORDER BY target_type DESC, score DESC", (obl_id,))
    pol = {p["id"]: p["name"] for p in db.all("SELECT id, name FROM policies")}
    ctl = {c["id"]: (c["name"], c["status"]) for c in db.all("SELECT id, name, status FROM controls")}
    for r in rows:
        r["rationale"] = jload(r["rationale"], [])
        if r["target_type"] == "policy":
            r["target_name"] = pol.get(r["target_id"], r["target_id"])
        else:
            name, status = ctl.get(r["target_id"], (r["target_id"], None))
            r["target_name"], r["control_status"] = name, status
    return rows


def mapping_overview(db):
    obls = db.all("SELECT id, regulator, clause_no, required_action, topic, department, document_id FROM obligations ORDER BY id")
    maps = db.all("SELECT * FROM mappings")
    finds = {f["obligation_id"]: _finding_row(f) for f in db.all("SELECT * FROM compliance_findings")}
    pol = {p["id"]: p["name"] for p in db.all("SELECT id, name FROM policies")}
    ctl = {c["id"]: c for c in db.all("SELECT id, name, status FROM controls")}
    by_obl = {}
    for m in maps:
        by_obl.setdefault(m["obligation_id"], []).append(m)
    out = []
    for o in obls:
        ms = by_obl.get(o["id"], [])
        f = finds.get(o["id"])
        out.append({
            **o,
            "policies": [{"id": m["target_id"], "name": pol.get(m["target_id"]), "score": m["score"], "method": m["method"], "mapping_id": m["id"]}
                         for m in ms if m["target_type"] == "policy"],
            "controls": [{"id": m["target_id"], "name": ctl.get(m["target_id"], {}).get("name"),
                          "status": ctl.get(m["target_id"], {}).get("status"), "score": m["score"], "method": m["method"], "mapping_id": m["id"]}
                         for m in ms if m["target_type"] == "control"],
            "mapping_confidence": round(100 * sum(m["score"] or 0 for m in ms) / len(ms)) if ms else 0,
            "missing": f["missing_controls"] if f else [],
            "uncovered": not any(m["target_type"] == "control" for m in ms),
        })
    return out


def add_mapping(db, obl_id, target_type, target_id, user):
    _obligation(db, obl_id)
    if target_type not in ("policy", "control"):
        raise ServiceError("target_type must be 'policy' or 'control'.", 422)
    table = "policies" if target_type == "policy" else "controls"
    if not db.one(f"SELECT id FROM {table} WHERE id = ?", (target_id,)):
        raise ServiceError(f"{target_id} does not exist.", 404)
    if db.one("SELECT id FROM mappings WHERE obligation_id = ? AND target_id = ?", (obl_id, target_id)):
        raise ServiceError(f"{target_id} is already mapped to {obl_id}.", 409)
    m_id = db.next_id("MAP", 5)
    db.insert("mappings", {"id": m_id, "obligation_id": obl_id, "target_type": target_type, "target_id": target_id,
                           "score": 1.0, "method": "manual", "rationale": [f"Manually mapped by {user['name']}"],
                           "created_by": user["name"], "created_at": now_iso()})
    audit(db, user, "Mapping changed", obl_id, None, {"added": target_id}, f"{user['name']} mapped {target_id} to {obl_id}")
    reassess(db, obl_id, user)
    return m_id


def remove_mapping(db, mapping_id, user):
    m = db.one("SELECT * FROM mappings WHERE id = ?", (mapping_id,))
    if not m:
        raise ServiceError("Mapping not found.", 404)
    db.execute("DELETE FROM mappings WHERE id = ?", (mapping_id,))
    audit(db, user, "Mapping changed", m["obligation_id"], {"removed": m["target_id"], "score": m["score"], "method": m["method"]},
          None, f"{user['name']} removed mapping {m['target_id']} from {m['obligation_id']}")
    reassess(db, m["obligation_id"], user)


def reassess(db, obl_id, user):
    """Re-run gap analysis after a mapping change. Prior decisions are kept in history, never overwritten silently."""
    obl = _obligation(db, obl_id)
    f = db.one("SELECT * FROM compliance_findings WHERE obligation_id = ? ORDER BY id DESC", (obl_id,))
    if not f:
        return
    f = _finding_row(f)
    policies, controls = _policies(db), _controls(db)
    _, missing = map_obligation(obl, policies, controls)
    pol_ids, mapped_controls, scores = _current_mapping_state(db, obl)
    mapped_ids = {c["id"] for c in mapped_controls}
    missing = [m for m in missing if m["id"] not in mapped_ids]
    result = assess(obl, mapped_controls, pol_ids, missing, reference_date(db), scores)
    before = {k: f[k] for k in ("status", "severity", "review_status", "affected_controls", "affected_policies")}
    changes = {"status": result["status"], "severity": result["severity"], "confidence": result["confidence"],
               "gap_description": result["gap_description"], "recommendation": result["recommendation"],
               "affected_policies": pol_ids, "affected_controls": [c["id"] for c in mapped_controls],
               "missing_controls": missing, "updated_at": now_iso(), "version": (f["version"] or 1) + 1}
    if f["review_status"] != "Pending":
        changes["review_status"] = "Pending"
    db.update("compliance_findings", "id", f["id"], changes)
    reopened = " Previous review decision retained in history; finding returned to Pending." if f["review_status"] != "Pending" else ""
    if reopened and isinstance(user, dict):
        _record_review(db, f["id"], user, "Reopened", "Mapping or control change triggered reassessment",
                       {"review_status": f["review_status"], "status": f["status"]},
                       {"review_status": "Pending", "status": result["status"]})
    audit(db, user, "Gap reassessed", f["id"], before,
          {k: changes[k] for k in ("status", "severity", "affected_controls", "affected_policies")} | {"review_status": changes.get("review_status", f["review_status"])},
          f"Finding recalculated after mapping change.{reopened}")
    _sync_action(db, f["id"], result, obl, user)


def _sync_action(db, finding_id, result, obl, user):
    a = db.one("SELECT * FROM action_items WHERE finding_id = ? ORDER BY id DESC", (finding_id,))
    needs = result["status"] in ("Partially Compliant", "Non-Compliant")
    if needs and not a:
        a_id = db.next_id("TSK", 4)
        db.insert("action_items", {
            "id": a_id, "finding_id": finding_id, "obligation_id": obl["id"], "clause_no": obl["clause_no"],
            "title": action_title(obl, result), "description": result["recommendation"], "owner": obl["owner"],
            "department": obl["department"], "priority": PRIORITY_FROM_SEVERITY[result["severity"]],
            "due_date": result["due_date"], "status": "Awaiting Approval", "progress": 0, "evidence": "",
            "created_by": "Action engine", "created_at": now_iso(), "updated_at": now_iso()})
        audit(db, user, "Task created", a_id, None, {"finding": finding_id}, f"Draft remediation task for {finding_id}")
    elif a and a["status"] == "Awaiting Approval":
        if needs:
            db.update("action_items", "id", a["id"], {"description": result["recommendation"],
                      "priority": PRIORITY_FROM_SEVERITY[result["severity"]], "due_date": result["due_date"], "updated_at": now_iso()})
        else:
            db.update("action_items", "id", a["id"], {"status": "Cancelled", "updated_at": now_iso()})
            audit(db, user, "Task updated", a["id"], {"status": "Awaiting Approval"}, {"status": "Cancelled"},
                  "Draft task cancelled: obligation now assessed as compliant")


# ------------------------------------------------------------------ findings and review
def list_findings(db, regulator=None, severity=None, department=None, status=None, review_status=None):
    sql = ("SELECT f.*, o.regulator, o.clause_no, o.source_text, o.required_action, o.regulation_title, "
           "o.page_no, o.document_id FROM compliance_findings f JOIN obligations o ON o.id = f.obligation_id WHERE 1=1")
    params = []
    for col, val in (("o.regulator", regulator), ("f.severity", severity), ("f.department", department),
                     ("f.status", status), ("f.review_status", review_status)):
        if val:
            sql += f" AND {col} = ?"; params.append(val)
    rows = db.all(sql + " ORDER BY f.id", params)
    return [_finding_row(r) for r in rows]


def get_finding(db, f_id):
    f = db.one("SELECT * FROM compliance_findings WHERE id = ?", (f_id,))
    if not f:
        raise ServiceError("Finding not found.", 404)
    f = _finding_row(f)
    f["obligation"] = get_obligation(db, f["obligation_id"])
    doc = db.one("SELECT id, title, reference_no, is_demo FROM regulatory_documents WHERE id = ?", (f["obligation"]["document_id"],))
    f["document"] = doc
    f["reviews"] = db.all("SELECT * FROM officer_reviews WHERE finding_id = ? ORDER BY created_at, id", (f_id,))
    for r in f["reviews"]:
        r["before_value"] = jload(r["before_value"], None)
        r["after_value"] = jload(r["after_value"], None)
    f["actions"] = db.all("SELECT * FROM action_items WHERE finding_id = ? ORDER BY id", (f_id,))
    return f


def _require_reviewer(user):
    if user["role"] not in REVIEWER_ROLES:
        raise ServiceError("Only a Compliance Officer or Administrator can review findings.", 403)


def _record_review(db, f_id, user, decision, reason=None, before=None, after=None):
    db.insert("officer_reviews", {"id": db.next_id("REV", 4), "finding_id": f_id, "reviewer_id": user["id"],
                                  "reviewer_name": user["name"], "decision": decision, "reason": reason,
                                  "before_value": before, "after_value": after, "created_at": now_iso()})


def approve_finding(db, f_id, user, comment=None):
    _require_reviewer(user)
    f = get_finding(db, f_id)
    if f["review_status"] == "Approved":
        raise ServiceError("This finding is already approved.", 409)
    if f["review_status"] == "Rejected":
        raise ServiceError("A rejected finding cannot be approved. Reassess the mapping to reopen it.", 409)
    ts = now_iso()
    db.update("compliance_findings", "id", f_id, {"review_status": "Approved", "reviewed_by": user["name"],
                                                  "reviewed_at": ts, "updated_at": ts})
    _record_review(db, f_id, user, "Approved", comment, {"review_status": f["review_status"]}, {"review_status": "Approved"})
    audit(db, user, "Finding approved", f_id, {"review_status": f["review_status"]}, {"review_status": "Approved", "at": ts},
          f"{user['name']} approved {f_id} ({f['status']}, {f['severity']})" + (f": {comment}" if comment else ""))
    for a in f["actions"]:
        if a["status"] == "Awaiting Approval":
            db.update("action_items", "id", a["id"], {"status": "Open", "updated_at": ts})
            audit(db, user, "Task assigned", a["id"], {"status": "Awaiting Approval"}, {"status": "Open", "owner": a["owner"]},
                  f"Task activated and assigned to {a['owner']} after approval of {f_id}")
    return get_finding(db, f_id)


def reject_finding(db, f_id, reason, user):
    _require_reviewer(user)
    if not (reason or "").strip() or len(reason.strip()) < 5:
        raise ServiceError("A rejection reason of at least 5 characters is required.", 422)
    f = get_finding(db, f_id)
    if f["review_status"] in ("Approved", "Rejected"):
        raise ServiceError(f"This finding is already {f['review_status'].lower()}.", 409)
    ts = now_iso()
    db.update("compliance_findings", "id", f_id, {"review_status": "Rejected", "reviewed_by": user["name"],
                                                  "reviewed_at": ts, "rejection_reason": reason.strip(), "updated_at": ts})
    _record_review(db, f_id, user, "Rejected", reason.strip(), {"review_status": f["review_status"]}, {"review_status": "Rejected"})
    audit(db, user, "Finding rejected", f_id, {"review_status": f["review_status"]}, {"review_status": "Rejected", "reason": reason.strip()},
          f"{user['name']} rejected {f_id}: {reason.strip()}")
    for a in f["actions"]:
        if a["status"] == "Awaiting Approval":
            db.update("action_items", "id", a["id"], {"status": "Cancelled", "updated_at": ts})
            audit(db, user, "Task updated", a["id"], {"status": "Awaiting Approval"}, {"status": "Cancelled"},
                  f"Draft task cancelled because {f_id} was rejected")
    return get_finding(db, f_id)


def edit_finding(db, f_id, data, user):
    _require_reviewer(user)
    f = get_finding(db, f_id)
    if f["review_status"] in ("Approved", "Rejected"):
        raise ServiceError(f"This finding is already {f['review_status'].lower()}; its decision cannot be overwritten.", 409)
    editable = ["interpretation", "status", "severity", "recommendation", "gap_description", "owner", "due_date"]
    changes = {k: data[k] for k in editable if k in data and data[k] is not None and data[k] != f.get(k)}
    if "status" in changes and changes["status"] not in FINDING_STATUSES:
        raise ServiceError("Invalid compliance status.", 422)
    if "severity" in changes and changes["severity"] not in SEVERITIES:
        raise ServiceError("Invalid severity.", 422)
    if "due_date" in changes:
        try:
            date.fromisoformat(changes["due_date"])
        except ValueError:
            raise ServiceError("Due date must be YYYY-MM-DD.", 422)
    new_controls = data.get("affected_controls")
    if new_controls is not None and sorted(new_controls) != sorted(f["affected_controls"]):
        valid = {c["id"] for c in db.all("SELECT id FROM controls")}
        bad = [c for c in new_controls if c not in valid]
        if bad:
            raise ServiceError(f"Unknown control IDs: {', '.join(bad)}", 422)
        for m in db.all("SELECT * FROM mappings WHERE obligation_id = ? AND target_type = 'control'", (f["obligation_id"],)):
            if m["target_id"] not in new_controls:
                db.execute("DELETE FROM mappings WHERE id = ?", (m["id"],))
        for cid in new_controls:
            if cid not in f["affected_controls"]:
                db.insert("mappings", {"id": db.next_id("MAP", 5), "obligation_id": f["obligation_id"], "target_type": "control",
                                       "target_id": cid, "score": 1.0, "method": "manual",
                                       "rationale": [f"Set by reviewer {user['name']}"], "created_by": user["name"], "created_at": now_iso()})
        changes["affected_controls"] = new_controls
    if not changes:
        raise ServiceError("No changes were made.", 422)
    before = {k: f.get(k) for k in changes}
    changes.update({"review_status": "Edited", "was_edited": 1, "version": (f["version"] or 1) + 1, "updated_at": now_iso()})
    db.update("compliance_findings", "id", f_id, changes)
    after = {k: v for k, v in changes.items() if k in before}
    _record_review(db, f_id, user, "Edited", data.get("comment"), before, after)
    audit(db, user, "Finding edited", f_id, before, after,
          f"{user['name']} revised {', '.join(before.keys())} on {f_id}; awaiting approval")
    for a in f["actions"]:
        if a["status"] == "Awaiting Approval":
            upd = {"updated_at": now_iso()}
            if "recommendation" in changes: upd["description"] = changes["recommendation"]
            if "severity" in changes: upd["priority"] = PRIORITY_FROM_SEVERITY[changes["severity"]]
            if "owner" in changes: upd["owner"] = changes["owner"]
            if "due_date" in changes: upd["due_date"] = changes["due_date"]
            db.update("action_items", "id", a["id"], upd)
    if changes.get("status") == "Compliant":
        for a in f["actions"]:
            if a["status"] == "Awaiting Approval":
                db.update("action_items", "id", a["id"], {"status": "Cancelled", "updated_at": now_iso()})
                audit(db, user, "Task updated", a["id"], {"status": "Awaiting Approval"}, {"status": "Cancelled"},
                      "Draft task cancelled: reviewer marked finding compliant")
    return get_finding(db, f_id)


# ------------------------------------------------------------------ actions
def list_actions(db, status=None, owner=None, priority=None):
    sql = "SELECT * FROM action_items WHERE 1=1"
    params = []
    for col, val in (("status", status), ("owner", owner), ("priority", priority)):
        if val:
            sql += f" AND {col} = ?"; params.append(val)
    return db.all(sql + " ORDER BY due_date, id", params)


def _validate_action(data, partial=False):
    if not partial and not (data.get("title") or "").strip():
        raise ServiceError("Task title is required.", 422)
    if "priority" in data and data["priority"] not in PRIORITIES:
        raise ServiceError("Invalid priority.", 422)
    if "status" in data and data["status"] not in ACTION_STATUSES:
        raise ServiceError("Invalid status.", 422)
    if data.get("due_date"):
        try:
            date.fromisoformat(data["due_date"])
        except ValueError:
            raise ServiceError("Due date must be YYYY-MM-DD.", 422)
    if "progress" in data:
        try:
            p = int(data["progress"])
        except (TypeError, ValueError):
            raise ServiceError("Progress must be a number.", 422)
        if not 0 <= p <= 100:
            raise ServiceError("Progress must be between 0 and 100.", 422)


def create_action(db, data, user):
    _validate_action(data)
    if data.get("finding_id") and not db.one("SELECT id FROM compliance_findings WHERE id = ?", (data["finding_id"],)):
        raise ServiceError("Linked finding does not exist.", 404)
    a_id = db.next_id("TSK", 4)
    obl_id, clause = data.get("obligation_id"), data.get("clause_no")
    if data.get("finding_id") and not obl_id:
        f = db.one("SELECT obligation_id FROM compliance_findings WHERE id = ?", (data["finding_id"],))
        obl_id = f["obligation_id"]
        clause = db.scalar("SELECT clause_no FROM obligations WHERE id = ?", (obl_id,))
    db.insert("action_items", {
        "id": a_id, "finding_id": data.get("finding_id"), "obligation_id": obl_id, "clause_no": clause,
        "title": data["title"].strip(), "description": data.get("description", ""), "owner": data.get("owner") or "Unassigned",
        "department": data.get("department", ""), "priority": data.get("priority", "Medium"),
        "due_date": data.get("due_date"), "status": "Open", "progress": 0, "evidence": "",
        "created_by": user["name"], "created_at": now_iso(), "updated_at": now_iso()})
    audit(db, user, "Task created", a_id, None, {"title": data["title"], "owner": data.get("owner")}, f"{user['name']} created task '{data['title']}'")
    return db.one("SELECT * FROM action_items WHERE id = ?", (a_id,))


def update_action(db, a_id, data, user):
    a = db.one("SELECT * FROM action_items WHERE id = ?", (a_id,))
    if not a:
        raise ServiceError("Task not found.", 404)
    _validate_action(data, partial=True)
    fields = ["title", "description", "owner", "department", "priority", "due_date", "status", "progress", "evidence"]
    changes = {k: data[k] for k in fields if k in data and data[k] != a.get(k)}
    if a["status"] == "Awaiting Approval" and changes.get("status") not in (None, "Awaiting Approval"):
        raise ServiceError("This task activates when its finding is approved in Officer Review.", 409)
    if changes.get("status") == "Completed":
        ev = changes.get("evidence", a.get("evidence"))
        if not (ev or "").strip():
            raise ServiceError("Add completion evidence before marking the task completed.", 422)
        changes["progress"] = 100
        changes["completed_at"] = now_iso()
    if "progress" in changes:
        changes["progress"] = int(changes["progress"])
        if changes["progress"] == 100 and "status" not in changes and a["status"] != "Completed":
            pass
        elif changes["progress"] > 0 and a["status"] == "Open" and "status" not in changes:
            changes["status"] = "In Progress"
    if not changes:
        return a
    changes["updated_at"] = now_iso()
    db.update("action_items", "id", a_id, changes)
    before = {k: a.get(k) for k in changes if k not in ("updated_at", "completed_at")}
    after = {k: v for k, v in changes.items() if k not in ("updated_at", "completed_at")}
    if "owner" in changes:
        audit(db, user, "Task assigned", a_id, {"owner": a["owner"]}, {"owner": changes["owner"]}, f"Task reassigned to {changes['owner']}")
    if changes.get("status") == "Completed":
        audit(db, user, "Task completed", a_id, {"status": a["status"]}, {"status": "Completed", "evidence": changes.get("evidence", a["evidence"])},
              f"{user['name']} completed '{a['title']}' with evidence")
    rest = {k: v for k, v in after.items() if k not in ("owner",) and not (k == "status" and v == "Completed")}
    if rest:
        audit(db, user, "Task updated", a_id, {k: before[k] for k in rest}, rest, f"Task updated: {', '.join(rest.keys())}")
    return db.one("SELECT * FROM action_items WHERE id = ?", (a_id,))


# ------------------------------------------------------------------ policies and controls
def list_policies(db):
    return _policies(db)


def get_policy(db, pid):
    for p in _policies(db):
        if p["id"] == pid:
            return p
    raise ServiceError("Policy not found.", 404)


def update_policy(db, pid, data, user):
    p = get_policy(db, pid)
    fields = ["name", "description", "version", "last_reviewed", "department", "sections", "control_refs"]
    changes = {k: data[k] for k in fields if k in data and data[k] != p.get(k)}
    if "sections" in changes:
        for s in changes["sections"]:
            if not str(s.get("no", "")).strip() or not str(s.get("text", "")).strip():
                raise ServiceError("Each section needs a number and text.", 422)
            s.setdefault("tags", [])
            s.setdefault("title", "")
    if not changes:
        return p
    changes["updated_at"] = now_iso()
    db.update("policies", "id", pid, changes)
    audit(db, user, "Policy edited", pid, {k: p.get(k) for k in changes if k != "updated_at"},
          {k: v for k, v in changes.items() if k != "updated_at"}, f"{user['name']} edited {p['name']}")
    return get_policy(db, pid)


def list_controls(db):
    return _controls(db)


def update_control(db, cid, data, user):
    c = db.one("SELECT * FROM controls WHERE id = ?", (cid,))
    if not c:
        raise ServiceError("Control not found.", 404)
    if "status" in data and data["status"] not in ("Implemented", "Partially Implemented", "Not Implemented", "Planned"):
        raise ServiceError("Invalid control status.", 422)
    fields = ["name", "description", "owner", "department", "status", "coverage_note", "last_reviewed", "evidence_ref"]
    changes = {k: data[k] for k in fields if k in data and data[k] != c.get(k)}
    if not changes:
        return c
    changes["updated_at"] = now_iso()
    db.update("controls", "id", cid, changes)
    audit(db, user, "Control updated", cid, {k: c.get(k) for k in changes if k != "updated_at"},
          {k: v for k, v in changes.items() if k != "updated_at"}, f"{user['name']} updated {cid} {c['name']}")
    reassessed = []
    if "status" in changes or "coverage_note" in changes:
        for row in db.all("SELECT DISTINCT obligation_id FROM mappings WHERE target_type = 'control' AND target_id = ?", (cid,)):
            reassess(db, row["obligation_id"], user)
            reassessed.append(row["obligation_id"])
    out = db.one("SELECT * FROM controls WHERE id = ?", (cid,))
    out["reassessed"] = reassessed
    return out


# ------------------------------------------------------------------ assistant
def ask_assistant(db, question, user, history=None):
    from .engine import ai_assistant as AI
    q = (question or "").strip()
    if len(q) < 2:
        raise ServiceError("Please enter a question.", 422)
    if len(q) > 1000:
        raise ServiceError("Questions are limited to 1000 characters.", 422)
    policies = _policies(db)
    notice = None
    result = None
    if AI.enabled():
        try:
            result = AI.ask(q, policies, history, get_settings(db).get("organisation_name", "Demo Bank Ltd"))
        except AI.AIError as e:
            notice = (f"{e} Showing the closest policy-search result instead." if e.kind != "auth"
                      else "AI answers are unavailable (API key problem). Showing the policy-search result instead.")
    if result is None:
        result = answer_question(q, policies)
        result["source"] = "policy" if result["answered"] else "none"
        result["engine"] = "rules"
    result["notice"] = notice
    audit(db, user, "Policy question asked", None, None,
          {"answered": result["answered"], "source": result["source"], "engine": result["engine"],
           "citations": [f"{c['policy_id']} s.{c['section']}" for c in result["citations"]]},
          f"Q: {q[:120]}")
    return result


# ------------------------------------------------------------------ dashboard
def _quarter(d):
    try:
        dt = date.fromisoformat(d)
    except (TypeError, ValueError):
        return None
    return f"{dt.year} Q{(dt.month - 1) // 3 + 1}"


def dashboard(db):
    ref = reference_date(db)
    docs = db.all("SELECT id, title, regulator, publication_date, status, reference_no FROM regulatory_documents ORDER BY publication_date DESC")
    findings = db.all("SELECT status, severity, review_status FROM compliance_findings")
    actions = db.all("SELECT id, title, owner, due_date, status, priority, clause_no FROM action_items")
    live = [f for f in findings if f["review_status"] != "Rejected"]
    open_gaps = [f for f in live if f["status"] in ("Partially Compliant", "Non-Compliant")]

    regs = sorted({d["regulator"] for d in docs})
    qs = sorted({q for q in (_quarter(d["publication_date"]) for d in docs) if q})
    quarters = []
    if qs:
        y, n = int(qs[0][:4]), int(qs[0][-1])
        while f"{y} Q{n}" <= qs[-1]:
            quarters.append(f"{y} Q{n}")
            n += 1
            if n == 5:
                y, n = y + 1, 1
    activity = []
    for q in quarters:
        row = {"period": q}
        for r in regs:
            row[r] = sum(1 for d in docs if d["regulator"] == r and _quarter(d["publication_date"]) == q)
        activity.append(row)

    status_counts = {"Compliant": 0, "Partially Compliant": 0, "Non-Compliant": 0, "Pending Review": 0}
    for f in live:
        if f["review_status"] in ("Pending", "Edited"):
            status_counts["Pending Review"] += 1
        elif f["status"] in status_counts:
            status_counts[f["status"]] += 1
    risk = {s: sum(1 for f in open_gaps if f["severity"] == s) for s in SEVERITIES}

    upcoming = []
    for a in sorted([a for a in actions if a["status"] not in ("Completed", "Cancelled") and a["due_date"]], key=lambda a: a["due_date"])[:6]:
        days = (date.fromisoformat(a["due_date"]) - ref).days
        urgency = "Overdue" if days < 0 else "Urgent" if days <= 14 else "Due soon" if days <= 30 else "On track"
        upcoming.append({**a, "days_left": days, "urgency": urgency})

    recent = db.all("SELECT * FROM audit_logs WHERE action <> 'User signed in' AND action <> 'Policy question asked' ORDER BY ts DESC, id DESC LIMIT 8")
    return {
        "reference_date": ref.isoformat(),
        "kpis": {
            "regulations": len(docs),
            "obligations": db.scalar("SELECT COUNT(*) AS n FROM obligations") or 0,
            "open_gaps": len(open_gaps),
            "critical": risk["Critical"],
            "pending_approvals": sum(1 for f in findings if f["review_status"] in ("Pending", "Edited")),
            "completed_tasks": sum(1 for a in actions if a["status"] == "Completed"),
            "total_tasks": sum(1 for a in actions if a["status"] != "Cancelled"),
        },
        "regulators": regs,
        "activity": activity,
        "compliance_status": [{"name": k, "value": v} for k, v in status_counts.items()],
        "risk_distribution": [{"name": k, "value": v} for k, v in risk.items()],
        "recent_documents": docs[:5],
        "upcoming": upcoming,
        "recent_activity": recent,
    }


def list_audit(db, q=None, action=None, user_name=None, limit=500):
    sql = "SELECT * FROM audit_logs WHERE 1=1"
    params = []
    if action:
        sql += " AND action = ?"; params.append(action)
    if user_name:
        sql += " AND user_name = ?"; params.append(user_name)
    if q:
        like = f"%{q.lower()}%"
        sql += " AND (lower(description) LIKE ? OR lower(record_id) LIKE ? OR lower(id) LIKE ?)"
        params += [like, like, like]
    limit = max(1, min(int(limit or 500), 2000))
    return db.all(sql + f" ORDER BY ts DESC, id DESC LIMIT {limit}", params)
