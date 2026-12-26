from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class LessonProgressUpdate(BaseModel):
    status: Literal["in_progress", "completed"]


class LessonProgressPublic(BaseModel):
    id: str
    lesson_id: str
    course_id: str
    status: str
    completed_at: datetime | None
    last_viewed_at: datetime
    time_spent_sec: int
    course_progress_percent: float


class LessonViewResponse(BaseModel):
    lesson: dict
    progress: LessonProgressPublic | None
