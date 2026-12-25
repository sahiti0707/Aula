from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import ForeignKeyConstraint, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.kernel.database import Base

TA_ROLE_KEY = "teaching_assistant"
TA_PERMISSIONS = frozenset(
    {
        "course.view",
        "materials.manage",
        "announcements.manage",
        "discussions.moderate",
        "assessments.view",
    }
)


@dataclass(slots=True)
class TAAssignmentRecord:
    id: str
    workspace_id: str
    user_id: str
    course_ids: list[str] = field(default_factory=list)
    assigned_by: str = ""
    created_at: datetime | None = None


class TAAssignment(Base):
    __tablename__ = "ta_assignments"
    __table_args__ = (
        ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_ids: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    assigned_by: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False)
