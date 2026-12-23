from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.learning.models import LessonProgressRecord


class LearningRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def get_progress(
        self, workspace_id: str, user_id: str, lesson_id: str
    ) -> LessonProgressRecord | None: ...

    def list_progress(
        self, workspace_id: str, user_id: str, course_id: str
    ) -> list[LessonProgressRecord]: ...

    def get_enrollment_id(self, workspace_id: str, course_id: str, user_id: str) -> str | None: ...

    def upsert_progress(self, progress: LessonProgressRecord) -> None: ...
