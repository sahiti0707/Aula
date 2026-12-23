from __future__ import annotations

from dataclasses import dataclass
from dataclasses import replace
from datetime import datetime

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.access.models import AccessGrantRecord, EnrollmentRecord
from app.modules.access.repository import AccessRepository
from app.modules.access.schemas import AccessDecisionPublic


@dataclass(frozen=True, slots=True)
class AccessDecision:
    allowed: bool
    reason: str
    source: str | None = None
    expires_at: datetime | None = None


class AccessService:
    """The only learner-content access decision used by course and assessment services."""

    def __init__(self, repository: AccessRepository, clock: Clock) -> None:
        self.repository = repository
        self.clock = clock

    def decide(self, context: RequestContext, course_id: str) -> AccessDecision:
        if context.is_staff:
            return AccessDecision(True, "staff_access", "staff")
        grant = self.repository.find_access_grant(
            context.workspace_id, course_id, context.user_id, self.clock.now()
        )
        if grant is None:
            return AccessDecision(False, "no_active_access_grant")
        return AccessDecision(
            True,
            "active_access_grant",
            grant.source_type,
            grant.expires_at,
        )

    def require(self, context: RequestContext, course_id: str) -> AccessDecision:
        decision = self.decide(context, course_id)
        if not decision.allowed:
            raise APIError(
                403,
                "course_access_denied",
                "You do not have access to this course.",
                {"reason": decision.reason},
            )
        return decision

    @staticmethod
    def public(decision: AccessDecision) -> AccessDecisionPublic:
        return AccessDecisionPublic(
            allowed=decision.allowed,
            reason=decision.reason,
            source=decision.source,
            expires_at=decision.expires_at,
        )

    def grant_purchase(
        self,
        decision: AccessDecision,
        *,
        workspace_id: str,
        course_id: str,
        user_id: str,
        now: datetime,
    ) -> AccessDecision:
        """Idempotently grant purchase access after a captured payment."""
        existing = self.repository.find_purchase_grant(
            workspace_id, course_id, user_id, now
        )
        if (
            existing is not None
            and existing.status == "active"
            and (existing.expires_at is None or existing.expires_at > now)
        ):
            return AccessDecision(True, "purchase_grant_exists", "purchase", existing.expires_at)

        enrollment = self.repository.get_enrollment(workspace_id, course_id, user_id)
        if enrollment is None:
            enrollment = EnrollmentRecord(
                id=new_id(),
                workspace_id=workspace_id,
                course_id=course_id,
                user_id=user_id,
                status="active",
                enrolled_at=now,
            )
            self.repository.create_enrollment(enrollment)

        self.repository.create_access_grant(
            AccessGrantRecord(
                id=new_id(),
                workspace_id=workspace_id,
                course_id=course_id,
                user_id=user_id,
                enrollment_id=enrollment.id,
                source_type="purchase",
                status="active",
                starts_at=now,
                expires_at=None,
            )
        )
        return AccessDecision(True, "purchase_access_granted", "purchase", None)

    def revoke_purchase_grant(self, grant: AccessGrantRecord, now: datetime) -> None:
        """Revoke a purchase grant (e.g. after a refund). Idempotent."""
        if grant.status == "active":
            self.repository.save_access_grant(replace(grant, status="revoked"))
