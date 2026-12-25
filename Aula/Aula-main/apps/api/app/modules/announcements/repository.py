from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.announcements.models import AnnouncementRecord


class AnnouncementRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def list_announcements(
        self, workspace_id: str, *, course_id: str | None = None, include_drafts: bool = False
    ) -> list[AnnouncementRecord]: ...

    def get_announcement(self, workspace_id: str, announcement_id: str) -> AnnouncementRecord | None: ...

    def create_announcement(self, announcement: AnnouncementRecord) -> None: ...

    def update_announcement(self, announcement: AnnouncementRecord) -> None: ...

    def delete_announcement(self, workspace_id: str, announcement_id: str) -> None: ...
