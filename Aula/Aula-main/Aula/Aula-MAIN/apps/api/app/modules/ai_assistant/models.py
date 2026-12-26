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
class AIExamRequestRecord:
    id: str
    workspace_id: str
    course_id: str
    faculty_id: str
    material_id: str | None
    test_pattern: str
    num_questions: int
    total_marks: int
    difficulty: str
    status: str  # draft, approved, rejected, published
    created_at: datetime
    approved_at: datetime | None
    approved_by: str | None


@dataclass(slots=True)
class GeneratedExamRecord:
    id: str
    workspace_id: str
    course_id: str
    ai_request_id: str
    title: str
    description: str | None
    duration_min: int
    max_attempts: int
    release_policy: str
    status: str  # draft, published
    created_at: datetime
    published_at: datetime | None


@dataclass(slots=True)
class GeneratedQuestionRecord:
    id: str
    workspace_id: str
    exam_id: str
    type: str
    body: dict[str, Any]
    answer_key: Any
    grading_mode: str
    default_points: float
    position: int


@dataclass(slots=True)
class AIChatSessionRecord:
    id: str
    workspace_id: str
    course_id: str
    user_id: str
    title: str
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class AIChatMessageRecord:
    id: str
    workspace_id: str
    session_id: str
    role: str  # user, assistant
    content: str
    created_at: datetime


@dataclass(slots=True)
class AISummaryRecord:
    id: str
    workspace_id: str
    course_id: str
    material_id: str | None
    lesson_id: str | None
    faculty_id: str
    title: str
    content: str
    status: str  # draft, published
    created_at: datetime
    published_at: datetime | None


class AIExamRequest(Base):
    __tablename__ = "ai_exam_requests"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_ai_exam_requests_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "course_id"],
            ["courses.workspace_id", "courses.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    faculty_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    material_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    test_pattern: Mapped[str] = mapped_column(String(30), nullable=False)
    num_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    total_marks: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(nullable=True)
    approved_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False))


class GeneratedExam(Base):
    __tablename__ = "ai_generated_exams"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_ai_generated_exams_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "course_id"],
            ["courses.workspace_id", "courses.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "ai_request_id"],
            ["ai_exam_requests.workspace_id", "ai_exam_requests.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    ai_request_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_min: Mapped[int] = mapped_column(Integer, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    release_policy: Mapped[str] = mapped_column(String(20), nullable=False, default="manual")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(nullable=True)


class GeneratedQuestion(Base):
    __tablename__ = "ai_generated_questions"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_ai_generated_questions_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "exam_id"],
            ["ai_generated_exams.workspace_id", "ai_generated_exams.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    exam_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    type: Mapped[str] = mapped_column(String(30), nullable=False)
    body: Mapped[dict] = mapped_column(JSONB, nullable=False)
    answer_key: Mapped[Any] = mapped_column(JSONB)
    grading_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    default_points: Mapped[float] = mapped_column(nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)


class AIChatSession(Base):
    __tablename__ = "ai_chat_sessions"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_ai_chat_sessions_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "course_id"],
            ["courses.workspace_id", "courses.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False)
    updated_at: Mapped[datetime] = mapped_column(nullable=False)


class AISummary(Base):
    __tablename__ = "ai_summaries"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_ai_summaries_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "course_id"],
            ["courses.workspace_id", "courses.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    material_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    lesson_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    faculty_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(nullable=False)
    published_at: Mapped[datetime | None]


class AIChatMessage(Base):
    __tablename__ = "ai_chat_messages"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_ai_chat_messages_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "session_id"],
            ["ai_chat_sessions.workspace_id", "ai_chat_sessions.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    session_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False)
