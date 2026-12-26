from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.courses.models import CourseRecord, LessonRecord, LiveSessionRecord, ModuleRecord


class CourseRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def get_course(self, workspace_id: str, course_id: str) -> CourseRecord | None: ...

    def list_courses(self, workspace_id: str) -> list[CourseRecord]: ...

    def list_modules(self, workspace_id: str, course_id: str) -> list[ModuleRecord]: ...

    def list_lessons(self, workspace_id: str, course_id: str) -> list[LessonRecord]: ...

    def get_lesson(self, workspace_id: str, lesson_id: str) -> LessonRecord | None: ...

    def list_live_sessions(self, workspace_id: str, course_id: str) -> list[LiveSessionRecord]: ...

    def create_cloned_course(self, course: CourseRecord) -> None:
        self.courses[course.id] = course
