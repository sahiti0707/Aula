from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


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
