from __future__ import annotations

from datetime import timedelta
from typing import Any

from app.adapters.payments.mock_gateway import MockPaymentGateway
from app.kernel.clock import Clock
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.billing.models import InvoiceRecord, SubscriptionRecord
from app.modules.billing.repository import BillingRepository
from app.modules.billing.schemas import InvoicePublic, PlanPublic, PlansResponse, SubscribeRequest, SubscriptionPublic
from app.modules.entitlements import EntitlementService

PLAN_ORDER = {"starter": 0, "growth": 1, "scale": 2}


class BillingService:
    def __init__(
        self,
        repository: BillingRepository,
        entitlements: EntitlementService,
        gateway: MockPaymentGateway,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.entitlements = entitlements
        self.gateway = gateway
        self.clock = clock

    def _plan_public(self, plan) -> PlanPublic:
        return PlanPublic(
            code=plan.code,
            name=plan.name,
            audience=plan.audience,
            description=plan.description,
            monthly_minor=plan.monthly_minor,
            annual_minor=plan.annual_minor,
            currency=plan.currency,
            features=list(plan.features),
            limits=dict(plan.limits),
        )

    def plans(self) -> PlansResponse:
        return PlansResponse(
            items=[self._plan_public(plan) for plan in self.repository.list_plan_prices()]
        )

    def _apply_due_changes(self, subscription: SubscriptionRecord) -> SubscriptionRecord:
        if (
            subscription.pending_plan_code is not None
            and subscription.current_period_end <= self.clock.now()
        ):
            subscription = replace(
                subscription,
                plan_code=subscription.pending_plan_code,
                pending_plan_code=None,
                updated_at=self.clock.now(),
            )
            self.repository.save_subscription(subscription)
        return subscription

    def _public(self, subscription: SubscriptionRecord) -> SubscriptionPublic:
        plan = self.repository.get_plan_price(subscription.plan_code)
        if plan is None:
            raise APIError(404, "not_found", "Subscription plan not found.")
        invoices = self.repository.list_invoices(subscription.workspace_id)
        return SubscriptionPublic(
            plan_code=subscription.plan_code,
            plan_name=plan.name,
            status=subscription.status,
            current_period_end=subscription.current_period_end,
            cancel_at_period_end=subscription.cancel_at_period_end,
            pending_plan_code=subscription.pending_plan_code,
            invoices=[
                InvoicePublic(
                    id=invoice.id,
                    number=invoice.number,
                    plan_code=invoice.plan_code,
                    amount_minor=invoice.amount_minor,
                    currency=invoice.currency,
                    status=invoice.status,
                    issued_at=invoice.issued_at,
                    period=invoice.period,
                )
                for invoice in invoices
            ],
        )

    def subscription(self, workspace_id: str) -> SubscriptionPublic:
        subscription = self.repository.get_subscription(workspace_id)
        if subscription is None:
            raise APIError(404, "not_found", "Subscription not found.")
        return self._public(self._apply_due_changes(subscription))

    def subscribe(
        self,
        workspace_id: str,
        user_id: str,
        key: str,
        payload: SubscribeRequest,
    ) -> SubscriptionPublic:
        replay = self.repository.find_subscription_by_idempotency(user_id, key)
        if replay is not None and replay.workspace_id == workspace_id:
            return self._public(replay)
        plan = self.repository.get_plan_price(payload.plan_code)
        if plan is None:
            raise APIError(404, "not_found", "Plan not found.")
        if payload.interval not in {"monthly", "annual"}:
            raise APIError(422, "validation_error", "Interval must be monthly or annual.")
        current = self._apply_due_changes(self.repository.get_subscription(workspace_id))
        if current is None:
            raise APIError(404, "not_found", "Subscription not found.")
        now = self.clock.now()
        amount = plan.monthly_minor if payload.interval == "monthly" else plan.annual_minor
        period = payload.interval
        is_upgrade = PLAN_ORDER[plan.code] > PLAN_ORDER[current.plan_code]
        effective_plan_code = plan.code if is_upgrade or plan.code == current.plan_code else current.plan_code
        pending_plan_code = None if is_upgrade or plan.code == current.plan_code else plan.code
        period_end = now + (timedelta(days=30) if payload.interval == "monthly" else timedelta(days=365))
        subscription = SubscriptionRecord(
            id=current.id,
            workspace_id=workspace_id,
            plan_code=effective_plan_code,
            status="active",
            current_period_end=period_end,
            cancel_at_period_end=False,
            pending_plan_code=pending_plan_code,
            interval=payload.interval,
            updated_at=now,
        )
        # Gateway call is local and produces a receipt; price always comes from plan_prices.
        self.gateway.create_subscription(
            workspace_id=workspace_id,
            plan_code=plan.code,
            interval=payload.interval,
            amount_minor=amount,
            currency=plan.currency,
        )
        invoice = InvoiceRecord(
            id=new_id(),
            workspace_id=workspace_id,
            number=f"INV-{now:%Y%m}-{new_id()[:8].upper()}",
            plan_code=plan.code,
            amount_minor=amount,
            currency=plan.currency,
            status="paid",
            issued_at=now,
            period=period,
        )
        with self.repository.transaction():
            self.repository.save_subscription(subscription)
            self.repository.create_invoice(invoice)
        return self._public(subscription)

    def entitlement_limits(self, workspace_id: str) -> dict[str, Any]:
        """Delegate limit resolution to the entitlements module, plan-aware."""
        subscription = self.repository.get_subscription(workspace_id)
        plan = (
            self.repository.get_plan_price(subscription.plan_code)
            if subscription is not None
            else None
        )
        limits: dict[str, Any] = {
            "courses.max": 25,
            "students.max": 500,
            "storage.gb": 20,
            "ai.quiz_generation": False,
        }
        if plan is not None:
            limits.update(plan.limits)
        return limits
