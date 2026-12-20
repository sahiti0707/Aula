from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.entitlements.models import FeatureRecord


class EntitlementRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def list_effective_features(self, workspace_id: str) -> list[FeatureRecord]: ...
