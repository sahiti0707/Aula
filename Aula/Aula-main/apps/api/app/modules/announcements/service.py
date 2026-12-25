from __future__ import annotations

from typing import TYPE_CHECKING

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.announcements.models import AnnouncementRecord
from app.modules.announcements.repository import AnnouncementRepository
from app.modules.announcements.schemas import (
    AnnouncementCreateRequest,
    AnnouncementListResponse,
    AnnouncementPublic,
    AnnouncementUpdateRequest,
)

if TYPE_CHECKING:
    from app.modules.teaching_assistants.service import TeachingAssistantService


def _public(record: AnnouncementRecord) -> AnnouncementPublic:
    return AnnouncementPublic(
        id=record.id,
        workspace_id=record.workspace_id,
        course_id=record.course_id,
        title=record.title,
        body=record.body,
        status=record.status,
        pinned=record.pinned,
        author_id=record.author_id,
        created_at=record.created_at,
        published_at=record.published_at,
    )


class AnnouncementService:
    def __init__(
        self,
        repository: AnnouncementRepository,
        clock: Clock,
        teaching_assistants: "TeachingAssistantService | None" = None,
    ) -> None:
        self.repository = repository
        self.clock = clock
        self.teaching_assistants = teaching_assistants

    def _can_write(self, context: RequestContext, course_id: str | None) -> bool:
        if context.is_staff:
            return True
        if self.teaching_assistants is None:
            return False
        if course_id:
            return self.teaching_assistants.is_ta_for_course(
                context.workspace_id, context.user_id, course_id
            )
        # Workspace-wide announcements: only staff (or TA not allowed without course scope)
        return False

    def _can_manage_existing(self, context: RequestContext, record: AnnouncementRecord) -> bool:
        return self._can_write(context, record.course_id)

    def list_announcements(
        self, context: RequestContext, *, course_id: str | None = None
    ) -> AnnouncementListResponse:
        include_drafts = context.is_staff
        if not include_drafts and self.teaching_assistants is not None:
            # TAs can see drafts for courses they assist.
            if course_id:
                include_drafts = self.teaching_assistants.is_ta_for_course(
                    context.workspace_id, context.user_id, course_id
                )
            else:
                # For workspace-wide listing, only show drafts if staff; TA without course scope sees published only.
                include_drafts = False
        items = self.repository.list_announcements(
            context.workspace_id, course_id=course_id, include_drafts=include_drafts
        )
        # If requester is a TA listing without course_id, also include drafts for their TA courses.
        if not context.is_staff and self.teaching_assistants is not None and course_id is None:
            all_items = self.repository.list_announcements(
                context.workspace_id, course_id=None, include_drafts=True
            )
            visible = []
            for item in all_items:
                if item.status == "published":
                    visible.append(item)
                elif item.course_id and self.teaching_assistants.is_ta_for_course(
                    context.workspace_id, context.user_id, item.course_id
                ):
                    visible.append(item)
            items = visible
        # Sort: pinned first, then newest
        items.sort(key=lambda r: (not r.pinned, r.created_at), reverse=False)
        # The sort above puts pinned False first when reversed oddly; do explicit sort:
        items.sort(key=lambda r: r.created_at, reverse=True)
        items.sort(key=lambda r: not r.pinned)
        return AnnouncementListResponse(items=[_public(item) for item in items])

    def create_announcement(
        self, context: RequestContext, payload: AnnouncementCreateRequest
    ) -> AnnouncementPublic:
        if not self._can_write(context, payload.course_id):
            raise APIError(
                403,
                "permission_denied",
                "You cannot create announcements for this scope.",
            )
        now = self.clock.now()
        status = payload.status
        published_at = now if status == "published" else None
        record = AnnouncementRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            course_id=payload.course_id,
            title=payload.title,
            body=payload.body,
            status=status,
            pinned=payload.pinned,
            author_id=context.user_id,
            created_at=now,
            published_at=published_at,
        )
        with self.repository.transaction():
            self.repository.create_announcement(record)
        return _public(record)

    def get_announcement(self, context: RequestContext, announcement_id: str) -> AnnouncementPublic:
        record = self.repository.get_announcement(context.workspace_id, announcement_id)
        if record is None:
            raise APIError(404, "not_found", "Announcement not found.")
        if record.status != "published" and not self._can_manage_existing(context, record):
            # Non-staff/non-TA should not see drafts.
            raise APIError(404, "not_found", "Announcement not found.")
        return _public(record)

    def update_announcement(
        self,
        context: RequestContext,
        announcement_id: str,
        payload: AnnouncementUpdateRequest,
    ) -> AnnouncementPublic:
        record = self.repository.get_announcement(context.workspace_id, announcement_id)
        if record is None:
            raise APIError(404, "not_found", "Announcement not found.")
        if not self._can_manage_existing(context, record):
            raise APIError(403, "permission_denied", "You cannot update this announcement.")
        if payload.title is not None:
            record.title = payload.title
        if payload.body is not None:
            record.body = payload.body
        if payload.pinned is not None:
            record.pinned = payload.pinned
        if payload.status is not None:
            if payload.status == "published" and record.status != "published":
                record.published_at = self.clock.now()
            record.status = payload.status
            if payload.status == "draft":
                record.published_at = None
        with self.repository.transaction():
            self.repository.update_announcement(record)
        return _public(record)

    def delete_announcement(self, context: RequestContext, announcement_id: str) -> None:
        record = self.repository.get_announcement(context.workspace_id, announcement_id)
        if record is None:
            raise APIError(404, "not_found", "Announcement not found.")
        if not self._can_manage_existing(context, record):
            raise APIError(403, "permission_denied", "You cannot delete this announcement.")
        with self.repository.transaction():
            self.repository.delete_announcement(context.workspace_id, announcement_id)
