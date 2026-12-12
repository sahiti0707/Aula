from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ForeignKey, ForeignKeyConstraint, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.kernel.database import Base, TimestampMixin


@dataclass(slots=True)
class CourseRecord:
    id: str
    workspace_id: str
    title: str
    slug: str
    summary: str
    status: str
    visibility: str
    owner_user_id: str
    start_at: datetime | None
    end_at: datetime | None


@dataclass(slots=True)
class ModuleRecord:
    id: str
    workspace_id: str
    course_id: str
    title: str
    position: int
    status: str


@dataclass(slots=True)
class LessonRecord:
    id: str
    workspace_id: str
    course_id: str
    module_id: str
    title: str
    type: str
    content: dict
    position: int
    is_required: bool
    status: str
    duration_min: int | None


@dataclass(slots=True)
class LiveSessionRecord:
    id: str
    workspace_id: str
    course_id: str
    lesson_id: str | None
    title: str
    provider: str
    join_url: str
    starts_at: datetime
    ends_at: datetime | None
    visible_from: datetime | None
    status: str


class Course(TimestampMixin, Base):
    __tablename__ = "courses"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_courses_workspace_id"),
        UniqueConstraint("workspace_id", "slug", name="uq_courses_workspace_slug"),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    slug: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    visibility: Mapped[str] = mapped_column(String(20), nullable=False, default="assigned")
    owner_user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id"), nullable=False
    )
    start_at: Mapped[datetime | None]
    end_at: Mapped[datetime | None]
    settings: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    deleted_at: Mapped[datetime | None]


class CourseModule(TimestampMixin, Base):
    __tablename__ = "modules"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_modules_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "course_id"],
            ["courses.workspace_id", "courses.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")


class Lesson(TimestampMixin, Base):
    __tablename__ = "lessons"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_lessons_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "course_id"],
            ["courses.workspace_id", "courses.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "module_id"],
            ["modules.workspace_id", "modules.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    module_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    is_required: Mapped[bool] = mapped_column(nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    duration_min: Mapped[int | None]
    assessment_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    deleted_at: Mapped[datetime | None]


class LiveSession(Base):
    __tablename__ = "live_sessions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["workspace_id", "course_id"],
            ["courses.workspace_id", "courses.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    lesson_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    title: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    join_url: Mapped[str] = mapped_column(Text, nullable=False)
    starts_at: Mapped[datetime] = mapped_column(nullable=False)
    ends_at: Mapped[datetime | None]
    visible_from: Mapped[datetime | None]
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="scheduled")
