from fastapi import APIRouter, Cookie, Response
from sqlalchemy.orm import Session

from app.core.security import SESSION_COOKIE, new_session_token
from app.db.session import SessionLocal
from app.models.candidate import Candidate
from app.schemas.candidate import CandidateCreate

router = APIRouter(prefix="/candidates", tags=["candidates"])


@router.post("")
def create_candidate(
    payload: CandidateCreate,
    response: Response,
    interview_session: str | None = Cookie(default=None),
):
    name = payload.name.strip()
    role = payload.target_role.strip()
    if not 2 <= len(name) <= 80:
        return {"error": {"code": "VALIDATION_ERROR", "message": "Full name must be 2–80 characters."}}
    if not 2 <= len(role) <= 120:
        return {"error": {"code": "VALIDATION_ERROR", "message": "Target role must be 2–120 characters."}}

    db: Session = SessionLocal()
    existing = None
    if interview_session:
        existing = db.query(Candidate).filter(Candidate.session_token == interview_session).first()
    if existing and existing.name == name and existing.target_role == role:
        db.close()
        response.set_cookie(
            key=SESSION_COOKIE,
            value=interview_session,
            httponly=True,
            samesite="lax",
            secure=False,
            max_age=60 * 60 * 24,
        )
        return {"candidate_id": existing.id, "name": existing.name, "target_role": existing.target_role}

    token = new_session_token()
    candidate = Candidate(session_token=token, name=name, target_role=role)
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    db.close()
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=60 * 60 * 24,
    )
    return {"candidate_id": candidate.id, "name": candidate.name, "target_role": candidate.target_role}
