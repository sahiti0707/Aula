from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context
from app.modules.completion.schemas import (
    CompletionRulePublic,
    CompletionRuleUpsert,
    CompletionStatusPublic,
)

router = APIRouter(tags=["completion"])


@router.get(
    "/courses/{course_id}/completion-rule",
    response_model=CompletionRulePublic | None,
)
def get_completion_rule(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> CompletionRulePublic | None:
    return container.completion.get_rule(context, course_id)


@router.post(
    "/courses/{course_id}/completion-rule",
    response_model=CompletionRulePublic,
)
def configure_completion_rule(
    course_id: str,
    payload: CompletionRuleUpsert,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> CompletionRulePublic:
    return container.completion.configure(context, course_id, payload)


@router.get(
    "/courses/{course_id}/completion-status",
    response_model=CompletionStatusPublic,
)
def completion_status(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> CompletionStatusPublic:
    return container.completion.status(context, course_id)
