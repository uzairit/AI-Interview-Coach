import httpx
import pytest

from app.core.config import settings
from app.services.resume_storage import ResumeStorage, ResumeStorageError


def test_local_resume_storage_writes_and_deletes(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "resume_storage_backend", "local")
    monkeypatch.setattr(settings, "resume_storage_dir", str(tmp_path))
    storage = ResumeStorage()

    storage.store("resume.pdf", b"pdf-content", "application/pdf")

    assert (tmp_path / "resume.pdf").read_bytes() == b"pdf-content"
    storage.delete("resume.pdf")
    assert not (tmp_path / "resume.pdf").exists()


def test_supabase_resume_storage_uploads_to_private_bucket(monkeypatch):
    requests = []
    client_class = httpx.Client

    def handle_request(request):
        requests.append(request)
        return httpx.Response(200, json={"Key": "resumes/resume.pdf"})

    monkeypatch.setattr(settings, "resume_storage_backend", "supabase")
    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co/")
    monkeypatch.setattr(settings, "supabase_service_role_key", "test-service-key")
    monkeypatch.setattr(settings, "supabase_storage_bucket", "private resumes")
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda **kwargs: client_class(
            transport=httpx.MockTransport(handle_request),
            **kwargs,
        ),
    )
    storage = ResumeStorage()

    storage.store("resume.pdf", b"pdf-content", "application/pdf")

    request = requests[0]
    assert request.method == "POST"
    assert request.url.raw_path == b"/storage/v1/object/private%20resumes/resume.pdf"
    assert request.headers["apikey"] == "test-service-key"
    assert request.headers["authorization"] == "Bearer test-service-key"
    assert request.content == b"pdf-content"


def test_supabase_storage_requires_server_credentials(monkeypatch):
    monkeypatch.setattr(settings, "resume_storage_backend", "supabase")
    monkeypatch.setattr(settings, "supabase_url", "")
    monkeypatch.setattr(settings, "supabase_service_role_key", "")
    monkeypatch.setattr(settings, "supabase_storage_bucket", "resumes")

    with pytest.raises(ResumeStorageError) as error:
        ResumeStorage()

    assert error.value.code == "STORAGE_NOT_CONFIGURED"


def test_supabase_storage_reports_provider_errors(monkeypatch):
    client_class = httpx.Client
    monkeypatch.setattr(settings, "resume_storage_backend", "supabase")
    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_service_role_key", "test-service-key")
    monkeypatch.setattr(settings, "supabase_storage_bucket", "resumes")
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda **kwargs: client_class(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(403, json={"message": "forbidden"})
            ),
            **kwargs,
        ),
    )
    storage = ResumeStorage()

    with pytest.raises(ResumeStorageError) as error:
        storage.store("resume.pdf", b"pdf-content", "application/pdf")

    assert error.value.code == "STORAGE_PROVIDER_ERROR"
    assert "403" in error.value.message
