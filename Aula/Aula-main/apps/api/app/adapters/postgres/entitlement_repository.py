"""PostgreSQL implementation of the EntitlementRepository contract.

Resolves a workspace's effective features from its active subscription:
workspace_subscriptions -> plans -> plan_entitlements -> features, with `used`
values taken from usage_counters. Every query filters by workspace_id and RLS
is configured per transaction.

No live PostgreSQL server is available here, so this is code-complete but not
integration-verified. The demo adapter's list_effective_features is hardcoded,
so the SQL mapping above is the documented interpretation of FeatureRecord.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from app.kernel.context import RequestContext
from app.modules.entitlements.models import (
    Feature,
    FeatureRecord,
    PlanEntitlement,
    UsageCounter,
    WorkspaceSubscription,
)

_active_session: ContextVar[Session | None] = ContextVar("entitlement_session", default=None)


class PostgreSQLEntitlementRepository:
    def __init__(
        self, session_factory: sessionmaker[Session], context: RequestContext
    ) -> None:
        self.session_factory = session_factory
        self.context = context

    def _configure(self, session: Session) -> None:
        session.execute(
            text(
                "SELECT set_config('app.workspace_id', :workspace_id, true), "
                "set_config('app.user_id', :user_id, true)"
            ),
            {
                "workspace_id": self.context.workspace_id,
                "user_id": self.context.user_id,
            },
        )

    @contextmanager
    def transaction(self) -> Iterator[None]:
        existing = _active_session.get()
        if existing is not None:
            yield  # Join the outer unit of work.
            return
        session = self.session_factory()
        token = _active_session.set(session)
        try:
            self._configure(session)
            yield
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            _active_session.reset(token)
            session.close()

    @contextmanager
    def _session(self) -> Iterator[Session]:
        active = _active_session.get()
        if active is not None:
            yield active
            return
        session = self.session_factory()
        try:
            self._configure(session)
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    # --- EntitlementRepository protocol ---

    def list_effective_features(self, workspace_id: str) -> list[FeatureRecord]:
        with self._session() as session:
            subscription = session.scalars(
                select(WorkspaceSubscription)
                .where(
                    WorkspaceSubscription.workspace_id == workspace_id,
                    WorkspaceSubscription.status == "active",
                )
                .order_by(WorkspaceSubscription.id)
            ).first()
            if subscription is None:
                return []

            rows = session.execute(
                select(Feature, PlanEntitlement.value)
                .join(PlanEntitlement, PlanEntitlement.feature_key == Feature.key)
                .where(
                    PlanEntitlement.plan_id == subscription.plan_id,
                    Feature.is_active.is_(True),
                )
                .order_by(Feature.key)
            ).all()

            usage = {
                counter.feature_key: float(counter.used)
                for counter in session.scalars(
                    select(UsageCounter).where(UsageCounter.workspace_id == workspace_id)
                )
            }

            return [
                FeatureRecord(
                    key=feature.key,
                    kind=feature.kind,
                    value=value,
                    source="plan",
                    used=usage.get(feature.key),
                )
                for feature, value in rows
            ]
