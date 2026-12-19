from pathlib import Path
import uuid

import fitz
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import require_session
from app.db.session import SessionLocal
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.schemas.resume import ResumeProfile
from app.services.groq_client import GroqError
from app.services.resume_analyzer import analyze_resume
from app.services.resume_parser import ResumeParseError, extract_pdf_text

router = APIRouter(prefix="/resumes", tags=["resumes"])


def owned_candidate(db: Session, token: str) -> Candidate:
    candidate = db.query(Candidate).filter(Candidate.session_token == token).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate session not found")
    return candidate


@router.post("")
def upload_resume(
    file: UploadFile = File(...),
    token: str = Depends(require_session),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail={"code": "INVALID_FILE_TYPE", "message": "Only PDF files are accepted."})
    if file.content_type not in {"application/pdf", "application/x-pdf"}:
        raise HTTPException(status_code=400, detail={"code": "INVALID_MIME_TYPE", "message": "The uploaded file is not a PDF."})

    db = SessionLocal()
    candidate = owned_candidate(db, token)
    storage = Path(settings.resume_storage_dir)
    storage.mkdir(parents=True, exist_ok=True)
    resume_id = str(uuid.uuid4())
    storage_key = f"{resume_id}.pdf"
    path = storage / storage_key
    max_bytes = settings.max_resume_size_mb * 1024 * 1024
    size = 0
    try:
        with path.open("wb") as output:
            while chunk := file.file.read(1024 * 1024):
                size += len(chunk)
                if size > max_bytes:
                    raise HTTPException(status_code=413, detail={"code": "FILE_TOO_LARGE", "message": f"PDF must be no larger than {settings.max_resume_size_mb} MB."})
                output.write(chunk)
        text = extract_pdf_text(path)
        text = text[:settings.max_resume_text_chars]
        profile, usage = analyze_resume(text)
        resume = Resume(
            id=resume_id,
            candidate_id=candidate.id,
            file_storage_key=storage_key,
            original_filename=Path(file.filename).name,
            mime_type=file.content_type,
            file_size=size,
            extracted_text=text,
            parsed_profile=profile,
            processing_status="parsed",
        )
        db.add(resume)
        db.commit()
        db.refresh(resume)
        return {
            "resume_id": resume.id,
            "processing_status": resume.processing_status,
            "profile": resume.parsed_profile,
        }
    except ResumeParseError as exc:
        if path.exists():
            path.unlink()
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message})
    except GroqError as exc:
        raise HTTPException(status_code=502, detail={"code": exc.code, "message": exc.message})
    except HTTPException:
        if path.exists():
            path.unlink()
        raise
    finally:
        db.close()


@router.get("/{resume_id}")
def get_resume(resume_id: str, token: str = Depends(require_session)):
    db = SessionLocal()
    candidate = owned_candidate(db, token)
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.candidate_id == candidate.id).first()
    if not resume:
        db.close()
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Resume not found."})
    result = {
        "resume_id": resume.id,
        "processing_status": resume.processing_status,
        "profile": resume.parsed_profile,
    }
    db.close()
    return result


@router.patch("/{resume_id}/profile")
def confirm_profile(resume_id: str, profile: dict, token: str = Depends(require_session)):
    db = SessionLocal()
    candidate = owned_candidate(db, token)
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.candidate_id == candidate.id).first()
    if not resume:
        db.close()
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Resume not found."})
    try:
        validated = ResumeProfile.model_validate(profile)
    except Exception as exc:
        db.close()
        raise HTTPException(status_code=422, detail={"code": "INVALID_PROFILE", "message": "The profile contains invalid fields."}) from exc
    resume.parsed_profile = validated.model_dump()
    resume.processing_status = "confirmed"
    db.commit()
    db.close()
    return {"resume_id": resume_id, "processing_status": "confirmed", "profile": validated.model_dump()}
