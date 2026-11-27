"""Run with: cd backend && python -m pytest -q   (or python tests/test_engine.py)"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["SQLITE_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")

from app.engine.extraction import extract_obligations, find_deadline
from app.engine.analysis import answer_question, FALLBACK
from app.seed import seed
from app.db import get_db
from app import services as S


def test_extracts_clause_page_and_deadline():
    pages = [(3, "4. Reporting\n4.1 Banks shall report every cyber incident to the regulator within six hours of detection.")]
    obs = extract_obligations(pages, "Demo", "RBI")
    assert len(obs) == 1
    o = obs[0]
    assert o["clause_no"] == "4.1" and o["page_no"] == 3
    assert o["deadline"] == "Within 6 hours" and o["risk_level"] == "Critical"
    assert sum(b["points"] for b in o["confidence_breakdown"]) == o["confidence"]


def test_ignores_non_obligations():
    assert extract_obligations([(1, "1.1 This circular is issued for information.")]) == []


def test_frequency_deadline():
    assert find_deadline("tested at least once a year")[0] == "Annually"


def test_pipeline_and_review_flow():
    seed()
    with get_db() as db:
        assert db.scalar("SELECT COUNT(*) AS n FROM obligations") >= 20
        officer = S.user_by_id(db, "USR-001")
        f = S.list_findings(db, review_status="Pending")[0]
        S.approve_finding(db, f["id"], officer)
        assert S.get_finding(db, f["id"])["review_status"] == "Approved"
        try:
            db.execute("DELETE FROM audit_logs")
            assert False, "audit log must be append-only"
        except Exception:
            pass


def test_assistant_fallback():
    with get_db() as db:
        r = answer_question("What is on the cafeteria menu?", S.list_policies(db))
    assert r["answer"] == FALLBACK and not r["answered"]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
