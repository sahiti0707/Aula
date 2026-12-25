from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class TAAssignmentCreateRequest(BaseModel):
    user_id: str = Field(min_length=1)
    course_ids: list[str] = Field(default_factory=list)


class TAAssignmentPublic(BaseModel):
    id: str
    workspace_id: str
    user_id: str
    course_ids: list[str]
    assigned_by: str
    created_at: datetime


class TAAssignmentListResponse(BaseModel):
    items: list[TAAssignmentPublic]


class TAPermissionsResponse(BaseModel):
    user_id: str
    workspace_id: str
    is_teaching_assistant: bool
    course_ids: list[str]
    permissions: list[str]
