from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ForeignKeyConstraint, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.kernel.database import Base


@dataclass(slots=True)
class LessonProgressRecord:
    id: str
    workspace_id: str
    enrollment_id: str
    user_id: str
    course_id: str
    lesson_id: str
    status: str
    completed_at: datetime | None
    last_viewed_at: datetime
    time_spent_sec: int


class LessonProgress(Base):
    __tablename__ = "lesson_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_progress_user_lesson"),
        ForeignKeyConstraint(
            ["workspace_id", "lesson_id"],
            ["lessons.workspace_id", "lessons.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "enrollment_id"],
            ["enrollments.workspace_id", "enrollments.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    enrollment_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    lesson_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    completed_at: Mapped[datetime | None]
    last_viewed_at: Mapped[datetime] = mapped_column(nullable=False)
    time_spent_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
