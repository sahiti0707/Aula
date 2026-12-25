from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context

router = APIRouter(tags=["teaching-assistants"])


@router.get("/teaching-assistants")
def list_teaching_assistants(
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
):
    return container.teaching_assistants.list_assignments(context)


@router.post("/teaching-assistants", status_code=status.HTTP_201_CREATED)
def assign_teaching_assistant(
    payload: dict,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
):
    from app.modules.teaching_assistants.schemas import TAAssignmentCreateRequest

    return container.teaching_assistants.assign(
        context, TAAssignmentCreateRequest.model_validate(payload)
    )


@router.delete("/teaching-assistants/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_teaching_assistant(
    user_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> None:
    container.teaching_assistants.remove(context, user_id)


@router.get("/teaching-assistants/{user_id}/permissions")
def get_teaching_assistant_permissions(
    user_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
):
    return container.teaching_assistants.get_permissions(context, user_id)
