from __future__ import annotations

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.modules.access import AccessService
from app.modules.courses.models import CourseRecord, LessonRecord, ModuleRecord
from app.modules.courses.repository import CourseRepository
from app.modules.courses.schemas import (
    CourseDetail,
    CoursesResponse,
    CourseSummary,
    LessonPublic,
    LiveSessionPublic,
    LiveSessionsResponse,
    ModulePublic,
)


class CourseService:
    def __init__(self, repository: CourseRepository, access: AccessService, clock: Clock) -> None:
        self.repository = repository
        self.access = access
        self.clock = clock

    def list_courses(self, context: RequestContext) -> CoursesResponse:
        items: list[CourseSummary] = []
        for course in self.repository.list_courses(context.workspace_id):
            if not context.is_staff:
                if course.status != "published":
                    continue
                if not self.access.decide(context, course.id).allowed:
                    continue
            items.append(self._summary(context, course))
        return CoursesResponse(items=items)

    def get_course(self, context: RequestContext, course_id: str) -> CourseDetail:
        course = self._course(context, course_id)
        self.access.require(context, course.id)
        return self._detail(context, course)

    def get_lesson(self, context: RequestContext, lesson_id: str) -> LessonPublic:
        lesson = self.repository.get_lesson(context.workspace_id, lesson_id)
        if lesson is None or (not context.is_staff and lesson.status != "published"):
            raise APIError(404, "not_found", "Lesson not found.")
        course = self._course(context, lesson.course_id)
        if not context.is_staff and course.status != "published":
            raise APIError(404, "not_found", "Lesson not found.")
        self.access.require(context, course.id)
        return self.lesson_public(lesson)

    def upcoming_sessions(self, context: RequestContext, course_id: str) -> LiveSessionsResponse:
        course = self._course(context, course_id)
        self.access.require(context, course.id)
        now = self.clock.now()
        sessions = []
        for session in self.repository.list_live_sessions(context.workspace_id, course.id):
            if session.status != "scheduled" or session.starts_at < now:
                continue
            join_url = (
                session.join_url
                if session.visible_from is None or session.visible_from <= now
                else None
            )
            sessions.append(
                LiveSessionPublic(
                    id=session.id,
                    course_id=session.course_id,
                    lesson_id=session.lesson_id,
                    title=session.title,
                    provider=session.provider,
                    join_url=join_url,
                    starts_at=session.starts_at,
                    ends_at=session.ends_at,
                    visible_from=session.visible_from,
                    status=session.status,
                )
            )
        return LiveSessionsResponse(items=sessions)

    def _course(self, context: RequestContext, course_id: str) -> CourseRecord:
        course = self.repository.get_course(context.workspace_id, course_id)
        if course is None or (not context.is_staff and course.status != "published"):
            raise APIError(404, "not_found", "Course not found.")

    def clone_course(self, context: RequestContext, course_id: str) -> CourseSummary:
        """Clone a course, creating a new course owned by the workspace."""
        original = self.repository.get_course(context.workspace_id, course_id)
        if not original:
            raise APIError(404, "not_found", f"Course {course_id} not found.")
        
        # Verify user has access to clone
        if not context.is_staff and original.owner_user_id != context.user_id:
            raise APIError(403, "permission_denied", "Only course owner or staff can clone courses.")
        
        # Create new course with same details but new ID
        from datetime import datetime
        from app.kernel.ids import new_id
        
        now = self.clock.now()
        cloned_id = new_id()
        
        # Build cloned course data
        cloned_course = CourseRecord(
            id=cloned_id,
            workspace_id=original.workspace_id,
            title=original.title,
            slug=original.slug,
            summary=original.summary,
            status=original.status,
            visibility=original.visibility,
            owner_user_id=context.user_id if context.user_id else original.owner_user_id,
            start_at=now,
            end_at=None,
        )
        
        self.repository.create_cloned_course(cloned_course)
        
        # Return course summary
        return CourseSummary(
            id=cloned_id,
            title=original.title,
            slug=original.slug,
            summary=original.summary,
            status=original.status,
        )

    def _summary(self, context: RequestContext, course: CourseRecord) -> CourseSummary:
        modules = self.repository.list_modules(context.workspace_id, course.id)
        lessons = self.repository.list_lessons(context.workspace_id, course.id)
        return CourseSummary(
            id=course.id,
            title=course.title,
            slug=course.slug,
            status=course.status,
        )

    def _detail(self, context: RequestContext, course: CourseRecord) -> CourseDetail:
        modules = self.repository.list_modules(context.workspace_id, course.id)
        lessons = self.repository.list_lessons(context.workspace_id, course.id)
        return CourseDetail(
            id=course.id,
            workspace_id=course.workspace_id,
            title=course.title,
            slug=course.slug,
            summary=course.summary,
            status=course.status,
            visibility=course.visibility,
            owner_user_id=course.owner_user_id,
            start_at=course.start_at,
            end_at=course.end_at,
            modules=modules,
            lessons=self.lesson_public_list(lessons),
        )

    def lesson_public_list(self, lessons: list[LessonRecord]) -> list[LessonPublic]:
        return [
            LessonPublic(
                id=lesson.id,
                course_id=lesson.course_id,
                title=lesson.title,
                description=lesson.description,
                status=lesson.status,
                position=lesson.position,
                is_required=lesson.is_required,
                duration_min=lesson.duration_min,
            )
            for lesson in lessons
        ]
