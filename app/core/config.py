from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    app_secret_key: str = "development-only-change-me"
    streamlit_url: str = "http://127.0.0.1:8501"
    database_url: str = "sqlite:///./ai_interview.db"
    resume_storage_backend: Literal["local", "supabase"] = "local"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    resume_storage_dir: str = "./uploads"
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "resumes"
    max_resume_size_mb: int = 5
    max_resume_text_chars: int = 30000
    beyond_presence_api_key: str = ""
    beyond_presence_base_url: str = "https://api.bey.dev/v1"
    beyond_presence_avatar_id: str = ""
    beyond_presence_enabled: bool = False
    bey_api_key: str = ""
    bey_avatar_id: str = ""
    bey_external_llm_api_id: str = ""
    llm_timeout_seconds: int = 45
    max_interview_questions: int = 8


settings = Settings()

