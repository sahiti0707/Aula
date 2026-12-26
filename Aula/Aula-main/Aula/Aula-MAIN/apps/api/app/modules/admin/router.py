from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.kernel.context import RequestContext
from app.kernel.dependencies import (
    get_container,
    platform_admin,
    workspace_context,
)
from app.modules.admin.schemas import (
    AdminWorkspaceListResponse,
    AdminWorkspacePublic,
    AuditLogListResponse,
    UsageDashboardResponse,
)
from app.modules.identity.models import UserRecord

router = APIRouter(tags=["admin"])


# --- Platform-level administration (platform admins only) ---

@router.get("/admin/workspaces", response_model=AdminWorkspaceListResponse)
def admin_workspaces(
    user: Annotated[UserRecord, Depends(platform_admin)],
    container=Depends(get_container),
) -> AdminWorkspaceListResponse:
    return container.admin.list_workspaces()


@router.put("/admin/workspaces/{workspace_id}/suspend", response_model=AdminWorkspacePublic)
def admin_suspend_workspace(
    workspace_id: str,
    user: Annotated[UserRecord, Depends(platform_admin)],
    container=Depends(get_container),
) -> AdminWorkspacePublic:
    return container.admin.set_workspace_status(user.id, workspace_id, "suspended")


@router.put("/admin/workspaces/{workspace_id}/reactivate", response_model=AdminWorkspacePublic)
def admin_reactivate_workspace(
    workspace_id: str,
    user: Annotated[UserRecord, Depends(platform_admin)],
    container=Depends(get_container),
) -> AdminWorkspacePublic:
    return container.admin.set_workspace_status(user.id, workspace_id, "active")


@router.get("/admin/audit-logs", response_model=AuditLogListResponse)
def admin_audit_logs(
    user: Annotated[UserRecord, Depends(platform_admin)],
    container=Depends(get_container),
    workspace_id: str | None = Query(default=None),
) -> AuditLogListResponse:
    return container.admin.audit_logs(workspace_id)


# --- Workspace usage dashboard (workspace staff) ---

@router.get("/workspaces/{workspace_id}/usage", response_model=UsageDashboardResponse)
def workspace_usage(
    workspace_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> UsageDashboardResponse:
    return container.admin.workspace_usage(context)
