from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context
from app.modules.payments.schemas import WebhookResult

router = APIRouter(tags=["payments"])


@router.post("/public/payments/webhook", response_model=WebhookResult)
async def webhook(
    request: Request,
    signature: Annotated[str, Header(alias="X-Webhook-Signature")],
    container=Depends(get_container),
) -> dict:
    raw = await request.body()
    return container.payments.webhook({"X-Webhook-Signature": signature}, raw).public()


@router.post("/public/orders/{order_id}/demo-pay", response_model=dict)
def demo_pay(
    order_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> dict:
    order, event_id = container.payments.demo_pay(order_id, context.user_id)
    return {"order": order, "eventId": event_id}

@router.post("/public/orders/{order_id}/refund", response_model=dict)
def process_refund(
    order_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> dict:
    result = container.payments.refund(order_id, context.user_id)
    return result
