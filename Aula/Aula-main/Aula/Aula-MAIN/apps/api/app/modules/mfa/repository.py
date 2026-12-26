from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.mfa.models import MFASecretRecord


class MFARepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def get_mfa_secret(self, user_id: str) -> MFASecretRecord | None: ...

    def upsert_mfa_secret(self, record: MFASecretRecord) -> None: ...
