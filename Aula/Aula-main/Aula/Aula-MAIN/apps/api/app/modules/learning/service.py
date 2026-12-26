from __future__ import annotations

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.access import AccessService
from app.modules.courses import CourseService
from app.modules.courses.schemas import CourseDetail, CoursesResponse, LessonPublic
from app.modules.learning.models import LessonProgressRecord
from app.modules.learning.repository import LearningRepository
from app.modules.learning.schemas import (
    LessonProgressPublic,
    LessonProgressUpdate,
    LessonViewResponse,
)


class LearningService:
    def __init__(
        self,
        repository: LearningRepository,
        courses: CourseService,
        access: AccessService,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.courses = courses
        self.access = access
        self.clock = clock

    def my_courses(self, context: RequestContext) -> CoursesResponse:
        response = self.courses.list_courses(context)
        response.items = [
            course.model_copy(
                update={"progress_percent": self.progress_percent(context, course.id)}
            )
            for course in response.items
        ]
        return response

    def outline(self, context: RequestContext, course_id: str) -> CourseDetail:
        detail = self.courses.get_course(context, course_id)
        progress = {
            item.lesson_id: item.status
            for item in self.repository.list_progress(
                context.workspace_id, context.user_id, course_id
            )
        }
        for module in detail.modules:
            for lesson in module.lessons:
                lesson.progress_status = progress.get(lesson.id, "not_started")
        detail.progress_percent = self.progress_percent(context, course_id)
        return detail

    def view_lesson(self, context: RequestContext, lesson_id: str) -> LessonViewResponse:
        lesson = self.courses.get_lesson(context, lesson_id)
        if context.is_staff:
            return LessonViewResponse(lesson=lesson.model_dump(), progress=None)
        progress = self.repository.get_progress(context.workspace_id, context.user_id, lesson_id)
        now = self.clock.now()
        if progress is None:
            progress = self._new_progress(context, lesson, now)
        progress.last_viewed_at = now
        if progress.status == "not_started":
            progress.status = "in_progress"
        self.repository.upsert_progress(progress)
        return LessonViewResponse(
            lesson=lesson.model_dump(),
            progress=self._progress_public(context, progress),
        )

    def update_progress(
        self, context: RequestContext, lesson_id: str, payload: LessonProgressUpdate
    ) -> LessonProgressPublic:
        if not context.can("course.learn"):
            raise APIError(403, "permission_denied", "Only learners can record lesson progress.")
        lesson = self.courses.get_lesson(context, lesson_id)
        with self.repository.transaction():
            progress = self.repository.get_progress(
                context.workspace_id, context.user_id, lesson_id
            )
            now = self.clock.now()
            if progress is None:
                progress = self._new_progress(context, lesson, now)
            progress.status = payload.status
            progress.last_viewed_at = now
            progress.completed_at = now if payload.status == "completed" else None
            self.repository.upsert_progress(progress)
            return self._progress_public(context, progress)

    def progress_percent(self, context: RequestContext, course_id: str) -> float:
        detail = self.courses.get_course(context, course_id)
        required = [
            lesson
            for module in detail.modules
            for lesson in module.lessons
            if lesson.is_required and lesson.status == "published"
        ]
        if not required:
            return 0.0
        required_ids = {lesson.id for lesson in required}
        completed = sum(
            item.lesson_id in required_ids and item.status == "completed"
            for item in self.repository.list_progress(
                context.workspace_id, context.user_id, course_id
            )
        )
        return round(completed * 100 / len(required), 1)

    def _new_progress(
        self, context: RequestContext, lesson: LessonPublic, now
    ) -> LessonProgressRecord:
        enrollment_id = self.repository.get_enrollment_id(
            context.workspace_id, lesson.course_id, context.user_id
        )
        if enrollment_id is None:
            raise APIError(403, "course_access_denied", "An active enrollment is required.")
        return LessonProgressRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            enrollment_id=enrollment_id,
            user_id=context.user_id,
            course_id=lesson.course_id,
            lesson_id=lesson.id,
            status="not_started",
            completed_at=None,
            last_viewed_at=now,
            time_spent_sec=0,
        )

    def _progress_public(
        self, context: RequestContext, progress: LessonProgressRecord
    ) -> LessonProgressPublic:
        return LessonProgressPublic(
            id=progress.id,
            lesson_id=progress.lesson_id,
            course_id=progress.course_id,
            status=progress.status,
            completed_at=progress.completed_at,
            last_viewed_at=progress.last_viewed_at,
            time_spent_sec=progress.time_spent_sec,
            course_progress_percent=self.progress_percent(context, progress.course_id),
        )
