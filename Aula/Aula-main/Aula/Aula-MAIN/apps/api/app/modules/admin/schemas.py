from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class AdminWorkspacePublic(BaseModel):
    id: str
    name: str
    slug: str
    type: str
    status: str
    owner_user_id: str


class AdminWorkspaceListResponse(BaseModel):
    items: list[AdminWorkspacePublic]


class AuditLogPublic(BaseModel):
    id: str
    workspace_id: str | None
    user_id: str
    action: str
    entity_type: str
    entity_id: str | None
    metadata: dict[str, Any]
    created_at: datetime


class AuditLogListResponse(BaseModel):
    items: list[AuditLogPublic]


class UsageMetricPublic(BaseModel):
    metric_key: str
    value: float
    limit: float | None = None
    percent: float | None = None
    warning: str | None = None


class UsageDashboardResponse(BaseModel):
    workspace_id: str
    metrics: list[UsageMetricPublic]
    warnings: list[str]
