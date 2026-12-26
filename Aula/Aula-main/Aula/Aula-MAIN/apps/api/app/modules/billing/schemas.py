from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class CamelModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    def public(self) -> dict:
        return self.model_dump(by_alias=True)


class PlanPublic(CamelModel):
    code: str
    name: str
    audience: str
    description: str
    monthly_minor: int
    annual_minor: int
    currency: str
    features: list[str]
    limits: dict[str, Any]


class PlansResponse(BaseModel):
    items: list[PlanPublic]


class SubscribeRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    plan_code: str
    interval: str


class InvoicePublic(CamelModel):
    id: str
    number: str
    plan_code: str
    amount_minor: int
    currency: str
    status: str
    issued_at: datetime
    period: str


class SubscriptionPublic(CamelModel):
    plan_code: str
    plan_name: str
    status: str
    current_period_end: datetime
    cancel_at_period_end: bool
    pending_plan_code: str | None
    invoices: list[InvoicePublic]
