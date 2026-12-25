from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import ForeignKey, ForeignKeyConstraint, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.kernel.database import Base, TimestampMixin


@dataclass(frozen=True, slots=True)
class PlanPriceRecord:
    code: str
    name: str
    audience: str
    description: str
    monthly_minor: int
    annual_minor: int
    currency: str
    features: tuple[str, ...]
    limits: dict[str, int | str]


@dataclass(frozen=True, slots=True)
class SubscriptionRecord:
    id: str
    workspace_id: str
    plan_code: str
    status: str
    current_period_end: datetime
    cancel_at_period_end: bool
    pending_plan_code: str | None
    interval: str
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class InvoiceRecord:
    id: str
    workspace_id: str
    number: str
    plan_code: str
    amount_minor: int
    currency: str
    status: str
    issued_at: datetime
    period: str


class PlanPrice(TimestampMixin, Base):
    __tablename__ = "plan_prices"
    __table_args__ = (
        UniqueConstraint("code", name="uq_plan_prices_code"),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    audience: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    monthly_minor: Mapped[int] = mapped_column(nullable=False, default=0)
    annual_minor: Mapped[int] = mapped_column(nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="usd")
    features: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    limits: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class Subscription(TimestampMixin, Base):
    __tablename__ = "subscriptions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("workspace_id", name="uq_subscriptions_workspace_id"),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    plan_code: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    current_period_end: Mapped[datetime]
    cancel_at_period_end: Mapped[bool] = mapped_column(nullable=False, default=False)
    pending_plan_code: Mapped[str | None]
    interval: Mapped[str] = mapped_column(String(20), nullable=False, default="monthly")
    updated_at: Mapped[datetime]


class Invoice(TimestampMixin, Base):
    __tablename__ = "invoices"
    __table_args__ = (
        ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    number: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    plan_code: Mapped[str] = mapped_column(String(50), nullable=False)
    amount_minor: Mapped[int] = mapped_column(nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="usd")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="unpaid")
    issued_at: Mapped[datetime]
    period: Mapped[str] = mapped_column(String(20), nullable=False)
