from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Protocol

from app.modules.access.models import AccessGrantRecord, EnrollmentRecord


class AccessRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def find_access_grant(
        self, workspace_id: str, course_id: str, user_id: str, now: datetime
    ) -> AccessGrantRecord | None: ...

    def get_enrollment(
        self, workspace_id: str, course_id: str, user_id: str
    ) -> EnrollmentRecord | None: ...

    def create_enrollment(self, enrollment: EnrollmentRecord) -> None: ...

    def create_access_grant(self, grant: AccessGrantRecord) -> None: ...

    def find_purchase_grant(
        self, workspace_id: str, course_id: str, user_id: str, now: datetime
    ) -> AccessGrantRecord | None: ...

    def save_access_grant(self, grant: AccessGrantRecord) -> None: ...
