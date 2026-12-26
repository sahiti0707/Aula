from typing import Any

from pydantic import BaseModel


class EffectiveFeature(BaseModel):
    enabled: bool | None = None
    limit: float | None = None
    value: Any = None
    used: float | None = None
    source: str


class EntitlementsResponse(BaseModel):
    features: dict[str, EffectiveFeature]
