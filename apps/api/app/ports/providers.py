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
    def verify_webhook(self, *, headers: dict[str, str], body: bytes) -> dict[str, Any]: ...
