from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import (
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.kernel.database import Base


@dataclass(slots=True)
class MaterialRecord:
    id: str
    workspace_id: str
    course_id: str
    module_id: str | None
    lesson_id: str | None
    title: str
    description: str | None
    material_type: str  # file, link, youtube, text
    content_type: str | None
    size_bytes: int
    storage_key: str | None
    external_url: str | None
    uploaded_by: str
    status: str
    created_at: datetime
    updated_at: datetime | None


@dataclass(slots=True)
class MaterialAccessRecord:
    id: str
    workspace_id: str
    material_id: str
    user_id: str
    role: str
    granted_at: datetime


class Material(Base):
    __tablename__ = "materials"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_materials_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "course_id"],
            ["courses.workspace_id", "courses.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "module_id"],
            ["modules.workspace_id", "modules.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "lesson_id"],
            ["lessons.workspace_id", "lessons.id"],
            ondelete="SET NULL",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    module_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    lesson_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    material_type: Mapped[str] = mapped_column(String(30), nullable=False, default="file")
    content_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    size_bytes: Mapped[int] = mapped_column(nullable=False, default=0)
    storage_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    external_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_by: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(nullable=False)
    updated_at: Mapped[datetime | None] = mapped_column(nullable=True)
