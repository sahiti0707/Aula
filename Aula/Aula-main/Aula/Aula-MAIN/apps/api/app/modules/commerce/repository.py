from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.commerce.models import OrderItemRecord, OrderRecord


class CommerceRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def find_order_by_idempotency(self, user_id: str, key: str) -> OrderRecord | None: ...

    def get_order(self, order_id: str) -> OrderRecord | None: ...

    def create_order(
        self, order: OrderRecord, item: OrderItemRecord, payment_id: str
    ) -> None: ...

    def save_order(self, order: OrderRecord) -> None: ...
