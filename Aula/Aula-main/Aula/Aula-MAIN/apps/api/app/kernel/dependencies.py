from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Depends, Request

from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.modules.identity.models import UserRecord


def get_container(request: Request) -> Any:
    return request.app.state.container


def extract_session_token(request: Request) -> str | None:
    authorization = request.headers.get("Authorization", "")
    scheme, _, value = authorization.partition(" ")
    if scheme.lower() == "bearer" and value.strip():
        return value.strip()
    return request.cookies.get("lms_demo_session")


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
