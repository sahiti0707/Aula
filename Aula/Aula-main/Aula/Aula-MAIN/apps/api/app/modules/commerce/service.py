from __future__ import annotations

from app.adapters.payments.mock_gateway import MockPaymentGateway
from app.kernel.clock import Clock
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.kernel.settings import Settings
from app.modules.access.repository import AccessRepository
from app.modules.catalog import CatalogService
from app.modules.commerce.models import OrderItemRecord, OrderRecord
from app.modules.commerce.repository import CommerceRepository
from app.modules.commerce.schemas import CheckoutRequest, OrderPublic, OrderStatusPublic


class CheckoutService:
    def __init__(
        self,
        repository: CommerceRepository,
        access_repository: AccessRepository,
        catalog: CatalogService,
        gateway: MockPaymentGateway,
        clock: Clock,
        settings: Settings,
    ) -> None:
        self.repository = repository
        self.access_repository = access_repository
        self.catalog = catalog
        self.gateway = gateway
        self.clock = clock
        self.settings = settings

    @staticmethod
    def public(order: OrderRecord) -> OrderPublic:
        return OrderPublic(
            id=order.id,
            course_id=order.course_id,
            workspace_id=order.workspace_id,
            status=order.status,
            amount_minor=order.amount_minor,
            tax_minor=order.tax_minor,
            total_minor=order.total_minor,
            currency=order.currency,
            created_at=order.created_at,
            checkout_url=f"/checkout/{order.course_id}?order={order.id}",
        )

    def checkout(
        self, user_id: str, key: str, payload: CheckoutRequest
    ) -> OrderPublic:
        replay = self.repository.find_order_by_idempotency(user_id, key)
        if replay is not None:
            return self.public(replay)

        detail = self.catalog.detail(payload.course_id)
        if not self.settings.demo_mode:
            raise APIError(404, "not_found", "Checkout is available in demo mode only.")
        now = self.clock.now()
        order = OrderRecord(
            id=new_id(),
            workspace_id=detail.workspace_id,
            course_id=payload.course_id,
            user_id=user_id,
            status="pending",
            amount_minor=detail.price_minor,
            tax_minor=0,
            total_minor=detail.price_minor,
            currency=detail.currency,
            created_at=now,
            idempotency_key=key,
        )
        item = OrderItemRecord(
            id=new_id(),
            order_id=order.id,
            course_id=order.course_id,
            amount_minor=order.amount_minor,
            currency=order.currency,
        )
        attempt = self.gateway.create_order(
            order_id=order.id,
            amount_minor=order.amount_minor,
            currency=order.currency,
            receipt=f"demo_{order.id[:8]}",
        )
        with self.repository.transaction():
            self.repository.create_order(order, item, attempt["id"])
        return self.public(order)

    def status(self, user_id: str, order_id: str) -> OrderStatusPublic:
        order = self.repository.get_order(order_id)
        if order is None or order.user_id != user_id:
            raise APIError(404, "not_found", "Order not found.")
        grant = self.access_repository.find_access_grant(
            order.workspace_id, order.course_id, order.user_id, self.clock.now()
        )
        return OrderStatusPublic(
            **self.public(order).model_dump(),
            access_granted=grant is not None,
        )
