from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ClassroomPublic(BaseModel):
    id: str
    workspace_id: str
    name: str
    created_by: str
    created_at: datetime


class ClassroomCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class ClassroomUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)


class ClassroomListResponse(BaseModel):
    items: list[ClassroomPublic]


class ClassroomMembershipPublic(BaseModel):
    id: str
    workspace_id: str
    classroom_id: str
    user_id: str
    role: str
    joined_at: datetime


class ClassroomMembershipRequest(BaseModel):
    user_id: str = Field(min_length=1)


class ClassroomMembershipBulkRequest(BaseModel):
    user_ids: list[str] = Field(min_length=1, max_length=100)


class ClassroomMemberListResponse(BaseModel):
    items: list[ClassroomMembershipPublic]
    total: int
    limit: int
    offset: int
