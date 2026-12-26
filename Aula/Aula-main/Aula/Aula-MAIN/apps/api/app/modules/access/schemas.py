from datetime import datetime

from pydantic import BaseModel


class AccessDecisionPublic(BaseModel):
    allowed: bool
    reason: str
    source: str | None = None
    expires_at: datetime | None = None
