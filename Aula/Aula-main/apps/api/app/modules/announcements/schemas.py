from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class AnnouncementCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    body: str = Field(min_length=1, max_length=20000)
    course_id: str | None = None
    pinned: bool = False
    status: str = Field(default="draft", pattern="^(draft|published)$")


class AnnouncementUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    body: str | None = Field(default=None, min_length=1, max_length=20000)
    status: str | None = Field(default=None, pattern="^(draft|published)$")
    pinned: bool | None = None


class AnnouncementPublic(BaseModel):
    id: str
    workspace_id: str
    course_id: str | None
    title: str
    body: str
    status: str
    pinned: bool
    author_id: str
    created_at: datetime
    published_at: datetime | None


class AnnouncementListResponse(BaseModel):
    items: list[AnnouncementPublic]
