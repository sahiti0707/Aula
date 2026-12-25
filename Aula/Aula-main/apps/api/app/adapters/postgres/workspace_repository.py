"""PostgreSQL implementation of the WorkspaceRepository contract.

Tenant queries filter by workspace_id and RLS is configured per transaction.
Not integration-verified without PostgreSQL.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import or_, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.kernel.context import RequestContext
from app.modules.identity.models import User
from app.modules.workspaces.models import (
    Invitation,
    InvitationRecord,
    MemberRecord,
    Membership,
    MembershipRecord,
    Role,
    RolePermission,
    RoleRecord,
    Workspace,
    WorkspaceRecord,
)

_active_session: ContextVar[Session | None] = ContextVar("workspace_session", default=None)


def _workspace_record(model: Workspace) -> WorkspaceRecord:
    return WorkspaceRecord(
        id=model.id,
        type=model.type,
        name=model.name,
        slug=model.slug,
        status=model.status,
        owner_user_id=model.owner_user_id,
        timezone=model.timezone,
        settings=dict(model.settings),
        branding=dict(model.branding),
    )


def _role_record(session: Session, model: Role) -> RoleRecord:
    permissions = session.scalars(
        select(RolePermission.permission_key).where(RolePermission.role_id == model.id)
    )
    return RoleRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        key=model.key,
        name=model.name,
        permissions=frozenset(permissions),
    )


class PostgreSQLWorkspaceRepository:
    def __init__(self, session_factory: sessionmaker[Session], context: RequestContext) -> None:
        self.session_factory = session_factory
        self.context = context

    def _configure(self, session: Session) -> None:
        session.execute(
            text(
                "SELECT set_config('app.workspace_id', :workspace_id, true), "
                "set_config('app.user_id', :user_id, true)"
            ),
            {"workspace_id": self.context.workspace_id, "user_id": self.context.user_id},
        )

    @contextmanager
    def transaction(self) -> Iterator[None]:
        existing = _active_session.get()
        if existing is not None:
            yield
            return
        session = self.session_factory()
        token = _active_session.set(session)
        try:
            self._configure(session)
            yield
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            _active_session.reset(token)
            session.close()

    @contextmanager
    def _session(self) -> Iterator[Session]:
        active = _active_session.get()
        if active is not None:
            yield active
            return
        session = self.session_factory()
        try:
            self._configure(session)
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    # --- WorkspaceRepository protocol ---

    def get_workspace(self, workspace_id: str) -> WorkspaceRecord | None:
        with self._session() as session:
            model = session.get(Workspace, workspace_id)
            return _workspace_record(model) if model is not None else None

    def get_membership(self, workspace_id: str, user_id: str) -> MembershipRecord | None:
        with self._session() as session:
            model = session.scalars(
                select(Membership).where(
                    Membership.workspace_id == workspace_id,
                    Membership.user_id == user_id,
                )
            ).first()
            if model is None:
                return None
            role = session.get(Role, model.role_id)
            return MembershipRecord(
                id=model.id,
                workspace_id=model.workspace_id,
                user_id=model.user_id,
                role_id=model.role_id,
                role=role.key if role is not None else "",
                status=model.status,
                external_id=model.external_id,
                joined_at=model.joined_at,
            )

    def get_role(self, workspace_id: str, role_key: str) -> RoleRecord | None:
        with self._session() as session:
            model = session.scalars(
                select(Role)
                .where(
                    Role.key == role_key,
                    or_(Role.workspace_id == workspace_id, Role.workspace_id.is_(None)),
                )
                .order_by(Role.workspace_id.is_(None))
            ).first()
            return _role_record(session, model) if model is not None else None

    def get_role_by_id(self, workspace_id: str, role_id: str) -> RoleRecord | None:
        with self._session() as session:
            model = session.get(Role, role_id)
            if model is None or (
                model.workspace_id is not None and model.workspace_id != workspace_id
            ):
                return None
            return _role_record(session, model)

    def update_membership(self, membership: MembershipRecord) -> None:
        with self._session() as session:
            model = session.get(Membership, membership.id)
            if model is None or model.workspace_id != membership.workspace_id:
                return
            model.role_id = membership.role_id
            model.status = membership.status
            model.external_id = membership.external_id
            model.joined_at = membership.joined_at

    def list_members(self, workspace_id: str) -> list[MemberRecord]:
        with self._session() as session:
            rows = session.execute(
                select(Membership, User, Role)
                .join(User, User.id == Membership.user_id)
                .join(Role, Role.id == Membership.role_id)
                .where(Membership.workspace_id == workspace_id)
                .order_by(User.full_name)
            )
            return [
                MemberRecord(
                    id=membership.id,
                    workspace_id=membership.workspace_id,
                    user_id=membership.user_id,
                    email=user.email,
                    full_name=user.full_name,
                    role_id=membership.role_id,
                    role=role.key,
                    status=membership.status,
                    external_id=membership.external_id,
                    joined_at=membership.joined_at,
                )
                for membership, user, role in rows
            ]

    def list_invitations(self, workspace_id: str) -> list[InvitationRecord]:
        with self._session() as session:
            rows = session.execute(
                select(Invitation, Role)
                .join(Role, Role.id == Invitation.role_id, isouter=True)
                .where(Invitation.workspace_id == workspace_id)
                .order_by(Invitation.expires_at)
            )
            return [
                InvitationRecord(
                    id=invitation.id,
                    workspace_id=invitation.workspace_id,
                    email=invitation.email,
                    role_id=invitation.role_id,
                    role=role.key if role is not None else "",
                    status=invitation.status,
                    expires_at=invitation.expires_at,
                    invited_by=invitation.invited_by,
                    # delivery_status has no column; it is a runtime-only concern.
                    delivery_status="unknown",
                )
                for invitation, role in rows
            ]

    def create_invitation(self, invitation: InvitationRecord) -> None:
        with self._session() as session:
            session.add(
                Invitation(
                    id=invitation.id,
                    workspace_id=invitation.workspace_id,
                    email=invitation.email,
                    role_id=invitation.role_id,
                    status=invitation.status,
                    token_hash=None,
                    expires_at=invitation.expires_at,
                    invited_by=invitation.invited_by,
                    accepted_at=None,
                )
            )
