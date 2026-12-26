from __future__ import annotations

from dataclasses import asdict
from datetime import datetime

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.groups.models import GroupMembershipRecord, GroupRecord
from app.modules.groups.repository import GroupRepository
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


class ClassroomService:
    def __init__(
        self,
        repository: GroupRepository,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.clock = clock

    def list_classrooms(self, context: RequestContext) -> ClassroomListResponse:
        if not context.can("member.read"):
            raise APIError(403, "permission_denied", "You cannot list classrooms.")
        items = self.repository.list_classrooms(context.workspace_id)
        return ClassroomListResponse(
            items=[
                ClassroomPublic(
                    id=item.id,
                    workspace_id=item.workspace_id,
                    name=item.name,
                    created_by=item.created_by,
                    created_at=item.created_at,
                )
                for item in items
            ]
        )

    def create_classroom(
        self, context: RequestContext, payload: ClassroomCreateRequest
    ) -> ClassroomPublic:
        if not context.can("member.manage"):
            raise APIError(403, "permission_denied", "You cannot create classrooms.")
        now = self.clock.now()
        classroom = GroupRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            name=payload.name,
            type="classroom",
            created_by=context.user_id,
            created_at=now,
        )
        with self.repository.transaction():
            self.repository.create_classroom(classroom)
        return ClassroomPublic(
            id=classroom.id,
            workspace_id=classroom.workspace_id,
            name=classroom.name,
            created_by=classroom.created_by,
            created_at=classroom.created_at,
        )

    def get_classroom(self, context: RequestContext, classroom_id: str) -> ClassroomPublic:
        group = self.repository.get_classroom(context.workspace_id, classroom_id)
        if group is None:
            raise APIError(404, "not_found", "Classroom not found.")
        if not context.is_staff and not self.repository.has_member(
            context.workspace_id, classroom_id, context.user_id
        ):
            raise APIError(404, "not_found", "Classroom not found.")
        return ClassroomPublic(
            id=group.id,
            workspace_id=group.workspace_id,
            name=group.name,
            created_by=group.created_by,
            created_at=group.created_at,
        )

    def update_classroom(
        self, context: RequestContext, classroom_id: str, payload: ClassroomUpdateRequest
    ) -> ClassroomPublic:
        if not context.can("member.manage"):
            raise APIError(403, "permission_denied", "You cannot update classrooms.")
        group = self.repository.get_classroom(context.workspace_id, classroom_id)
        if group is None:
            raise APIError(404, "not_found", "Classroom not found.")
        if group.created_by != context.user_id and not context.can("workspace.manage"):
            raise APIError(403, "permission_denied", "You are not the classroom owner.")
        if payload.name is not None:
            group.name = payload.name
        with self.repository.transaction():
            self.repository.update_classroom(group)
        return ClassroomPublic(
            id=group.id,
            workspace_id=group.workspace_id,
            name=group.name,
            created_by=group.created_by,
            created_at=group.created_at,
        )

    def delete_classroom(self, context: RequestContext, classroom_id: str) -> None:
        if not context.can("member.manage"):
            raise APIError(403, "permission_denied", "You cannot delete classrooms.")
        group = self.repository.get_classroom(context.workspace_id, classroom_id)
        if group is None:
            raise APIError(404, "not_found", "Classroom not found.")
        if group.created_by != context.user_id and not context.can("workspace.manage"):
            raise APIError(403, "permission_denied", "You are not the classroom owner.")
        with self.repository.transaction():
            self.repository.delete_classroom(context.workspace_id, classroom_id)

    def add_member(
        self, context: RequestContext, classroom_id: str, payload: ClassroomMembershipRequest
    ) -> ClassroomMembershipPublic:
        if not context.can("member.invite"):
            raise APIError(403, "permission_denied", "You cannot add classroom members.")
        group = self.repository.get_classroom(context.workspace_id, classroom_id)
        if group is None:
            raise APIError(404, "not_found", "Classroom not found.")
        if self.repository.has_member(context.workspace_id, classroom_id, payload.user_id):
            raise APIError(409, "conflict", "User is already a member of this classroom.")
        now = self.clock.now()
        membership = GroupMembershipRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            group_id=classroom_id,
            user_id=payload.user_id,
            role="member",
            joined_at=now,
        )
        with self.repository.transaction():
            self.repository.add_member(membership)
        return ClassroomMembershipPublic(
            id=membership.id,
            workspace_id=membership.workspace_id,
            classroom_id=membership.group_id,
            user_id=membership.user_id,
            role=membership.role,
            joined_at=membership.joined_at,
        )

    def add_members_bulk(
        self, context: RequestContext, classroom_id: str, payload: ClassroomMembershipBulkRequest
    ) -> ClassroomMemberListResponse:
        if not context.can("member.invite"):
            raise APIError(403, "permission_denied", "You cannot add classroom members.")
        group = self.repository.get_classroom(context.workspace_id, classroom_id)
        if group is None:
            raise APIError(404, "not_found", "Classroom not found.")
        now = self.clock.now()
        added: list[ClassroomMembershipPublic] = []
        skipped: list[str] = []
        with self.repository.transaction():
            for user_id in payload.user_ids:
                if self.repository.has_member(context.workspace_id, classroom_id, user_id):
                    skipped.append(user_id)
                    continue
                membership = GroupMembershipRecord(
                    id=new_id(),
                    workspace_id=context.workspace_id,
                    group_id=classroom_id,
                    user_id=user_id,
                    role="member",
                    joined_at=now,
                )
                self.repository.add_member(membership)
                added.append(
                    ClassroomMembershipPublic(
                        id=membership.id,
                        workspace_id=membership.workspace_id,
                        classroom_id=membership.group_id,
                        user_id=membership.user_id,
                        role=membership.role,
                        joined_at=membership.joined_at,
                    )
                )
        all_members = self.repository.list_classroom_members(context.workspace_id, classroom_id)
        return ClassroomMemberListResponse(
            items=[
                ClassroomMembershipPublic(
                    id=m.id,
                    workspace_id=m.workspace_id,
                    classroom_id=m.group_id,
                    user_id=m.user_id,
                    role=m.role,
                    joined_at=m.joined_at,
                )
                for m in all_members
            ],
            total=len(all_members),
            limit=len(all_members),
            offset=0,
        )

    def remove_member(
        self, context: RequestContext, classroom_id: str, user_id: str
    ) -> None:
        if not context.can("member.invite"):
            raise APIError(403, "permission_denied", "You cannot remove classroom members.")
        group = self.repository.get_classroom(context.workspace_id, classroom_id)
        if group is None:
            raise APIError(404, "not_found", "Classroom not found.")
        if not self.repository.has_member(context.workspace_id, classroom_id, user_id):
            raise APIError(404, "not_found", "Member not found in classroom.")
        if user_id != context.user_id and not context.can("workspace.manage"):
            if group.created_by != context.user_id:
                raise APIError(
                    403, "permission_denied", "You are not the classroom owner."
                )
        with self.repository.transaction():
            self.repository.remove_member(context.workspace_id, classroom_id, user_id)

    def list_user_classrooms(self, context: RequestContext) -> ClassroomListResponse:
        items = self.repository.list_user_classrooms(context.workspace_id, context.user_id)
        return ClassroomListResponse(
            items=[
                ClassroomPublic(
                    id=item.id,
                    workspace_id=item.workspace_id,
                    name=item.name,
                    created_by=item.created_by,
                    created_at=item.created_at,
                )
                for item in items
            ]
        )

    def list_classroom_members(
        self,
        context: RequestContext,
        classroom_id: str,
        limit: int = 50,
        offset: int = 0,
        q: str | None = None,
    ) -> ClassroomMemberListResponse:
        group = self.repository.get_classroom(context.workspace_id, classroom_id)
        if group is None:
            raise APIError(404, "not_found", "Classroom not found.")
        if not context.is_staff and not self.repository.has_member(
            context.workspace_id, classroom_id, context.user_id
        ):
            raise APIError(404, "not_found", "Classroom not found.")
        all_members = self.repository.list_classroom_members(
            context.workspace_id, classroom_id, q
        )
        paginated = all_members[offset : offset + limit]
        return ClassroomMemberListResponse(
            items=[
                ClassroomMembershipPublic(
                    id=m.id,
                    workspace_id=m.workspace_id,
                    classroom_id=m.group_id,
                    user_id=m.user_id,
                    role=m.role,
                    joined_at=m.joined_at,
                )
                for m in paginated
            ],
            total=len(all_members),
            limit=limit,
            offset=offset,
        )
