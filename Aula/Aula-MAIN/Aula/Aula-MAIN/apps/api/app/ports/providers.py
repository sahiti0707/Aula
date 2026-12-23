from __future__ import annotations

from datetime import datetime
from typing import Any, Protocol


class EmailProvider(Protocol):
    def send(self, *, to: str, template: str, data: dict[str, Any]) -> str: ...


class StoragePort(Protocol):
    def presign_upload(
        self, *, key: str, content_type: str, size_bytes: int, expires_at: datetime
    ) -> dict[str, Any]: ...

    def presign_download(self, *, key: str, expires_at: datetime) -> str: ...


class LLMProvider(Protocol):
    def generate_structured(
        self, *, capability: str, prompt: str, schema: dict[str, Any]
    ) -> dict[str, Any]: ...


class PaymentGateway(Protocol):
    """Local demo gateway boundary; all methods are side-effect-free stubs."""

    def sign(self, raw_body: bytes) -> str: ...

    def verify_webhook(self, *, headers: dict[str, str], body: bytes) -> dict[str, Any]: ...

    def create_order(
        self, *, order_id: str, amount_minor: int, currency: str, receipt: str
    ) -> dict[str, Any]: ...

    def refund(self, *, payment_id: str, amount_minor: int) -> dict[str, Any]: ...

    def create_subscription(
        self,
        *,
        workspace_id: str,
        plan_code: str,
        interval: str,
        amount_minor: int,
        currency: str,
    ) -> dict[str, Any]: ...

    def cancel_subscription(self, *, subscription_id: str) -> dict[str, Any]: ...
