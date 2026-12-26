from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.completion.models import CompletionRuleRecord


class CompletionRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def get_completion_rule(
        self, workspace_id: str, course_id: str
    ) -> CompletionRuleRecord | None: ...

    def upsert_completion_rule(self, rule: CompletionRuleRecord) -> None: ...
