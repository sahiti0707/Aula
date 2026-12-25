"""PostgreSQL implementation of the IdentityRepository contract.

Sessions are global (uniquely keyed by token hash); users are global. RLS
transaction settings are still configured per session. Not integration-verified
without PostgreSQL.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from app.kernel.context import RequestContext
from app.modules.identity.models import AuthSession, SessionRecord, User, UserRecord

_active_session: ContextVar[Session | None] = ContextVar("identity_session", default=None)


def _user_record(model: User) -> UserRecord:
    return UserRecord(
        id=model.id,
        email=model.email,
        full_name=model.full_name,
        status=model.status,
        locale=model.locale,
        timezone=model.timezone,
        email_verified_at=model.email_verified_at,
        created_at=model.created_at,
        is_platform_admin=model.is_platform_admin,
    )


def _session_record(model: AuthSession) -> SessionRecord:
    return SessionRecord(
        id=model.id,
        user_id=model.user_id,
        token_hash=model.token_hash,
        created_at=model.created_at,
        expires_at=model.expires_at,
        revoked_at=model.revoked_at,
    )


class PostgreSQLIdentityRepository:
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

    # --- IdentityRepository protocol ---

    def get_user(self, user_id: str) -> UserRecord | None:
        with self._session() as session:
            model = session.get(User, user_id)
            return _user_record(model) if model is not None else None

    def create_session(self, record: SessionRecord) -> None:
        with self._session() as session:
            session.add(
                AuthSession(
                    id=record.id,
                    user_id=record.user_id,
                    token_hash=record.token_hash,
                    created_at=record.created_at,
                    last_seen_at=record.created_at,
                    expires_at=record.expires_at,
                    revoked_at=record.revoked_at,
                )
            )

    def get_session_by_hash(self, token_hash: bytes) -> SessionRecord | None:
        with self._session() as session:
            model = session.scalars(
                select(AuthSession).where(AuthSession.token_hash == token_hash)
            ).first()
            return _session_record(model) if model is not None else None

    def revoke_session(self, record: SessionRecord) -> None:
        with self._session() as session:
            model = session.get(AuthSession, record.id)
            if model is None:
                return
            model.revoked_at = record.revoked_at
