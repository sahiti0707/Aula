from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import ForeignKey, ForeignKeyConstraint, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.kernel.database import Base, TimestampMixin


@dataclass(frozen=True, slots=True)
class CertificateRecord:
    id: str
    workspace_id: str
    course_id: str
    user_id: str
    learner_name: str
    course_title: str
    serial: str
    verification_code: str
    issued_at: datetime
    revoked_at: datetime | None = None


class Certificate(TimestampMixin, Base):
    __tablename__ = "certificates"
    __table_args__ = (
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "course_id"],
            ["courses.workspace_id", "courses.id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("serial", name="uq_certificates_serial"),
        UniqueConstraint("workspace_id", "id", name="uq_certificates_workspace_id"),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    learner_name: Mapped[str] = mapped_column(Text, nullable=False)
    course_title: Mapped[str] = mapped_column(Text, nullable=False)
    serial: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    verification_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True, unique=True)
    issued_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]
