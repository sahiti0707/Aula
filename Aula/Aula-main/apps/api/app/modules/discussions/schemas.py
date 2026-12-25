from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class DiscussionThreadCreateRequest(BaseModel):
    course_id: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=300)
    body: str = Field(min_length=1, max_length=20000)


class DiscussionThreadUpdateRequest(BaseModel):
    locked: bool | None = None
    title: str | None = Field(default=None, min_length=1, max_length=300)


class DiscussionPostCreateRequest(BaseModel):
    body: str = Field(min_length=1, max_length=20000)
    parent_post_id: str | None = None


class DiscussionPostPublic(BaseModel):
    id: str
    workspace_id: str
    thread_id: str
    author_id: str
    body: str
    created_at: datetime
    parent_post_id: str | None


class DiscussionThreadPublic(BaseModel):
    id: str
    workspace_id: str
    course_id: str
    title: str
    body: str
    author_id: str
    created_at: datetime
    locked: bool
    post_count: int


class DiscussionThreadDetail(DiscussionThreadPublic):
    posts: list[DiscussionPostPublic]


class DiscussionThreadListResponse(BaseModel):
    items: list[DiscussionThreadPublic]
