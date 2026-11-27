"""Table definitions (portable across SQLite and Postgres)."""
from .db import get_db, IS_PG

TABLES = [
    """CREATE TABLE IF NOT EXISTS counters (
        name TEXT PRIMARY KEY,
        value INTEGER NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        role TEXT NOT NULL,
        department TEXT,
        password_hash TEXT NOT NULL,
        created_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS regulatory_documents (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        regulator TEXT NOT NULL,
        reference_no TEXT,
        publication_date TEXT,
        effective_date TEXT,
        doc_type TEXT,
        status TEXT NOT NULL,
        is_demo INTEGER NOT NULL DEFAULT 0,
        source_note TEXT,
        filename TEXT,
        page_count INTEGER DEFAULT 0,
        uploaded_by TEXT,
        created_at TEXT,
        processed_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS document_pages (
        id TEXT PRIMARY KEY,
        document_id TEXT NOT NULL REFERENCES regulatory_documents(id),
        page_no INTEGER NOT NULL,
        text TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS obligations (
        id TEXT PRIMARY KEY,
        document_id TEXT NOT NULL REFERENCES regulatory_documents(id),
        regulation_title TEXT,
        regulator TEXT,
        clause_no TEXT,
        source_text TEXT NOT NULL,
        interpretation TEXT,
        required_action TEXT,
        department TEXT,
        owner TEXT,
        deadline TEXT,
        deadline_hours REAL,
        effective_date TEXT,
        topic TEXT,
        risk_category TEXT,
        risk_level TEXT,
        responsible_entity TEXT,
        confidence INTEGER,
        confidence_breakdown TEXT,
        page_no INTEGER,
        is_demo INTEGER DEFAULT 0,
        created_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS policies (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        description TEXT,
        version TEXT,
        last_reviewed TEXT,
        department TEXT,
        status TEXT,
        sections TEXT,
        control_refs TEXT,
        keywords TEXT,
        updated_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS controls (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        description TEXT,
        owner TEXT,
        department TEXT,
        status TEXT,
        coverage_note TEXT,
        sla_hours REAL,
        last_reviewed TEXT,
        evidence_ref TEXT,
        keywords TEXT,
        updated_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS mappings (
        id TEXT PRIMARY KEY,
        obligation_id TEXT NOT NULL REFERENCES obligations(id),
        target_type TEXT NOT NULL,
        target_id TEXT NOT NULL,
        score REAL,
        method TEXT,
        rationale TEXT,
        created_by TEXT,
        created_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS compliance_findings (
        id TEXT PRIMARY KEY,
        obligation_id TEXT NOT NULL REFERENCES obligations(id),
        status TEXT NOT NULL,
        severity TEXT NOT NULL,
        confidence INTEGER,
        gap_description TEXT,
        recommendation TEXT,
        interpretation TEXT,
        affected_policies TEXT,
        affected_controls TEXT,
        missing_controls TEXT,
        owner TEXT,
        department TEXT,
        due_date TEXT,
        review_status TEXT NOT NULL,
        was_edited INTEGER DEFAULT 0,
        reviewed_by TEXT,
        reviewed_at TEXT,
        rejection_reason TEXT,
        version INTEGER DEFAULT 1,
        created_at TEXT,
        updated_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS action_items (
        id TEXT PRIMARY KEY,
        finding_id TEXT,
        obligation_id TEXT,
        clause_no TEXT,
        title TEXT NOT NULL,
        description TEXT,
        owner TEXT,
        department TEXT,
        priority TEXT,
        due_date TEXT,
        status TEXT NOT NULL,
        progress INTEGER DEFAULT 0,
        evidence TEXT,
        created_by TEXT,
        created_at TEXT,
        updated_at TEXT,
        completed_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS officer_reviews (
        id TEXT PRIMARY KEY,
        finding_id TEXT NOT NULL,
        reviewer_id TEXT,
        reviewer_name TEXT,
        decision TEXT NOT NULL,
        reason TEXT,
        before_value TEXT,
        after_value TEXT,
        created_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS audit_logs (
        id TEXT PRIMARY KEY,
        ts TEXT NOT NULL,
        user_name TEXT,
        action TEXT NOT NULL,
        record_id TEXT,
        previous_value TEXT,
        new_value TEXT,
        description TEXT
    )""",
]

SQLITE_TRIGGERS = [
    """CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit_logs
       BEGIN SELECT RAISE(ABORT, 'audit_logs is append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit_logs
       BEGIN SELECT RAISE(ABORT, 'audit_logs is append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS reviews_no_update BEFORE UPDATE ON officer_reviews
       BEGIN SELECT RAISE(ABORT, 'officer_reviews is append-only'); END""",
]

PG_TRIGGERS = [
    """CREATE OR REPLACE FUNCTION rg_append_only() RETURNS trigger AS $$
       BEGIN RAISE EXCEPTION 'table is append-only'; END; $$ LANGUAGE plpgsql""",
    "DROP TRIGGER IF EXISTS audit_no_change ON audit_logs",
    """CREATE TRIGGER audit_no_change BEFORE UPDATE OR DELETE ON audit_logs
       FOR EACH ROW EXECUTE FUNCTION rg_append_only()""",
    "DROP TRIGGER IF EXISTS reviews_no_update ON officer_reviews",
    """CREATE TRIGGER reviews_no_update BEFORE UPDATE ON officer_reviews
       FOR EACH ROW EXECUTE FUNCTION rg_append_only()""",
]

INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_obl_doc ON obligations(document_id)",
    "CREATE INDEX IF NOT EXISTS idx_map_obl ON mappings(obligation_id)",
    "CREATE INDEX IF NOT EXISTS idx_find_obl ON compliance_findings(obligation_id)",
    "CREATE INDEX IF NOT EXISTS idx_pages_doc ON document_pages(document_id)",
    "CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_logs(ts)",
]


def create_schema():
    with get_db() as db:
        for t in TABLES:
            db.execute(t)
        for i in INDEXES:
            db.execute(i)
        for t in (PG_TRIGGERS if IS_PG else SQLITE_TRIGGERS):
            db.execute(t)


def is_seeded() -> bool:
    with get_db() as db:
        return (db.scalar("SELECT COUNT(*) AS n FROM users") or 0) > 0


def drop_all():
    """Used only by the reset script. Drops triggers first so append-only tables can go."""
    with get_db() as db:
        if IS_PG:
            db.execute("DROP TABLE IF EXISTS audit_logs, officer_reviews, action_items, compliance_findings, "
                       "mappings, controls, policies, obligations, document_pages, regulatory_documents, "
                       "users, settings, counters CASCADE")
        else:
            for name in ["audit_no_update", "audit_no_delete", "reviews_no_update"]:
                db.execute(f"DROP TRIGGER IF EXISTS {name}")
            for tbl in ["audit_logs", "officer_reviews", "action_items", "compliance_findings", "mappings",
                        "controls", "policies", "obligations", "document_pages", "regulatory_documents",
                        "users", "settings", "counters"]:
                db.execute(f"DROP TABLE IF EXISTS {tbl}")
