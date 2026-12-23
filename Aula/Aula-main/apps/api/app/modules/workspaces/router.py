from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, require_permission, workspace_context
from app.modules.workspaces.schemas import (
    InvitationCreate,
    InvitationCreateResponse,
    MemberPublic,
    MemberRoleUpdate,
    MembersResponse,
    WorkspacePublic,
)

router = APIRouter(tags=["workspaces"])


@router.get("", response_model=WorkspacePublic)
def workspace(
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> WorkspacePublic:
    return container.workspaces.get_workspace(context)


@router.get(
    "/members",
    response_model=MembersResponse,
)
def members(
    context: Annotated[RequestContext, Depends(require_permission("member.read"))],
    container=Depends(get_container),
) -> MembersResponse:
    return container.workspaces.list_members(context)


@router.patch(
    "/members/{user_id}",
    response_model=MemberPublic,
)
def update_member(
    user_id: str,
    payload: MemberRoleUpdate,
    context: Annotated[RequestContext, Depends(require_permission("member.manage"))],
    container=Depends(get_container),
) -> MemberPublic:
    return container.workspaces.update_member_role(context, user_id, payload.role)


@router.post(
    "/invitations",
    response_model=InvitationCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def invite(
    payload: InvitationCreate,
    context: Annotated[RequestContext, Depends(require_permission("member.invite"))],
    container=Depends(get_container),
) -> InvitationCreateResponse:
    return container.workspaces.invite(context, payload)
