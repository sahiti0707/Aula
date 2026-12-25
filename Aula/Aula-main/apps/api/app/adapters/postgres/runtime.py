"""Request-scoped PostgreSQL wiring with transaction-local tenant RLS.

When ``LMS_DEMO_MODE=false`` the API uses this runtime instead of the process-local
in-memory repository. Every PostgreSQL adapter sets ``app.workspace_id`` and
``app.user_id`` at transaction start, and the database enforces RLS policies on
all tenant tables using a non-BYPASSRLS role.

Modules that have no SQLAlchemy model / migration table (the R2 demo commerce,
payments, billing, catalog, certificates and AI assistant surfaces) still resolve
through an in-memory fallback adapter so the application remains runnable while
those tables are being introduced.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.adapters import postgres as pg_adapters
from app.adapters.demo.repository import InMemoryDemoRepository
from app.kernel.clock import Clock, SystemClock
from app.kernel.context import RequestContext
from app.kernel.database import build_engine, build_session_factory
from app.kernel.settings import Settings

ADAPTER_CLASSES = tuple(
    getattr(pg_adapters, name)
    for name in pg_adapters.__all__
    if name.endswith("Repository")
)


class PostgresCompositeRepository:
    """Delegates to tenant-scoped SQL repositories, with an in-memory fallback.

    RLS-protected tenant data lives in PostgreSQL. Calls to methods that do not
    yet have a SQL adapter are delegated to a per-process fallback repository.
    """

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        context: RequestContext,
        clock: Clock | None = None,
        fallback: InMemoryDemoRepository | None = None,
    ) -> None:
        self.session_factory = session_factory
        self.context = context
        self.fallback = fallback or InMemoryDemoRepository(clock or SystemClock())
        self._adapters: list[Any] = [
            cls(session_factory, context) for cls in ADAPTER_CLASSES
        ]
        self._method_map: dict[str, Any] = {}
        for adapter in self._adapters:
            for name in dir(adapter):
                if name.startswith("_"):
                    continue
                attr = getattr(adapter, name)
                if callable(attr) and name not in self._method_map:
                    self._method_map[name] = attr
        # transaction() must use the RLS-aware session helper.
        self._method_map["transaction"] = self.transaction

    @contextmanager
    def transaction(self) -> Iterator[None]:
        from app.kernel.database import tenant_session

        with tenant_session(self.session_factory, self.context):
            yield

    def __getattr__(self, name: str) -> Any:
        method = self._method_map.get(name)
        if method is not None:
            return method
        return getattr(self.fallback, name)

    @property
    def postgres_backed_methods(self) -> frozenset[str]:
        return frozenset(self._method_map)


class PostgresRuntime:
    """Owns the SQLAlchemy engine and builds request-scoped repositories."""

    def __init__(self, settings: Settings, clock: Clock | None = None) -> None:
        self.settings = settings
        self.clock = clock or SystemClock()
        self.engine = build_engine(settings.database_url)
        self.session_factory = build_session_factory(self.engine)
        self.fallback = InMemoryDemoRepository(self.clock)

    def repository_for(self, context: RequestContext) -> PostgresCompositeRepository:
        return PostgresCompositeRepository(
            self.session_factory, context, self.clock, self.fallback
        )

    def bootstrap_context(self) -> RequestContext:
        """Unauthenticated context for login/registration (no tenant settings)."""
        return RequestContext(
            user_id="00000000-0000-0000-0000-000000000000",
            workspace_id="00000000-0000-0000-0000-000000000000",
            membership_id="00000000-0000-0000-0000-000000000000",
            role="anonymous",
            permissions=frozenset(),
        )

    def dispose(self) -> None:
        self.engine.dispose()
