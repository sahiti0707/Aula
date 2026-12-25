from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.kernel.dependencies import current_user, get_container
from app.modules.identity.models import UserRecord

router = APIRouter(tags=["onboarding"])


@router.post("/start", status_code=status.HTTP_201_CREATED)
def start_onboarding(
    user: Annotated[UserRecord, Depends(current_user)],
    container=Depends(get_container),
):
    return container.onboarding.start(user)


@router.get("/status")
def onboarding_status(
    user: Annotated[UserRecord, Depends(current_user)],
    container=Depends(get_container),
):
    return container.onboarding.status(user)


@router.post("/complete-step")
def complete_onboarding_step(
    payload: dict,
    user: Annotated[UserRecord, Depends(current_user)],
    container=Depends(get_container),
):
    from app.modules.onboarding.schemas import OnboardingCompleteStepRequest

    return container.onboarding.complete_step(
        user, OnboardingCompleteStepRequest.model_validate(payload)
    )
