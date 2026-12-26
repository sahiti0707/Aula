from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class PaymentRecord:
    id: str
    order_id: str
    gateway_order_id: str
    status: str
    amount_minor: int
    currency: str
    created_at: datetime
    captured_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class WebhookEventRecord:
    event_id: str
    event_type: str
    payment_id: str
    order_id: str
    status: str
    received_at: datetime


@dataclass(frozen=True, slots=True)
class RefundRecord:
    id: str
    payment_id: str
    order_id: str
    amount_minor: int
    currency: str
    created_at: datetime
