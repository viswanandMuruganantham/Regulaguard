"""
Seeds the demo workspace. The demo documents are pushed through the same
extraction -> mapping -> gap -> action pipeline as an uploaded PDF, so every
number on the dashboard is derived from data, not typed in.
"""
import os
from datetime import date

from .db import get_db
from .schema import create_schema, is_seeded
from . import services as S
from .seed_data import DOCUMENTS, CONTROLS, POLICIES, USERS

SYSTEM = "System (demo seed)"


def seed(force=False):
    create_schema()
    if is_seeded() and not force:
        return False
    password = os.getenv("DEMO_PASSWORD", "Demo@2026")
    with get_db() as db:
        db.insert("settings", {"key": "reference_date", "value": os.getenv("DEMO_REFERENCE_DATE", date.today().isoformat())})
        db.insert("settings", {"key": "organisation_name", "value": "Demo Bank Ltd"})
        for uid, name, email, role, dept in USERS:
            db.insert("users", {"id": uid, "name": name, "email": email, "role": role, "department": dept,
                                "password_hash": S.hash_password(password), "created_at": S.now_iso()})
        for (cid, name, desc, owner, dept, status, note, sla, reviewed, evidence, kws) in CONTROLS:
            db.insert("controls", {"id": cid, "name": name, "description": desc, "owner": owner, "department": dept,
                                   "status": status, "coverage_note": note, "sla_hours": sla, "last_reviewed": reviewed,
                                   "evidence_ref": evidence, "keywords": kws, "updated_at": S.now_iso()})
        for p in POLICIES:
            db.insert("policies", {**p, "status": "Approved", "updated_at": S.now_iso()})
        S.audit(db, SYSTEM, "Workspace initialised", None, None, {"policies": len(POLICIES), "controls": len(CONTROLS)},
                "Demo policy handbook and control register loaded (DEMO DATA)")

    for d in DOCUMENTS:
        with get_db() as db:
            pages = [(i + 1, t) for i, t in enumerate(d["pages"])]
            meta = {k: d[k] for k in ("title", "regulator", "reference_no", "publication_date", "effective_date", "doc_type")}
            doc_id = S.create_document(db, meta, pages, SYSTEM, filename=None, is_demo=True)
            S.process_document(db, doc_id, SYSTEM)

    _simulate_history()
    return True


def _simulate_history():
    """Realistic review history so the demo opens mid-workflow; at least half the findings stay pending."""
    with get_db() as db:
        officer = S.user_by_id(db, "USR-001")
        analyst = S.user_by_id(db, "USR-002")
        S.audit(db, officer, "User signed in", officer["id"], None, None, f"{officer['name']} signed in")
        gaps = [f for f in S.list_findings(db) if f["status"] != "Compliant"]
        compliant = [f for f in S.list_findings(db) if f["status"] == "Compliant"]
        to_approve = gaps[0:8:2]  # every other gap among the first eight
        for f in to_approve:
            S.approve_finding(db, f["id"], officer, "Reviewed against control evidence.")
        for f in compliant[:2]:
            S.approve_finding(db, f["id"], officer, "Control evidence sighted.")
        pending = [f for f in S.list_findings(db, review_status="Pending") if f["status"] != "Compliant"]
        highs = [f for f in pending if f["severity"] == "High"]
        if highs:
            target = highs[-1]
            S.edit_finding(db, target["id"], {"severity": "Medium",
                                              "recommendation": target["recommendation"] + " Phase 1: cover customer-facing systems first.",
                                              "comment": "Compensating controls reduce exposure."}, officer)
        if compliant[2:3]:
            S.reject_finding(db, compliant[2]["id"], "Duplicate of a finding already tracked under another circular.", officer)

        open_tasks = S.list_actions(db, status="Open")
        if open_tasks:
            S.update_action(db, open_tasks[0]["id"], {"progress": 60}, analyst)
            S.update_action(db, open_tasks[0]["id"], {"evidence": "Change ticket CHG-20431 raised; rollout 60% complete."}, analyst)
        if len(open_tasks) > 1:
            S.update_action(db, open_tasks[1]["id"], {"status": "Completed",
                                                      "evidence": "Signed test report EV-2026-118 uploaded to GRC evidence library."}, analyst)
        if len(open_tasks) > 2:
            S.update_action(db, open_tasks[2]["id"], {"progress": 25}, analyst)
