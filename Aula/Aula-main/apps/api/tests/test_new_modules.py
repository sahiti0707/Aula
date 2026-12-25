from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone

import pytest

from app.adapters.demo.new_modules_extension import NewModulesDemoMixin
from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.modules.announcements.schemas import AnnouncementCreateRequest, AnnouncementUpdateRequest
from app.modules.announcements.service import AnnouncementService
from app.modules.discussions.schemas import (
    DiscussionPostCreateRequest,
    DiscussionThreadCreateRequest,
    DiscussionThreadUpdateRequest,
)
from app.modules.discussions.service import DiscussionService
from app.modules.identity.models import UserRecord
from app.modules.onboarding.schemas import OnboardingCompleteStepRequest
from app.modules.onboarding.service import OnboardingService
from app.modules.teaching_assistants.schemas import TAAssignmentCreateRequest
from app.modules.teaching_assistants.service import TeachingAssistantService
from app.modules.workspaces.models import MembershipRecord, WorkspaceRecord


class FixedClock(Clock):
    def __init__(self, now: datetime) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now


class DemoRepo(NewModulesDemoMixin):
    def __init__(self) -> None:
        self._lock = __import__("threading").RLock()
        self.workspaces: dict[str, WorkspaceRecord] = {}
        self.memberships: dict[str, MembershipRecord] = {}
        self._init_new_modules_extension()

    @contextmanager
    def transaction(self):
        with self._lock:
            yield

    # Workspace/membership helpers used by services
    def get_workspace(self, workspace_id: str):
        return self.workspaces.get(workspace_id)

    def get_membership(self, workspace_id: str, user_id: str):
        for m in self.memberships.values():
            if m.workspace_id == workspace_id and m.user_id == user_id:
                return m
        return None

    def add_workspace(self, workspace: WorkspaceRecord) -> None:
        self.workspaces[workspace.id] = workspace

    def add_membership(self, membership: MembershipRecord) -> None:
        self.memberships[membership.id] = membership


def make_context(
    *,
    user_id: str,
    workspace_id: str,
    role: str = "student",
    permissions: frozenset[str] = frozenset(),
) -> RequestContext:
    return RequestContext(
        user_id=user_id,
        workspace_id=workspace_id,
        membership_id=f"m-{user_id}",
        role=role,
        permissions=permissions,
    )


@pytest.fixture()
def clock():
    return FixedClock(datetime(2026, 1, 1, tzinfo=timezone.utc))


@pytest.fixture()
def repo():
    r = DemoRepo()
    r.add_workspace(
        WorkspaceRecord(
            id="ws1",
            type="team",
            name="WS1",
            slug="ws1",
            status="active",
            owner_user_id="u-admin",
            timezone="UTC",
            settings={},
            branding={},
        )
    )
    r.add_workspace(
        WorkspaceRecord(
            id="ws2",
            type="team",
            name="WS2",
            slug="ws2",
            status="active",
            owner_user_id="u-other",
            timezone="UTC",
            settings={},
            branding={},
        )
    )
    # memberships
    r.add_membership(MembershipRecord(id="m1", workspace_id="ws1", user_id="u-admin", role_id="r1", role="owner", status="active", external_id=None, joined_at=None))
    r.add_membership(MembershipRecord(id="m2", workspace_id="ws1", user_id="u-student", role_id="r2", role="student", status="active", external_id=None, joined_at=None))
    r.add_membership(MembershipRecord(id="m3", workspace_id="ws1", user_id="u-ta", role_id="r3", role="student", status="active", external_id=None, joined_at=None))
    r.add_membership(MembershipRecord(id="m4", workspace_id="ws2", user_id="u-ws2", role_id="r4", role="owner", status="active", external_id=None, joined_at=None))
    return r


def test_announcement_crud_and_draft_visibility(repo, clock):
    ta_service = TeachingAssistantService(repo, clock)
    svc = AnnouncementService(repo, clock, ta_service)
    admin = make_context(user_id="u-admin", workspace_id="ws1", role="owner", permissions=frozenset({"course.manage"}))
    student = make_context(user_id="u-student", workspace_id="ws1", role="student")

    created = svc.create_announcement(
        admin,
        AnnouncementCreateRequest(title="Hello", body="World", status="draft", course_id="c1"),
    )
    assert created.status == "draft"
    assert created.published_at is None

    # student should not see draft
    visible = svc.list_announcements(student)
    assert visible.items == []
    with pytest.raises(APIError) as exc:
        svc.get_announcement(student, created.id)
    assert exc.value.status_code == 404

    # publish
    updated = svc.update_announcement(admin, created.id, AnnouncementUpdateRequest(status="published", pinned=True))
    assert updated.status == "published"
    assert updated.pinned is True
    assert updated.published_at is not None

    visible2 = svc.list_announcements(student)
    assert [a.id for a in visible2.items] == [created.id]

    # edit
    edited = svc.update_announcement(admin, created.id, AnnouncementUpdateRequest(title="Hello 2"))
    assert edited.title == "Hello 2"

    # delete
    svc.delete_announcement(admin, created.id)
    with pytest.raises(APIError):
        svc.get_announcement(admin, created.id)


