from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import ForeignKeyConstraint, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.kernel.database import Base

SOLO_ONBOARDING_STEPS = [
    "create_workspace",
    "create_course",
    "add_material",
    "publish_course",
    "invite_learner",
]


@dataclass(slots=True)
class OnboardingProgressRecord:
    user_id: str
    workspace_id: str
    completed_steps: list[str] = field(default_factory=list)
    updated_at: datetime | None = None


class OnboardingProgress(Base):
    __tablename__ = "onboarding_progress"
    __table_args__ = (
        ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
    )

    # One progress row per user (solo onboarding). user_id is the natural key.
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    completed_steps: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    updated_at: Mapped[datetime] = mapped_column(nullable=False)
