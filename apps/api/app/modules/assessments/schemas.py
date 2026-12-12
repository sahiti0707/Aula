from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, JsonValue


class QuestionTypePublic(BaseModel):
    type: str
    grading_mode: str
    config_schema: dict[str, Any]


class AssessmentSummary(BaseModel):
    id: str
    course_id: str
    title: str
    kind: str
    status: str
    available_from: datetime | None
    available_until: datetime | None
    duration_min: int | None
    max_attempts: int | None
    question_count: int
    total_points: float
    release_policy: str


class AssessmentsResponse(BaseModel):
    items: list[AssessmentSummary]


class AssessmentStatusResponse(BaseModel):
    attempts_used: int
    max_attempts: int | None
    can_start: bool
    reason: str | None = None
    open_attempt_id: str | None
    server_time: datetime


class AttemptStartRequest(BaseModel):
    practice: bool = False


class AttemptPublic(BaseModel):
    id: str
    assessment_id: str
    attempt_no: int
    status: str
    started_at: datetime
    deadline_at: datetime | None
    submitted_at: datetime | None
    score: float | None
    max_score: float
    is_practice: bool
    server_time: datetime


class SavedAnswerPublic(BaseModel):
    answer: JsonValue = None
    version: int
    saved_at: datetime | None


class AttemptQuestionPublic(BaseModel):
    id: str
    source_question_id: str | None
    type: str
    position: int
    points: float
    body: dict[str, Any]
    answer: SavedAnswerPublic


class AttemptDetailResponse(BaseModel):
    attempt: AttemptPublic
    questions: list[AttemptQuestionPublic]


class AnswerSaveRequest(BaseModel):
    answer: JsonValue
    version: int = Field(ge=1)


class AnswerSaveResponse(BaseModel):
    attempt_id: str
    attempt_question_id: str
    version: int
    saved_at: datetime
    deadline_at: datetime | None
    server_time: datetime


class AnswerResultPublic(BaseModel):
    attempt_question_id: str
    score: float | None
    grading_status: str
    is_correct: bool | None
    feedback: str | None = None


class SubmissionResponse(BaseModel):
    attempt_id: str
    status: str
    submitted_at: datetime
    score: float | None
    max_score: float
    grading_status: str
    released: bool
    answers: list[AnswerResultPublic]


class GradebookEntryPublic(BaseModel):
    id: str
    course_id: str
    assessment_id: str
    assessment_title: str
    user_id: str
    score: float | None
    max_score: float
    best_attempt_id: str | None
    status: str
    computed_at: datetime


class GradebookResponse(BaseModel):
    items: list[GradebookEntryPublic]
