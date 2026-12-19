from pathlib import Path
from urllib.parse import quote

import httpx

from app.core.config import settings


class ResumeStorageError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class ResumeStorage:
    def __init__(self) -> None:
        self.backend = settings.resume_storage_backend
        self.storage_dir = Path(settings.resume_storage_dir)
        self.supabase_url = settings.supabase_url.rstrip("/")
        self.bucket = settings.supabase_storage_bucket
        self.service_role_key = settings.supabase_service_role_key
        self.timeout = httpx.Timeout(20.0, connect=5.0)

        if self.backend == "supabase" and not all(
            (self.supabase_url, self.bucket, self.service_role_key)
        ):
            raise ResumeStorageError(
                "STORAGE_NOT_CONFIGURED",
                "Supabase resume storage is selected but its URL, bucket, or service key is missing.",
            )

    def store(self, key: str, content: bytes, content_type: str) -> None:
        if self.backend == "local":
            self.storage_dir.mkdir(parents=True, exist_ok=True)
            (self.storage_dir / key).write_bytes(content)
            return

        object_url = self._object_url(key)
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    object_url,
                    headers=self._headers(content_type),
                    content=content,
                )
        except httpx.TimeoutException as exc:
            raise ResumeStorageError(
                "STORAGE_TIMEOUT",
                "Resume storage timed out. Please retry.",
            ) from exc
        except httpx.RequestError as exc:
            raise ResumeStorageError(
                "STORAGE_UNAVAILABLE",
                "Could not connect to resume storage. Please retry.",
            ) from exc
        if response.is_error:
            raise ResumeStorageError(
                "STORAGE_PROVIDER_ERROR",
                f"Resume storage returned HTTP {response.status_code}.",
            )

    def delete(self, key: str) -> None:
        if self.backend == "local":
            path = self.storage_dir / key
            if path.exists():
                path.unlink()
            return

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.delete(
                    self._bucket_url(),
                    headers=self._headers("application/json"),
                    json={"prefixes": [key]},
                )
        except httpx.TimeoutException as exc:
            raise ResumeStorageError(
                "STORAGE_TIMEOUT",
                "Resume storage timed out while removing an incomplete upload.",
            ) from exc
        except httpx.RequestError as exc:
            raise ResumeStorageError(
                "STORAGE_UNAVAILABLE",
                "Could not connect to resume storage while removing an incomplete upload.",
            ) from exc
        if response.is_error:
            raise ResumeStorageError(
                "STORAGE_PROVIDER_ERROR",
                f"Resume storage returned HTTP {response.status_code} while removing an incomplete upload.",
            )

    def _bucket_url(self) -> str:
        return (
            f"{self.supabase_url}/storage/v1/object/"
            f"{quote(self.bucket, safe='')}"
        )

    def _object_url(self, key: str) -> str:
        return f"{self._bucket_url()}/{quote(key, safe='')}"

    def _headers(self, content_type: str) -> dict[str, str]:
        return {
            "apikey": self.service_role_key,
            "Authorization": f"Bearer {self.service_role_key}",
            "Content-Type": content_type,
        }
