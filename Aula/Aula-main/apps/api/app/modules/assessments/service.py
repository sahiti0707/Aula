from __future__ import annotations

import csv
import io
import random
from copy import deepcopy
from datetime import datetime, timedelta
from uuid import uuid4

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.access import AccessService
from app.modules.assessments.grading import ObjectiveGrader, QuestionTypeRegistry
from app.modules.assessments.models import (
    AssessmentRecord,
    AttemptAnswerRecord,
    AttemptQuestionRecord,
    AttemptRecord,
    GradebookRecord,
)
from app.modules.assessments.repository import AssessmentRepository
from app.modules.assessments.schemas import (
    AnswerResultPublic,
    AnswerSaveRequest,
    AnswerSaveResponse,
    AssessmentsResponse,
    AssessmentStatusResponse,
    AssessmentSummary,
    AttemptDetailResponse,
    AttemptPublic,
    AttemptQuestionPublic,
    GradebookEntryPublic,
    GradebookResponse,
    SavedAnswerPublic,
    SubmissionResponse,
)
from app.modules.courses import CourseService
from app.modules.entitlements import EntitlementService


def compute_deadline(
    started_at: datetime, duration_min: int | None, available_until: datetime | None
) -> datetime | None:
    duration_deadline = (
        started_at + timedelta(minutes=duration_min) if duration_min is not None else None
    )
    candidates = [value for value in (duration_deadline, available_until) if value is not None]
    return min(candidates) if candidates else None


