from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class OrderRecord:
    id: str
    workspace_id: str
    course_id: str
    user_id: str
    status: str
    amount_minor: int
    tax_minor: int
    total_minor: int
    currency: str
    created_at: datetime
    idempotency_key: str
    payment_id: str | None = None


@dataclass(frozen=True, slots=True)
class OrderItemRecord:
    id: str
    order_id: str
    course_id: str
    amount_minor: int
    currency: str
