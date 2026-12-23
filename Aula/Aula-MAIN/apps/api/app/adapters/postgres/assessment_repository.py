"""PostgreSQL implementation of the AssessmentRepository contract.

Every query filters by workspace_id and RLS is configured per transaction.
Not integration-verified without PostgreSQL.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from app.kernel.context import RequestContext
from app.modules.assessments.models import (
    Assessment,
    AssessmentQuestion,
    AssessmentQuestionRecord,
    AssessmentRecord,
    Attempt,
    AttemptAnswer,
    AttemptAnswerRecord,
    AttemptQuestion,
    AttemptQuestionRecord,
    AttemptRecord,
    GradebookEntry,
    GradebookRecord,
    Question,
    QuestionRecord,
)

_active_session: ContextVar[Session | None] = ContextVar("assessment_session", default=None)


def _question_record(model: Question) -> QuestionRecord:
    return QuestionRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        course_id=model.course_id,
        type=model.type,
        body=dict(model.body),
        answer_key=model.answer_key,
        grading_mode=model.grading_mode,
        default_points=float(model.default_points),
        status=model.status,
        tags=list(model.tags),
    )


def _assessment_record(model: Assessment) -> AssessmentRecord:
    return AssessmentRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        course_id=model.course_id,
        title=model.title,
        kind=model.kind,
        status=model.status,
        available_from=model.available_from,
        available_until=model.available_until,
        duration_min=model.duration_min,
        max_attempts=model.max_attempts,
        randomize_questions=model.randomize_questions,
        randomize_options=model.randomize_options,
        scoring_policy=model.scoring_policy,
        release_policy=model.release_policy,
    )


def _attempt_record(model: Attempt) -> AttemptRecord:
    return AttemptRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        assessment_id=model.assessment_id,
        user_id=model.user_id,
        attempt_no=model.attempt_no,
        status=model.status,
        started_at=model.started_at,
        deadline_at=model.deadline_at,
        submitted_at=model.submitted_at,
        score=float(model.score) if model.score is not None else None,
        max_score=float(model.max_score),
        is_practice=model.is_practice,
        seed=model.seed,
        released_at=model.released_at,
        idempotency_key=model.idempotency_key,
    )


def _attempt_question_record(model: AttemptQuestion) -> AttemptQuestionRecord:
    return AttemptQuestionRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        attempt_id=model.attempt_id,
        source_question_id=model.source_question_id or "",
        position=model.position,
        points=float(model.points),
        snapshot=dict(model.snapshot),
    )


def _attempt_answer_record(model: AttemptAnswer) -> AttemptAnswerRecord:
    return AttemptAnswerRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        attempt_id=model.attempt_id,
        attempt_question_id=model.attempt_question_id,
        answer=model.answer,
        answer_version=model.answer_version,
        saved_at=model.saved_at,
        auto_score=float(model.auto_score) if model.auto_score is not None else None,
        manual_score=float(model.manual_score) if model.manual_score is not None else None,
        final_score=float(model.final_score) if model.final_score is not None else None,
        feedback=model.feedback,
        grading_status=model.grading_status,
    )


def _gradebook_record(session: Session, model: GradebookEntry) -> GradebookRecord:
    assessment = session.get(Assessment, model.assessment_id)
    return GradebookRecord(
        id=model.id,
        workspace_id=model.workspace_id,
        course_id=model.course_id,
        assessment_id=model.assessment_id,
        assessment_title=assessment.title if assessment is not None else "",
        user_id=model.user_id,
        score=float(model.score) if model.score is not None else None,
        max_score=float(model.max_score),
        best_attempt_id=model.best_attempt_id,
        status=model.status,
        computed_at=model.computed_at,
    )


class PostgreSQLAssessmentRepository:
    def __init__(self, session_factory: sessionmaker[Session], context: RequestContext) -> None:
        self.session_factory = session_factory
        self.context = context

    def _configure(self, session: Session) -> None:
        session.execute(
            text(
                "SELECT set_config('app.workspace_id', :workspace_id, true), "
                "set_config('app.user_id', :user_id, true)"
            ),
            {"workspace_id": self.context.workspace_id, "user_id": self.context.user_id},
        )

    @contextmanager
    def transaction(self) -> Iterator[None]:
        existing = _active_session.get()
        if existing is not None:
            yield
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

    # --- AssessmentRepository protocol ---

    def get_assessment(self, workspace_id: str, assessment_id: str) -> AssessmentRecord | None:
        with self._session() as session:
            model = session.get(Assessment, assessment_id)
            if model is None or model.workspace_id != workspace_id:
                return None
            return _assessment_record(model)

    def list_assessments(self, workspace_id: str, course_id: str) -> list[AssessmentRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(Assessment)
                .where(Assessment.workspace_id == workspace_id, Assessment.course_id == course_id)
                .order_by(Assessment.title)
            )
            return [_assessment_record(row) for row in rows]

    def get_question(self, workspace_id: str, question_id: str) -> QuestionRecord | None:
        with self._session() as session:
            model = session.get(Question, question_id)
            if model is None or model.workspace_id != workspace_id:
                return None
            return _question_record(model)

    def list_assessment_questions(
        self, workspace_id: str, assessment_id: str
    ) -> list[AssessmentQuestionRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(AssessmentQuestion)
                .where(
                    AssessmentQuestion.workspace_id == workspace_id,
                    AssessmentQuestion.assessment_id == assessment_id,
                )
                .order_by(AssessmentQuestion.position)
            )
            return [
                AssessmentQuestionRecord(
                    assessment_id=row.assessment_id,
                    question_id=row.question_id,
                    workspace_id=row.workspace_id,
                    position=row.position,
                    points=float(row.points),
                )
                for row in rows
            ]

    def list_attempts_for_user(
        self, workspace_id: str, assessment_id: str, user_id: str
    ) -> list[AttemptRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(Attempt)
                .where(
                    Attempt.workspace_id == workspace_id,
                    Attempt.assessment_id == assessment_id,
                    Attempt.user_id == user_id,
                )
                .order_by(Attempt.started_at)
            )
            return [_attempt_record(row) for row in rows]

    def get_attempt(self, workspace_id: str, attempt_id: str) -> AttemptRecord | None:
        with self._session() as session:
            model = session.get(Attempt, attempt_id)
            if model is None or model.workspace_id != workspace_id:
                return None
            return _attempt_record(model)

    def get_attempt_by_idempotency(
        self, workspace_id: str, assessment_id: str, user_id: str, key: str
    ) -> AttemptRecord | None:
        with self._session() as session:
            model = session.scalars(
                select(Attempt).where(
                    Attempt.workspace_id == workspace_id,
                    Attempt.assessment_id == assessment_id,
                    Attempt.user_id == user_id,
                    Attempt.idempotency_key == key,
                )
            ).first()
            return _attempt_record(model) if model is not None else None

    def create_attempt(
        self,
        attempt: AttemptRecord,
        questions: list[AttemptQuestionRecord],
        answers: list[AttemptAnswerRecord],
    ) -> None:
        with self._session() as session:
            session.add(
                Attempt(
                    id=attempt.id,
                    workspace_id=attempt.workspace_id,
                    assessment_id=attempt.assessment_id,
                    user_id=attempt.user_id,
                    attempt_no=attempt.attempt_no,
                    status=attempt.status,
                    started_at=attempt.started_at,
                    deadline_at=attempt.deadline_at,
                    submitted_at=attempt.submitted_at,
                    score=attempt.score,
                    max_score=attempt.max_score,
                    is_practice=attempt.is_practice,
                    seed=attempt.seed,
                    released_at=attempt.released_at,
                    idempotency_key=attempt.idempotency_key,
                )
            )
            for question in questions:
                session.add(
                    AttemptQuestion(
                        id=question.id,
                        workspace_id=question.workspace_id,
                        attempt_id=question.attempt_id,
                        source_question_id=question.source_question_id or None,
                        position=question.position,
                        points=question.points,
                        snapshot=question.snapshot,
                    )
                )
            for answer in answers:
                session.add(
                    AttemptAnswer(
                        id=answer.id,
                        workspace_id=answer.workspace_id,
                        attempt_id=answer.attempt_id,
                        attempt_question_id=answer.attempt_question_id,
                        answer=answer.answer,
                        answer_version=answer.answer_version,
                        saved_at=answer.saved_at,
                        auto_score=answer.auto_score,
                        manual_score=answer.manual_score,
                        final_score=answer.final_score,
                        feedback=answer.feedback,
                        grading_status=answer.grading_status,
                    )
                )

    def save_attempt(self, attempt: AttemptRecord) -> None:
        with self._session() as session:
            model = session.get(Attempt, attempt.id)
            if model is None or model.workspace_id != attempt.workspace_id:
                return
            model.status = attempt.status
            model.deadline_at = attempt.deadline_at
            model.submitted_at = attempt.submitted_at
            model.score = attempt.score
            model.max_score = attempt.max_score
            model.released_at = attempt.released_at

    def get_attempt_questions(
        self, workspace_id: str, attempt_id: str
    ) -> list[AttemptQuestionRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(AttemptQuestion)
                .where(
                    AttemptQuestion.workspace_id == workspace_id,
                    AttemptQuestion.attempt_id == attempt_id,
                )
                .order_by(AttemptQuestion.position)
            )
            return [_attempt_question_record(row) for row in rows]

    def get_attempt_answers(
        self, workspace_id: str, attempt_id: str
    ) -> list[AttemptAnswerRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(AttemptAnswer).where(
                    AttemptAnswer.workspace_id == workspace_id,
                    AttemptAnswer.attempt_id == attempt_id,
                )
            )
            return [_attempt_answer_record(row) for row in rows]

    def get_attempt_question(
        self, workspace_id: str, attempt_id: str, attempt_question_id: str
    ) -> AttemptQuestionRecord | None:
        with self._session() as session:
            model = session.get(AttemptQuestion, attempt_question_id)
            if model is None or model.workspace_id != workspace_id or model.attempt_id != attempt_id:
                return None
            return _attempt_question_record(model)

    def get_attempt_answer(
        self, workspace_id: str, attempt_id: str, attempt_question_id: str
    ) -> AttemptAnswerRecord | None:
        with self._session() as session:
            model = session.scalars(
                select(AttemptAnswer).where(
                    AttemptAnswer.workspace_id == workspace_id,
                    AttemptAnswer.attempt_id == attempt_id,
                    AttemptAnswer.attempt_question_id == attempt_question_id,
                )
            ).first()
            return _attempt_answer_record(model) if model is not None else None

    def save_answer(self, answer: AttemptAnswerRecord) -> None:
        with self._session() as session:
            model = session.get(AttemptAnswer, answer.id)
            if model is None or model.workspace_id != answer.workspace_id:
                return
            model.answer = answer.answer
            model.answer_version = answer.answer_version
            model.saved_at = answer.saved_at
            model.auto_score = answer.auto_score
            model.manual_score = answer.manual_score
            model.final_score = answer.final_score
            model.feedback = answer.feedback
            model.grading_status = answer.grading_status

    def get_gradebook_entry(
        self, workspace_id: str, assessment_id: str, user_id: str
    ) -> GradebookRecord | None:
        with self._session() as session:
            model = session.scalars(
                select(GradebookEntry).where(
                    GradebookEntry.workspace_id == workspace_id,
                    GradebookEntry.assessment_id == assessment_id,
                    GradebookEntry.user_id == user_id,
                )
            ).first()
            return _gradebook_record(session, model) if model is not None else None

    def upsert_gradebook_entry(self, entry: GradebookRecord) -> None:
        with self._session() as session:
            model = session.scalars(
                select(GradebookEntry).where(
                    GradebookEntry.assessment_id == entry.assessment_id,
                    GradebookEntry.user_id == entry.user_id,
                )
            ).first()
            if model is None:
                session.add(
                    GradebookEntry(
                        id=entry.id,
                        workspace_id=entry.workspace_id,
                        course_id=entry.course_id,
                        assessment_id=entry.assessment_id,
                        user_id=entry.user_id,
                        score=entry.score,
                        max_score=entry.max_score,
                        best_attempt_id=entry.best_attempt_id,
                        status=entry.status,
                        computed_at=entry.computed_at,
                    )
                )
                return
            model.score = entry.score
            model.max_score = entry.max_score
            model.best_attempt_id = entry.best_attempt_id
            model.status = entry.status
            model.computed_at = entry.computed_at

    def list_grades_for_user(self, workspace_id: str, user_id: str) -> list[GradebookRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(GradebookEntry).where(
                    GradebookEntry.workspace_id == workspace_id,
                    GradebookEntry.user_id == user_id,
                )
            )
            return [_gradebook_record(session, row) for row in rows]

    def list_grades_for_course(
        self, workspace_id: str, course_id: str
    ) -> list[GradebookRecord]:
        with self._session() as session:
            rows = session.scalars(
                select(GradebookEntry).where(
                    GradebookEntry.workspace_id == workspace_id,
                    GradebookEntry.course_id == course_id,
                )
            )
            return [_gradebook_record(session, row) for row in rows]