class AssessmentService:
    def __init__(
        self,
        repository: AssessmentRepository,
        courses: CourseService,
        access: AccessService,
        entitlements: EntitlementService,
        clock: Clock,
        grader: ObjectiveGrader | None = None,
    ) -> None:
        self.repository = repository
        self.courses = courses
        self.access = access
        self.entitlements = entitlements
        self.clock = clock
        self.grader = grader or ObjectiveGrader()

    @staticmethod
    def question_types():
        return QuestionTypeRegistry.list()

    def list_assessments(self, context: RequestContext, course_id: str) -> AssessmentsResponse:
        self.courses.get_course(context, course_id)
        items = []
        for assessment in self.repository.list_assessments(context.workspace_id, course_id):
            if not context.is_staff and assessment.status != "published":
                continue
            items.append(self._summary(context, assessment))
        return AssessmentsResponse(items=items)

    def get_assessment(self, context: RequestContext, assessment_id: str) -> AssessmentSummary:
        assessment = self._learner_assessment(context, assessment_id)
        return self._summary(context, assessment)

    def status(self, context: RequestContext, assessment_id: str) -> AssessmentStatusResponse:
        assessment = self._learner_assessment(context, assessment_id)
        self._require_learner(context)
        now = self.clock.now()
        attempts = self.repository.list_attempts_for_user(
            context.workspace_id, assessment_id, context.user_id
        )
        open_attempt = next((item for item in attempts if item.status == "in_progress"), None)
        if open_attempt is not None and self._expire_if_needed(open_attempt, now):
            open_attempt = None
            attempts = self.repository.list_attempts_for_user(
                context.workspace_id, assessment_id, context.user_id
            )
        used = sum(not item.is_practice for item in attempts)
        can_start, reason = self._can_start(assessment, open_attempt, used, now)
        return AssessmentStatusResponse(
            attempts_used=used,
            max_attempts=assessment.max_attempts,
            can_start=can_start,
            reason=reason,
            open_attempt_id=open_attempt.id if open_attempt else None,
            server_time=now,
        )

    def start_attempt(
        self,
        context: RequestContext,
        assessment_id: str,
        *,
        practice: bool,
        idempotency_key: str | None,
    ) -> tuple[AttemptDetailResponse, bool]:
        self._require_learner(context)
        self.entitlements.require_enabled(context, "assessments.timed")
        with self.repository.transaction():
            assessment = self._learner_assessment(context, assessment_id)
            now = self.clock.now()
            if idempotency_key:
                existing = self.repository.get_attempt_by_idempotency(
                    context.workspace_id, assessment_id, context.user_id, idempotency_key
                )
                if existing is not None:
                    if existing.is_practice != practice:
                        raise APIError(
                            409,
                            "conflict",
                            "The idempotency key was already used with different parameters.",
                        )
                    self._expire_if_needed(existing, now)
                    return self._detail(existing), False

            attempts = self.repository.list_attempts_for_user(
                context.workspace_id, assessment_id, context.user_id
            )
            open_attempt = next((item for item in attempts if item.status == "in_progress"), None)
            if open_attempt is not None:
                if not self._expire_if_needed(open_attempt, now):
                    return self._detail(open_attempt), False
                attempts = self.repository.list_attempts_for_user(
                    context.workspace_id, assessment_id, context.user_id
                )
            used = sum(not item.is_practice for item in attempts)
            can_start, reason = self._can_start(assessment, None, used, now)
            if not can_start:
                code = "attempt_limit_reached" if reason == "attempt_limit_reached" else "conflict"
                raise APIError(409, code, "A new attempt cannot be started.", {"reason": reason})

            links = self.repository.list_assessment_questions(context.workspace_id, assessment_id)
            if not links:
                raise APIError(409, "conflict", "The assessment has no questions.")
            attempt_id = new_id()
            seed = uuid4().int % 2_147_483_647
            snapshots: list[AttemptQuestionRecord] = []
            for link in links:
                question = self.repository.get_question(context.workspace_id, link.question_id)
                if question is None or question.status != "approved":
                    raise APIError(409, "conflict", "An attached question is not available.")
                snapshots.append(
                    AttemptQuestionRecord(
                        id=new_id(),
                        workspace_id=context.workspace_id,
                        attempt_id=attempt_id,
                        source_question_id=question.id,
                        position=link.position,
                        points=link.points,
                        snapshot={
                            "type": question.type,
                            "grading_mode": question.grading_mode,
                            "body": deepcopy(question.body),
                            "answer_key": deepcopy(question.answer_key),
                        },
                    )
                )
            if assessment.randomize_questions:
                random.Random(seed).shuffle(snapshots)
            for position, snapshot in enumerate(snapshots, start=1):
                snapshot.position = position
                if assessment.randomize_options and isinstance(
                    snapshot.snapshot["body"].get("options"), list
                ):
                    random.Random(seed + position).shuffle(snapshot.snapshot["body"]["options"])

            attempt = AttemptRecord(
                id=attempt_id,
                workspace_id=context.workspace_id,
                assessment_id=assessment_id,
                user_id=context.user_id,
                attempt_no=max((item.attempt_no for item in attempts), default=0) + 1,
                status="in_progress",
                started_at=now,
                deadline_at=compute_deadline(
                    now, assessment.duration_min, assessment.available_until
                ),
                submitted_at=None,
                score=None,
                max_score=sum(item.points for item in snapshots),
                is_practice=practice,
                seed=seed,
                released_at=None,
                idempotency_key=idempotency_key,
            )
            answers = [
                AttemptAnswerRecord(
                    id=new_id(),
                    workspace_id=context.workspace_id,
                    attempt_id=attempt_id,
                    attempt_question_id=question.id,
                    answer=None,
                    answer_version=0,
                    saved_at=None,
                )
                for question in snapshots
            ]
            self.repository.create_attempt(attempt, snapshots, answers)
            return self._detail(attempt), True

    def get_attempt(self, context: RequestContext, attempt_id: str) -> AttemptDetailResponse:
        with self.repository.transaction():
            attempt = self._readable_attempt(context, attempt_id)
            self._expire_if_needed(attempt, self.clock.now())
            return self._detail(attempt)

    def save_answer(
        self,
        context: RequestContext,
        attempt_id: str,
        attempt_question_id: str,
        payload: AnswerSaveRequest,
    ) -> AnswerSaveResponse:
        with self.repository.transaction():
            attempt = self._owned_attempt(context, attempt_id)
            now = self.clock.now()
            if attempt.status != "in_progress":
                raise APIError(410, "attempt_closed", "This attempt is closed.")
            if self._expire_if_needed(attempt, now):
                raise APIError(
                    410,
                    "attempt_closed",
                    "The server deadline passed; the attempt was auto-submitted.",
                    {"deadline_at": attempt.deadline_at, "server_time": now},
                )
            question = self.repository.get_attempt_question(
                context.workspace_id, attempt_id, attempt_question_id
            )
            answer = self.repository.get_attempt_answer(
                context.workspace_id, attempt_id, attempt_question_id
            )
            if question is None or answer is None:
                raise APIError(404, "not_found", "Attempt question not found.")
            expected = answer.answer_version + 1
            if payload.version != expected:
                raise APIError(
                    409,
                    "stale_version",
                    "The answer version is stale or skips a version.",
                    {
                        "current_version": answer.answer_version,
                        "expected_version": expected,
                        "received_version": payload.version,
                    },
                )
            answer.answer = payload.answer
            answer.answer_version = payload.version
            answer.saved_at = now
            self.repository.save_answer(answer)
            return AnswerSaveResponse(
                attempt_id=attempt_id,
                attempt_question_id=attempt_question_id,
                version=answer.answer_version,
                saved_at=now,
                deadline_at=attempt.deadline_at,
                server_time=now,
            )

    def submit(self, context: RequestContext, attempt_id: str) -> SubmissionResponse:
        with self.repository.transaction():
            attempt = self._owned_attempt(context, attempt_id)
            now = self.clock.now()
            if attempt.status == "in_progress":
                expired = attempt.deadline_at is not None and now >= attempt.deadline_at
                self._submit_locked(attempt, auto=expired, now=now)
            return self._submission(attempt)

    def result(self, context: RequestContext, attempt_id: str) -> SubmissionResponse:
        with self.repository.transaction():
            attempt = self._readable_attempt(context, attempt_id)
            self._expire_if_needed(attempt, self.clock.now())
            if attempt.submitted_at is None:
                raise APIError(409, "conflict", "The attempt has not been submitted.")
            if attempt.released_at is None and not context.is_staff:
                raise APIError(403, "permission_denied", "The result has not been released.")
            return self._submission(attempt, include_unreleased=context.is_staff)

    def my_grades(self, context: RequestContext) -> GradebookResponse:
        records = self.repository.list_grades_for_user(context.workspace_id, context.user_id)
        return GradebookResponse(items=[self._grade_public(item) for item in records])

    def course_gradebook(self, context: RequestContext, course_id: str) -> GradebookResponse:
        if not context.can("grade.read"):
            raise APIError(403, "permission_denied", "You cannot read this gradebook.")
        self.courses.get_course(context, course_id)
        records = self.repository.list_grades_for_course(context.workspace_id, course_id)
        return GradebookResponse(items=[self._grade_public(item) for item in records])

    def leaderboard(self, context: RequestContext, course_id: str) -> list[dict]:
        """Return course leaderboard sorted by score (descending)."""
        if not context.is_staff:
            raise APIError(403, "permission_denied", "Only staff can view leaderboards.")
        self.courses.get_course(context, course_id)
        records = self.repository.list_grades_for_course(context.workspace_id, course_id)
        result = []
        for r in records:
            percentage = round(r.score * 100 / r.max_score, 1) if r.score is not None else None
            result.append({
                "user_id": r.user_id,
                "username": r.user_id,
                "score": r.score,
                "max_score": r.max_score,
                "percentage": percentage,
                "assessment_id": r.assessment_id,
            })
        return result

    def export_gradebook_csv(self, context: RequestContext, course_id: str) -> str:
        """Export the course gradebook as CSV (faculty/staff only)."""
        if not context.can("grade.read"):
            raise APIError(403, "permission_denied", "You cannot export this gradebook.")
        self.courses.get_course(context, course_id)
        records = self.repository.list_grades_for_course(context.workspace_id, course_id)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "Student ID",
                "Assessment ID",
                "Assessment",
                "Score",
                "Max Score",
                "Percent",
                "Status",
                "Computed At",
            ]
        )
        for record in records:
            percent = (
                round(record.score * 100 / record.max_score, 1)
                if record.score is not None and record.max_score
                else ""
            )
            writer.writerow(
                [
                    record.user_id,
                    record.assessment_id,
                    record.assessment_title,
                    "" if record.score is None else record.score,
                    record.max_score,
                    percent,
                    record.status,
                    record.computed_at.isoformat(),
                ]
            )
        return output.getvalue()

    def _learner_assessment(self, context: RequestContext, assessment_id: str) -> AssessmentRecord:
        assessment = self.repository.get_assessment(context.workspace_id, assessment_id)
        if assessment is None or assessment.status != "published":
            raise APIError(404, "not_found", "Assessment not found.")
        self.courses.get_course(context, assessment.course_id)
        return assessment

    @staticmethod
    def _require_learner(context: RequestContext) -> None:
        if not context.can("assessment.attempt"):
            raise APIError(403, "permission_denied", "Only learners can attempt assessments.")

    def _owned_attempt(self, context: RequestContext, attempt_id: str) -> AttemptRecord:
        self._require_learner(context)
        attempt = self.repository.get_attempt(context.workspace_id, attempt_id)
        if attempt is None or attempt.user_id != context.user_id:
            raise APIError(404, "not_found", "Attempt not found.")
        assessment = self.repository.get_assessment(context.workspace_id, attempt.assessment_id)
        if assessment is None:
            raise APIError(404, "not_found", "Attempt not found.")
        self.access.require(context, assessment.course_id)
        return attempt

    def _readable_attempt(self, context: RequestContext, attempt_id: str) -> AttemptRecord:
        attempt = self.repository.get_attempt(context.workspace_id, attempt_id)
        if attempt is None:
            raise APIError(404, "not_found", "Attempt not found.")
        if attempt.user_id != context.user_id and not context.can("grade.read"):
            raise APIError(404, "not_found", "Attempt not found.")
        return attempt

    def _expire_if_needed(self, attempt: AttemptRecord, now: datetime) -> bool:
        if (
            attempt.status == "in_progress"
            and attempt.deadline_at is not None
            and now >= attempt.deadline_at
        ):
            self._submit_locked(attempt, auto=True, now=now)
            return True
        return False

    def _submit_locked(self, attempt: AttemptRecord, *, auto: bool, now: datetime) -> None:
        assessment = self.repository.get_assessment(attempt.workspace_id, attempt.assessment_id)
        if assessment is None:
            raise APIError(404, "not_found", "Assessment not found.")
        questions = self.repository.get_attempt_questions(attempt.workspace_id, attempt.id)
        answers = {
            answer.attempt_question_id: answer
            for answer in self.repository.get_attempt_answers(attempt.workspace_id, attempt.id)
        }
        needs_review = False
        for question in questions:
            answer = answers[question.id]
            outcome = self.grader.grade(question.snapshot, answer.answer, question.points)
            answer.auto_score = outcome.score if outcome.status == "auto_graded" else None
            answer.final_score = outcome.score
            answer.grading_status = outcome.status
            self.repository.save_answer(answer)
            needs_review = needs_review or outcome.status == "needs_review"

        attempt.score = round(sum(answer.final_score or 0 for answer in answers.values()), 2)
        attempt.submitted_at = attempt.deadline_at if auto else now
        attempt.status = "auto_submitted" if auto else ("grading" if needs_review else "graded")
        if assessment.release_policy == "immediate" and not needs_review:
            attempt.released_at = attempt.submitted_at
        else:
            attempt.released_at = None
        self.repository.save_attempt(attempt)
        if not attempt.is_practice:
            self._upsert_gradebook(attempt, assessment, needs_review)

    def _upsert_gradebook(
        self, attempt: AttemptRecord, assessment: AssessmentRecord, needs_review: bool
    ) -> None:
        existing = self.repository.get_gradebook_entry(
            attempt.workspace_id, attempt.assessment_id, attempt.user_id
        )
        entry = GradebookRecord(
            id=existing.id if existing else new_id(),
            workspace_id=attempt.workspace_id,
            course_id=assessment.course_id,
            assessment_id=assessment.id,
            assessment_title=assessment.title,
            user_id=attempt.user_id,
            score=attempt.score,
            max_score=attempt.max_score,
            best_attempt_id=attempt.id,
            status=(
                "pending_review"
                if needs_review
                else ("released" if attempt.released_at is not None else "pending_release")
            ),
            computed_at=attempt.submitted_at or self.clock.now(),
        )
        self.repository.upsert_gradebook_entry(entry)

    def _detail(self, attempt: AttemptRecord) -> AttemptDetailResponse:
        questions = self.repository.get_attempt_questions(attempt.workspace_id, attempt.id)
        answers = {
            answer.attempt_question_id: answer
            for answer in self.repository.get_attempt_answers(attempt.workspace_id, attempt.id)
        }
        return AttemptDetailResponse(
            attempt=AttemptPublic(
                id=attempt.id,
                assessment_id=attempt.assessment_id,
                attempt_no=attempt.attempt_no,
                status=attempt.status,
                started_at=attempt.started_at,
                deadline_at=attempt.deadline_at,
                submitted_at=attempt.submitted_at,
                score=attempt.score if attempt.released_at is not None else None,
                max_score=attempt.max_score,
                is_practice=attempt.is_practice,
                server_time=self.clock.now(),
            ),
            questions=[
                AttemptQuestionPublic(
                    id=question.id,
                    source_question_id=question.source_question_id,
                    type=question.snapshot["type"],
                    position=question.position,
                    points=question.points,
                    body=question.snapshot["body"],
                    answer=SavedAnswerPublic(
                        answer=answers[question.id].answer,
                        version=answers[question.id].answer_version,
                        saved_at=answers[question.id].saved_at,
                    ),
                )
                for question in sorted(questions, key=lambda item: item.position)
            ],
        )

    def _submission(
        self, attempt: AttemptRecord, *, include_unreleased: bool = False
    ) -> SubmissionResponse:
        assert attempt.submitted_at is not None
        questions = self.repository.get_attempt_questions(attempt.workspace_id, attempt.id)
        points = {question.id: question.points for question in questions}
        answers = self.repository.get_attempt_answers(attempt.workspace_id, attempt.id)
        released = attempt.released_at is not None
        show_scores = released or include_unreleased
        needs_review = any(answer.grading_status == "needs_review" for answer in answers)
        return SubmissionResponse(
            attempt_id=attempt.id,
            status=attempt.status,
            submitted_at=attempt.submitted_at,
            score=attempt.score if show_scores else None,
            max_score=attempt.max_score,
            grading_status="needs_review" if needs_review else "complete",
            released=released,
            answers=[
                AnswerResultPublic(
                    attempt_question_id=answer.attempt_question_id,
                    score=answer.final_score if show_scores else None,
                    grading_status=answer.grading_status,
                    is_correct=(
                        answer.final_score == points[answer.attempt_question_id]
                        if show_scores and answer.grading_status != "needs_review"
                        else None
                    ),
                    feedback=answer.feedback if show_scores else None,
                )
                for answer in answers
            ],
        )

    def _summary(self, context: RequestContext, assessment: AssessmentRecord) -> AssessmentSummary:
        links = self.repository.list_assessment_questions(context.workspace_id, assessment.id)
        return AssessmentSummary(
            id=assessment.id,
            course_id=assessment.course_id,
            title=assessment.title,
            kind=assessment.kind,
            status=assessment.status,
            available_from=assessment.available_from,
            available_until=assessment.available_until,
            duration_min=assessment.duration_min,
            max_attempts=assessment.max_attempts,
            question_count=len(links),
            total_points=sum(link.points for link in links),
            release_policy=assessment.release_policy,
        )

    @staticmethod
    def _can_start(
        assessment: AssessmentRecord,
        open_attempt: AttemptRecord | None,
        attempts_used: int,
        now: datetime,
    ) -> tuple[bool, str | None]:
        if open_attempt is not None:
            return False, "resume_open_attempt"
        if assessment.available_from and now < assessment.available_from:
            return False, "not_yet_available"
        if assessment.available_until and now >= assessment.available_until:
            return False, "assessment_closed"
        if assessment.max_attempts is not None and attempts_used >= assessment.max_attempts:
            return False, "attempt_limit_reached"
        return True, None

    @staticmethod
    def _grade_public(record: GradebookRecord) -> GradebookEntryPublic:
        return GradebookEntryPublic(
            id=record.id,
            course_id=record.course_id,
            assessment_id=record.assessment_id,
            assessment_title=record.assessment_title,
            user_id=record.user_id,
            score=record.score,
            max_score=record.max_score,
            best_attempt_id=record.best_attempt_id,
            status=record.status,
            computed_at=record.computed_at,
        )

    def leaderboard(self, context: RequestContext, course_id: str) -> list[dict]:
        """Return course leaderboard sorted by score (descending)."""
        if not context.is_staff:
            raise APIError(403, "permission_denied", "Only staff can view leaderboards.")
        self.courses.get_course(context, course_id)
        records = self.repository.list_grades_for_course(context.workspace_id, course_id)
        result = []
        for r in records:
            percentage = round(r.score * 100 / r.max_score, 1) if r.score is not None else None
            result.append({
                "user_id": r.user_id,
                "username": r.user_id,
                "score": r.score,
                "max_score": r.max_score,
                "percentage": percentage,
                "assessment_id": r.assessment_id,
            })
        return result

    def leaderboard(self, context: RequestContext, course_id: str) -> list[dict]:
        """Return course leaderboard sorted by score (descending)."""
        if not context.is_staff:
            raise APIError(403, "permission_denied", "Only staff can view leaderboards.")
        self.courses.get_course(context, course_id)
        records = self.repository.list_grades_for_course(context.workspace_id, course_id)
        result = []
        for r in records:
            percentage = round(r.score * 100 / r.max_score, 1) if r.score is not None else None
            result.append({
                "user_id": r.user_id,
                "username": r.user_id,
                "score": r.score,
                "max_score": r.max_score,
                "percentage": percentage,
                "assessment_id": r.assessment_id,
            })
        return result
