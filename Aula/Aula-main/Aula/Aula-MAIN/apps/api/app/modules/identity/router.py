from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.kernel.dependencies import current_user, extract_session_token, get_container
from app.modules.identity.models import UserRecord
from app.modules.identity.schemas import DemoSessionRequest, DemoSessionResponse, MeResponse

router = APIRouter(tags=["identity"])


@router.post("/auth/demo-session", response_model=DemoSessionResponse)
def demo_session(
    request: Request,
    response: Response,
    payload: DemoSessionRequest | None = None,
    container=Depends(get_container),
) -> DemoSessionResponse:
    """Issue an impersonation session for a seeded demo user (demo mode only)."""

    if not container.settings.demo_mode:
        from app.kernel.errors import APIError

        raise APIError(404, "not_found", "Endpoint not found.")
    raw_token, session = container.identity.issue_demo_session(payload.user_id if payload else None)
    container.identity.set_cookie(response, raw_token, session.expires_at)
    return session


@router.get("/me", response_model=MeResponse)
def me(
    user: Annotated[UserRecord, Depends(current_user)],
    container=Depends(get_container),
) -> MeResponse:
    return MeResponse(user=container.identity.user_public(user))


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, container=Depends(get_container)) -> None:
    container.identity.logout(extract_session_token(request))
    response.delete_cookie("lms_demo_session", path="/")
