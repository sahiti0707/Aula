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
    cors_origins: tuple[str, ...] = field(
        default=("http://localhost:3000", "http://127.0.0.1:3000")
    )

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
            cors_origins=tuple(item.strip() for item in origins.split(",") if item.strip()),
        )
