from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.teaching_assistants.models import TAAssignmentRecord


class TeachingAssistantRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def list_ta_assignments(self, workspace_id: str) -> list[TAAssignmentRecord]: ...

    def get_ta_assignment(self, workspace_id: str, user_id: str) -> TAAssignmentRecord | None: ...

    def upsert_ta_assignment(self, assignment: TAAssignmentRecord) -> None: ...

    def delete_ta_assignment(self, workspace_id: str, user_id: str) -> None: ...
