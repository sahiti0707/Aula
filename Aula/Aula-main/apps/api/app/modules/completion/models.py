from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Boolean, ForeignKeyConstraint, Numeric, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.kernel.database import Base


@dataclass(slots=True)
class CompletionRuleRecord:
    id: str
    workspace_id: str
    course_id: str
    min_progress_pct: float
    require_all_lessons: bool
    require_all_assessments: bool
    created_at: datetime
    updated_at: datetime | None


class CourseCompletionRule(Base):
    """Configurable course-completion criteria (certificates remain R2 scope)."""

    __tablename__ = "course_completion_rules"
    __table_args__ = (
        UniqueConstraint("workspace_id", "course_id", name="uq_completion_rules_course"),
        ForeignKeyConstraint(
            ["workspace_id", "course_id"],
            ["courses.workspace_id", "courses.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    min_progress_pct: Mapped[float] = mapped_column(Numeric(5, 1), nullable=False)
    require_all_lessons: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    require_all_assessments: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    created_at: Mapped[datetime] = mapped_column(nullable=False)
    updated_at: Mapped[datetime | None]
