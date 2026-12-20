from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, Response

from app.kernel.dependencies import extract_session_token, get_container
from app.kernel.errors import APIError
from app.modules.demo.schemas import DemoBootstrapResponse

router = APIRouter(tags=["demo"])


def _bootstrap(
    request: Request,
    response: Response,
    user_id: str | None,
    container,
) -> DemoBootstrapResponse:
    if not container.settings.demo_mode:
        raise APIError(404, "not_found", "Endpoint not found.")
    token, state = container.demo.bootstrap(extract_session_token(request), user_id=user_id)
    container.identity.set_cookie(response, token, state.session.expires_at)
    return state


@router.get("/demo/bootstrap", response_model=DemoBootstrapResponse)
def get_bootstrap(
    request: Request,
    response: Response,
    user_id: str | None = Query(default=None),
    container=Depends(get_container),
) -> DemoBootstrapResponse:
    """Convenient read-style alias for frontend bootstrapping; also issues a session."""

    return _bootstrap(request, response, user_id, container)


@router.post("/demo/bootstrap", response_model=DemoBootstrapResponse)
def post_bootstrap(
    request: Request,
    response: Response,
    user_id: str | None = Query(default=None),
    container=Depends(get_container),
) -> DemoBootstrapResponse:
    return _bootstrap(request, response, user_id, container)


@router.post("/demo/reset", response_model=DemoBootstrapResponse)
def reset(
    response: Response,
    user_id: str | None = Query(default=None),
    container=Depends(get_container),
) -> DemoBootstrapResponse:
    if not container.settings.demo_mode:
        raise APIError(404, "not_found", "Endpoint not found.")
    token, state = container.demo.reset(user_id)
    container.identity.set_cookie(response, token, state.session.expires_at)
    return state
