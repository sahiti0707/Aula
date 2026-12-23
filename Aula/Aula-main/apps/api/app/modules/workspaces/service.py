from __future__ import annotations

from dataclasses import asdict, replace
from datetime import timedelta

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.entitlements import EntitlementService
from app.modules.workspaces.models import InvitationRecord
from app.modules.workspaces.repository import WorkspaceRepository
from app.modules.workspaces.schemas import (
    InvitationCreate,
    InvitationCreateResponse,
    InvitationPublic,
    InvitationSkipped,
    MemberPublic,
    MembersResponse,
    WorkspacePublic,
)


class WorkspaceService:
    def __init__(
        self,
        repository: WorkspaceRepository,
        clock: Clock,
        entitlements: EntitlementService,
    ) -> None:
        self.repository = repository
        self.clock = clock
        self.entitlements = entitlements

    def resolve_context(self, workspace_id: str, user_id: str) -> RequestContext:
        workspace = self.repository.get_workspace(workspace_id)
        membership = self.repository.get_membership(workspace_id, user_id)
        if (
            workspace is None
            or workspace.status != "active"
            or membership is None
            or membership.status != "active"
        ):
            # Tenant and resource existence are intentionally indistinguishable.
            raise APIError(404, "not_found", "Workspace not found.")
        role = self.repository.get_role_by_id(workspace_id, membership.role_id)
        if role is None:
            raise APIError(403, "permission_denied", "The membership has no valid role.")
        return RequestContext(
            user_id=user_id,
            workspace_id=workspace_id,
            membership_id=membership.id,
            role=membership.role,
            permissions=role.permissions,
        )

    def get_workspace(self, context: RequestContext) -> WorkspacePublic:
        workspace = self.repository.get_workspace(context.workspace_id)
        if workspace is None:
            raise APIError(404, "not_found", "Workspace not found.")
        return WorkspacePublic(**asdict(workspace))

    def list_members(self, context: RequestContext) -> MembersResponse:
        if not context.can("member.read"):
            raise APIError(403, "permission_denied", "You cannot list workspace members.")
        return MembersResponse(
            items=[
                MemberPublic(**asdict(member))
                for member in self.repository.list_members(context.workspace_id)
            ]
        )

    def demo_bootstrap_members(self, workspace_id: str) -> list[MemberPublic]:
        """Return fake directory entries for the public demo fixture only."""

        return [
            MemberPublic(**asdict(member)) for member in self.repository.list_members(workspace_id)
        ]

    def update_member_role(
        self, context: RequestContext, user_id: str, role_key: str
    ) -> MemberPublic:
        if not context.can("member.manage"):
            raise APIError(403, "permission_denied", "You cannot manage workspace members.")
        role = self.repository.get_role(context.workspace_id, role_key)
        if role is None:
            raise APIError(422, "validation_error", "The requested role is not available.")
        membership = self.repository.get_membership(context.workspace_id, user_id)
        if membership is None:
            raise APIError(404, "not_found", "Member not found.")
        if membership.role == "owner":
            raise APIError(403, "permission_denied", "The workspace owner role cannot be changed.")
        with self.repository.transaction():
            self.repository.update_membership(
                replace(membership, role_id=role.id, role=role.key)
            )
        member = next(
            (
                item
                for item in self.repository.list_members(context.workspace_id)
                if item.user_id == user_id
            ),
            None,
        )
        if member is None:
            raise APIError(404, "not_found", "Member not found.")
        return MemberPublic(**asdict(member))

    def invite(
        self, context: RequestContext, payload: InvitationCreate
    ) -> InvitationCreateResponse:
        if not context.can("member.invite"):
            raise APIError(403, "permission_denied", "You cannot invite workspace members.")
        role = self.repository.get_role(context.workspace_id, payload.role)
        if role is None:
            raise APIError(422, "validation_error", "The requested role is not available.")

        with self.repository.transaction():
            members = self.repository.list_members(context.workspace_id)
            member_emails = {
                member.email.lower() for member in members if member.status != "removed"
            }
            pending_emails = {
                invite.email.lower()
                for invite in self.repository.list_invitations(context.workspace_id)
                if invite.status == "pending"
            }
            if payload.role == "student":
                active_students = sum(
                    member.role == "student" and member.status == "active" for member in members
                )
                self.entitlements.check_student_capacity(context, active_students)

            created: list[InvitationPublic] = []
            skipped: list[InvitationSkipped] = []
            seen: set[str] = set()
            for email in payload.emails:
                if email in seen:
                    skipped.append(InvitationSkipped(email=email, reason="duplicate_in_request"))
                    continue
                seen.add(email)
                if email in member_emails:
                    skipped.append(InvitationSkipped(email=email, reason="already_a_member"))
                    continue
                if email in pending_emails:
                    skipped.append(
                        InvitationSkipped(email=email, reason="invitation_already_pending")
                    )
                    continue
                invitation = InvitationRecord(
                    id=new_id(),
                    workspace_id=context.workspace_id,
                    email=email,
                    role_id=role.id,
                    role=role.key,
                    status="pending",
                    expires_at=self.clock.now() + timedelta(days=7),
                    invited_by=context.user_id,
                    delivery_status="stubbed_no_email_sent",
                )
                self.repository.create_invitation(invitation)
                pending_emails.add(email)
                created.append(
                    InvitationPublic(
                        id=invitation.id,
                        email=invitation.email,
                        role_id=invitation.role_id,
                        role=invitation.role,
                        status=invitation.status,
                        expires_at=invitation.expires_at,
                        delivery_status=invitation.delivery_status,
                    )
                )
        return InvitationCreateResponse(created=created, skipped=skipped)
