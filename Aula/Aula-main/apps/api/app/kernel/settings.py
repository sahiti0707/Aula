from __future__ import annotations

import os
from dataclasses import dataclass, field


def _as_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    environment: str = "demo"
    demo_mode: bool = True
    demo_cookie_secure: bool = False
    database_url: str = "postgresql+psycopg://lms_app:change-me@localhost/lms"
    alembic_database_url: str | None = None
    cors_origins: tuple[str, ...] = field(
        default=("http://localhost:3000", "http://127.0.0.1:3000")
    )
    public_base_url: str = "http://127.0.0.1:8000"
    secret_key: str = "local-development-secret-change-me"

    # Email delivery (SMTP; works with local Mailpit on port 1025)
    smtp_host: str = "127.0.0.1"
    smtp_port: int = 1025
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_use_tls: bool = False
    email_from: str = "Aula <no-reply@aula.local>"

    # Object storage
    storage_backend: str = "local"  # "local" or "s3"
    local_storage_dir: str = "/tmp/opencode/aula-storage"
    s3_bucket: str = "aula-materials"
    s3_region: str = "us-east-1"
    s3_endpoint_url: str | None = None
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None

    # Google OAuth 2.0
    oauth_google_client_id: str | None = None
    oauth_google_client_secret: str | None = None

    # Groq LLM API
    groq_api_key: str | None = None
    groq_model: str = "qwen/qwen3.8-27b"

    @classmethod
    def from_env(cls) -> Settings:
        origins = os.getenv("LMS_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
        return cls(
            environment=os.getenv("LMS_ENV", "demo"),
            demo_mode=_as_bool(os.getenv("LMS_DEMO_MODE"), True),
            demo_cookie_secure=_as_bool(os.getenv("LMS_DEMO_COOKIE_SECURE"), False),
            database_url=os.getenv(
                "LMS_DATABASE_URL",
                "postgresql+psycopg://lms_app:change-me@localhost/lms",
            ),
            alembic_database_url=os.getenv("LMS_ALEMBIC_DATABASE_URL"),
            cors_origins=tuple(item.strip() for item in origins.split(",") if item.strip()),
            public_base_url=os.getenv("LMS_PUBLIC_BASE_URL", "http://127.0.0.1:8000"),
            secret_key=os.getenv("LMS_SECRET_KEY", "local-development-secret-change-me"),
            smtp_host=os.getenv("LMS_SMTP_HOST", "127.0.0.1"),
            smtp_port=int(os.getenv("LMS_SMTP_PORT", "1025")),
            smtp_user=os.getenv("LMS_SMTP_USER"),
            smtp_password=os.getenv("LMS_SMTP_PASSWORD"),
            smtp_use_tls=_as_bool(os.getenv("LMS_SMTP_USE_TLS"), False),
            email_from=os.getenv("LMS_EMAIL_FROM", "Aula <no-reply@aula.local>"),
            storage_backend=os.getenv("LMS_STORAGE_BACKEND", "local"),
            local_storage_dir=os.getenv("LMS_LOCAL_STORAGE_DIR", "/tmp/opencode/aula-storage"),
            s3_bucket=os.getenv("LMS_S3_BUCKET", "aula-materials"),
            s3_region=os.getenv("LMS_S3_REGION", "us-east-1"),
            s3_endpoint_url=os.getenv("LMS_S3_ENDPOINT_URL"),
            s3_access_key_id=os.getenv("LMS_S3_ACCESS_KEY_ID"),
            s3_secret_access_key=os.getenv("LMS_S3_SECRET_ACCESS_KEY"),
            oauth_google_client_id=os.getenv("LMS_GOOGLE_CLIENT_ID"),
            oauth_google_client_secret=os.getenv("LMS_GOOGLE_CLIENT_SECRET"),
            groq_api_key=os.getenv("GROQ_API_KEY"),
            groq_model=os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
        )
