from __future__ import annotations

from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.modules.entitlements.repository import EntitlementRepository
from app.modules.entitlements.schemas import EffectiveFeature, EntitlementsResponse


class EntitlementService:
    def __init__(self, repository: EntitlementRepository) -> None:
        self.repository = repository

    def effective(self, context: RequestContext) -> EntitlementsResponse:
        features: dict[str, EffectiveFeature] = {}
        for feature in self.repository.list_effective_features(context.workspace_id):
            if feature.kind == "boolean":
                value = EffectiveFeature(
                    enabled=bool(feature.value), value=feature.value, source=feature.source
                )
            elif feature.kind == "limit":
                value = EffectiveFeature(
                    limit=float(feature.value),
                    value=feature.value,
                    used=feature.used,
                    source=feature.source,
                )
            else:
                value = EffectiveFeature(value=feature.value, source=feature.source)
            features[feature.key] = value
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
