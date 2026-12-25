from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Depends, Request

from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.modules.identity.models import UserRecord


def extract_session_token(request: Request) -> str | None:
    authorization = request.headers.get("Authorization", "")
    scheme, _, value = authorization.partition(" ")
    if scheme.lower() == "bearer" and value.strip():
        return value.strip()
    return request.cookies.get("lms_demo_session")


def get_container(request: Request) -> Any:
    """Return the demo singleton container or a request-scoped PostgreSQL container."""

    app = request.app
    if getattr(app.state, "postgres_runtime", None) is None:
        return app.state.container
    cached = getattr(request.state, "container", None)
    if cached is not None:
        return cached

    from app.adapters.postgres.runtime import PostgresRuntime
    from app.container import build_container
    from app.modules.entitlements.service import EntitlementService
    from app.modules.identity.service import IdentityService
    from app.modules.workspaces.service import WorkspaceService

    runtime: PostgresRuntime = app.state.postgres_runtime
    settings = app.state.settings
    clock = app.state.clock
    bootstrap = runtime.repository_for(runtime.bootstrap_context())
    identity_bootstrap = IdentityService(
        bootstrap, clock, default_demo_user_id="", cookie_secure=settings.demo_cookie_secure
    )
    user = identity_bootstrap.authenticate(extract_session_token(request))

    workspace_id = request.path_params.get("workspace_id")
    if workspace_id:
        workspaces_bootstrap = WorkspaceService(bootstrap, clock, EntitlementService(bootstrap))
        context = workspaces_bootstrap.resolve_context(workspace_id, user.id)
    else:
        context = RequestContext(
            user_id=user.id,
            workspace_id=str(getattr(user, "primary_workspace_id", None) or "")
            or runtime.bootstrap_context().workspace_id,
            membership_id="00000000-0000-0000-0000-000000000000",
            role="member",
            permissions=frozenset(),
        )
    container = build_container(
        settings, clock, context=context, postgres_runtime=runtime
    )
    request.state.container = container
    return container


def current_user(request: Request) -> UserRecord:
    container = get_container(request)
    return container.identity.authenticate(extract_session_token(request))


def workspace_context(workspace_id: str, request: Request) -> RequestContext:
    container = get_container(request)
    user = container.identity.authenticate(extract_session_token(request))
    return container.workspaces.resolve_context(workspace_id, user.id)


def platform_admin(user: Annotated[UserRecord, Depends(current_user)]) -> UserRecord:
    """System-level administrator, distinct from workspace owners."""

    if not user.is_platform_admin:
        raise APIError(403, "permission_denied", "Platform administrator access required.")
    return user


def require_permission(permission: str) -> Callable:
    def dependency(
        context: RequestContext = Depends(workspace_context),
    ) -> RequestContext:
        if not context.can(permission):
            raise APIError(403, "permission_denied", "You do not have the required permission.")
        return context

    return dependency
