from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse

from app.api.routes.auth import router as auth_router
from app.api.routes.candidates import router as candidate_router
from app.api.routes.interviews import router as interview_router
from app.api.routes.resumes import router as resume_router
from app.core.logging import configure_logging
from app.core.config import settings
from app.db.session import Base, engine

configure_logging()

app = FastAPI(
    title="AI Interview Coach",
    version="1.0.0",
    description="Resume-aware text and optional video interview practice with evidence-based feedback.",
)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if isinstance(exc.detail, dict) and "code" in exc.detail:
        payload = {"error": exc.detail}
    else:
        payload = {
            "error": {
                "code": "REQUEST_ERROR",
                "message": exc.detail if isinstance(exc.detail, str) else "The request could not be completed.",
            }
        }
    return JSONResponse(status_code=exc.status_code, content=payload)


@app.get("/api/v1/health")
def health():
    return {"status": "ok", "service": "AI Interview Coach"}


@app.get("/", include_in_schema=False)
def frontend():
    return RedirectResponse(url=settings.streamlit_url)


app.include_router(candidate_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(resume_router, prefix="/api/v1")
app.include_router(interview_router, prefix="/api/v1")
