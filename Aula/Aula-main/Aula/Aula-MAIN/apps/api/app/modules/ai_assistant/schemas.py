from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, JsonValue


class AIExamRequestCreate(BaseModel):
    material_id: str | None = None
    test_pattern: str = Field(min_length=1, max_length=50)
    num_questions: int = Field(ge=1, le=100)
    total_marks: int = Field(ge=1, le=1000)
    difficulty: str = Field(pattern="^(easy|medium|hard)$")


class AIExamRequestPublic(BaseModel):
    id: str
    course_id: str
    material_id: str | None
    test_pattern: str
    num_questions: int
    total_marks: int
    difficulty: str
    status: str
    created_at: datetime
    approved_at: datetime | None
    approved_by: str | None


class GeneratedExamPublic(BaseModel):
    id: str
    course_id: str
    ai_request_id: str
    title: str
    description: str | None
    duration_min: int
    max_attempts: int
    release_policy: str
    status: str
    created_at: datetime
    published_at: datetime | None
    question_count: int = 0
    total_points: float = 0.0


class GeneratedQuestionPublic(BaseModel):
    id: str
    type: str
    position: int
    points: float
    body: dict[str, Any]
    answer_key: JsonValue | None = None


class AIExamGenerateResponse(BaseModel):
    request_id: str
    exam_id: str
    status: str
    questions: list[GeneratedQuestionPublic]


class AIExamApproveRequest(BaseModel):
    approve: bool


class AIChatMessageRequest(BaseModel):
    course_id: str
    message: str = Field(min_length=1, max_length=4000)
    session_id: str | None = None


class AIChatMessagePublic(BaseModel):
    id: str
    role: str
    content: str
    created_at: datetime


class AIChatSessionPublic(BaseModel):
    id: str
    course_id: str
    title: str
    created_at: datetime
    updated_at: datetime


class AISummaryGenerateRequest(BaseModel):
    material_id: str | None = None
    lesson_id: str | None = None
    title: str | None = Field(default=None, max_length=200)


class AISummaryUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=1, max_length=20000)


class AISummaryPublic(BaseModel):
    id: str
    course_id: str
    material_id: str | None
    lesson_id: str | None
    title: str
    content: str
    status: str
    created_at: datetime
    published_at: datetime | None


class AISummaryListResponse(BaseModel):
    items: list[AISummaryPublic]


class BankQuestionPublic(BaseModel):
    id: str
    type: str
    points: float
    body: dict[str, Any]
    answer_key: JsonValue | None = None
