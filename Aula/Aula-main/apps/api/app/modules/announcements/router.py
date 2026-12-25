from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context

router = APIRouter(tags=["announcements"])


@router.get("/announcements")
def list_announcements(
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
    course_id: str | None = Query(default=None),
):
    return container.announcements.list_announcements(context, course_id=course_id)


@router.post("/announcements", status_code=status.HTTP_201_CREATED)
def create_announcement(
    payload: dict,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
):
    from app.modules.announcements.schemas import AnnouncementCreateRequest

    return container.announcements.create_announcement(
        context, AnnouncementCreateRequest.model_validate(payload)
    )


@router.get("/announcements/{announcement_id}")
def get_announcement(
    announcement_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
):
    return container.announcements.get_announcement(context, announcement_id)


@router.patch("/announcements/{announcement_id}")
def update_announcement(
    announcement_id: str,
    payload: dict,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
):
    from app.modules.announcements.schemas import AnnouncementUpdateRequest

    return container.announcements.update_announcement(
        context, announcement_id, AnnouncementUpdateRequest.model_validate(payload)
    )


@router.delete("/announcements/{announcement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_announcement(
    announcement_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> None:
    container.announcements.delete_announcement(context, announcement_id)
