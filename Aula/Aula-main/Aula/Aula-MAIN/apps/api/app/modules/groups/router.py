from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, require_permission, workspace_context
from app.modules.groups.schemas import (
    ClassroomCreateRequest,
    ClassroomListResponse,
    ClassroomMembershipBulkRequest,
    ClassroomMembershipPublic,
    ClassroomMembershipRequest,
    ClassroomMemberListResponse,
    ClassroomPublic,
    ClassroomUpdateRequest,
)

router = APIRouter(tags=["classrooms"])


@router.get("/me", response_model=ClassroomListResponse)
def list_my_classrooms(
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> ClassroomListResponse:
    return container.classrooms.list_user_classrooms(context)


@router.get("", response_model=ClassroomListResponse)
def list_classrooms(
    context: Annotated[RequestContext, Depends(require_permission("member.read"))],
    container=Depends(get_container),
) -> ClassroomListResponse:
    return container.classrooms.list_classrooms(context)


@router.post("", response_model=ClassroomPublic, status_code=status.HTTP_201_CREATED)
def create_classroom(
    payload: ClassroomCreateRequest,
    context: Annotated[RequestContext, Depends(require_permission("member.manage"))],
    container=Depends(get_container),
) -> ClassroomPublic:
    return container.classrooms.create_classroom(context, payload)


@router.get("/{classroom_id}", response_model=ClassroomPublic)
def get_classroom(
    classroom_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> ClassroomPublic:
    return container.classrooms.get_classroom(context, classroom_id)


@router.put("/{classroom_id}", response_model=ClassroomPublic)
def update_classroom(
    classroom_id: str,
    payload: ClassroomUpdateRequest,
    context: Annotated[RequestContext, Depends(require_permission("member.manage"))],
    container=Depends(get_container),
) -> ClassroomPublic:
    return container.classrooms.update_classroom(context, classroom_id, payload)


@router.delete("/{classroom_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_classroom(
    classroom_id: str,
    context: Annotated[RequestContext, Depends(require_permission("member.manage"))],
    container=Depends(get_container),
) -> None:
    container.classrooms.delete_classroom(context, classroom_id)


@router.post(
    "/{classroom_id}/members",
    response_model=ClassroomMembershipPublic,
    status_code=status.HTTP_201_CREATED,
)
def add_classroom_member(
    classroom_id: str,
    payload: ClassroomMembershipRequest,
    context: Annotated[RequestContext, Depends(require_permission("member.invite"))],
    container=Depends(get_container),
) -> ClassroomMembershipPublic:
    return container.classrooms.add_member(context, classroom_id, payload)


@router.post(
    "/{classroom_id}/members/bulk",
    response_model=ClassroomMemberListResponse,
    status_code=status.HTTP_201_CREATED,
)
def bulk_add_classroom_members(
    classroom_id: str,
    payload: ClassroomMembershipBulkRequest,
    context: Annotated[RequestContext, Depends(require_permission("member.invite"))],
    container=Depends(get_container),
) -> ClassroomMemberListResponse:
    return container.classrooms.add_members_bulk(context, classroom_id, payload)


@router.delete(
    "/{classroom_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT
)
def remove_classroom_member(
    classroom_id: str,
    user_id: str,
    context: Annotated[RequestContext, Depends(require_permission("member.invite"))],
    container=Depends(get_container),
) -> None:
    container.classrooms.remove_member(context, classroom_id, user_id)


@router.get("/{classroom_id}/members", response_model=ClassroomMemberListResponse)
def list_classroom_members(
    classroom_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
    limit: int = Query(default=50, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    q: str | None = Query(default=None, max_length=200),
) -> ClassroomMemberListResponse:
    return container.classrooms.list_classroom_members(
        context, classroom_id, limit=limit, offset=offset, q=q
    )
