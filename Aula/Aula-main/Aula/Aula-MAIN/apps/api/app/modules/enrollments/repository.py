from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Protocol

from app.modules.access.models import AccessGrantRecord, EnrollmentRecord
from app.modules.workspaces.models import InvitationRecord, MemberRecord, RoleRecord


class EnrollmentRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def get_enrollment(
        self, workspace_id: str, course_id: str, user_id: str
    ) -> EnrollmentRecord | None: ...

    def create_enrollment(self, enrollment: EnrollmentRecord) -> None: ...

    def create_access_grant(self, grant: AccessGrantRecord) -> None: ...

    def list_members(self, workspace_id: str) -> list[MemberRecord]: ...

    def list_invitations(self, workspace_id: str) -> list[InvitationRecord]: ...

    def create_invitation(self, invitation: InvitationRecord) -> None: ...

    def get_role(self, workspace_id: str, role_key: str) -> RoleRecord | None: ...
