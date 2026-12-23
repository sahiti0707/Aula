from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.kernel.database import Base


@dataclass(slots=True)
class AuditLogRecord:
    id: str
    workspace_id: str | None
    user_id: str
    action: str
    entity_type: str
    entity_id: str | None
    metadata: dict[str, Any]
    created_at: datetime


@dataclass(slots=True)
class UsageMetricRecord:
    id: str
    workspace_id: str
    metric_key: str
    metric_value: float
    period_start: datetime
    period_end: datetime
    recorded_at: datetime


class AuditLog(Base):
    """Append-only audit trail; workspace_id is null for platform-level events."""

    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(nullable=False)


class UsageMetric(Base):
    """Periodic usage snapshots: for reporting and quota warnings only.

    Hard quota enforcement uses live state at the time of the mutation.
    """

    __tablename__ = "usage_metrics"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id", "metric_key", "period_start", name="uq_usage_metric_period"
        ),
    )

    # Deterministic composite id ("workspace:metric:period") enables idempotent upserts.
    id: Mapped[str] = mapped_column(Text, primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    metric_key: Mapped[str] = mapped_column(String(80), nullable=False)
    metric_value: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    period_start: Mapped[datetime] = mapped_column(nullable=False)
    period_end: Mapped[datetime] = mapped_column(nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(nullable=False)
