from __future__ import annotations

from dataclasses import asdict

from app.kernel.clock import Clock
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.identity.models import UserRecord
from app.modules.onboarding.models import SOLO_ONBOARDING_STEPS, OnboardingProgressRecord
from app.modules.onboarding.repository import OnboardingRepository
from app.modules.onboarding.schemas import (
    OnboardingCompleteStepRequest,
    OnboardingCompleteStepResponse,
    OnboardingStartResponse,
    OnboardingStatusResponse,
)


def _next_step(completed: list[str]) -> str | None:
    completed_set = set(completed)
    for step in SOLO_ONBOARDING_STEPS:
        if step not in completed_set:
            return step
    return None


def _percent(completed: list[str]) -> int:
    if not SOLO_ONBOARDING_STEPS:
        return 100
    done = len([s for s in SOLO_ONBOARDING_STEPS if s in set(completed)])
    return int((done / len(SOLO_ONBOARDING_STEPS)) * 100)


class OnboardingService:
    def __init__(self, repository: OnboardingRepository, clock: Clock) -> None:
        self.repository = repository
        self.clock = clock

    def _ensure_workspace(self, user: UserRecord) -> tuple[str, str, str]:
        """Return (workspace_id, name, slug) for the user's solo onboarding workspace.

        Uses repository helpers that operate on the in-memory demo adapter. For the
        real Postgres path, the container should wire a repository that can create
        a workspace; this service only depends on the onboarding repository protocol.
        """
        existing_id = self.repository.get_onboarding_workspace_id(user.id)
        # The demo repo exposes workspaces dict; prefer explicit lookup helpers.
        get_workspace = getattr(self.repository, "get_workspace", None)
        if existing_id and callable(get_workspace):
            ws = get_workspace(existing_id)
            if ws is not None:
                return ws.id, ws.name, ws.slug

        # Create via demo-repo convenience if available.
        create_solo = getattr(self.repository, "create_solo_workspace", None)
        if callable(create_solo):
            ws = create_solo(user)
            self.repository.set_onboarding_workspace_id(user.id, ws.id)
            return ws.id, ws.name, ws.slug

        # Fallback: cannot create workspace without workspace service wiring.
        raise APIError(
            501,
            "not_implemented",
            "Solo workspace creation is not wired for this repository.",
        )

    def start(self, user: UserRecord) -> OnboardingStartResponse:
        workspace_id, name, slug = self._ensure_workspace(user)
        progress = self.repository.get_onboarding_progress(user.id)
        now = self.clock.now()
        if progress is None:
            progress = OnboardingProgressRecord(
                user_id=user.id,
                workspace_id=workspace_id,
                completed_steps=["create_workspace"],
                updated_at=now,
            )
            with self.repository.transaction():
                self.repository.upsert_onboarding_progress(progress)
                self.repository.set_onboarding_workspace_id(user.id, workspace_id)
        else:
            # Ensure workspace is recorded
            if progress.workspace_id != workspace_id:
                progress.workspace_id = workspace_id
            if "create_workspace" not in progress.completed_steps:
                progress.completed_steps = list(progress.completed_steps) + ["create_workspace"]
                progress.updated_at = now
                with self.repository.transaction():
                    self.repository.upsert_onboarding_progress(progress)
        return OnboardingStartResponse(
            workspace_id=workspace_id,
            workspace_name=name,
            workspace_slug=slug,
            completed_steps=list(progress.completed_steps),
            next_step=_next_step(progress.completed_steps),
            percent_complete=_percent(progress.completed_steps),
        )

    def status(self, user: UserRecord) -> OnboardingStatusResponse:
        progress = self.repository.get_onboarding_progress(user.id)
        if progress is None:
            return OnboardingStatusResponse(
                workspace_id=self.repository.get_onboarding_workspace_id(user.id),
                completed_steps=[],
                next_step=SOLO_ONBOARDING_STEPS[0] if SOLO_ONBOARDING_STEPS else None,
                percent_complete=0,
            )
        return OnboardingStatusResponse(
            workspace_id=progress.workspace_id,
            completed_steps=list(progress.completed_steps),
            next_step=_next_step(progress.completed_steps),
            percent_complete=_percent(progress.completed_steps),
        )

    def complete_step(
        self, user: UserRecord, payload: OnboardingCompleteStepRequest
    ) -> OnboardingCompleteStepResponse:
        if payload.step not in SOLO_ONBOARDING_STEPS:
            raise APIError(
                422,
                "validation_error",
                f"Unknown onboarding step '{payload.step}'.",
            )
        progress = self.repository.get_onboarding_progress(user.id)
        if progress is None:
            # Auto-start if needed
            start = self.start(user)
            progress = self.repository.get_onboarding_progress(user.id)
            if progress is None:
                raise APIError(500, "internal_error", "Onboarding progress could not be initialized.")
        now = self.clock.now()
        if payload.step not in progress.completed_steps:
            progress.completed_steps = list(progress.completed_steps) + [payload.step]
        progress.updated_at = now
        with self.repository.transaction():
            self.repository.upsert_onboarding_progress(progress)
        return OnboardingCompleteStepResponse(
            workspace_id=progress.workspace_id,
            completed_steps=list(progress.completed_steps),
            next_step=_next_step(progress.completed_steps),
            percent_complete=_percent(progress.completed_steps),
            updated_at=now,
        )
