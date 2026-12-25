from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context

router = APIRouter(tags=["discussions"])


@router.get("/discussions")
def list_discussions(
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
    course_id: str | None = Query(default=None),
):
    return container.discussions.list_threads(context, course_id=course_id)


@router.post("/discussions", status_code=status.HTTP_201_CREATED)
def create_discussion(
    payload: dict,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
):
    from app.modules.discussions.schemas import DiscussionThreadCreateRequest

    return container.discussions.create_thread(
        context, DiscussionThreadCreateRequest.model_validate(payload)
    )


@router.get("/discussions/{thread_id}")
def get_discussion(
    thread_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
):
    return container.discussions.get_thread(context, thread_id)


@router.post("/discussions/{thread_id}/posts", status_code=status.HTTP_201_CREATED)
def create_discussion_post(
    thread_id: str,
    payload: dict,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
):
    from app.modules.discussions.schemas import DiscussionPostCreateRequest

    return container.discussions.create_post(
        context, thread_id, DiscussionPostCreateRequest.model_validate(payload)
    )


@router.patch("/discussions/{thread_id}")
def update_discussion(
    thread_id: str,
    payload: dict,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
):
    from app.modules.discussions.schemas import DiscussionThreadUpdateRequest

    return container.discussions.update_thread(
        context, thread_id, DiscussionThreadUpdateRequest.model_validate(payload)
    )


@router.delete("/discussions/{thread_id}/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_discussion_post(
    thread_id: str,
    post_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> None:
    container.discussions.delete_post(context, thread_id, post_id)
