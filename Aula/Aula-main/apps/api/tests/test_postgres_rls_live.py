"""Live PostgreSQL migration + RLS + persistence verification.

Runs when a PostgreSQL server is reachable at LMS_DATABASE_URL (defaults to the
local dev database). Skips cleanly when no server is available (e.g. CI without
services). Uses a non-BYPASSRLS application role so RLS is genuinely enforced.
"""

from __future__ import annotations

import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

DEFAULT_URL = "postgresql+psycopg://lms_app:lms_app_dev@127.0.0.1:5432/lms_r1_demo_api"


@pytest.fixture(scope="module")
def db_url() -> str:
    return os.getenv("LMS_DATABASE_URL", DEFAULT_URL)


@pytest.fixture(scope="module")
def engine(db_url: str):
    try:
        eng = create_engine(db_url, pool_pre_ping=True)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        pytest.skip("PostgreSQL server is not available")
    yield eng
    eng.dispose()


def _scope(conn, workspace_id: str, user_id: str) -> None:
    conn.execute(
        text("SELECT set_config('app.workspace_id', :wid, false), "
             "set_config('app.user_id', :uid, false)"),
        {"wid": workspace_id, "uid": user_id},
    )


def test_migrations_applied_and_rls_enabled(engine):
    with engine.connect() as conn:
        version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
        assert version == "0003_production_features"
        role = conn.execute(text("SELECT current_user")).scalar()
        bypass = conn.execute(
            text("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = :r"),
            {"r": role},
        ).scalar()
        assert bypass is False, "application role must not bypass RLS"
        rls_tables = {
            row[0]
            for row in conn.execute(
                text("SELECT tablename FROM pg_tables "
                     "WHERE schemaname = 'public' AND rowsecurity = true")
            )
        }
        for required in (
            "workspaces", "courses", "enrollments", "access_grants",
            "announcements", "discussion_threads", "discussion_posts",
            "ta_assignments", "onboarding_progress", "auth_tokens",
        ):
            assert required in rls_tables, f"{required} must have RLS enabled"


def test_tenant_isolation_and_persistence(engine):
    user_a = str(uuid4())
    user_b = str(uuid4())
    ws_a = str(uuid4())
    ws_b = str(uuid4())
    course_a = str(uuid4())
    course_b = str(uuid4())

    # Seed as the application role under each tenant's RLS scope.
    with engine.begin() as conn:
        _scope(conn, ws_a, user_a)
        conn.execute(
            text("INSERT INTO users (id, email, full_name) VALUES "
                 "(:id, :email, 'RLS Test A')"),
            {"id": user_a, "email": f"rls-a-{user_a[:8]}@example.test"},
        )
        conn.execute(
            text("INSERT INTO workspaces (id, type, name, slug, status, owner_user_id) "
                 "VALUES (:id, 'solo', 'RLS A', :slug, 'active', :uid)"),
            {"id": ws_a, "slug": f"rls-a-{ws_a[:8]}", "uid": user_a},
        )
        conn.execute(
            text("INSERT INTO courses (id, workspace_id, title, slug, status, visibility, "
                 "owner_user_id) VALUES (:id, :wid, 'Course A', :slug, 'published', "
                 "'workspace_open', :uid)"),
            {"id": course_a, "wid": ws_a, "slug": f"course-a-{course_a[:8]}", "uid": user_a},
        )

    with engine.begin() as conn:
        _scope(conn, ws_b, user_b)
        conn.execute(
            text("INSERT INTO users (id, email, full_name) VALUES "
                 "(:id, :email, 'RLS Test B')"),
            {"id": user_b, "email": f"rls-b-{user_b[:8]}@example.test"},
        )
        conn.execute(
            text("INSERT INTO workspaces (id, type, name, slug, status, owner_user_id) "
                 "VALUES (:id, 'organization', 'RLS B', :slug, 'active', :uid)"),
            {"id": ws_b, "slug": f"rls-b-{ws_b[:8]}", "uid": user_b},
        )
        conn.execute(
            text("INSERT INTO courses (id, workspace_id, title, slug, status, visibility, "
                 "owner_user_id) VALUES (:id, :wid, 'Course B', :slug, 'published', "
                 "'workspace_open', :uid)"),
            {"id": course_b, "wid": ws_b, "slug": f"course-b-{course_b[:8]}", "uid": user_b},
        )

    try:
        # Fresh engine = simulated restart; data must still be present.
        with create_engine(engine.url).connect() as conn:
            _scope(conn, ws_a, user_a)
            visible = [
                str(r[0])
                for r in conn.execute(text("SELECT id FROM courses"))
            ]
            assert visible == [course_a], "workspace A must only see its own courses"
            assert conn.execute(
                text("SELECT title FROM courses WHERE id = :id"), {"id": course_b}
            ).scalar() is None

            _scope(conn, ws_b, user_b)
            visible_b = [str(r[0]) for r in conn.execute(text("SELECT id FROM courses"))]
            assert visible_b == [course_b], "workspace B must only see its own courses"

            conn.execute(text("SELECT set_config('app.workspace_id', '', false)"))
            assert conn.execute(text("SELECT count(*) FROM courses")).scalar() == 0
    finally:
        # Clean up test rows under each tenant's RLS scope.
        for wid, uid in ((ws_a, user_a), (ws_b, user_b)):
            with engine.begin() as conn:
                _scope(conn, wid, uid)
                conn.execute(
                    text("DELETE FROM courses WHERE workspace_id = :wid"), {"wid": wid}
                )
                conn.execute(
                    text("DELETE FROM workspaces WHERE id = :wid"), {"wid": wid}
                )
                conn.execute(text("DELETE FROM users WHERE id = :uid"), {"uid": uid})