def test_discussion_threads_posts_and_moderation(repo, clock):
    ta_service = TeachingAssistantService(repo, clock)
    disc = DiscussionService(repo, clock, ta_service)
    admin = make_context(user_id="u-admin", workspace_id="ws1", role="owner")
    student = make_context(user_id="u-student", workspace_id="ws1", role="student")
    other = make_context(user_id="u-ta", workspace_id="ws1", role="student")

    thread = disc.create_thread(student, DiscussionThreadCreateRequest(course_id="c1", title="Q1", body="Help"))
    assert thread.post_count == 0

    post = disc.create_post(other, thread.id, DiscussionPostCreateRequest(body="Answer"))
    assert post.thread_id == thread.id

    detail = disc.get_thread(student, thread.id)
    assert detail.id == thread.id
    assert len(detail.posts) == 1
    assert detail.post_count == 1

    # student cannot lock
    with pytest.raises(APIError) as exc:
        disc.update_thread(student, thread.id, DiscussionThreadUpdateRequest(locked=True))
    assert exc.value.status_code == 403

    # admin locks
    locked = disc.update_thread(admin, thread.id, DiscussionThreadUpdateRequest(locked=True))
    assert locked.locked is True

    # non-moderator cannot post in locked thread
    with pytest.raises(APIError) as exc:
        disc.create_post(student, thread.id, DiscussionPostCreateRequest(body="Late"))
    assert exc.value.status_code == 409

    # admin can post in locked thread
    disc.create_post(admin, thread.id, DiscussionPostCreateRequest(body="Mod note"))

    # author can delete own post? post was by other
    with pytest.raises(APIError):
        disc.delete_post(student, thread.id, post.id)
    # moderator can delete
    disc.delete_post(admin, thread.id, post.id)
    detail2 = disc.get_thread(student, thread.id)
    assert len(detail2.posts) == 1


def test_ta_assignment_and_permissions(repo, clock):
    svc = TeachingAssistantService(repo, clock)
    admin = make_context(user_id="u-admin", workspace_id="ws1", role="owner")
    student = make_context(user_id="u-student", workspace_id="ws1", role="student")
    ta_user = make_context(user_id="u-ta", workspace_id="ws1", role="student")

    # non-staff cannot assign
    with pytest.raises(APIError) as exc:
        svc.assign(student, TAAssignmentCreateRequest(user_id="u-ta", course_ids=["c1"]))
    assert exc.value.status_code == 403

    assigned = svc.assign(admin, TAAssignmentCreateRequest(user_id="u-ta", course_ids=["c1"]))
    assert assigned.user_id == "u-ta"
    assert assigned.course_ids == ["c1"]

    assert svc.is_ta_for_course("ws1", "u-ta", "c1") is True
    assert svc.is_ta_for_course("ws1", "u-ta", "c2") is False
    assert svc.is_ta_for_course("ws1", "u-student", "c1") is False

    perms = svc.get_permissions(ta_user, "u-ta")
    assert perms.is_teaching_assistant is True
    assert "announcements.manage" in perms.permissions

    # effective permissions merges
    eff = svc.effective_permissions(ta_user)
    assert "discussions.moderate" in eff

    # cannot view other user's permissions as student
    with pytest.raises(APIError):
        svc.get_permissions(student, "u-ta")

    # remove
    svc.remove(admin, "u-ta")
    assert svc.is_ta("ws1", "u-ta") is False


def test_onboarding_start_status_complete_step(repo, clock):
    svc = OnboardingService(repo, clock)
    user = UserRecord(id="u-new", email="new@example.com", full_name="New Instructor", status="active", locale="en", timezone="UTC", email_verified_at=None, created_at=clock.now())

    started = svc.start(user)
    assert started.workspace_id
    assert started.workspace_name == "New Instructor's Workspace"
    assert "create_workspace" in started.completed_steps
    assert started.next_step == "create_course"
    assert started.percent_complete == 20

    status = svc.status(user)
    assert status.workspace_id == started.workspace_id
    assert status.next_step == "create_course"

    # complete a step
    step = svc.complete_step(user, OnboardingCompleteStepRequest(step="create_course"))
    assert "create_course" in step.completed_steps
    assert step.next_step == "add_material"
    assert step.percent_complete == 40

    # invalid step
    with pytest.raises(APIError) as exc:
        svc.complete_step(user, OnboardingCompleteStepRequest(step="nope"))
    assert exc.value.status_code == 422

    # start again is idempotent
    started2 = svc.start(user)
    assert started2.workspace_id == started.workspace_id
    assert "create_course" in started2.completed_steps


def test_workspace_isolation(repo, clock):
    ta_service = TeachingAssistantService(repo, clock)
    ann = AnnouncementService(repo, clock, ta_service)
    disc = DiscussionService(repo, clock, ta_service)
    admin1 = make_context(user_id="u-admin", workspace_id="ws1", role="owner")
    admin2 = make_context(user_id="u-ws2", workspace_id="ws2", role="owner")

    a = ann.create_announcement(admin1, AnnouncementCreateRequest(title="WS1", body="secret", status="published"))
    t = disc.create_thread(admin1, DiscussionThreadCreateRequest(course_id="c1", title="WS1 thread", body="body"))

    # ws2 cannot see ws1 records
    assert ann.list_announcements(admin2).items == []
    with pytest.raises(APIError) as exc:
        ann.get_announcement(admin2, a.id)
    assert exc.value.status_code == 404

    assert disc.list_threads(admin2).items == []
    with pytest.raises(APIError) as exc:
        disc.get_thread(admin2, t.id)
    assert exc.value.status_code == 404


def test_migration_module_imports():
    import importlib.util
    import pathlib

    path = pathlib.Path(__file__).resolve().parents[1] / "migrations" / "versions" / "0003_production_features.py"
    spec = importlib.util.spec_from_file_location("migration_0003", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.revision == "0003_production_features"
    assert mod.down_revision == "0002_r1_1_features"
    assert callable(mod.upgrade)
    assert callable(mod.downgrade)
