from typing import Annotated

from fastapi import APIRouter, Depends, Header

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context
from app.modules.commerce.schemas import CheckoutRequest, OrderPublic, OrderStatusPublic

router = APIRouter(tags=["commerce"])


@router.post("/public/checkout", response_model=OrderPublic)
def checkout(
    payload: CheckoutRequest,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> dict:
    return container.commerce.checkout(context.user_id, idempotency_key, payload).public()


@router.get("/public/orders/{order_id}", response_model=OrderStatusPublic)
def order_status(
    order_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> dict:
    return container.commerce.status(context.user_id, order_id).public()
