from typing import Annotated

from fastapi import APIRouter, Depends

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context
from app.modules.entitlements.schemas import EntitlementsResponse

router = APIRouter(tags=["entitlements"])


@router.get("/entitlements/me", response_model=EntitlementsResponse)
def my_entitlements(
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> EntitlementsResponse:
    return container.entitlements.effective(context)
