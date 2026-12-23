"""PostgreSQL implementation of the GroupRepository (Classroom) contract.

Tenant isolation is enforced twice: every query filters by workspace_id and the
database enforces RLS via the transaction-local `app.workspace_id` setting.

A live PostgreSQL server is not available in the current environment, so this
implementation is code-complete but not integration-verified.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import String, cast, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.kernel.context import RequestContext
from app.modules.groups.models import Group, GroupMembership, GroupMembershipRecord, GroupRecord

_active_session: ContextVar[Session | None] = ContextVar("group_session", default=None)


def _record(model: Group) -> GroupRecord:
    return GroupRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        name=model.name,
        type=model.type,
        created_by=model.created_by,
        created_at=model.created_at,
    )


def _membership_record(model: GroupMembership) -> GroupMembershipRecord:
    return GroupMembershipRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        group_id=model.group_id,
        user_id=model.user_id,
        role=model.role,
        joined_at=model.joined_at,
    )


class PostgreSQLGroupRepository:
    def __init__(
        self, session_factory: sessionmaker[Session], context: RequestContext
    ) -> None:
        self.session_factory = session_factory
        self.context = context

    def _configure(self, session: Session) -> None:
        session.execute(
            text(
                "SELECT set_config('app.workspace_id', :workspace_id, true), "
                "set_config('app.user_id', :user_id, true)"
            ),
            {
                "workspace_id": self.context.workspace_id,
                "user_id": self.context.user_id,
            },
        )

    @contextmanager
    def transaction(self) -> Iterator[None]:
        existing = _active_session.get()
        if existing is not None:
            yield  # Join the outer unit of work.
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

    # --- ClassroomRepository protocol ---

    def get_classroom(self, workspace_id: str, classroom_id: str) -> GroupRecord | None:
        with self._session() as session:
            model = session.get(Group, classroom_id)
            if model is None or model.workspace_id != workspace_id:
                return None
            return _record(model)

    def list_classrooms(self, workspace_id: str) -> list[GroupRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(Group)
                .where(Group.workspace_id == workspace_id)
                .order_by(Group.created_at.desc())
            )
            return [_record(row) for row in rows]

    def create_classroom(self, classroom: GroupRecord) -> None:
        with self._session() as session:
            session.add(
                Group(
                    id=classroom.id,
                    workspace_id=classroom.workspace_id,
                    name=classroom.name,
                    type=classroom.type,
                    created_by=classroom.created_by,
                    created_at=classroom.created_at,
                    updated_at=None,
                )
            )

    def update_classroom(self, classroom: GroupRecord) -> None:
        with self._session() as session:
            model = session.get(Group, classroom.id)
            if model is None or model.workspace_id != classroom.workspace_id:
                return
            model.name = classroom.name
            model.type = classroom.type

    def delete_classroom(self, workspace_id: str, classroom_id: str) -> None:
        with self._session() as session:
            model = session.get(Group, classroom_id)
            if model is not None and model.workspace_id == workspace_id:
                session.delete(model)

    def add_member(self, membership: GroupMembershipRecord) -> None:
        with self._session() as session:
            session.add(
                GroupMembership(
                    id=membership.id,
                    workspace_id=membership.workspace_id,
                    group_id=membership.group_id,
                    user_id=membership.user_id,
                    role=membership.role,
                    joined_at=membership.joined_at,
                )
            )

    def remove_member(self, workspace_id: str, classroom_id: str, user_id: str) -> None:
        with self._session() as session:
            model = session.scalars(
                select(GroupMembership).where(
                    GroupMembership.workspace_id == workspace_id,
                    GroupMembership.group_id == classroom_id,
                    GroupMembership.user_id == user_id,
                )
            ).first()
            if model is not None:
                session.delete(model)

    def list_classroom_members(
        self, workspace_id: str, classroom_id: str, q: str | None = None
    ) -> list[GroupMembershipRecord]:
        with self._session() as session:
            statement = (
                select(GroupMembership)
                .where(
                    GroupMembership.workspace_id == workspace_id,
                    GroupMembership.group_id == classroom_id,
                )
                .order_by(GroupMembership.joined_at)
            )
            if q:
                statement = statement.where(
                    cast(GroupMembership.user_id, String).ilike(f"%{q}%")
                )
            return [_membership_record(row) for row in session.scalars(statement)]

    def has_member(self, workspace_id: str, classroom_id: str, user_id: str) -> bool:
        with self._session() as session:
            return (
                session.scalars(
                    select(GroupMembership.id).where(
                        GroupMembership.workspace_id == workspace_id,
                        GroupMembership.group_id == classroom_id,
                        GroupMembership.user_id == user_id,
                    )
                ).first()
                is not None
            )

    def list_user_classrooms(self, workspace_id: str, user_id: str) -> list[GroupRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(Group)
                .join(GroupMembership, GroupMembership.group_id == Group.id)
                .where(
                    Group.workspace_id == workspace_id,
                    GroupMembership.user_id == user_id,
                )
                .order_by(Group.created_at.desc())
            )
            return [_record(row) for row in rows]
