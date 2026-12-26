from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

from app.kernel.errors import APIError

WEBHOOK_SECRET = "aula-demo-webhook-secret"


class MockPaymentGateway:
    """In-process payment stub. No network calls and no provider credentials."""

    def __init__(self, secret: str = WEBHOOK_SECRET) -> None:
        self.secret = secret

    def sign(self, raw_body: bytes) -> str:
        return hmac.new(self.secret.encode(), raw_body, hashlib.sha256).hexdigest()

    def verify_webhook(self, *, headers: dict[str, str], body: bytes) -> dict[str, Any]:
        provided = headers.get("X-Webhook-Signature") or headers.get("x-webhook-signature")
        expected = self.sign(body)
        if not provided or not hmac.compare_digest(provided, expected):
            raise APIError(401, "invalid_webhook_signature", "Webhook signature is invalid.")
        try:
            payload = json.loads(body)
        except (ValueError, UnicodeDecodeError) as exc:
            raise APIError(400, "invalid_webhook_event", "Webhook body is not valid JSON.") from exc
        if not isinstance(payload, dict):
            raise APIError(400, "invalid_webhook_event", "Webhook body must be an object.")
        return payload

    def create_order(
        self,
        *,
        order_id: str,
        amount_minor: int,
        currency: str,
        receipt: str,
    ) -> dict[str, Any]:
        return {
            "id": f"order_{order_id.replace('-', '')}",
            "status": "created",
            "amount": amount_minor,
            "currency": currency,
            "receipt": receipt,
        }

    def refund(self, *, payment_id: str, amount_minor: int) -> dict[str, Any]:
        return {"id": f"refund_{payment_id}", "status": "refunded", "amount": amount_minor}

    def create_subscription(
        self,
        *,
        workspace_id: str,
        plan_code: str,
        interval: str,
        amount_minor: int,
        currency: str,
    ) -> dict[str, Any]:
        return {
            "id": f"sub_{workspace_id.replace('-', '')}_{plan_code}",
            "status": "active",
            "plan_code": plan_code,
            "interval": interval,
            "amount": amount_minor,
            "currency": currency,
        }

    def cancel_subscription(self, *, subscription_id: str) -> dict[str, Any]:
        return {"id": subscription_id, "status": "cancel_scheduled"}
