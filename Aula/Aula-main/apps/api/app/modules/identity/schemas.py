from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserPublic(BaseModel):
    id: str
    email: str
    full_name: str
    locale: str
    timezone: str


class DemoSessionRequest(BaseModel):
    user_id: str | None = Field(
        default=None,
        description="A user id returned by demo/bootstrap. Defaults to the demo student.",
    )


class DemoSessionResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"token_type": "bearer"}]})

    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: UserPublic


class MeResponse(BaseModel):
    user: UserPublic


class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str
    locale: str = "en"
    timezone: str = "Asia/Kolkata"


class LoginRequest(BaseModel):
    email: str
    password: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class MessageResponse(BaseModel):
    message: str


class RegisterResponse(UserPublic):
    """Created user (both flat and nested under ``user`` for client convenience)."""

    user: UserPublic
    message: str = "Account created. Check your email to verify your address."


class VerifyEmailResponse(UserPublic):
    user: UserPublic
    message: str = "Email verified."


class OAuthStartResponse(BaseModel):
    authorization_url: str
    state: str
