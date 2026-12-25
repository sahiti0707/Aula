from __future__ import annotations

from typing import TYPE_CHECKING

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.discussions.models import DiscussionPostRecord, DiscussionThreadRecord
from app.modules.discussions.repository import DiscussionRepository
from app.modules.discussions.schemas import (
    DiscussionPostCreateRequest,
    DiscussionPostPublic,
    DiscussionThreadCreateRequest,
    DiscussionThreadDetail,
    DiscussionThreadListResponse,
    DiscussionThreadPublic,
    DiscussionThreadUpdateRequest,
)

if TYPE_CHECKING:
    from app.modules.teaching_assistants.service import TeachingAssistantService


def _thread_public(record: DiscussionThreadRecord) -> DiscussionThreadPublic:
    return DiscussionThreadPublic(
        id=record.id,
        workspace_id=record.workspace_id,
        course_id=record.course_id,
        title=record.title,
        body=record.body,
        author_id=record.author_id,
        created_at=record.created_at,
        locked=record.locked,
        post_count=record.post_count,
    )


def _post_public(record: DiscussionPostRecord) -> DiscussionPostPublic:
    return DiscussionPostPublic(
        id=record.id,
        workspace_id=record.workspace_id,
        thread_id=record.thread_id,
        author_id=record.author_id,
        body=record.body,
        created_at=record.created_at,
        parent_post_id=record.parent_post_id,
    )


class DiscussionService:
    def __init__(
        self,
        repository: DiscussionRepository,
        clock: Clock,
        teaching_assistants: "TeachingAssistantService | None" = None,
    ) -> None:
        self.repository = repository
        self.clock = clock
        self.teaching_assistants = teaching_assistants

    def _can_moderate(self, context: RequestContext, course_id: str) -> bool:
        if context.is_staff:
            return True
        if self.teaching_assistants is None:
            return False
        return self.teaching_assistants.is_ta_for_course(
            context.workspace_id, context.user_id, course_id
        )

    def list_threads(
        self, context: RequestContext, *, course_id: str | None = None
    ) -> DiscussionThreadListResponse:
        # Any workspace member can read; membership is enforced by workspace_context.
        items = self.repository.list_threads(context.workspace_id, course_id=course_id)
        items.sort(key=lambda r: r.created_at, reverse=True)
        return DiscussionThreadListResponse(items=[_thread_public(i) for i in items])

    def create_thread(
        self, context: RequestContext, payload: DiscussionThreadCreateRequest
    ) -> DiscussionThreadPublic:
        now = self.clock.now()
        record = DiscussionThreadRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            course_id=payload.course_id,
            title=payload.title,
            body=payload.body,
            author_id=context.user_id,
            created_at=now,
            locked=False,
            post_count=0,
        )
        with self.repository.transaction():
            self.repository.create_thread(record)
        return _thread_public(record)

    def get_thread(self, context: RequestContext, thread_id: str) -> DiscussionThreadDetail:
        thread = self.repository.get_thread(context.workspace_id, thread_id)
        if thread is None:
            raise APIError(404, "not_found", "Discussion thread not found.")
        posts = self.repository.list_posts(context.workspace_id, thread_id)
        posts.sort(key=lambda p: p.created_at)
        return DiscussionThreadDetail(**_thread_public(thread).model_dump(), posts=[_post_public(p) for p in posts])

    def create_post(
        self, context: RequestContext, thread_id: str, payload: DiscussionPostCreateRequest
    ) -> DiscussionPostPublic:
        thread = self.repository.get_thread(context.workspace_id, thread_id)
        if thread is None:
            raise APIError(404, "not_found", "Discussion thread not found.")
        if thread.locked and not self._can_moderate(context, thread.course_id):
            raise APIError(409, "conflict", "This thread is locked.")
        if payload.parent_post_id:
            parent = self.repository.get_post(context.workspace_id, payload.parent_post_id)
            if parent is None or parent.thread_id != thread_id:
                raise APIError(404, "not_found", "Parent post not found.")
        now = self.clock.now()
        post = DiscussionPostRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            thread_id=thread_id,
            author_id=context.user_id,
            body=payload.body,
            created_at=now,
            parent_post_id=payload.parent_post_id,
        )
        with self.repository.transaction():
            self.repository.create_post(post)
            # refresh thread post count
            thread.post_count = len(self.repository.list_posts(context.workspace_id, thread_id))
            self.repository.update_thread(thread)
        return _post_public(post)

    def update_thread(
        self, context: RequestContext, thread_id: str, payload: DiscussionThreadUpdateRequest
    ) -> DiscussionThreadPublic:
        thread = self.repository.get_thread(context.workspace_id, thread_id)
        if thread is None:
            raise APIError(404, "not_found", "Discussion thread not found.")
        if not self._can_moderate(context, thread.course_id):
            raise APIError(403, "permission_denied", "You cannot moderate this thread.")
        if payload.locked is not None:
            thread.locked = payload.locked
        if payload.title is not None:
            thread.title = payload.title
        with self.repository.transaction():
            self.repository.update_thread(thread)
        return _thread_public(thread)

    def delete_post(self, context: RequestContext, thread_id: str, post_id: str) -> None:
        thread = self.repository.get_thread(context.workspace_id, thread_id)
        if thread is None:
            raise APIError(404, "not_found", "Discussion thread not found.")
        post = self.repository.get_post(context.workspace_id, post_id)
        if post is None or post.thread_id != thread_id:
            raise APIError(404, "not_found", "Post not found.")
        if post.author_id != context.user_id and not self._can_moderate(context, thread.course_id):
            raise APIError(403, "permission_denied", "You cannot delete this post.")
        with self.repository.transaction():
            self.repository.delete_post(context.workspace_id, post_id)
            thread.post_count = len(self.repository.list_posts(context.workspace_id, thread_id))
            self.repository.update_thread(thread)
