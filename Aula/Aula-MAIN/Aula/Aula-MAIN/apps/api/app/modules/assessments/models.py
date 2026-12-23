from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import (
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.kernel.database import Base


@dataclass(slots=True)
class QuestionRecord:
    id: str
    workspace_id: str
    course_id: str | None
    type: str
    body: dict[str, Any]
    answer_key: Any
    grading_mode: str
    default_points: float
    status: str
    tags: list[str]


@dataclass(slots=True)
class AssessmentRecord:
    id: str
    workspace_id: str
    course_id: str
    title: str
    kind: str
    status: str
    available_from: datetime | None
    available_until: datetime | None
    duration_min: int | None
    max_attempts: int | None
    randomize_questions: bool
    randomize_options: bool
    scoring_policy: str
    release_policy: str


@dataclass(slots=True)
class AssessmentQuestionRecord:
    assessment_id: str
    question_id: str
    workspace_id: str
    position: int
    points: float


@dataclass(slots=True)
class AttemptRecord:
    id: str
    workspace_id: str
    assessment_id: str
    user_id: str
    attempt_no: int
    status: str
    started_at: datetime
    deadline_at: datetime | None
    submitted_at: datetime | None
    score: float | None
    max_score: float
    is_practice: bool
    seed: int
    released_at: datetime | None
    idempotency_key: str | None = None


@dataclass(slots=True)
class AttemptQuestionRecord:
    id: str
    workspace_id: str
    attempt_id: str
    source_question_id: str
    position: int
    points: float
    snapshot: dict[str, Any]


@dataclass(slots=True)
class AttemptAnswerRecord:
    id: str
    workspace_id: str
    attempt_id: str
    attempt_question_id: str
    answer: Any
    answer_version: int
    saved_at: datetime | None
    auto_score: float | None = None
    manual_score: float | None = None
    final_score: float | None = None
    feedback: str | None = None
    grading_status: str = "pending"


@dataclass(slots=True)
class GradebookRecord:
    id: str
    workspace_id: str
    course_id: str
    assessment_id: str
    assessment_title: str
    user_id: str
    score: float | None
    max_score: float
    best_attempt_id: str | None
    status: str
    computed_at: datetime


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (UniqueConstraint("workspace_id", "id", name="uq_questions_workspace_id"),)

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    type: Mapped[str] = mapped_column(String(30), nullable=False)
    body: Mapped[dict] = mapped_column(JSONB, nullable=False)
    answer_key: Mapped[Any] = mapped_column(JSONB)
    grading_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    default_points: Mapped[float] = mapped_column(Numeric(8, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class Assessment(Base):
    __tablename__ = "assessments"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_assessments_workspace_id"),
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
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    available_from: Mapped[datetime | None]
    available_until: Mapped[datetime | None]
    duration_min: Mapped[int | None]
    max_attempts: Mapped[int | None]
    randomize_questions: Mapped[bool] = mapped_column(nullable=False, default=False)
    randomize_options: Mapped[bool] = mapped_column(nullable=False, default=False)
    scoring_policy: Mapped[str] = mapped_column(String(20), nullable=False, default="latest")
    release_policy: Mapped[str] = mapped_column(String(20), nullable=False, default="immediate")


class AssessmentQuestion(Base):
    __tablename__ = "assessment_questions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["workspace_id", "assessment_id"],
            ["assessments.workspace_id", "assessments.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "question_id"],
            ["questions.workspace_id", "questions.id"],
            ondelete="RESTRICT",
        ),
    )

    assessment_id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    question_id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    points: Mapped[float] = mapped_column(Numeric(8, 2), nullable=False)


class Attempt(Base):
    __tablename__ = "attempts"
    __table_args__ = (
        UniqueConstraint("assessment_id", "user_id", "attempt_no", name="uq_attempts_number"),
        UniqueConstraint("workspace_id", "id", name="uq_attempts_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "assessment_id"],
            ["assessments.workspace_id", "assessments.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    assessment_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id"), nullable=False
    )
    attempt_no: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    started_at: Mapped[datetime] = mapped_column(nullable=False)
    deadline_at: Mapped[datetime | None]
    submitted_at: Mapped[datetime | None]
    score: Mapped[float | None] = mapped_column(Numeric(8, 2))
    max_score: Mapped[float] = mapped_column(Numeric(8, 2), nullable=False)
    is_practice: Mapped[bool] = mapped_column(nullable=False, default=False)
    seed: Mapped[int] = mapped_column(Integer, nullable=False)
    released_at: Mapped[datetime | None]
    idempotency_key: Mapped[str | None] = mapped_column(String(128))


class AttemptQuestion(Base):
    __tablename__ = "attempt_questions"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_attempt_questions_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "attempt_id"],
            ["attempts.workspace_id", "attempts.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    attempt_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    source_question_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    points: Mapped[float] = mapped_column(Numeric(8, 2), nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)


class AttemptAnswer(Base):
    __tablename__ = "attempt_answers"
    __table_args__ = (
        UniqueConstraint("attempt_question_id", name="uq_attempt_answers_question"),
        UniqueConstraint("workspace_id", "id", name="uq_attempt_answers_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "attempt_id"],
            ["attempts.workspace_id", "attempts.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "attempt_question_id"],
            ["attempt_questions.workspace_id", "attempt_questions.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    attempt_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    attempt_question_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    answer: Mapped[Any] = mapped_column(JSONB)
    answer_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    saved_at: Mapped[datetime | None]
    auto_score: Mapped[float | None] = mapped_column(Numeric(8, 2))
    manual_score: Mapped[float | None] = mapped_column(Numeric(8, 2))
    final_score: Mapped[float | None] = mapped_column(Numeric(8, 2))
    feedback: Mapped[str | None] = mapped_column(Text)
    grading_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")


class GradebookEntry(Base):
    __tablename__ = "gradebook_entries"
    __table_args__ = (
        UniqueConstraint("assessment_id", "user_id", name="uq_gradebook_assessment_user"),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    assessment_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id"), nullable=False
    )
    score: Mapped[float | None] = mapped_column(Numeric(8, 2))
    max_score: Mapped[float] = mapped_column(Numeric(8, 2), nullable=False)
    best_attempt_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    computed_at: Mapped[datetime] = mapped_column(nullable=False)
