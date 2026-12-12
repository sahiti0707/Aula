from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.assessments.models import (
    AssessmentQuestionRecord,
    AssessmentRecord,
    AttemptAnswerRecord,
    AttemptQuestionRecord,
    AttemptRecord,
    GradebookRecord,
    QuestionRecord,
)


class AssessmentRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def get_assessment(self, workspace_id: str, assessment_id: str) -> AssessmentRecord | None: ...

    def list_assessments(self, workspace_id: str, course_id: str) -> list[AssessmentRecord]: ...

    def get_question(self, workspace_id: str, question_id: str) -> QuestionRecord | None: ...

    def list_assessment_questions(
        self, workspace_id: str, assessment_id: str
    ) -> list[AssessmentQuestionRecord]: ...

    def list_attempts_for_user(
        self, workspace_id: str, assessment_id: str, user_id: str
    ) -> list[AttemptRecord]: ...

    def get_attempt(self, workspace_id: str, attempt_id: str) -> AttemptRecord | None: ...

    def get_attempt_by_idempotency(
        self, workspace_id: str, assessment_id: str, user_id: str, key: str
    ) -> AttemptRecord | None: ...

    def create_attempt(
        self,
        attempt: AttemptRecord,
        questions: list[AttemptQuestionRecord],
        answers: list[AttemptAnswerRecord],
    ) -> None: ...

    def save_attempt(self, attempt: AttemptRecord) -> None: ...

    def get_attempt_questions(
        self, workspace_id: str, attempt_id: str
    ) -> list[AttemptQuestionRecord]: ...

    def get_attempt_answers(
        self, workspace_id: str, attempt_id: str
    ) -> list[AttemptAnswerRecord]: ...

    def get_attempt_question(
        self, workspace_id: str, attempt_id: str, attempt_question_id: str
    ) -> AttemptQuestionRecord | None: ...

    def get_attempt_answer(
        self, workspace_id: str, attempt_id: str, attempt_question_id: str
    ) -> AttemptAnswerRecord | None: ...

    def save_answer(self, answer: AttemptAnswerRecord) -> None: ...

    def get_gradebook_entry(
        self, workspace_id: str, assessment_id: str, user_id: str
    ) -> GradebookRecord | None: ...

    def upsert_gradebook_entry(self, entry: GradebookRecord) -> None: ...

    def list_grades_for_user(self, workspace_id: str, user_id: str) -> list[GradebookRecord]: ...

    def list_grades_for_course(
        self, workspace_id: str, course_id: str
    ) -> list[GradebookRecord]: ...
