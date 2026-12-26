from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.kernel.dependencies import current_user, get_container
from app.modules.identity.models import UserRecord
from app.modules.mfa.schemas import (
    MFAChallengeResponse,
    MFAEnableResponse,
    MFASetupResponse,
    MFAStatusResponse,
    MFAValidateRequest,
    MFAVerifyRequest,
)
from app.modules.identity.schemas import DemoSessionResponse

router = APIRouter(tags=["mfa"])


@router.post("/auth/mfa/setup", response_model=MFASetupResponse)
def mfa_setup(
    user: Annotated[UserRecord, Depends(current_user)],
    container=Depends(get_container),
) -> MFASetupResponse:
    return container.mfa.setup(user.id, user.email)


@router.post("/auth/mfa/verify", response_model=MFAEnableResponse)
def mfa_verify(
    payload: MFAVerifyRequest,
    user: Annotated[UserRecord, Depends(current_user)],
    container=Depends(get_container),
) -> MFAEnableResponse:
    return container.mfa.verify(user.id, payload)


@router.get("/auth/mfa/status", response_model=MFAStatusResponse)
def mfa_status(
    user: Annotated[UserRecord, Depends(current_user)],
    container=Depends(get_container),
) -> MFAStatusResponse:
    return container.mfa.status(user.id)


@router.post("/auth/mfa/challenge", response_model=MFAChallengeResponse)
def mfa_challenge(
    user: Annotated[UserRecord, Depends(current_user)],
    container=Depends(get_container),
) -> MFAChallengeResponse:
    return container.mfa.challenge(user.id)


@router.post("/auth/mfa/validate", response_model=DemoSessionResponse)
def mfa_validate(
    payload: MFAValidateRequest,
    response: Response,
    container=Depends(get_container),
) -> DemoSessionResponse:
    token, session = container.mfa.validate(payload)
    container.identity.set_cookie(response, token, session.expires_at)
    return session
