from typing import Annotated

from fastapi import APIRouter, Depends, Header

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context
from app.modules.billing.schemas import PlansResponse, SubscribeRequest, SubscriptionPublic

router = APIRouter(tags=["billing"])


@router.get("/public/plans", response_model=PlansResponse)
def plans(container=Depends(get_container)) -> PlansResponse:
    return container.billing.plans()


@router.get("/billing/subscription", response_model=SubscriptionPublic)
def subscription(
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> dict:
    return container.billing.subscription(context.workspace_id).public()


@router.post("/billing/subscribe", response_model=SubscriptionPublic)
def subscribe(
    payload: SubscribeRequest,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> dict:
    return container.billing.subscribe(
        context.workspace_id, context.user_id, idempotency_key, payload
    ).public()
