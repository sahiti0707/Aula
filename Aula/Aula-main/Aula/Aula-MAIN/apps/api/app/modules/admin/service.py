from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, time, timedelta

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.admin.models import AuditLogRecord, UsageMetricRecord
from app.modules.admin.repository import AdminRepository
from app.modules.admin.schemas import (
    AdminWorkspaceListResponse,
    AdminWorkspacePublic,
    AuditLogListResponse,
    AuditLogPublic,
    UsageDashboardResponse,
    UsageMetricPublic,
)
from app.modules.entitlements import EntitlementService


class AdminService:
    def __init__(
        self,
        repository: AdminRepository,
        entitlements: EntitlementService,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.entitlements = entitlements
        self.clock = clock

    # --- Platform administration (caller must be a platform admin) ---

    def list_workspaces(self) -> AdminWorkspaceListResponse:
        return AdminWorkspaceListResponse(
            items=[
                AdminWorkspacePublic(
                    id=item.id,
                    name=item.name,
                    slug=item.slug,
                    type=item.type,
                    status=item.status,
                    owner_user_id=item.owner_user_id,
                )
                for item in self.repository.list_all_workspaces()
            ]
        )

    def set_workspace_status(
        self, actor_user_id: str, workspace_id: str, status: str
    ) -> AdminWorkspacePublic:
        if status not in {"active", "suspended"}:
            raise APIError(422, "validation_error", "Unsupported workspace status.")
        workspace = next(
            (w for w in self.repository.list_all_workspaces() if w.id == workspace_id), None
        )
        if workspace is None:
            raise APIError(404, "not_found", "Workspace not found.")
        workspace.status = status
        with self.repository.transaction():
            self.repository.save_workspace(workspace)
            self.repository.create_audit_log(
                AuditLogRecord(
                    id=new_id(),
                    workspace_id=workspace.id,
                    user_id=actor_user_id,
                    action=f"workspace.{'suspend' if status == 'suspended' else 'reactivate'}",
                    entity_type="workspace",
                    entity_id=workspace.id,
                    metadata={"status": status},
                    created_at=self.clock.now(),
                )
            )
        return AdminWorkspacePublic(
            id=workspace.id,
            name=workspace.name,
            slug=workspace.slug,
            type=workspace.type,
            status=workspace.status,
            owner_user_id=workspace.owner_user_id,
        )

    def audit_logs(self, workspace_id: str | None = None) -> AuditLogListResponse:
        records = self.repository.list_audit_logs(workspace_id)
        return AuditLogListResponse(
            items=[
                AuditLogPublic(
                    id=item.id,
                    workspace_id=item.workspace_id,
                    user_id=item.user_id,
                    action=item.action,
                    entity_type=item.entity_type,
                    entity_id=item.entity_id,
                    metadata=item.metadata,
                    created_at=item.created_at,
                )
                for item in records
            ]
        )

    # --- Workspace usage dashboard (workspace staff) ---

    def workspace_usage(self, context: RequestContext) -> UsageDashboardResponse:
        if not context.can("member.read"):
            raise APIError(403, "permission_denied", "You cannot view workspace usage.")

        members = self.repository.list_members(context.workspace_id)
        active_students = sum(
            member.role == "student" and member.status == "active" for member in members
        )
        courses = len(self.repository.list_courses(context.workspace_id))
        enrollments = self.repository.count_enrollments(context.workspace_id)

        features = self.entitlements.effective(context).features
        student_limit = features["students.max"].limit if "students.max" in features else None
        course_limit = features["courses.max"].limit if "courses.max" in features else None

        metrics: list[UsageMetricPublic] = []
        warnings: list[str] = []
        for key, value, limit in [
            ("students.active", float(active_students), student_limit),
            ("courses.total", float(courses), course_limit),
            ("enrollments.total", float(enrollments), None),
        ]:
            percent = round(value * 100 / limit, 1) if limit else None
            warning = None
            if percent is not None and percent >= 100:
                warning = f"{key} limit reached ({value:.0f}/{limit:.0f})"
            elif percent is not None and percent >= 80:
                warning = f"{key} approaching limit ({percent}%)"
            if warning:
                warnings.append(warning)
            metrics.append(
                UsageMetricPublic(
                    metric_key=key,
                    value=value,
                    limit=limit,
                    percent=percent,
                    warning=warning,
                )
            )

        self._record_daily_snapshot(context.workspace_id, metrics)
        return UsageDashboardResponse(
            workspace_id=context.workspace_id, metrics=metrics, warnings=warnings
        )

    def _record_daily_snapshot(
        self, workspace_id: str, metrics: list[UsageMetricPublic]
    ) -> None:
        """Persist one snapshot per metric per day (scheduled task seam)."""
        now = self.clock.now()
        period_start = datetime.combine(now.date(), time.min, tzinfo=now.tzinfo)
        period_end = period_start + timedelta(days=1)
        with self.repository.transaction():
            for metric in metrics:
                self.repository.upsert_usage_metric(
                    UsageMetricRecord(
                        id=f"{workspace_id}:{metric.metric_key}:{period_start.date()}",
                        workspace_id=workspace_id,
                        metric_key=metric.metric_key,
                        metric_value=metric.value,
                        period_start=period_start,
                        period_end=period_end,
                        recorded_at=now,
                    )
                )
