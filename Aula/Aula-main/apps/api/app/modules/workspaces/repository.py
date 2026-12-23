from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.workspaces.models import (
    InvitationRecord,
    MemberRecord,
    MembershipRecord,
    RoleRecord,
    WorkspaceRecord,
)


class WorkspaceRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def get_workspace(self, workspace_id: str) -> WorkspaceRecord | None: ...

    def get_membership(self, workspace_id: str, user_id: str) -> MembershipRecord | None: ...

    def update_membership(self, membership: MembershipRecord) -> None: ...

    def get_role(self, workspace_id: str, role_key: str) -> RoleRecord | None: ...

    def get_role_by_id(self, workspace_id: str, role_id: str) -> RoleRecord | None: ...

    def list_members(self, workspace_id: str) -> list[MemberRecord]: ...

    def list_invitations(self, workspace_id: str) -> list[InvitationRecord]: ...

    def create_invitation(self, invitation: InvitationRecord) -> None: ...
