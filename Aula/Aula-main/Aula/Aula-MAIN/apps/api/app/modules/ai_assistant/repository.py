from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Protocol

from app.modules.ai_assistant.models import (
    AIChatMessageRecord,
    AIChatSessionRecord,
    AIExamRequestRecord,
    AISummaryRecord,
    GeneratedExamRecord,
    GeneratedQuestionRecord,
)


class AIRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    # Exam requests
    def get_exam_request(
        self, workspace_id: str, request_id: str
    ) -> AIExamRequestRecord | None: ...

    def list_exam_requests(
        self, workspace_id: str, course_id: str, faculty_id: str | None = None
    ) -> list[AIExamRequestRecord]: ...

    def create_exam_request(self, request: AIExamRequestRecord) -> None: ...

    def update_exam_request(self, request: AIExamRequestRecord) -> None: ...

    # Generated exams
    def get_generated_exam(
        self, workspace_id: str, exam_id: str
    ) -> GeneratedExamRecord | None: ...

    def list_generated_exams(
        self, workspace_id: str, course_id: str
    ) -> list[GeneratedExamRecord]: ...

    def create_generated_exam(self, exam: GeneratedExamRecord) -> None: ...

    def update_generated_exam(self, exam: GeneratedExamRecord) -> None: ...

    # Generated questions
    def list_generated_questions(
        self, workspace_id: str, exam_id: str
    ) -> list[GeneratedQuestionRecord]: ...

    def create_generated_questions(
        self, questions: list[GeneratedQuestionRecord]
    ) -> None: ...

    # Chat sessions
    def get_chat_session(
        self, workspace_id: str, session_id: str
    ) -> AIChatSessionRecord | None: ...

    def list_chat_sessions(
        self, workspace_id: str, course_id: str, user_id: str
    ) -> list[AIChatSessionRecord]: ...

    def create_chat_session(self, session: AIChatSessionRecord) -> None: ...

    def update_chat_session(self, session: AIChatSessionRecord) -> None: ...

    # Chat messages
    def list_chat_messages(
        self, workspace_id: str, session_id: str
    ) -> list[AIChatMessageRecord]: ...

    def create_chat_message(self, message: AIChatMessageRecord) -> None: ...

    # AI lesson summaries
    def get_summary(self, workspace_id: str, summary_id: str) -> AISummaryRecord | None: ...

    def list_summaries(
        self, workspace_id: str, course_id: str
    ) -> list[AISummaryRecord]: ...

    def create_summary(self, summary: AISummaryRecord) -> None: ...

    def update_summary(self, summary: AISummaryRecord) -> None: ...

    # Question bank writes (approved AI questions become usable questions)
    def create_bank_question(self, question) -> None: ...

    def list_bank_questions(
        self, workspace_id: str, course_id: str
    ) -> list: ...
