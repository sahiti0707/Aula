from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class LessonPublic(BaseModel):
    id: str
    module_id: str
    course_id: str
    title: str
    type: str
    content: dict[str, Any]
    position: int
    is_required: bool
    status: str
    duration_min: int | None
    progress_status: str = "not_started"


class ModulePublic(BaseModel):
    id: str
    title: str
    position: int
    status: str
    lessons: list[LessonPublic]


class CourseSummary(BaseModel):
    id: str
    title: str
    slug: str
    summary: str
    status: str
    visibility: str
    owner_user_id: str
    start_at: datetime | None
    end_at: datetime | None
    module_count: int
    lesson_count: int
    progress_percent: float = 0


class CourseDetail(CourseSummary):
    modules: list[ModulePublic]


class CoursesResponse(BaseModel):
    items: list[CourseSummary]
    next_cursor: str | None = None


class LiveSessionPublic(BaseModel):
    id: str
    course_id: str
    lesson_id: str | None
    title: str
    provider: str
    join_url: str | None
    starts_at: datetime
    ends_at: datetime | None
    visible_from: datetime | None
    status: str


class LiveSessionsResponse(BaseModel):
    items: list[LiveSessionPublic]
