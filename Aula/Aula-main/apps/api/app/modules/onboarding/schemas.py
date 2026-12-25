from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class OnboardingStartResponse(BaseModel):
    workspace_id: str
    workspace_name: str
    workspace_slug: str
    completed_steps: list[str]
    next_step: str | None
    percent_complete: int


class OnboardingStatusResponse(BaseModel):
    workspace_id: str | None
    completed_steps: list[str]
    next_step: str | None
    percent_complete: int


class OnboardingCompleteStepRequest(BaseModel):
    step: str = Field(min_length=1)


class OnboardingCompleteStepResponse(BaseModel):
    workspace_id: str
    completed_steps: list[str]
    next_step: str | None
    percent_complete: int
    updated_at: datetime
