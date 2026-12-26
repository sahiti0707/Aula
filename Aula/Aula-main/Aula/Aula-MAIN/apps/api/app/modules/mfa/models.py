from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.kernel.database import Base


@dataclass(slots=True)
class MFASecretRecord:
    user_id: str
    encrypted_secret: str
    encryption_key_id: str
    recovery_codes: list[str]
    recovery_codes_used: list[str]
    verified_at: datetime | None
    enabled_at: datetime | None
    created_at: datetime


class MFASecret(Base):
    """TOTP secrets are encrypted at rest; recovery codes are argon2id hashes."""

    __tablename__ = "mfa_secrets"

    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    encrypted_secret: Mapped[str] = mapped_column(Text, nullable=False)
    encryption_key_id: Mapped[str] = mapped_column(String(40), nullable=False)
    recovery_codes: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    recovery_codes_used: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    verified_at: Mapped[datetime | None]
    enabled_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(nullable=False)
