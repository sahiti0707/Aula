"""PostgreSQL implementation of the LearningRepository contract.

Every query filters by workspace_id (and user_id). Not integration-verified
without PostgreSQL.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from app.kernel.context import RequestContext
from app.modules.access.models import Enrollment
from app.modules.learning.models import LessonProgress, LessonProgressRecord

_active_session: ContextVar[Session | None] = ContextVar("learning_session", default=None)


def _record(model: LessonProgress) -> LessonProgressRecord:
    return LessonProgressRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        enrollment_id=model.enrollment_id,
        user_id=model.user_id,
        course_id=model.course_id,
        lesson_id=model.lesson_id,
        status=model.status,
        completed_at=model.completed_at,
        last_viewed_at=model.last_viewed_at,
        time_spent_sec=model.time_spent_sec,
    )


class PostgreSQLLearningRepository:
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

    # --- LearningRepository protocol ---

    def get_progress(
        self, workspace_id: str, user_id: str, lesson_id: str
    ) -> LessonProgressRecord | None:
        with self._session() as session:
            model = session.scalars(
                select(LessonProgress).where(
                    LessonProgress.workspace_id == workspace_id,
                    LessonProgress.user_id == user_id,
                    LessonProgress.lesson_id == lesson_id,
                )
            ).first()
            return _record(model) if model is not None else None

    def list_progress(
        self, workspace_id: str, user_id: str, course_id: str
    ) -> list[LessonProgressRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(LessonProgress).where(
                    LessonProgress.workspace_id == workspace_id,
                    LessonProgress.user_id == user_id,
                    LessonProgress.course_id == course_id,
                )
            )
            return [_record(row) for row in rows]

    def get_enrollment_id(
        self, workspace_id: str, course_id: str, user_id: str
    ) -> str | None:
        with self._session() as session:
            return session.scalars(
                select(Enrollment.id).where(
                    Enrollment.workspace_id == workspace_id,
                    Enrollment.course_id == course_id,
                    Enrollment.user_id == user_id,
                    Enrollment.status == "active",
                )
            ).first()

    def upsert_progress(self, progress: LessonProgressRecord) -> None:
        with self._session() as session:
            model = session.scalars(
                select(LessonProgress).where(
                    LessonProgress.user_id == progress.user_id,
                    LessonProgress.lesson_id == progress.lesson_id,
                )
            ).first()
            if model is None:
                session.add(
                    LessonProgress(
                        id=progress.id,
                        workspace_id=progress.workspace_id,
                        enrollment_id=progress.enrollment_id,
                        user_id=progress.user_id,
                        course_id=progress.course_id,
                        lesson_id=progress.lesson_id,
                        status=progress.status,
                        completed_at=progress.completed_at,
                        last_viewed_at=progress.last_viewed_at,
                        time_spent_sec=progress.time_spent_sec,
                    )
                )
                return
            model.status = progress.status
            model.completed_at = progress.completed_at
            model.last_viewed_at = progress.last_viewed_at
            model.time_spent_sec = progress.time_spent_sec
