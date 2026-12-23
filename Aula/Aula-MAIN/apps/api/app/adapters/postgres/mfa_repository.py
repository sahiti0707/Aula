"""PostgreSQL implementation of the MFARepository contract.

MFA secrets are user-scoped; RLS for mfa_secrets is keyed on `app.user_id`, and
every query filters by user_id. Not integration-verified without PostgreSQL.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.kernel.context import RequestContext
from app.modules.mfa.models import MFASecret, MFASecretRecord

_active_session: ContextVar[Session | None] = ContextVar("mfa_session", default=None)


def _record(model: MFASecret) -> MFASecretRecord:
    return MFASecretRecord(
        user_id=model.user_id,
        encrypted_secret=model.encrypted_secret,
        encryption_key_id=model.encryption_key_id,
        recovery_codes=list(model.recovery_codes),
        recovery_codes_used=list(model.recovery_codes_used),
        verified_at=model.verified_at,
        enabled_at=model.enabled_at,
        created_at=model.created_at,
    )


class PostgreSQLMFARepository:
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

    # --- MFARepository protocol ---

    def get_mfa_secret(self, user_id: str) -> MFASecretRecord | None:
        with self._session() as session:
            model = session.get(MFASecret, user_id)
            return _record(model) if model is not None else None

    def upsert_mfa_secret(self, record: MFASecretRecord) -> None:
        with self._session() as session:
            model = session.get(MFASecret, record.user_id)
            if model is None:
                session.add(
                    MFASecret(
                        user_id=record.user_id,
                        encrypted_secret=record.encrypted_secret,
                        encryption_key_id=record.encryption_key_id,
                        recovery_codes=record.recovery_codes,
                        recovery_codes_used=record.recovery_codes_used,
                        verified_at=record.verified_at,
                        enabled_at=record.enabled_at,
                        created_at=record.created_at,
                    )
                )
                return
            model.encrypted_secret = record.encrypted_secret
            model.encryption_key_id = record.encryption_key_id
            model.recovery_codes = record.recovery_codes
            model.recovery_codes_used = record.recovery_codes_used
            model.verified_at = record.verified_at
            model.enabled_at = record.enabled_at
