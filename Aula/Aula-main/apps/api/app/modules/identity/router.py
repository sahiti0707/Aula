from __future__ import annotations

import secrets
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, Response, status

from app.adapters.demo.auth_extension import ensure_auth_extension
from app.adapters.email import SMTPEmailProvider
from app.kernel.dependencies import current_user, extract_session_token, get_container
from app.kernel.errors import APIError
from app.modules.identity.models import UserRecord
from app.modules.identity.schemas import (
    DemoSessionRequest,
    DemoSessionResponse,
    ForgotPasswordRequest,
    LoginRequest,
    MeResponse,
    MessageResponse,
    OAuthStartResponse,
    RegisterRequest,
    RegisterResponse,
    ResetPasswordRequest,
    UserPublic,
    VerifyEmailResponse,
)

router = APIRouter(tags=["identity"])


def _auth_service(container: Any):
    """Ensure the demo repository and identity service support real auth."""

    ensure_auth_extension(container.repository)
    identity = container.identity
    if not getattr(identity, "_settings_provided", False):
        identity.settings = container.settings
    if not getattr(identity, "_email_provider_provided", False):
        identity.email_provider = getattr(container, "email_provider", None) or SMTPEmailProvider(
            settings=container.settings, repository=container.repository
        )
    return identity


def _user_response(user: UserRecord) -> UserPublic:
    return UserPublic(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        locale=user.locale,
        timezone=user.timezone,
    )


@router.post("/auth/demo-session", response_model=DemoSessionResponse)
def demo_session(
    request: Request,
    response: Response,
    payload: DemoSessionRequest | None = None,
    container=Depends(get_container),
) -> DemoSessionResponse:
    """Issue an impersonation session for a seeded demo user (demo mode only)."""

    if not container.settings.demo_mode:
        raise APIError(404, "not_found", "Endpoint not found.")
    raw_token, session = container.identity.issue_demo_session(payload.user_id if payload else None)
    container.identity.set_cookie(response, raw_token, session.expires_at)
    return session


@router.post("/auth/register", status_code=status.HTTP_201_CREATED, response_model=RegisterResponse)
def register(
    payload: RegisterRequest,
    container=Depends(get_container),
) -> RegisterResponse:
    user = _auth_service(container).register(
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        locale=payload.locale,
        timezone=payload.timezone,
    )
    public = _user_response(user)
    return RegisterResponse(
        **public.model_dump(),
        user=public,
        message="Account created. Check your email to verify your address.",
    )


@router.post("/auth/login", response_model=DemoSessionResponse)
def login(
    payload: LoginRequest,
    response: Response,
    container=Depends(get_container),
) -> DemoSessionResponse:
    return _auth_service(container).login(
        email=payload.email, password=payload.password, response=response
    )


@router.post("/auth/verify-email", response_model=VerifyEmailResponse)
def verify_email(
    token: str,
    container=Depends(get_container),
) -> VerifyEmailResponse:
    user = _auth_service(container).verify_email(token)
    public = _user_response(user)
    return VerifyEmailResponse(**public.model_dump(), user=public, message="Email verified.")


@router.post("/auth/forgot-password", response_model=MessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    container=Depends(get_container),
) -> MessageResponse:
    _auth_service(container).forgot_password(payload.email)
    return MessageResponse(message="If the account exists, a reset link has been sent.")


@router.post("/auth/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    container=Depends(get_container),
) -> MessageResponse:
    _auth_service(container).reset_password(token=payload.token, new_password=payload.new_password)
    return MessageResponse(message="Password updated.")


@router.get("/auth/oauth/{provider}/start", response_model=OAuthStartResponse)
def oauth_start(
    provider: str,
    container=Depends(get_container),
) -> OAuthStartResponse:
    state = secrets.token_urlsafe(32)
    authorization_url = _auth_service(container).oauth_authorization_url(provider, state)
    return OAuthStartResponse(authorization_url=authorization_url, state=state)


@router.get("/auth/oauth/{provider}/callback", response_model=DemoSessionResponse)
def oauth_callback(
    provider: str,
    code: str,
    state: str,
    response: Response,
    container=Depends(get_container),
) -> DemoSessionResponse:
    return _auth_service(container).oauth_callback(provider, code, state, response)


@router.get("/me", response_model=MeResponse)
def me(
    user: Annotated[UserRecord, Depends(current_user)],
    container=Depends(get_container),
) -> MeResponse:
    return MeResponse(user=container.identity.user_public(user))


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, container=Depends(get_container)) -> None:
    container.identity.logout(extract_session_token(request))
    response.delete_cookie("lms_demo_session", path="/")
