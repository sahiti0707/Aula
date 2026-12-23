from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RequestContext:
    user_id: str
    workspace_id: str
    membership_id: str
    role: str
    permissions: frozenset[str]

    @property
    def is_staff(self) -> bool:
        return self.role in {"owner", "admin", "faculty"}

    def can(self, permission: str) -> bool:
        return permission in self.permissions
