from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace

from app.kernel.ids import new_id
from app.modules.announcements.models import AnnouncementRecord
from app.modules.discussions.models import DiscussionPostRecord, DiscussionThreadRecord
from app.modules.onboarding.models import OnboardingProgressRecord
from app.modules.teaching_assistants.models import TAAssignmentRecord
from app.modules.workspaces.models import WorkspaceRecord


class NewModulesDemoMixin:
    """In-memory demo storage for announcements, discussions, TAs, and onboarding.

    Designed to be mixed into the demo repository. Services call these methods via
    `container.repository` (the in-memory repo).
    """

    def _init_new_modules_extension(self) -> None:
        self.announcements: dict[str, AnnouncementRecord] = {}
        self.discussion_threads: dict[str, DiscussionThreadRecord] = {}
        self.discussion_posts: dict[str, DiscussionPostRecord] = {}
        self.ta_assignments: dict[str, TAAssignmentRecord] = {}
        self.onboarding_progress: dict[str, OnboardingProgressRecord] = {}
        self.onboarding_workspaces: dict[str, str] = {}  # user_id -> workspace_id

    def _nm_lock(self):
        lock = getattr(self, "_lock", None)
        if lock is None:
            # Fallback no-op context manager
            from contextlib import nullcontext

            return nullcontext()
        return lock

    # ---- Announcements ----
    def list_announcements(
        self, workspace_id: str, *, course_id: str | None = None, include_drafts: bool = False
    ) -> list[AnnouncementRecord]:
        with self._nm_lock():
            items = [a for a in self.announcements.values() if a.workspace_id == workspace_id]
            if course_id is not None:
                items = [a for a in items if a.course_id == course_id]
            if not include_drafts:
                items = [a for a in items if a.status == "published"]
            return [replace(a) for a in items]

    def get_announcement(self, workspace_id: str, announcement_id: str) -> AnnouncementRecord | None:
        with self._nm_lock():
            item = self.announcements.get(announcement_id)
            if item is None or item.workspace_id != workspace_id:
                return None
            return replace(item)

    def create_announcement(self, announcement: AnnouncementRecord) -> None:
        with self._nm_lock():
            self.announcements[announcement.id] = replace(announcement)

    def update_announcement(self, announcement: AnnouncementRecord) -> None:
        with self._nm_lock():
            self.announcements[announcement.id] = replace(announcement)

    def delete_announcement(self, workspace_id: str, announcement_id: str) -> None:
        with self._nm_lock():
            item = self.announcements.get(announcement_id)
            if item and item.workspace_id == workspace_id:
                del self.announcements[announcement_id]

    # ---- Discussions ----
    def list_threads(self, workspace_id: str, *, course_id: str | None = None) -> list[DiscussionThreadRecord]:
        with self._nm_lock():
            items = [t for t in self.discussion_threads.values() if t.workspace_id == workspace_id]
            if course_id is not None:
                items = [t for t in items if t.course_id == course_id]
            return [replace(t) for t in items]

    def get_thread(self, workspace_id: str, thread_id: str) -> DiscussionThreadRecord | None:
        with self._nm_lock():
            item = self.discussion_threads.get(thread_id)
            if item is None or item.workspace_id != workspace_id:
                return None
            return replace(item)

    def create_thread(self, thread: DiscussionThreadRecord) -> None:
        with self._nm_lock():
            self.discussion_threads[thread.id] = replace(thread)

    def update_thread(self, thread: DiscussionThreadRecord) -> None:
        with self._nm_lock():
            self.discussion_threads[thread.id] = replace(thread)

    def delete_thread(self, workspace_id: str, thread_id: str) -> None:
        with self._nm_lock():
            item = self.discussion_threads.get(thread_id)
            if item and item.workspace_id == workspace_id:
                del self.discussion_threads[thread_id]
                # cascade posts
                to_delete = [p_id for p_id, p in self.discussion_posts.items() if p.thread_id == thread_id and p.workspace_id == workspace_id]
                for p_id in to_delete:
                    del self.discussion_posts[p_id]

    def list_posts(self, workspace_id: str, thread_id: str) -> list[DiscussionPostRecord]:
        with self._nm_lock():
            return [replace(p) for p in self.discussion_posts.values() if p.workspace_id == workspace_id and p.thread_id == thread_id]

    def get_post(self, workspace_id: str, post_id: str) -> DiscussionPostRecord | None:
        with self._nm_lock():
            item = self.discussion_posts.get(post_id)
            if item is None or item.workspace_id != workspace_id:
                return None
            return replace(item)

    def create_post(self, post: DiscussionPostRecord) -> None:
        with self._nm_lock():
            self.discussion_posts[post.id] = replace(post)

    def delete_post(self, workspace_id: str, post_id: str) -> None:
        with self._nm_lock():
            item = self.discussion_posts.get(post_id)
            if item and item.workspace_id == workspace_id:
                del self.discussion_posts[post_id]

    # ---- Teaching assistants ----
    def list_ta_assignments(self, workspace_id: str) -> list[TAAssignmentRecord]:
        with self._nm_lock():
            return [replace(a) for a in self.ta_assignments.values() if a.workspace_id == workspace_id]

    def get_ta_assignment(self, workspace_id: str, user_id: str) -> TAAssignmentRecord | None:
        with self._nm_lock():
            item = self.ta_assignments.get((workspace_id, user_id))
            # also support id-keyed storage
            if item is None:
                for a in self.ta_assignments.values():
                    if a.workspace_id == workspace_id and a.user_id == user_id:
                        return replace(a)
                return None
            return replace(item)

    def upsert_ta_assignment(self, assignment: TAAssignmentRecord) -> None:
        with self._nm_lock():
            self.ta_assignments[(assignment.workspace_id, assignment.user_id)] = replace(assignment)
            # also store by id for convenience
            self.ta_assignments[assignment.id] = replace(assignment)

    def delete_ta_assignment(self, workspace_id: str, user_id: str) -> None:
        with self._nm_lock():
            key = (workspace_id, user_id)
            existing = self.ta_assignments.get(key)
            if existing:
                self.ta_assignments.pop(key, None)
                self.ta_assignments.pop(existing.id, None)
            else:
                # find by scan
                for k, a in list(self.ta_assignments.items()):
                    if isinstance(a, TAAssignmentRecord) and a.workspace_id == workspace_id and a.user_id == user_id:
                        self.ta_assignments.pop(k, None)
                        self.ta_assignments.pop(a.id, None)
                        self.ta_assignments.pop((workspace_id, user_id), None)

    # ---- Onboarding ----
    def get_onboarding_progress(self, user_id: str) -> OnboardingProgressRecord | None:
        with self._nm_lock():
            item = self.onboarding_progress.get(user_id)
            return replace(item) if item else None

    def upsert_onboarding_progress(self, progress: OnboardingProgressRecord) -> None:
        with self._nm_lock():
            self.onboarding_progress[progress.user_id] = replace(progress)

    def get_onboarding_workspace_id(self, user_id: str) -> str | None:
        with self._nm_lock():
            return self.onboarding_workspaces.get(user_id)

    def set_onboarding_workspace_id(self, user_id: str, workspace_id: str) -> None:
        with self._nm_lock():
            self.onboarding_workspaces[user_id] = workspace_id

    def get_workspace(self, workspace_id: str):
        # Delegate to existing repo if present; used by onboarding service.
        with self._nm_lock():
            ws = getattr(self, "workspaces", None)
            if isinstance(ws, dict):
                return ws.get(workspace_id)
            # If workspaces was wrapped as namespace with get
            getter = getattr(ws, "get", None) if ws is not None else None
            if callable(getter):
                return getter(workspace_id)
            return None

    def create_solo_workspace(self, user) -> WorkspaceRecord:
        """Convenience for demo onboarding: creates a minimal solo workspace."""
        from datetime import datetime, timezone

        now = getattr(getattr(self, "clock", None), "now", lambda: datetime.now(timezone.utc))()
        workspace = WorkspaceRecord(
            id=new_id(),
            type="solo",
            name=f"{getattr(user, 'full_name', 'Instructor')}'s Workspace",
            slug=f"solo-{new_id()[:8]}",
            status="active",
            owner_user_id=user.id,
            timezone=getattr(user, "timezone", "UTC"),
            settings={},
            branding={},
        )
        with self._nm_lock():
            ws = getattr(self, "workspaces", None)
            if isinstance(ws, dict):
                ws[workspace.id] = workspace
            else:
                # namespace-style
                setter = getattr(ws, "__setitem__", None) if ws is not None else None
                if callable(setter):
                    ws[workspace.id] = workspace
                elif ws is not None and hasattr(ws, "workspaces") and isinstance(ws.workspaces, dict):
                    ws.workspaces[workspace.id] = workspace
                else:
                    # last resort: store on self
                    if not hasattr(self, "_solo_workspaces"):
                        self._solo_workspaces = {}
                    self._solo_workspaces[workspace.id] = workspace
        return workspace
