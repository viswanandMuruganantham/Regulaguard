"""
RegulaGuard API (FastAPI).
Thin HTTP layer over app.services; Swagger UI is served at /docs.
"""
import os
import re
from typing import List, Optional

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import services as S
from .db import get_db, IS_PG
from .seed import seed

app = FastAPI(
    title="RegulaGuard API",
    version="1.0.0",
    description="Rule-based regulatory intelligence and compliance workflow API. "
                "No AI services are used: extraction, mapping and gap analysis are deterministic rules. "
                "DEMO DATA - illustrative, not an official legal interpretation.",
)

origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=os.getenv("CORS_ORIGIN_REGEX") or None,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    if os.getenv("AUTO_SEED", "true").lower() == "true":
        seed()
    else:
        from .schema import create_schema
        create_schema()


@app.exception_handler(S.ServiceError)
def service_error(_: Request, exc: S.ServiceError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.message})


@app.exception_handler(Exception)
def unhandled(_: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": f"Server error: {type(exc).__name__}"})


# ------------------------------------------------------------------ auth dependency
def current_user(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Sign in required.")
    uid = S.read_token(authorization.split(" ", 1)[1].strip())
    if not uid:
        raise HTTPException(401, "Session expired. Please sign in again.")
    with get_db() as db:
        u = S.user_by_id(db, uid)
    if not u:
        raise HTTPException(401, "User no longer exists.")
    return u


# ------------------------------------------------------------------ models
class LoginIn(BaseModel):
    email: str
    password: str


class ObligationIn(BaseModel):
    interpretation: Optional[str] = None
    required_action: Optional[str] = None
    department: Optional[str] = None
    owner: Optional[str] = None
    deadline: Optional[str] = None
    risk_level: Optional[str] = None


class MappingIn(BaseModel):
    obligation_id: str
    target_type: str
    target_id: str


class ApproveIn(BaseModel):
    comment: Optional[str] = None


class RejectIn(BaseModel):
    reason: str


class FindingEditIn(BaseModel):
    interpretation: Optional[str] = None
    status: Optional[str] = None
    severity: Optional[str] = None
    recommendation: Optional[str] = None
    gap_description: Optional[str] = None
    owner: Optional[str] = None
    due_date: Optional[str] = None
    affected_controls: Optional[List[str]] = None
    comment: Optional[str] = None


class ActionIn(BaseModel):
    title: str
    description: Optional[str] = ""
    owner: Optional[str] = None
    department: Optional[str] = ""
    priority: Optional[str] = "Medium"
    due_date: Optional[str] = None
    finding_id: Optional[str] = None


class ActionUpdateIn(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    owner: Optional[str] = None
    department: Optional[str] = None
    priority: Optional[str] = None
    due_date: Optional[str] = None
    status: Optional[str] = None
    progress: Optional[int] = None
    evidence: Optional[str] = None


class Section(BaseModel):
    no: str
    title: Optional[str] = ""
    text: str
    tags: Optional[List[str]] = []


class PolicyIn(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    version: Optional[str] = None
    last_reviewed: Optional[str] = None
    department: Optional[str] = None
    sections: Optional[List[Section]] = None
    control_refs: Optional[List[str]] = None


class ControlIn(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    owner: Optional[str] = None
    department: Optional[str] = None
    status: Optional[str] = None
    coverage_note: Optional[str] = None
    last_reviewed: Optional[str] = None
    evidence_ref: Optional[str] = None


class Turn(BaseModel):
    role: str
    text: str


class AskIn(BaseModel):
    question: str
    history: Optional[List[Turn]] = None


class SettingsIn(BaseModel):
    reference_date: Optional[str] = None
    organisation_name: Optional[str] = None


def _set(model: BaseModel):
    data = model.model_dump(exclude_none=True) if hasattr(model, "model_dump") else model.dict(exclude_none=True)
    return data


# ------------------------------------------------------------------ system
@app.get("/", tags=["system"])
def root():
    return {"name": "RegulaGuard API", "docs": "/docs", "health": "/api/health"}


@app.get("/api/health", tags=["system"])
def health():
    with get_db() as db:
        n = db.scalar("SELECT COUNT(*) AS n FROM regulatory_documents")
    from .engine.ai_assistant import status as ai_status
    return {"status": "ok", "database": "postgres" if IS_PG else "sqlite", "documents": n, "ai": ai_status()}


@app.post("/api/auth/login", tags=["auth"])
def login(body: LoginIn):
    with get_db() as db:
        return S.login(db, body.email, body.password)


@app.get("/api/auth/me", tags=["auth"])
def me(user=Depends(current_user)):
    return S.public_user(user)


@app.get("/api/users", tags=["auth"])
def users(user=Depends(current_user)):
    with get_db() as db:
        return [S.public_user(u) for u in db.all("SELECT * FROM users ORDER BY id")]


@app.get("/api/settings", tags=["system"])
def get_settings(user=Depends(current_user)):
    with get_db() as db:
        return S.get_settings(db)


@app.put("/api/settings", tags=["system"])
def put_settings(body: SettingsIn, user=Depends(current_user)):
    if user["role"] != "Administrator" and user["role"] != "Compliance Officer":
        raise HTTPException(403, "Only an Administrator or Compliance Officer can change settings.")
    with get_db() as db:
        return S.update_settings(db, _set(body), user)


@app.get("/api/dashboard", tags=["dashboard"])
def dashboard(user=Depends(current_user)):
    with get_db() as db:
        return S.dashboard(db)


# ------------------------------------------------------------------ documents
@app.get("/api/documents", tags=["documents"])
def documents(user=Depends(current_user)):
    with get_db() as db:
        return S.list_documents(db)


@app.get("/api/documents/{doc_id}", tags=["documents"])
def document(doc_id: str, user=Depends(current_user)):
    with get_db() as db:
        return S.get_document(db, doc_id)


@app.post("/api/documents/upload", tags=["documents"])
async def upload(
    file: UploadFile = File(...),
    title: str = Form(...),
    regulator: str = Form(...),
    reference_no: str = Form(""),
    publication_date: str = Form(""),
    effective_date: str = Form(""),
    doc_type: str = Form("Circular"),
    user=Depends(current_user),
):
    name = file.filename or "upload.pdf"
    if not name.lower().endswith(".pdf"):
        raise HTTPException(422, "Only PDF files are accepted.")
    data = await file.read()
    if len(data) == 0:
        raise HTTPException(422, "The uploaded file is empty.")
    if len(data) > S.MAX_UPLOAD_BYTES:
        raise HTTPException(413, "PDF exceeds the 15 MB limit.")
    for label, value in (("Publication date", publication_date), ("Effective date", effective_date)):
        if value and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise HTTPException(422, f"{label} must be YYYY-MM-DD.")
    pages = S.pdf_to_pages(data)
    meta = {"title": title, "regulator": regulator, "reference_no": reference_no,
            "publication_date": publication_date or None, "effective_date": effective_date or None, "doc_type": doc_type}
    with get_db() as db:
        doc_id = S.create_document(db, meta, pages, user, filename=name)
        result = S.process_document(db, doc_id, user)
    return result


# ------------------------------------------------------------------ obligations and mappings
@app.get("/api/obligations", tags=["obligations"])
def obligations(regulator: Optional[str] = None, risk: Optional[str] = None, q: Optional[str] = None,
                document_id: Optional[str] = None, user=Depends(current_user)):
    with get_db() as db:
        return S.list_obligations(db, regulator, risk, q, document_id)


@app.get("/api/obligations/{obl_id}", tags=["obligations"])
def obligation(obl_id: str, user=Depends(current_user)):
    with get_db() as db:
        return S.get_obligation(db, obl_id)


@app.put("/api/obligations/{obl_id}", tags=["obligations"])
def put_obligation(obl_id: str, body: ObligationIn, user=Depends(current_user)):
    with get_db() as db:
        return S.update_obligation(db, obl_id, _set(body), user)


@app.get("/api/mappings", tags=["mapping"])
def mappings(obligation_id: Optional[str] = None, user=Depends(current_user)):
    with get_db() as db:
        if obligation_id:
            return S.mappings_for(db, obligation_id)
        return S.mapping_overview(db)


@app.post("/api/mappings", tags=["mapping"])
def add_mapping(body: MappingIn, user=Depends(current_user)):
    with get_db() as db:
        m_id = S.add_mapping(db, body.obligation_id, body.target_type, body.target_id, user)
        return {"id": m_id, "mappings": S.mappings_for(db, body.obligation_id)}


@app.delete("/api/mappings/{mapping_id}", tags=["mapping"])
def delete_mapping(mapping_id: str, user=Depends(current_user)):
    with get_db() as db:
        S.remove_mapping(db, mapping_id, user)
    return {"deleted": mapping_id}


# ------------------------------------------------------------------ policies and controls
@app.get("/api/policies", tags=["policies"])
def policies(user=Depends(current_user)):
    with get_db() as db:
        return S.list_policies(db)


@app.get("/api/policies/{pid}", tags=["policies"])
def policy(pid: str, user=Depends(current_user)):
    with get_db() as db:
        return S.get_policy(db, pid)


@app.put("/api/policies/{pid}", tags=["policies"])
def put_policy(pid: str, body: PolicyIn, user=Depends(current_user)):
    data = _set(body)
    if "sections" in data:
        data["sections"] = [dict(s) for s in data["sections"]]
    with get_db() as db:
        return S.update_policy(db, pid, data, user)


@app.get("/api/controls", tags=["controls"])
def controls(user=Depends(current_user)):
    with get_db() as db:
        return S.list_controls(db)


@app.put("/api/controls/{cid}", tags=["controls"])
def put_control(cid: str, body: ControlIn, user=Depends(current_user)):
    with get_db() as db:
        return S.update_control(db, cid, _set(body), user)


# ------------------------------------------------------------------ findings and review
@app.get("/api/findings", tags=["findings"])
def findings(regulator: Optional[str] = None, severity: Optional[str] = None, department: Optional[str] = None,
             status: Optional[str] = None, review_status: Optional[str] = None, user=Depends(current_user)):
    with get_db() as db:
        return S.list_findings(db, regulator, severity, department, status, review_status)


@app.get("/api/findings/{f_id}", tags=["findings"])
def finding(f_id: str, user=Depends(current_user)):
    with get_db() as db:
        return S.get_finding(db, f_id)


@app.post("/api/findings/{f_id}/approve", tags=["review"])
def approve(f_id: str, body: ApproveIn = ApproveIn(), user=Depends(current_user)):
    with get_db() as db:
        return S.approve_finding(db, f_id, user, body.comment)


@app.post("/api/findings/{f_id}/reject", tags=["review"])
def reject(f_id: str, body: RejectIn, user=Depends(current_user)):
    with get_db() as db:
        return S.reject_finding(db, f_id, body.reason, user)


@app.put("/api/findings/{f_id}", tags=["review"])
def edit(f_id: str, body: FindingEditIn, user=Depends(current_user)):
    with get_db() as db:
        return S.edit_finding(db, f_id, _set(body), user)


# ------------------------------------------------------------------ actions
@app.get("/api/actions", tags=["actions"])
def actions(status: Optional[str] = None, owner: Optional[str] = None, priority: Optional[str] = None,
            user=Depends(current_user)):
    with get_db() as db:
        return S.list_actions(db, status, owner, priority)


@app.post("/api/actions", tags=["actions"])
def create_action(body: ActionIn, user=Depends(current_user)):
    with get_db() as db:
        return S.create_action(db, _set(body), user)


@app.put("/api/actions/{a_id}", tags=["actions"])
def update_action(a_id: str, body: ActionUpdateIn, user=Depends(current_user)):
    with get_db() as db:
        return S.update_action(db, a_id, _set(body), user)


# ------------------------------------------------------------------ audit and assistant
@app.get("/api/audit", tags=["audit"])
def audit(q: Optional[str] = None, action: Optional[str] = None, user_name: Optional[str] = None,
          limit: int = 500, user=Depends(current_user)):
    with get_db() as db:
        return S.list_audit(db, q, action, user_name, limit)


@app.post("/api/assistant/ask", tags=["assistant"])
def ask(body: AskIn, user=Depends(current_user)):
    with get_db() as db:
        history = [t.model_dump() for t in body.history] if body.history else None
        return S.ask_assistant(db, body.question, user, history)
