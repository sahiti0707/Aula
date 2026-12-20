from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.groups.models import GroupMembershipRecord, GroupRecord


class GroupRepository(Protocol):
    """Persistence contract for classrooms.

    The module folder and record class names remain `groups`/`Group*` to avoid
    unnecessary database churn; the user-facing and method-level terminology is
    classroom-oriented.
    """

    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def get_classroom(self, workspace_id: str, classroom_id: str) -> GroupRecord | None: ...

    def list_classrooms(self, workspace_id: str) -> list[GroupRecord]: ...

    def create_classroom(self, classroom: GroupRecord) -> None: ...

    def update_classroom(self, classroom: GroupRecord) -> None: ...

    def delete_classroom(self, workspace_id: str, classroom_id: str) -> None: ...

    def add_member(self, membership: GroupMembershipRecord) -> None: ...

    def remove_member(
        self, workspace_id: str, classroom_id: str, user_id: str
    ) -> None: ...

    def list_classroom_members(
        self, workspace_id: str, classroom_id: str, q: str | None = None
    ) -> list[GroupMembershipRecord]: ...

    def has_member(self, workspace_id: str, classroom_id: str, user_id: str) -> bool: ...

    def list_user_classrooms(
        self, workspace_id: str, user_id: str
    ) -> list[GroupRecord]: ...
