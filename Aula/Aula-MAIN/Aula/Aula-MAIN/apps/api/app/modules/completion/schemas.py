from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class CompletionRulePublic(BaseModel):
    id: str
    course_id: str
    min_progress_pct: float
    require_all_lessons: bool
    require_all_assessments: bool
    created_at: datetime
    updated_at: datetime | None


class CompletionRuleUpsert(BaseModel):
    min_progress_pct: float = Field(default=100, ge=0, le=100)
    require_all_lessons: bool = True
    require_all_assessments: bool = False


class CompletionStatusPublic(BaseModel):
    course_id: str
    progress_percent: float
    min_progress_pct: float
    require_all_lessons: bool
    require_all_assessments: bool
    assessments_completed: int
    assessments_required: int
    completed: bool
    reason: str | None = None
