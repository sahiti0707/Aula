from __future__ import annotations

import json
from dataclasses import replace

from app.adapters.payments.mock_gateway import MockPaymentGateway
from app.kernel.clock import Clock
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.access import AccessService, AccessDecision
from app.modules.access.models import AccessGrantRecord, EnrollmentRecord
from app.modules.access.repository import AccessRepository
from app.modules.commerce.service import CheckoutService
from app.modules.payments.models import PaymentRecord, RefundRecord, WebhookEventRecord
from app.modules.payments.repository import PaymentRepository
from app.modules.payments.schemas import WebhookEvent, WebhookResult

CAPTURED_TYPES = {"payment.captured", "payment.succeeded"}
REFUNDED_TYPES = {"payment.refunded", "order.refunded"}


class PaymentService:
    def __init__(
        self,
        repository: PaymentRepository,
        access_repository: AccessRepository,
        access: AccessService,
        commerce: CheckoutService,
        gateway: MockPaymentGateway,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.access_repository = access_repository
        self.access = access
        self.commerce = commerce
        self.gateway = gateway
        self.clock = clock

    def webhook(self, headers: dict[str, str], body: bytes) -> WebhookResult:
        # The gateway verifies the raw payload before any JSON parsing or state change.
        payload = self.gateway.verify_webhook(headers=headers, body=body)
        try:
            event = WebhookEvent.model_validate(payload)
        except ValueError as exc:
            raise APIError(400, "invalid_webhook_event", "Malformed webhook event.", {}) from exc
        if self.repository.get_webhook_event(event.event_id) is not None:
            return WebhookResult(event_id=event.event_id, duplicate=True, status="duplicate")
        order = self.repository.get_order(event.order_id)
        if order is None:
            raise APIError(404, "not_found", "Webhook order not found.")
        payment = self.repository.get_payment(event.payment_id)
        if payment is None:
            payment = PaymentRecord(
                id=event.payment_id,
                order_id=order.id,
                gateway_order_id=event.payment_id,
                status="created",
                amount_minor=order.total_minor,
                currency=order.currency,
                created_at=self.clock.now(),
            )
        now = self.clock.now()
        with self.repository.transaction():
            self.repository.create_webhook_event(
                WebhookEventRecord(
                    event_id=event.event_id,
                    event_type=event.type,
                    payment_id=event.payment_id,
                    order_id=event.order_id,
                    status=event.status,
                    received_at=now,
                )
            )
            if event.type in CAPTURED_TYPES and event.status in {"captured", "succeeded", "paid"}:
                self.repository.save_payment(replace(payment, status="captured", captured_at=now))
                self.repository.save_order(replace(order, status="paid", payment_id=event.payment_id))
                self._grant_purchase_access(order.workspace_id, order.course_id, order.user_id, now)
            elif event.type in REFUNDED_TYPES:
                self.repository.save_payment(replace(payment, status="refunded"))
                self.repository.save_order(replace(order, status="refunded"))
                self.repository.create_refund(
                    RefundRecord(
                        id=new_id(),
                        payment_id=event.payment_id,
                        order_id=order.id,
                        amount_minor=order.total_minor,
                        currency=order.currency,
                        created_at=now,
                    )
                )
                self._revoke_purchase_grant(
                    order.workspace_id, order.course_id, order.user_id, now
                )
        return WebhookResult(event_id=event.event_id, status="processed")

    def _grant_purchase_access(
        self, workspace_id: str, course_id: str, user_id: str, now
    ) -> None:
        # Only AccessService decides entitlement semantics; payments never writes grants directly.
        decision = self.access.grant_purchase(
            AccessDecision(False, "webhook_purchase"),
            workspace_id=workspace_id,
            course_id=course_id,
            user_id=user_id,
            now=now,
        )
        if not decision.allowed:
            raise APIError(403, "access_grant_denied", decision.reason)

    def _revoke_purchase_grant(
        self, workspace_id: str, course_id: str, user_id: str, now
    ) -> None:
        grant = self.access_repository.find_purchase_grant(
            workspace_id, course_id, user_id, now
        )
        if grant is not None:
            self.access.revoke_purchase_grant(grant, now)

    def demo_pay(self, order_id: str, user_id: str) -> tuple[dict, str]:
        order = self.repository.get_order(order_id)
        if order is None or order.user_id != user_id:
            raise APIError(404, "not_found", "Order not found.")
        if order.status != "pending":
            raise APIError(409, "conflict", "The order has already been finalized.")
        event = {
            "eventId": new_id(),
            "type": "payment.captured",
            "paymentId": f"pay_{new_id()}",
            "orderId": order.id,
            "status": "captured",
        }
        raw = json.dumps(event, separators=(",", ":")).encode()
        signature = self.gateway.sign(raw)
        result = self.webhook({"X-Webhook-Signature": signature}, raw)
        return self.commerce.status(user_id, order.id).public(), result.event_id

    def refund(self, order_id: str, user_id: str) -> dict:
        """Process a refund for an order."""
        from datetime import datetime
        from dataclasses import replace
        from app.modules.commerce.models import OrderRecord
        from app.modules.payments.models import RefundRecord, PaymentRecord
        
        # Get the order and payment
        order = self.repository.get_order(order_id)
        if not order:
            raise APIError(404, "not_found", f"Order {order_id} not found.")
        
        # Verify user has access to this workspace
        if order.workspace_id != user_id:
            raise APIError(403, "permission_denied", "You cannot refund this order.")
        
        # Get the payment record
        payment = self.repository.get_payment(order.payment_id) if order.payment_id else None
        
        # Process the refund
        # Update payment status
        if payment:
            self.repository.save_payment(replace(payment, status="refunded"))
        
        # Update order status
        self.repository.save_order(replace(order, status="refunded"))
        now = self.clock.now()
        
        # Create refund record
        refund_record = RefundRecord(
            id=new_id(),
            payment_id=order.payment_id,
            order_id=order.id,
            amount_minor=order.total_minor,
            currency=order.currency,
            created_at=now,
        )
        self.repository.create_refund(refund_record)
        
        return {
            "id": refund_record.id,
            "payment_id": order.payment_id,
            "order_id": order.id,
            "amount": order.total_minor,
            "currency": order.currency,
            "status": "refunded",
            "created_at": now.isoformat(),
        }
        
        # Create refund record
        refund_record = RefundRecord(
            id=new_id(),
            payment_id=order.payment_id,
            order_id=order.id,
            amount_minor=order.total_minor,
            currency=order.currency,
            created_at=now,
        )
        self.repository.create_refund(refund_record)
        
        return {
            "id": refund_record.id,
            "payment_id": order.payment_id,
            "order_id": order.id,
            "amount": order.total_minor,
            "currency": order.currency,
            "status": "refunded",
            "created_at": now.isoformat(),
        }
