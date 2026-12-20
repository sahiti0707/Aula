from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.admin.models import AuditLogRecord, UsageMetricRecord
from app.modules.workspaces.models import WorkspaceRecord


class AdminRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def list_all_workspaces(self) -> list[WorkspaceRecord]: ...

    def save_workspace(self, workspace: WorkspaceRecord) -> None: ...

    def create_audit_log(self, record: AuditLogRecord) -> None: ...

    def list_audit_logs(self, workspace_id: str | None = None) -> list[AuditLogRecord]: ...

    def upsert_usage_metric(self, record: UsageMetricRecord) -> None: ...

    def list_usage_metrics(self, workspace_id: str) -> list[UsageMetricRecord]: ...
