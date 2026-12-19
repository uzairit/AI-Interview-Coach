import json
import time
from typing import Any

import httpx

from app.core.config import settings


class GroqError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class GroqClient:
    def __init__(self) -> None:
        self.api_key = settings.groq_api_key
        self.model = settings.groq_model
        self.timeout = settings.llm_timeout_seconds

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def chat_json(self, system: str, user: str, schema_hint: str) -> tuple[dict[str, Any], dict[str, Any]]:
        if not self.configured:
            raise GroqError("GROQ_NOT_CONFIGURED", "Groq is not configured. Add GROQ_API_KEY to .env.")

        payload = {
            "model": self.model,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": f"{schema_hint}\n\nUSER_DATA:\n{user}"},
            ],
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        started = time.monotonic()
        try:
            response = httpx.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.timeout,
            )
        except httpx.TimeoutException as exc:
            raise GroqError("GROQ_TIMEOUT", "Groq timed out. Please retry.") from exc
        except httpx.RequestError as exc:
            raise GroqError("GROQ_UNAVAILABLE", "Groq is temporarily unavailable.") from exc

        elapsed_ms = round((time.monotonic() - started) * 1000)
        if response.status_code == 401:
            raise GroqError("GROQ_AUTH_FAILED", "Groq authentication failed.")
        if response.status_code == 429:
            raise GroqError("GROQ_RATE_LIMITED", "Groq quota or rate limit was reached. Please retry later.")
        if response.status_code >= 400:
            raise GroqError("GROQ_PROVIDER_ERROR", f"Groq returned HTTP {response.status_code}.")

        try:
            body = response.json()
            content = body["choices"][0]["message"]["content"]
            parsed = json.loads(content)
        except (KeyError, IndexError, json.JSONDecodeError, TypeError) as exc:
            raise GroqError("GROQ_INVALID_JSON", "Groq returned invalid JSON. Please retry.") from exc

        usage = body.get("usage") or {}
        usage["latency_ms"] = elapsed_ms
        return parsed, usage
