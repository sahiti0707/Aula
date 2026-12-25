"""PostgreSQL implementation of the AccessRepository contract.

Covers enrollments and access grants (including purchase grants). Tenant
isolation is enforced twice: every query filters by workspace_id and the
database enforces RLS via the transaction-local `app.workspace_id` setting.

No live PostgreSQL server is available in this environment, so this
implementation is code-complete but not integration-verified. Behaviour tests
require PostgreSQL and are not part of the in-memory demo suite.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from app.kernel.context import RequestContext
from app.modules.access.models import AccessGrant, AccessGrantRecord, Enrollment, EnrollmentRecord

_active_session: ContextVar[Session | None] = ContextVar("access_session", default=None)


def _enrollment_record(model: Enrollment) -> EnrollmentRecord:
    return EnrollmentRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        course_id=model.course_id,
        user_id=model.user_id,
        status=model.status,
        enrolled_at=model.enrolled_at,
    )


def _grant_record(model: AccessGrant) -> AccessGrantRecord:
    return AccessGrantRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        course_id=model.course_id,
        user_id=model.user_id,
        enrollment_id=model.enrollment_id,
        source_type=model.source_type,
        status=model.status,
        starts_at=model.starts_at,
        expires_at=model.expires_at,
    )


class PostgreSQLAccessRepository:
    def __init__(
        self, session_factory: sessionmaker[Session], context: RequestContext
    ) -> None:
        self.session_factory = session_factory
        self.context = context

    def _configure(self, session: Session) -> None:
        session.execute(
            text(
                "SELECT set_config('app.workspace_id', :workspace_id, true), "
                "set_config('app.user_id', :user_id, true)"
            ),
            {
                "workspace_id": self.context.workspace_id,
                "user_id": self.context.user_id,
            },
        )

    @contextmanager
    def transaction(self) -> Iterator[None]:
        existing = _active_session.get()
        if existing is not None:
            yield  # Join the outer unit of work.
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

    # --- AccessRepository protocol ---

    def find_access_grant(
        self, workspace_id: str, course_id: str, user_id: str, now: datetime
    ) -> AccessGrantRecord | None:
        with self._session() as session:
            model = session.scalars(
                select(AccessGrant).where(
                    AccessGrant.workspace_id == workspace_id,
                    AccessGrant.course_id == course_id,
                    AccessGrant.user_id == user_id,
                    AccessGrant.status == "active",
                    AccessGrant.starts_at <= now,
                    (AccessGrant.expires_at.is_(None)) | (AccessGrant.expires_at > now),
                )
            ).first()
            return _grant_record(model) if model is not None else None

    def get_enrollment(
        self, workspace_id: str, course_id: str, user_id: str
    ) -> EnrollmentRecord | None:
        with self._session() as session:
            model = session.scalars(
                select(Enrollment).where(
                    Enrollment.workspace_id == workspace_id,
                    Enrollment.course_id == course_id,
                    Enrollment.user_id == user_id,
                    Enrollment.status == "active",
                )
            ).first()
            return _enrollment_record(model) if model is not None else None

    def create_enrollment(self, enrollment: EnrollmentRecord) -> None:
        with self._session() as session:
            session.add(
                Enrollment(
                    id=enrollment.id,
                    workspace_id=enrollment.workspace_id,
                    course_id=enrollment.course_id,
                    user_id=enrollment.user_id,
                    status=enrollment.status,
                    enrolled_at=enrollment.enrolled_at,
                )
            )

    def create_access_grant(self, grant: AccessGrantRecord) -> None:
        with self._session() as session:
            session.add(
                AccessGrant(
                    id=grant.id,
                    workspace_id=grant.workspace_id,
                    course_id=grant.course_id,
                    user_id=grant.user_id,
                    enrollment_id=grant.enrollment_id,
                    source_type=grant.source_type,
                    status=grant.status,
                    starts_at=grant.starts_at,
                    expires_at=grant.expires_at,
                )
            )

    def find_purchase_grant(
        self, workspace_id: str, course_id: str, user_id: str, now: datetime
    ) -> AccessGrantRecord | None:
        with self._session() as session:
            model = session.scalars(
                select(AccessGrant).where(
                    AccessGrant.workspace_id == workspace_id,
                    AccessGrant.course_id == course_id,
                    AccessGrant.user_id == user_id,
                    AccessGrant.source_type == "purchase",
                    AccessGrant.status.in_(("active", "revoked")),
                )
            ).first()
            return _grant_record(model) if model is not None else None

    def save_access_grant(self, grant: AccessGrantRecord) -> None:
        with self._session() as session:
            model = session.get(AccessGrant, grant.id)
            if model is None or model.workspace_id != grant.workspace_id:
                return
            model.status = grant.status
            model.source_type = grant.source_type
            model.expires_at = grant.expires_at
            model.enrollment_id = grant.enrollment_id
