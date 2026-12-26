from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.identity.models import SessionRecord, UserRecord


class IdentityRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def get_user(self, user_id: str) -> UserRecord | None: ...

    def create_session(self, session: SessionRecord) -> None: ...

    def get_session_by_hash(self, token_hash: bytes) -> SessionRecord | None: ...

    def revoke_session(self, session: SessionRecord) -> None: ...
