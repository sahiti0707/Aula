from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class MFASetupResponse(BaseModel):
    secret: str
    otpauth_uri: str
    qr_svg: str


class MFAVerifyRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6)


class MFAEnableResponse(BaseModel):
    enabled: bool
    recovery_codes: list[str]


class MFAChallengeResponse(BaseModel):
    challenge_token: str
    expires_at: datetime


class MFAValidateRequest(BaseModel):
    challenge_token: str = Field(min_length=1)
    code: str | None = Field(default=None, min_length=6, max_length=6)
    recovery_code: str | None = None


class MFAStatusResponse(BaseModel):
    enabled: bool
