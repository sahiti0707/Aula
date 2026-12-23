from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CamelModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    def public(self) -> dict:
        return self.model_dump(by_alias=True)


class CheckoutRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    course_id: str


class OrderPublic(CamelModel):
    id: str
    course_id: str
    workspace_id: str
    status: str
    amount_minor: int
    tax_minor: int
    total_minor: int
    currency: str
    created_at: datetime
    checkout_url: str


class OrderStatusPublic(OrderPublic):
    access_granted: bool
