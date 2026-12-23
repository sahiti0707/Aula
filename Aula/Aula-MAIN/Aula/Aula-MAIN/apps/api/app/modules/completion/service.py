from __future__ import annotations

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.assessments import AssessmentService
from app.modules.completion.models import CompletionRuleRecord
from app.modules.completion.repository import CompletionRepository
from app.modules.completion.schemas import (
    CompletionRulePublic,
    CompletionRuleUpsert,
    CompletionStatusPublic,
)
from app.modules.courses import CourseService
from app.modules.learning import LearningService


def _rule_public(rule: CompletionRuleRecord) -> CompletionRulePublic:
    return CompletionRulePublic(
        id=rule.id,
        course_id=rule.course_id,
        min_progress_pct=rule.min_progress_pct,
        require_all_lessons=rule.require_all_lessons,
        require_all_assessments=rule.require_all_assessments,
        created_at=rule.created_at,
        updated_at=rule.updated_at,
    )


class CompletionService:
    def __init__(
        self,
        repository: CompletionRepository,
        courses: CourseService,
        learning: LearningService,
        assessments: AssessmentService,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.courses = courses
        self.learning = learning
        self.assessments = assessments
        self.clock = clock

    def get_rule(
        self, context: RequestContext, course_id: str
    ) -> CompletionRulePublic | None:
        self.courses.get_course(context, course_id)
        rule = self.repository.get_completion_rule(context.workspace_id, course_id)
        return _rule_public(rule) if rule else None

    def configure(
        self, context: RequestContext, course_id: str, payload: CompletionRuleUpsert
    ) -> CompletionRulePublic:
        if not context.can("course.manage"):
            raise APIError(
                403, "permission_denied", "You cannot configure completion rules."
            )
        self.courses.get_course(context, course_id)
        now = self.clock.now()
        existing = self.repository.get_completion_rule(context.workspace_id, course_id)
        rule = CompletionRuleRecord(
            id=existing.id if existing else new_id(),
            workspace_id=context.workspace_id,
            course_id=course_id,
            min_progress_pct=payload.min_progress_pct,
            require_all_lessons=payload.require_all_lessons,
            require_all_assessments=payload.require_all_assessments,
            created_at=existing.created_at if existing else now,
            updated_at=now if existing else None,
        )
        with self.repository.transaction():
            self.repository.upsert_completion_rule(rule)
        return _rule_public(rule)

    def status(self, context: RequestContext, course_id: str) -> CompletionStatusPublic:
        if not context.can("course.learn"):
            raise APIError(
                403, "permission_denied", "Only learners have completion status."
            )
        self.courses.get_course(context, course_id)
        rule = self.repository.get_completion_rule(context.workspace_id, course_id)
        min_progress = rule.min_progress_pct if rule else 100.0
        require_lessons = rule.require_all_lessons if rule else True
        require_assessments = rule.require_all_assessments if rule else False

        progress = self.learning.progress_percent(context, course_id)

        published = [
            item
            for item in self.assessments.list_assessments(context, course_id).items
            if item.status == "published"
        ]
        completed_assessments = 0
        for assessment in published:
            attempts = self.assessments.repository.list_attempts_for_user(
                context.workspace_id, assessment.id, context.user_id
            )
            if any(item.status != "in_progress" for item in attempts):
                completed_assessments += 1

        progress_ok = progress >= min_progress
        lessons_ok = (not require_lessons) or progress >= 100
        assessments_ok = (
            not require_assessments
        ) or completed_assessments >= len(published)

        reason: str | None = None
        if not progress_ok:
            reason = "progress_below_minimum"
        elif not lessons_ok:
            reason = "lessons_incomplete"
        elif not assessments_ok:
            reason = "assessments_incomplete"

        return CompletionStatusPublic(
            course_id=course_id,
            progress_percent=progress,
            min_progress_pct=min_progress,
            require_all_lessons=require_lessons,
            require_all_assessments=require_assessments,
            assessments_completed=completed_assessments,
            assessments_required=len(published),
            completed=reason is None,
            reason=reason,
        )
