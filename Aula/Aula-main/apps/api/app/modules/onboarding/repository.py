from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.onboarding.models import OnboardingProgressRecord


class OnboardingRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def get_onboarding_progress(self, user_id: str) -> OnboardingProgressRecord | None: ...

    def upsert_onboarding_progress(self, progress: OnboardingProgressRecord) -> None: ...

    def get_onboarding_workspace_id(self, user_id: str) -> str | None: ...

    def set_onboarding_workspace_id(self, user_id: str, workspace_id: str) -> None: ...
