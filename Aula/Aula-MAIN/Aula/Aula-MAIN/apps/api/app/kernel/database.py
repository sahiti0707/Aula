"""PostgreSQL/SQLAlchemy seam; the in-memory demo does not use this module at runtime."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from typing import Annotated

from sqlalchemy import DateTime, Engine, create_engine, func, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.kernel.context import RequestContext


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


WorkspaceID = Annotated[str, "UUID workspace identifier"]


def build_engine(database_url: str) -> Engine:
    return create_engine(database_url, pool_pre_ping=True)


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, class_=Session, expire_on_commit=False)


def tenant_session(factory: sessionmaker[Session], context: RequestContext) -> Iterator[Session]:
    """Set transaction-local RLS values before any repository query.

    Production callers must use a non-owner, non-BYPASSRLS database role.
    """

    session = factory()
    try:
        session.execute(
            text(
                "SELECT set_config('app.workspace_id', :workspace_id, true), "
                "set_config('app.user_id', :user_id, true)"
            ),
            {"workspace_id": context.workspace_id, "user_id": context.user_id},
        )
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
