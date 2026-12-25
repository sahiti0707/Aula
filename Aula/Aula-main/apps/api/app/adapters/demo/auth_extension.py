"""Real-auth persistence extension for the in-memory demo repository.

Mix this into ``InMemoryDemoRepository`` (``class Repo(AuthDemoMixin, InMemoryDemoRepository)``)
or attach it at runtime with :func:`ensure_auth_extension`. It adds password-backed
users, single-use auth tokens and an email outbox without changing the demo adapter.
"""

from __future__ import annotations

import hmac
from contextlib import contextmanager, nullcontext
from datetime import UTC, datetime
from types import MethodType
from typing import Any, Iterator

from app.kernel.ids import new_id
from app.modules.identity.models import AuthTokenRecord, UserRecord

AUTH_EXTENSION_METHODS = (
    "_auth_lock",
    "_init_auth_extension",
    "_normalize_email",
    "_token_now",
    "create_user",
    "get_user_by_email",
    "save_user",
    "create_auth_token",
    "_find_auth_token",
    "_expand_datetime",
    "get_auth_token_by_hash",
    "consume_auth_token",
    "append_email_outbox",
    "list_email_outbox",
)


class AuthDemoMixin:
    """Password/token/outbox storage for process-local demo runs."""

    def _init_auth_extension(self) -> None:
        self._auth_tokens: dict[str, AuthTokenRecord] = {}
        self._users_by_email: dict[str, str] = {}
        self._email_outbox: list[dict[str, Any]] = []
        for user in getattr(self, "users", {}).values():
            self._users_by_email[self._normalize_email(user.email)] = user.id

    @contextmanager
    def _auth_lock(self) -> Iterator[None]:
        lock = getattr(self, "_lock", None)
        if lock is None:
            with nullcontext():
                yield
        else:
            with lock:
                yield

    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().lower()

    def _token_now(self) -> datetime:
        clock = getattr(self, "clock", None)
        now = clock.now() if clock is not None and callable(clock.now) else datetime.now(UTC)
        return now if now.tzinfo is not None else now.replace(tzinfo=UTC)

    def create_user(
        self, user: UserRecord | None = None, *, password_hash: str | None = None, **kwargs: Any
    ) -> UserRecord:
        if user is None:
            now = self._token_now()
            user = UserRecord(
                id=kwargs.pop("id", new_id()),
                email=kwargs.pop("email"),
                full_name=kwargs.pop("full_name", ""),
                status=kwargs.pop("status", "active"),
                locale=kwargs.pop("locale", "en"),
                timezone=kwargs.pop("timezone", "Asia/Kolkata"),
                email_verified_at=kwargs.pop("email_verified_at", None),
                created_at=kwargs.pop("created_at", now),
                is_platform_admin=kwargs.pop("is_platform_admin", False),
                password_hash=kwargs.pop("password_hash", None),
            )
        if password_hash is not None:
            user.password_hash = password_hash
        with self._auth_lock():
            self.users[user.id] = user
            self._users_by_email[self._normalize_email(user.email)] = user.id
        return user

    def get_user_by_email(self, email: str) -> UserRecord | None:
        key = self._normalize_email(email)
        with self._auth_lock():
            user_id = self._users_by_email.get(key)
            if user_id is not None:
                user = self.users.get(user_id)
                if user is not None:
                    return user
            return next(
                (user for user in self.users.values() if self._normalize_email(user.email) == key),
                None,
            )

    def save_user(self, user: UserRecord) -> None:
        with self._auth_lock():
            previous = self.users.get(user.id)
            if previous is not None:
                old_key = self._normalize_email(previous.email)
                if self._users_by_email.get(old_key) == user.id:
                    self._users_by_email.pop(old_key, None)
            self.users[user.id] = user
            self._users_by_email[self._normalize_email(user.email)] = user.id

    def create_auth_token(
        self, token: AuthTokenRecord | None = None, **kwargs: Any
    ) -> AuthTokenRecord:
        if token is None:
            token = AuthTokenRecord(
                id=kwargs.pop("id", new_id()),
                user_id=kwargs.pop("user_id", ""),
                purpose=kwargs.pop("purpose"),
                token_hash=kwargs.pop("token_hash"),
                expires_at=kwargs.pop("expires_at"),
                consumed_at=kwargs.pop("consumed_at", None),
                metadata=kwargs.pop("metadata", {}),
            )
        with self._auth_lock():
            self._auth_tokens[token.id] = token
        return token

    def _find_auth_token(
        self, token_hash: str, *, purpose: str | None = None
    ) -> AuthTokenRecord | None:
        with self._auth_lock():
            return next(
                (
                    record
                    for record in self._auth_tokens.values()
                    if hmac.compare_digest(record.token_hash, token_hash)
                    and (purpose is None or record.purpose == purpose)
                    and record.consumed_at is None
                    and self._expand_datetime(record.expires_at) > self._token_now()
                ),
                None,
            )

    @staticmethod
    def _expand_datetime(value: datetime) -> datetime:
        return value if value.tzinfo is not None else value.replace(tzinfo=UTC)

    def get_auth_token_by_hash(
        self, token_hash: str, *, purpose: str | None = None
    ) -> AuthTokenRecord | None:
        return self._find_auth_token(token_hash, purpose=purpose)

    def consume_auth_token(
        self, token_hash: str, *, purpose: str | None = None
    ) -> AuthTokenRecord | None:
        with self._auth_lock():
            record = self._find_auth_token(token_hash, purpose=purpose)
            if record is None:
                return None
            record.consumed_at = self._token_now()
            return record

    def append_email_outbox(self, message: dict[str, Any]) -> None:
        with self._auth_lock():
            self._email_outbox.append(message)

    def list_email_outbox(self) -> list[dict[str, Any]]:
        with self._auth_lock():
            return list(self._email_outbox)


def ensure_auth_extension(repository: Any) -> Any:
    """Attach :class:`AuthDemoMixin` methods to a repository instance if absent."""

    missing = [name for name in AUTH_EXTENSION_METHODS if not hasattr(repository, name)]
    if missing:
        for name in missing:
            attr = AuthDemoMixin.__dict__[name]
            if isinstance(attr, staticmethod):
                setattr(repository, name, attr.__func__)
            elif isinstance(attr, classmethod):
                setattr(repository, name, attr.__get__(None, type(repository)))
            else:
                setattr(repository, name, MethodType(attr, repository))
    if not all(
        hasattr(repository, attr)
        for attr in ("_auth_tokens", "_users_by_email", "_email_outbox")
    ):
        repository._init_auth_extension()
    return repository


__all__ = ["AUTH_EXTENSION_METHODS", "AuthDemoMixin", "ensure_auth_extension"]
