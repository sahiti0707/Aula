"""PostgreSQL implementation of the CourseRepository contract.

Every query filters by workspace_id and RLS is configured per transaction.
Not integration-verified without PostgreSQL.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from app.kernel.context import RequestContext
from app.modules.courses.models import (
    Course,
    CourseModule,
    CourseRecord,
    Lesson,
    LessonRecord,
    LiveSession,
    LiveSessionRecord,
    ModuleRecord,
)

_active_session: ContextVar[Session | None] = ContextVar("course_session", default=None)


def _course_record(model: Course) -> CourseRecord:
    return CourseRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        title=model.title,
        slug=model.slug,
        summary=model.summary,
        status=model.status,
        visibility=model.visibility,
        owner_user_id=model.owner_user_id,
        start_at=model.start_at,
        end_at=model.end_at,
    )


def _module_record(model: CourseModule) -> ModuleRecord:
    return ModuleRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        course_id=model.course_id,
        title=model.title,
        position=model.position,
        status=model.status,
    )


def _lesson_record(model: Lesson) -> LessonRecord:
    return LessonRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        course_id=model.course_id,
        module_id=model.module_id,
        title=model.title,
        type=model.type,
        content=dict(model.content),
        position=model.position,
        is_required=model.is_required,
        status=model.status,
        duration_min=model.duration_min,
    )


def _live_session_record(model: LiveSession) -> LiveSessionRecord:
    return LiveSessionRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        course_id=model.course_id,
        lesson_id=model.lesson_id,
        title=model.title,
        provider=model.provider,
        join_url=model.join_url,
        starts_at=model.starts_at,
        ends_at=model.ends_at,
        visible_from=model.visible_from,
        status=model.status,
    )


class PostgreSQLCourseRepository:
    def __init__(self, session_factory: sessionmaker[Session], context: RequestContext) -> None:
        self.session_factory = session_factory
        self.context = context

    def _configure(self, session: Session) -> None:
        session.execute(
            text(
                "SELECT set_config('app.workspace_id', :workspace_id, true), "
                "set_config('app.user_id', :user_id, true)"
            ),
            {"workspace_id": self.context.workspace_id, "user_id": self.context.user_id},
        )

    @contextmanager
    def transaction(self) -> Iterator[None]:
        existing = _active_session.get()
        if existing is not None:
            yield
            return
        session = self.session_factory()
        token = _active_session.set(session)
        try:
            self._configure(session)
            yield
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            _active_session.reset(token)
            session.close()

    @contextmanager
    def _session(self) -> Iterator[Session]:
        active = _active_session.get()
        if active is not None:
            yield active
            return
        session = self.session_factory()
        try:
            self._configure(session)
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    # --- CourseRepository protocol ---

    def get_course(self, workspace_id: str, course_id: str) -> CourseRecord | None:
        with self._session() as session:
            model = session.get(Course, course_id)
            if model is None or model.workspace_id != workspace_id or model.deleted_at is not None:
                return None
            return _course_record(model)

    def course_slug_exists(self, workspace_id: str, slug: str) -> bool:
        with self._session() as session:
            # No deleted_at filter: the UNIQUE(workspace_id, slug) constraint
            # also covers soft-deleted rows.
            return (
                session.scalars(
                    select(Course.id).where(
                        Course.workspace_id == workspace_id, Course.slug == slug
                    )
                ).first()
                is not None
            )

    def list_courses(self, workspace_id: str) -> list[CourseRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(Course)
                .where(Course.workspace_id == workspace_id, Course.deleted_at.is_(None))
                .order_by(Course.title)
            )
            return [_course_record(row) for row in rows]

    def list_modules(self, workspace_id: str, course_id: str) -> list[ModuleRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(CourseModule)
                .where(
                    CourseModule.workspace_id == workspace_id,
                    CourseModule.course_id == course_id,
                )
                .order_by(CourseModule.position)
            )
            return [_module_record(row) for row in rows]

    def list_lessons(self, workspace_id: str, course_id: str) -> list[LessonRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(Lesson)
                .where(
                    Lesson.workspace_id == workspace_id,
                    Lesson.course_id == course_id,
                    Lesson.deleted_at.is_(None),
                )
                .order_by(Lesson.position)
            )
            return [_lesson_record(row) for row in rows]

    def get_lesson(self, workspace_id: str, lesson_id: str) -> LessonRecord | None:
        with self._session() as session:
            model = session.get(Lesson, lesson_id)
            if model is None or model.workspace_id != workspace_id or model.deleted_at is not None:
                return None
            return _lesson_record(model)

    def list_live_sessions(
        self, workspace_id: str, course_id: str
    ) -> list[LiveSessionRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(LiveSession)
                .where(
                    LiveSession.workspace_id == workspace_id,
                    LiveSession.course_id == course_id,
                )
                .order_by(LiveSession.starts_at)
            )
            return [_live_session_record(row) for row in rows]

    def create_cloned_course(self, course: CourseRecord) -> None:
        with self._session() as session:
            session.add(
                Course(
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
                )
            )

    def create_module(self, module: ModuleRecord) -> None:
        with self._session() as session:
            session.add(
                CourseModule(
                    id=module.id,
                    workspace_id=module.workspace_id,
                    course_id=module.course_id,
                    title=module.title,
                    position=module.position,
                    status=module.status,
                )
            )

    def create_lesson(self, lesson: LessonRecord) -> None:
        with self._session() as session:
            session.add(
                Lesson(
                    id=lesson.id,
                    workspace_id=lesson.workspace_id,
                    course_id=lesson.course_id,
                    module_id=lesson.module_id,
                    title=lesson.title,
                    type=lesson.type,
                    content=lesson.content,
                    position=lesson.position,
                    is_required=lesson.is_required,
                    status=lesson.status,
                    duration_min=lesson.duration_min,
                )
            )
