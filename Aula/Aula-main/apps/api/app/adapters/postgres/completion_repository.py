"""PostgreSQL implementation of the CompletionRepository contract.

Every query filters by workspace_id (and course_id). Not integration-verified
without PostgreSQL.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from app.kernel.context import RequestContext
from app.modules.completion.models import CompletionRuleRecord, CourseCompletionRule

_active_session: ContextVar[Session | None] = ContextVar("completion_session", default=None)


def _record(model: CourseCompletionRule) -> CompletionRuleRecord:
    return CompletionRuleRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        course_id=model.course_id,
        min_progress_pct=float(model.min_progress_pct),
        require_all_lessons=model.require_all_lessons,
        require_all_assessments=model.require_all_assessments,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


class PostgreSQLCompletionRepository:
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

    # --- CompletionRepository protocol ---

    def get_completion_rule(
        self, workspace_id: str, course_id: str
    ) -> CompletionRuleRecord | None:
        with self._session() as session:
            model = session.scalars(
                select(CourseCompletionRule).where(
                    CourseCompletionRule.workspace_id == workspace_id,
                    CourseCompletionRule.course_id == course_id,
                )
            ).first()
            return _record(model) if model is not None else None

    def upsert_completion_rule(self, rule: CompletionRuleRecord) -> None:
        with self._session() as session:
            model = session.scalars(
                select(CourseCompletionRule).where(
                    CourseCompletionRule.workspace_id == rule.workspace_id,
                    CourseCompletionRule.course_id == rule.course_id,
                )
            ).first()
            if model is None:
                session.add(
                    CourseCompletionRule(
                        id=rule.id,
                        workspace_id=rule.workspace_id,
                        course_id=rule.course_id,
                        min_progress_pct=rule.min_progress_pct,
                        require_all_lessons=rule.require_all_lessons,
                        require_all_assessments=rule.require_all_assessments,
                        created_at=rule.created_at,
                        updated_at=rule.updated_at,
                    )
                )
                return
            model.min_progress_pct = rule.min_progress_pct
            model.require_all_lessons = rule.require_all_lessons
            model.require_all_assessments = rule.require_all_assessments
            model.updated_at = rule.updated_at
