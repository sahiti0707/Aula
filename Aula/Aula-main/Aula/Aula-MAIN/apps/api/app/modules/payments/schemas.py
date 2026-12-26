from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class WebhookEvent(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    event_id: str
    type: str
    payment_id: str
    order_id: str
    status: str

    def public(self) -> dict:
        return self.model_dump(by_alias=True)


class WebhookResult(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    event_id: str
    duplicate: bool = False
    status: str = "processed"

    def public(self) -> dict:
        return self.model_dump(by_alias=True)


class DemoPayResult(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    order: dict
    event_id: str

    def public(self) -> dict:
        return self.model_dump()
