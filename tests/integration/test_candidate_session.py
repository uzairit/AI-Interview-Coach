from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app
from app.models.candidate import Candidate


def test_restarting_same_candidate_preserves_session_and_history_access():
    candidate_id = None
    with TestClient(app) as client:
        payload = {"name": "Session Test", "target_role": "Test Engineer"}
        first = client.post("/api/v1/candidates", json=payload)
        assert first.status_code == 200
        candidate_id = first.json()["candidate_id"]
        session_cookie = client.cookies.get("interview_session")

        second = client.post("/api/v1/candidates", json=payload)

        assert second.status_code == 200
        assert second.json()["candidate_id"] == candidate_id
        assert client.cookies.get("interview_session") == session_cookie

    db = SessionLocal()
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if candidate:
        db.delete(candidate)
        db.commit()
    db.close()
