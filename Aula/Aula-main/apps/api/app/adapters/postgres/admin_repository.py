"""PostgreSQL implementation of the AdminRepository contract.

The admin surface is platform-level, but audit/usage rows stay workspace-scoped
and RLS transaction settings are configured per session. Not integration-verified
without PostgreSQL.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from app.kernel.context import RequestContext
from app.modules.admin.models import AuditLog, AuditLogRecord, UsageMetric, UsageMetricRecord
from app.modules.workspaces.models import Workspace, WorkspaceRecord

_active_session: ContextVar[Session | None] = ContextVar("admin_session", default=None)


def _workspace_record(model: Workspace) -> WorkspaceRecord:
    return WorkspaceRecord(
        id=model.id,
        type=model.type,
        name=model.name,
        slug=model.slug,
        status=model.status,
        owner_user_id=model.owner_user_id,
        timezone=model.timezone,
        settings=dict(model.settings),
        branding=dict(model.branding),
    )


def _audit_record(model: AuditLog) -> AuditLogRecord:
    return AuditLogRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        user_id=model.user_id,
        action=model.action,
        entity_type=model.entity_type,
        entity_id=model.entity_id,
        metadata=dict(model.metadata_json),
        created_at=model.created_at,
    )


def _usage_record(model: UsageMetric) -> UsageMetricRecord:
    return UsageMetricRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        metric_key=model.metric_key,
        metric_value=float(model.metric_value),
        period_start=model.period_start,
        period_end=model.period_end,
        recorded_at=model.recorded_at,
    )


class PostgreSQLAdminRepository:
    def __init__(self, session_factory: sessionmaker[Session], context: RequestContext) -> None:
        self.session_factory = session_factory
        self.context = context

    def _configure(self, session: Session) -> None:
        session.execute(
            text(
                "SELECT set_config('app.workspace_id', :workspace_id, true), "
                "set_config('app.user_id', :user_id, true)"
            ),
            {"workspace_id": self.context.workspace_id, "user_id": self.context.user_id},
        )

    @contextmanager
    def transaction(self) -> Iterator[None]:
        existing = _active_session.get()
        if existing is not None:
            yield
            return
        session = self.session_factory()
        token = _active_session.set(session)
        try:
            self._configure(session)
            yield
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            _active_session.reset(token)
            session.close()

    @contextmanager
    def _session(self) -> Iterator[Session]:
        active = _active_session.get()
        if active is not None:
            yield active
            return
        session = self.session_factory()
        try:
            self._configure(session)
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    # --- AdminRepository protocol ---

    def list_all_workspaces(self) -> list[WorkspaceRecord]:
        with self._session() as session:
            rows = session.scalars(select(Workspace).order_by(Workspace.name))
            return [_workspace_record(row) for row in rows]

    def save_workspace(self, workspace: WorkspaceRecord) -> None:
        with self._session() as session:
            model = session.get(Workspace, workspace.id)
            if model is None:
                return
            model.name = workspace.name
            model.status = workspace.status
            model.timezone = workspace.timezone
            model.settings = workspace.settings
            model.branding = workspace.branding

    def create_audit_log(self, record: AuditLogRecord) -> None:
        with self._session() as session:
            session.add(
                AuditLog(
                    id=record.id,
                    workspace_id=record.workspace_id,
                    user_id=record.user_id,
                    action=record.action,
                    entity_type=record.entity_type,
                    entity_id=record.entity_id,
                    metadata_json=record.metadata,
                    created_at=record.created_at,
                )
            )

    def list_audit_logs(self, workspace_id: str | None = None) -> list[AuditLogRecord]:
        with self._session() as session:
            statement = select(AuditLog).order_by(AuditLog.created_at.desc())
            if workspace_id is not None:
                statement = statement.where(AuditLog.workspace_id == workspace_id)
            return [_audit_record(row) for row in session.scalars(statement)]

    def upsert_usage_metric(self, record: UsageMetricRecord) -> None:
        with self._session() as session:
            model = session.get(UsageMetric, record.id)
            if model is None:
                session.add(
                    UsageMetric(
                        id=record.id,
                        workspace_id=record.workspace_id,
                        metric_key=record.metric_key,
                        metric_value=record.metric_value,
                        period_start=record.period_start,
                        period_end=record.period_end,
                        recorded_at=record.recorded_at,
                    )
                )
                return
            model.metric_value = record.metric_value
            model.period_end = record.period_end
            model.recorded_at = record.recorded_at

    def list_usage_metrics(self, workspace_id: str) -> list[UsageMetricRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(UsageMetric)
                .where(UsageMetric.workspace_id == workspace_id)
                .order_by(UsageMetric.period_start)
            )
            return [_usage_record(row) for row in rows]
