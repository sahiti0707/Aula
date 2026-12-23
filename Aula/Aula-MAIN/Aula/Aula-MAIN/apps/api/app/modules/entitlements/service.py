from __future__ import annotations

from typing import Any

from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.modules.entitlements.repository import EntitlementRepository
from app.modules.entitlements.schemas import EffectiveFeature, EntitlementsResponse


class EntitlementService:
    def __init__(self, repository: EntitlementRepository) -> None:
        self.repository = repository

    def _active_plan_limits(self, workspace_id: str) -> dict[str, Any]:
        """R2 plan entitlements; demo repositories expose these shared records."""
        get_subscription = getattr(self.repository, "get_subscription", None)
        get_plan_price = getattr(self.repository, "get_plan_price", None)
        if get_subscription is None or get_plan_price is None:
            return {}
        subscription = get_subscription(workspace_id)
        if subscription is None:
            return {}
        plan = get_plan_price(subscription.plan_code)
        return dict(plan.limits) if plan is not None else {}

    @staticmethod
    def _boolean(value: Any) -> bool:
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)

    def effective(self, context: RequestContext) -> EntitlementsResponse:
        features: dict[str, EffectiveFeature] = {}
        plan_limits = self._active_plan_limits(context.workspace_id)
        for feature in self.repository.list_effective_features(context.workspace_id):
            value = plan_limits.get(feature.key, feature.value)
            if feature.kind == "boolean":
                effective = EffectiveFeature(
                    enabled=self._boolean(value), value=self._boolean(value), source="plan"
                )
            elif feature.kind == "limit":
                effective = EffectiveFeature(
                    limit=float(value), value=value, used=feature.used, source="plan"
                )
            else:
                effective = EffectiveFeature(value=value, source="plan")
            features[feature.key] = effective
        return EntitlementsResponse(features=features)

    def require_enabled(self, context: RequestContext, feature_key: str) -> None:
        feature = self.effective(context).features.get(feature_key)
        if feature is None or feature.enabled is not True:
            raise APIError(
                403,
                "feature_not_available",
                "This feature is not available on the workspace plan.",
                {"feature": feature_key},
            )

    def check_student_capacity(self, context: RequestContext, current_students: int) -> None:
        feature = self.effective(context).features.get("students.max")
        if feature and feature.limit is not None and current_students >= feature.limit:
            raise APIError(
                403,
                "quota_exceeded",
                "The workspace student limit has been reached.",
                {"feature": "students.max", "limit": feature.limit, "used": current_students},
            )
