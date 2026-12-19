import logging
import uuid
from pathlib import Path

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
from app.services.resume_storage import ResumeStorage, ResumeStorageError

router = APIRouter(prefix="/resumes", tags=["resumes"])
logger = logging.getLogger(__name__)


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
    storage: ResumeStorage | None = None
    resume_id = str(uuid.uuid4())
    storage_key = f"{resume_id}.pdf"
    max_bytes = settings.max_resume_size_mb * 1024 * 1024
    size = 0
    content = bytearray()
    storage_attempted = False
    committed = False
    try:
        storage = ResumeStorage()
        candidate = owned_candidate(db, token)
        while chunk := file.file.read(1024 * 1024):
            size += len(chunk)
            if size > max_bytes:
                raise HTTPException(status_code=413, detail={"code": "FILE_TOO_LARGE", "message": f"PDF must be no larger than {settings.max_resume_size_mb} MB."})
            content.extend(chunk)
        pdf_content = bytes(content)
        text = extract_pdf_text(pdf_content)
        text = text[:settings.max_resume_text_chars]
        profile, usage = analyze_resume(text)
        storage_attempted = True
        storage.store(storage_key, pdf_content, file.content_type)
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
        committed = True
        db.refresh(resume)
        return {
            "resume_id": resume.id,
            "processing_status": resume.processing_status,
            "profile": resume.parsed_profile,
        }
    except ResumeParseError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message})
    except GroqError as exc:
        raise HTTPException(status_code=502, detail={"code": exc.code, "message": exc.message})
    except ResumeStorageError as exc:
        raise HTTPException(status_code=502, detail={"code": exc.code, "message": exc.message})
    except HTTPException:
        raise
    finally:
        if storage_attempted and not committed and storage:
            try:
                storage.delete(storage_key)
            except ResumeStorageError:
                logger.exception("Could not remove incomplete resume upload %s", storage_key)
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
