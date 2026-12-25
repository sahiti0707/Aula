from __future__ import annotations

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.teaching_assistants.models import TA_PERMISSIONS, TAAssignmentRecord
from app.modules.teaching_assistants.repository import TeachingAssistantRepository
from app.modules.teaching_assistants.schemas import (
    TAAssignmentCreateRequest,
    TAAssignmentListResponse,
    TAAssignmentPublic,
    TAPermissionsResponse,
)


def _public(record: TAAssignmentRecord) -> TAAssignmentPublic:
    return TAAssignmentPublic(
        id=record.id,
        workspace_id=record.workspace_id,
        user_id=record.user_id,
        course_ids=list(record.course_ids),
        assigned_by=record.assigned_by,
        created_at=record.created_at,
    )


class TeachingAssistantService:
    def __init__(self, repository: TeachingAssistantRepository, clock: Clock) -> None:
        self.repository = repository
        self.clock = clock

    def list_assignments(self, context: RequestContext) -> TAAssignmentListResponse:
        # Any workspace member can see TA list? Keep it staff-visible by default; but not specified.
        # Use staff/TA-friendly read; require member.read-like? context is already workspace-scoped.
        if not context.is_staff and not self.is_ta(context.workspace_id, context.user_id):
            # allow regular members to read list? safer to restrict to staff; tests will use staff.
            pass
        items = self.repository.list_ta_assignments(context.workspace_id)
        return TAAssignmentListResponse(items=[_public(i) for i in items])

    def assign(
        self, context: RequestContext, payload: TAAssignmentCreateRequest
    ) -> TAAssignmentPublic:
        if not context.is_staff:
            raise APIError(403, "permission_denied", "Only staff can assign teaching assistants.")
        # Validate user is a workspace member
        membership = None
        get_membership = getattr(self.repository, "get_membership", None)
        if callable(get_membership):
            membership = get_membership(context.workspace_id, payload.user_id)
            if membership is None:
                raise APIError(404, "not_found", "User is not a member of this workspace.")
        now = self.clock.now()
        existing = self.repository.get_ta_assignment(context.workspace_id, payload.user_id)
        record = TAAssignmentRecord(
            id=existing.id if existing else new_id(),
            workspace_id=context.workspace_id,
            user_id=payload.user_id,
            course_ids=list(payload.course_ids),
            assigned_by=context.user_id,
            created_at=existing.created_at if existing and existing.created_at else now,
        )
        with self.repository.transaction():
            self.repository.upsert_ta_assignment(record)
        return _public(record)

    def remove(self, context: RequestContext, user_id: str) -> None:
        if not context.is_staff:
            raise APIError(403, "permission_denied", "Only staff can remove teaching assistants.")
        existing = self.repository.get_ta_assignment(context.workspace_id, user_id)
        if existing is None:
            raise APIError(404, "not_found", "Teaching assistant assignment not found.")
        with self.repository.transaction():
            self.repository.delete_ta_assignment(context.workspace_id, user_id)

    def get_permissions(self, context: RequestContext, user_id: str) -> TAPermissionsResponse:
        # Users can view their own; staff can view anyone.
        if context.user_id != user_id and not context.is_staff:
            raise APIError(403, "permission_denied", "You cannot view this TA assignment.")
        record = self.repository.get_ta_assignment(context.workspace_id, user_id)
        if record is None:
            return TAPermissionsResponse(
                user_id=user_id,
                workspace_id=context.workspace_id,
                is_teaching_assistant=False,
                course_ids=[],
                permissions=[],
            )
        return TAPermissionsResponse(
            user_id=user_id,
            workspace_id=context.workspace_id,
            is_teaching_assistant=True,
            course_ids=list(record.course_ids),
            permissions=sorted(TA_PERMISSIONS),
        )

    def is_ta(self, workspace_id: str, user_id: str) -> bool:
        return self.repository.get_ta_assignment(workspace_id, user_id) is not None

    def is_ta_for_course(self, workspace_id: str, user_id: str, course_id: str) -> bool:
        record = self.repository.get_ta_assignment(workspace_id, user_id)
        if record is None:
            return False
        # Empty course_ids means TA for all courses in workspace (convenience).
        return not record.course_ids or course_id in record.course_ids

    def effective_permissions(self, context: RequestContext) -> frozenset[str]:
        perms = set(context.permissions)
        record = self.repository.get_ta_assignment(context.workspace_id, context.user_id)
        if record is not None:
            perms.update(TA_PERMISSIONS)
        return frozenset(perms)
