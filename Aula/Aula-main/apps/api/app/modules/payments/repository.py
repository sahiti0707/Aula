from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.commerce.models import OrderRecord
from app.modules.payments.models import PaymentRecord, RefundRecord, WebhookEventRecord


class PaymentRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def get_order(self, order_id: str) -> OrderRecord | None: ...

    def save_order(self, order: OrderRecord) -> None: ...

    def get_payment(self, payment_id: str) -> PaymentRecord | None: ...

    def save_payment(self, payment: PaymentRecord) -> None: ...

    def get_webhook_event(self, event_id: str) -> WebhookEventRecord | None: ...

    def create_webhook_event(self, event: WebhookEventRecord) -> None: ...

    def create_refund(self, refund: RefundRecord) -> None: ...
