from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Boolean, ForeignKeyConstraint, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.kernel.database import Base


@dataclass(slots=True)
class DiscussionThreadRecord:
    id: str
    workspace_id: str
    course_id: str
    title: str
    body: str
    author_id: str
    created_at: datetime
    locked: bool
    post_count: int


@dataclass(slots=True)
class DiscussionPostRecord:
    id: str
    workspace_id: str
    thread_id: str
    author_id: str
    body: str
    created_at: datetime
    parent_post_id: str | None


class DiscussionThread(Base):
    __tablename__ = "discussion_threads"
    __table_args__ = (
        ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    course_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    author_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False)
    locked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    post_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class DiscussionPost(Base):
    __tablename__ = "discussion_posts"
    __table_args__ = (
        ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    thread_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    author_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False)
    parent_post_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
