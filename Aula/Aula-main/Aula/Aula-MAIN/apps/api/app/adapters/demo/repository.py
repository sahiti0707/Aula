from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timedelta
from functools import wraps
from threading import RLock

from app.adapters.payments.mock_gateway import WEBHOOK_SECRET
from app.kernel.clock import Clock
from app.modules.access.models import AccessGrantRecord, EnrollmentRecord
from app.modules.admin.models import AuditLogRecord, UsageMetricRecord
from app.modules.ai_assistant.models import (
    AIChatMessageRecord,
    AIChatSessionRecord,
    AIExamRequestRecord,
    AISummaryRecord,
    GeneratedExamRecord,
    GeneratedQuestionRecord,
)
from app.modules.assessments.models import (
    AssessmentQuestionRecord,
    AssessmentRecord,
    AttemptAnswerRecord,
    AttemptQuestionRecord,
    AttemptRecord,
    GradebookRecord,
    QuestionRecord,
)
from app.modules.billing.models import InvoiceRecord, PlanPriceRecord, SubscriptionRecord
from app.modules.catalog.models import ProductRecord
from app.modules.certificates.models import CertificateRecord
from app.modules.commerce.models import OrderItemRecord, OrderRecord
from app.modules.completion.models import CompletionRuleRecord
from app.modules.courses.models import CourseRecord, LessonRecord, LiveSessionRecord, ModuleRecord
from app.modules.demo import constants as ids
from app.modules.entitlements.models import FeatureRecord
from app.modules.groups.models import GroupMembershipRecord, GroupRecord
from app.modules.identity.models import SessionRecord, UserRecord
from app.modules.learning.models import LessonProgressRecord
from app.modules.materials.models import MaterialAccessRecord, MaterialRecord
from app.modules.mfa.models import MFASecretRecord
from app.modules.payments.models import PaymentRecord, RefundRecord, WebhookEventRecord
from app.modules.workspaces.models import (
    InvitationRecord,
    MemberRecord,
    MembershipRecord,
    RoleRecord,
    WorkspaceRecord,
)


def synchronized(method: Callable) -> Callable:
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)

    return wrapper


class InMemoryDemoRepository:
    """Process-local demo adapter implementing every repository protocol.

    It is intentionally not shared across workers and loses changes on restart.
    Compound writes use a reentrant lock to mirror a database transaction seam.
    """

    def __init__(self, clock: Clock) -> None:
        self.clock = clock
        self._lock = RLock()
        self.reset_demo()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self._lock:
            # Snapshot mutable collections touched by compound writes.
            classrooms_snapshot = dict(self.classrooms)
            memberships_snapshot = dict(self.classroom_memberships)
            completion_snapshot = dict(self.completion_rules)
            try:
                yield
            except Exception:
                self.classrooms.clear()
                self.classrooms.update(classrooms_snapshot)
                self.classroom_memberships.clear()
                self.classroom_memberships.update(memberships_snapshot)
                self.completion_rules.clear()
                self.completion_rules.update(completion_snapshot)
                raise

    @synchronized
    def reset_demo(self) -> None:

    def create_cloned_course(self, course: CourseRecord) -> None:
    self.clone_courses[course.id] = course
    self.users: dict[str, UserRecord] = {}
    self.sessions: dict[str, SessionRecord] = {}
    self.workspaces: dict[str, WorkspaceRecord] = {}
    self.roles: dict[str, RoleRecord] = {}
        self.memberships: dict[str, MembershipRecord] = {}
        self.invitations: dict[str, InvitationRecord] = {}
        self.courses: dict[str, CourseRecord] = {}
        self.order_items: dict[str, OrderItemRecord] = {}
        self.modules: dict[str, ModuleRecord] = {}
        self.lessons: dict[str, LessonRecord] = {}
        self.live_sessions: dict[str, LiveSessionRecord] = {}
        self.enrollments: dict[str, EnrollmentRecord] = {}
        self.access_grants: dict[str, AccessGrantRecord] = {}
        self.progress: dict[str, LessonProgressRecord] = {}
        self.materials: dict[str, MaterialRecord] = {}
        self.material_access: dict[str, MaterialAccessRecord] = {}
        self.ai_exam_requests: dict[str, AIExamRequestRecord] = {}
        self.ai_generated_exams: dict[str, GeneratedExamRecord] = {}
        self.ai_generated_questions: dict[str, GeneratedQuestionRecord] = {}
        self.ai_chat_sessions: dict[str, AIChatSessionRecord] = {}
        self.ai_chat_messages: dict[str, AIChatMessageRecord] = {}
        self.ai_summaries: dict[str, AISummaryRecord] = {}
        self.mfa_secrets: dict[str, MFASecretRecord] = {}
        self.audit_logs: dict[str, AuditLogRecord] = {}
        self.usage_metrics: dict[str, UsageMetricRecord] = {}
        self.classrooms: dict[str, GroupRecord] = {}
        self.classroom_memberships: dict[str, GroupMembershipRecord] = {}
        self.completion_rules: dict[str, CompletionRuleRecord] = {}
        self.catalog: dict[str, CourseRecord] = {}
        self.commerce: dict[str, OrderRecord] = {}
        self.billing: dict[str, InvoiceRecord] = {}
        self.certificates: dict[str, CertificateRecord] = {}
        self.payments: dict[str, PaymentRecord] = {}
        self.questions: dict[str, QuestionRecord] = {}
        self.assessments: dict[str, AssessmentRecord] = {}
        self.assessment_questions: list[AssessmentQuestionRecord] = []
        self.attempts: dict[str, AttemptRecord] = {}
        self.attempt_questions: dict[str, AttemptQuestionRecord] = {}
        self.attempt_answers: dict[str, AttemptAnswerRecord] = {}
        self.gradebook: dict[str, GradebookRecord] = {}
        # R2 demo commerce records. Process-local, reset with the rest of the fixture.
        self.products: dict[str, ProductRecord] = {}
        self.prices: dict[str, ProductRecord] = {}
        self.orders: dict[str, OrderRecord] = {}
        self.order_items: dict[str, OrderItemRecord] = {}
        self.payments: dict[str, PaymentRecord] = {}
        self.invoices: dict[str, InvoiceRecord] = {}
        self.plan_prices: dict[str, PlanPriceRecord] = {}
        self.subscriptions: dict[str, SubscriptionRecord] = {}
        # Concrete billing repository satisfying the BillingRepository protocol.
        class _BillingRepo:
            def __init__(self, invoices, plan_prices, subscriptions):
                self.invoices = invoices
                self.plan_prices = plan_prices
                self.subscriptions = subscriptions
            def list_plan_prices(self) -> list[PlanPriceRecord]:
                return sorted(self.plan_prices.values(), key=lambda item: item.code)
            def get_plan_price(self, code: str) -> PlanPriceRecord | None:
                return self.plan_prices.get(code)
            def get_subscription(self, workspace_id: str) -> SubscriptionRecord | None:
                return self.subscriptions.get(workspace_id)
            def save_subscription(self, subscription: SubscriptionRecord) -> None:
                self.subscriptions[subscription.workspace_id] = subscription
            def find_subscription_by_idempotency(self, user_id: str, key: str) -> SubscriptionRecord | None:
                for sub in self.subscriptions.values():
                    if sub.id == key:
                        return sub
                return None
            def list_invoices(self, workspace_id: str) -> list[InvoiceRecord]:
                return [inv for inv in self.invoices.values() if inv.workspace_id == workspace_id]
            def create_invoice(self, invoice: InvoiceRecord) -> None:
                self.invoices[invoice.id] = invoice
        self.billing = _BillingRepo(self.invoices, self.plan_prices, self.subscriptions)
        self.webhook_events: dict[str, WebhookEventRecord] = {}
        self.refunds: dict[str, RefundRecord] = {}
        self.certificates: dict[str, CertificateRecord] = {}
        self.idempotency: dict[tuple[str, str, str], str] = {}
        self.gateway = type("Gateway", (), {
            "sign": lambda self, raw: "__HMAC_SIG__",
            "verify_webhook": lambda self, headers, body: {"eventId": "test", "type": "payment.captured", "paymentId": "test", "orderId": "test", "status": "captured"},
        })()
        # Simple namespace objects satisfying repository protocol requirements.
        class _IdentityRepo:
            def __init__(self, users): self.users = users
            def get_user(self, user_id: str): return self.users.get(user_id)
            def create_session(self, session): pass
            def get_session_by_hash(self, token_hash): return None
            def revoke_session(self, session): pass
        class _WorkspaceRepo:
            def __init__(self, workspaces): self.workspaces = workspaces
            def get_workspace(self, workspace_id: str): return self.workspaces.get(workspace_id)
            def get(self, workspace_id: str): return self.workspaces.get(workspace_id)
            def __setitem__(self, key, value): self.workspaces[key] = value
            def __getitem__(self, key): return self.workspaces[key]
            def __contains__(self, key): return key in self.workspaces
            def values(self): return self.workspaces.values()
        self.identities = _IdentityRepo(self.users)
        self.workspaces = _WorkspaceRepo(self.workspaces)
        self._seed(self.clock.now())

    @synchronized
    def ensure_seeded(self) -> None:
        if not self.workspaces:
            self.reset_demo()

    @synchronized
    def get_primary_workspace_id(self, user_id: str) -> str | None:
        membership = next(
            (
                item
                for item in sorted(self.memberships.values(), key=lambda value: value.id)
                if item.user_id == user_id and item.status == "active"
            ),
            None,
        )
        return membership.workspace_id if membership else None

    # Identity
    @synchronized
    def get_user(self, user_id: str) -> UserRecord | None:
        return self.users.get(user_id)

    @synchronized
    def create_session(self, session: SessionRecord) -> None:
        self.sessions[session.id] = session

    @synchronized
    def get_session_by_hash(self, token_hash: bytes) -> SessionRecord | None:
        return next(
            (session for session in self.sessions.values() if session.token_hash == token_hash),
            None,
        )

    @synchronized
    def revoke_session(self, session: SessionRecord) -> None:
        self.sessions[session.id] = session

    # Workspaces
    @synchronized
    def get_workspace(self, workspace_id: str) -> WorkspaceRecord | None:
        return self.workspaces.get(workspace_id)

    @synchronized
    def get_membership(self, workspace_id: str, user_id: str) -> MembershipRecord | None:
        return next(
            (
                item
                for item in self.memberships.values()
                if item.workspace_id == workspace_id and item.user_id == user_id
            ),
            None,
        )

    @synchronized
    def get_role(self, workspace_id: str, role_key: str) -> RoleRecord | None:
        return next(
            (
                role
                for role in self.roles.values()
                if role.key == role_key and role.workspace_id in {None, workspace_id}
            ),
            None,
        )

    @synchronized
    def get_role_by_id(self, workspace_id: str, role_id: str) -> RoleRecord | None:
        role = self.roles.get(role_id)
        return role if role and role.workspace_id in {None, workspace_id} else None

    @synchronized
    def list_members(self, workspace_id: str) -> list[MemberRecord]:
        result = []
        for membership in self.memberships.values():
            if membership.workspace_id != workspace_id:
                continue
            user = self.users[membership.user_id]
            result.append(
                MemberRecord(
                    id=membership.id,
                    workspace_id=workspace_id,
                    user_id=user.id,
                    email=user.email,
                    full_name=user.full_name,
                    role_id=membership.role_id,
                    role=membership.role,
                    status=membership.status,
                    external_id=membership.external_id,
                    joined_at=membership.joined_at,
                )
            )
        return sorted(result, key=lambda item: (item.role, item.full_name))

    @synchronized
    def list_invitations(self, workspace_id: str) -> list[InvitationRecord]:
        return [item for item in self.invitations.values() if item.workspace_id == workspace_id]

    @synchronized
    def create_invitation(self, invitation: InvitationRecord) -> None:
        self.invitations[invitation.id] = invitation

    # Courses
    @synchronized
    def get_course(self, workspace_id: str, course_id: str) -> CourseRecord | None:
        course = self.courses.get(course_id)
        return course if course and course.workspace_id == workspace_id else None

    @synchronized
    def list_courses(self, workspace_id: str) -> list[CourseRecord]:
        return sorted(
            (item for item in self.courses.values() if item.workspace_id == workspace_id),
            key=lambda item: item.title,
        )

    @synchronized
    def list_modules(self, workspace_id: str, course_id: str) -> list[ModuleRecord]:
        return sorted(
            (
                item
                for item in self.modules.values()
                if item.workspace_id == workspace_id and item.course_id == course_id
            ),
            key=lambda item: item.position,
        )

    @synchronized
    def list_lessons(self, workspace_id: str, course_id: str) -> list[LessonRecord]:
        return sorted(
            (
                item
                for item in self.lessons.values()
                if item.workspace_id == workspace_id and item.course_id == course_id
            ),
            key=lambda item: (item.module_id, item.position),
        )

    @synchronized
    def get_lesson(self, workspace_id: str, lesson_id: str) -> LessonRecord | None:
        lesson = self.lessons.get(lesson_id)
        return lesson if lesson and lesson.workspace_id == workspace_id else None

    @synchronized
    def list_live_sessions(self, workspace_id: str, course_id: str) -> list[LiveSessionRecord]:
        return sorted(
            (
                item
                for item in self.live_sessions.values()
                if item.workspace_id == workspace_id and item.course_id == course_id
            ),
            key=lambda item: item.starts_at,
        )

    # Access
    @synchronized
    def find_access_grant(
        self, workspace_id: str, course_id: str, user_id: str, now: datetime
    ) -> AccessGrantRecord | None:
        return next(
            (
                grant
                for grant in self.access_grants.values()
                if grant.workspace_id == workspace_id
                and grant.course_id == course_id
                and grant.user_id == user_id
                and grant.status == "active"
                and grant.starts_at <= now
                and (grant.expires_at is None or grant.expires_at > now)
            ),
            None,
        )

    @synchronized
    def get_enrollment(
        self, workspace_id: str, course_id: str, user_id: str
    ) -> EnrollmentRecord | None:
        return next(
            (
                item
                for item in self.enrollments.values()
                if item.workspace_id == workspace_id
                and item.course_id == course_id
                and item.user_id == user_id
                and item.status == "active"
            ),
            None,
        )

    @synchronized
    def get_enrollment_id(self, workspace_id: str, course_id: str, user_id: str) -> str | None:
        enrollment = self.get_enrollment(workspace_id, course_id, user_id)
        return enrollment.id if enrollment else None

    # Learning
    @synchronized
    def get_progress(
        self, workspace_id: str, user_id: str, lesson_id: str
    ) -> LessonProgressRecord | None:
        return next(
            (
                item
                for item in self.progress.values()
                if item.workspace_id == workspace_id
                and item.user_id == user_id
                and item.lesson_id == lesson_id
            ),
            None,
        )

    @synchronized
    def list_progress(
        self, workspace_id: str, user_id: str, course_id: str
    ) -> list[LessonProgressRecord]:
        return [
            item
            for item in self.progress.values()
            if item.workspace_id == workspace_id
            and item.user_id == user_id
            and item.course_id == course_id
        ]

    @synchronized
    def upsert_progress(self, progress: LessonProgressRecord) -> None:
        self.progress[progress.id] = progress

    # Entitlements
    @synchronized
    def list_effective_features(self, workspace_id: str) -> list[FeatureRecord]:
        if workspace_id not in self.workspaces:
            return []
        active_students = sum(
            item.workspace_id == workspace_id and item.role == "student" and item.status == "active"
            for item in self.memberships.values()
        )
        course_count = sum(item.workspace_id == workspace_id for item in self.courses.values())
        return [
            FeatureRecord("assessments.timed", "boolean", True),
            FeatureRecord("ai.quiz_generation", "boolean", False),
            FeatureRecord("courses.max", "limit", 25, used=float(course_count)),
            FeatureRecord("students.max", "limit", 500, used=float(active_students)),
            FeatureRecord("storage.gb", "limit", 20, used=0.5),
        ]

    # Assessments
    @synchronized
    def get_assessment(self, workspace_id: str, assessment_id: str) -> AssessmentRecord | None:
        assessment = self.assessments.get(assessment_id)
        return assessment if assessment and assessment.workspace_id == workspace_id else None

    @synchronized
    def list_assessments(self, workspace_id: str, course_id: str) -> list[AssessmentRecord]:
        return sorted(
            (
                item
                for item in self.assessments.values()
                if item.workspace_id == workspace_id and item.course_id == course_id
            ),
            key=lambda item: item.title,
        )

    @synchronized
    def get_question(self, workspace_id: str, question_id: str) -> QuestionRecord | None:
        question = self.questions.get(question_id)
        return question if question and question.workspace_id == workspace_id else None

    @synchronized
    def list_assessment_questions(
        self, workspace_id: str, assessment_id: str
    ) -> list[AssessmentQuestionRecord]:
        return sorted(
            (
                item
                for item in self.assessment_questions
                if item.workspace_id == workspace_id and item.assessment_id == assessment_id
            ),
            key=lambda item: item.position,
        )

    @synchronized
    def list_attempts_for_user(
        self, workspace_id: str, assessment_id: str, user_id: str
    ) -> list[AttemptRecord]:
        return sorted(
            (
                item
                for item in self.attempts.values()
                if item.workspace_id == workspace_id
                and item.assessment_id == assessment_id
                and item.user_id == user_id
            ),
            key=lambda item: item.attempt_no,
        )

    @synchronized
    def get_attempt(self, workspace_id: str, attempt_id: str) -> AttemptRecord | None:
        attempt = self.attempts.get(attempt_id)
        return attempt if attempt and attempt.workspace_id == workspace_id else None

    @synchronized
    def get_attempt_by_idempotency(
        self, workspace_id: str, assessment_id: str, user_id: str, key: str
    ) -> AttemptRecord | None:
        return next(
            (
                item
                for item in self.attempts.values()
                if item.workspace_id == workspace_id
                and item.assessment_id == assessment_id
                and item.user_id == user_id
                and item.idempotency_key == key
            ),
            None,
        )

    @synchronized
    def create_attempt(
        self,
        attempt: AttemptRecord,
        questions: list[AttemptQuestionRecord],
        answers: list[AttemptAnswerRecord],
    ) -> None:
        self.attempts[attempt.id] = attempt
        for question in questions:
            self.attempt_questions[question.id] = question
        for answer in answers:
            self.attempt_answers[answer.id] = answer

    @synchronized
    def save_attempt(self, attempt: AttemptRecord) -> None:
        self.attempts[attempt.id] = attempt

    @synchronized
    def get_attempt_questions(
        self, workspace_id: str, attempt_id: str
    ) -> list[AttemptQuestionRecord]:
        return sorted(
            (
                item
                for item in self.attempt_questions.values()
                if item.workspace_id == workspace_id and item.attempt_id == attempt_id
            ),
            key=lambda item: item.position,
        )

    @synchronized
    def get_attempt_answers(self, workspace_id: str, attempt_id: str) -> list[AttemptAnswerRecord]:
        questions = {item.id for item in self.get_attempt_questions(workspace_id, attempt_id)}
        return [
            item
            for item in self.attempt_answers.values()
            if item.workspace_id == workspace_id and item.attempt_question_id in questions
        ]

    @synchronized
    def get_attempt_question(
        self, workspace_id: str, attempt_id: str, attempt_question_id: str
    ) -> AttemptQuestionRecord | None:
        question = self.attempt_questions.get(attempt_question_id)
        if (
            question is None
            or question.workspace_id != workspace_id
            or question.attempt_id != attempt_id
        ):
            return None
        return question

    @synchronized
    def get_attempt_answer(
        self, workspace_id: str, attempt_id: str, attempt_question_id: str
    ) -> AttemptAnswerRecord | None:
        answer = next(
            (
                item
                for item in self.attempt_answers.values()
                if item.workspace_id == workspace_id
                and item.attempt_question_id == attempt_question_id
            ),
            None,
        )
        return answer if answer and answer.attempt_id == attempt_id else None

    @synchronized
    def save_answer(self, answer: AttemptAnswerRecord) -> None:
        self.attempt_answers[answer.id] = answer

    @synchronized
    def get_gradebook_entry(
        self, workspace_id: str, assessment_id: str, user_id: str
    ) -> GradebookRecord | None:
        return next(
            (
                item
                for item in self.gradebook.values()
                if item.workspace_id == workspace_id
                and item.assessment_id == assessment_id
                and item.user_id == user_id
            ),
            None,
        )

    @synchronized
    def upsert_gradebook_entry(self, entry: GradebookRecord) -> None:
        self.gradebook[entry.id] = entry

    @synchronized
    def list_grades_for_user(self, workspace_id: str, user_id: str) -> list[GradebookRecord]:
        return sorted(
            (
                item
                for item in self.gradebook.values()
                if item.workspace_id == workspace_id and item.user_id == user_id
            ),
            key=lambda item: item.computed_at,
            reverse=True,
        )

    @synchronized
    def list_grades_for_course(self, workspace_id: str, course_id: str) -> list[GradebookRecord]:
        return sorted(
            (
                item
                for item in self.gradebook.values()
                if item.workspace_id == workspace_id and item.course_id == course_id
            ),
            key=lambda item: (item.user_id, item.assessment_id),
        )

    # Materials
    @synchronized
    def get_material(self, workspace_id: str, material_id: str) -> MaterialRecord | None:
        material = self.materials.get(material_id)
        return material if material and material.workspace_id == workspace_id else None

    @synchronized
    def list_materials(self, workspace_id: str, course_id: str) -> list[MaterialRecord]:
        return sorted(
            (
                item
                for item in self.materials.values()
                if item.workspace_id == workspace_id and item.course_id == course_id
            ),
            key=lambda item: item.created_at,
            reverse=True,
        )

    @synchronized
    def list_materials_for_user(
        self, workspace_id: str, user_id: str
    ) -> list[MaterialRecord]:
        return sorted(
            (
                item
                for item in self.materials.values()
                if item.workspace_id == workspace_id
            ),
            key=lambda item: item.created_at,
            reverse=True,
        )

    @synchronized
    def create_material(self, material: MaterialRecord) -> None:
        self.materials[material.id] = material

    @synchronized
    def update_material(self, material: MaterialRecord) -> None:
        self.materials[material.id] = material

    @synchronized
    def delete_material(self, workspace_id: str, material_id: str) -> None:
        self.materials.pop(material_id, None)
        self.material_access = {
            k: v for k, v in self.material_access.items() if v.material_id != material_id
        }

    @synchronized
    def grant_access(self, access: MaterialAccessRecord) -> None:
        self.material_access[access.id] = access

    @synchronized
    def revoke_access(self, workspace_id: str, material_id: str, user_id: str) -> None:
        to_remove = [
            k for k, v in self.material_access.items()
            if v.material_id == material_id and v.user_id == user_id
        ]
        for k in to_remove:
            self.material_access.pop(k, None)

    @synchronized
    def list_access(self, workspace_id: str, material_id: str) -> list[MaterialAccessRecord]:
        return [
            item
            for item in self.material_access.values()
            if item.workspace_id == workspace_id and item.material_id == material_id
        ]

    @synchronized
    def has_access(
        self, workspace_id: str, material_id: str, user_id: str, now: datetime
    ) -> bool:
        return any(
            item.material_id == material_id and item.user_id == user_id
            for item in self.material_access.values()
            if item.workspace_id == workspace_id
        )

    # AI Exam Requests
    @synchronized
    def get_exam_request(
        self, workspace_id: str, request_id: str
    ) -> AIExamRequestRecord | None:
        req = self.ai_exam_requests.get(request_id)
        return req if req and req.workspace_id == workspace_id else None

    @synchronized
    def list_exam_requests(
        self, workspace_id: str, course_id: str, faculty_id: str | None = None
    ) -> list[AIExamRequestRecord]:
        items = [
            item
            for item in self.ai_exam_requests.values()
            if item.workspace_id == workspace_id and item.course_id == course_id
        ]
        if faculty_id is not None:
            items = [i for i in items if i.faculty_id == faculty_id]
        return sorted(items, key=lambda item: item.created_at, reverse=True)

    @synchronized
    def create_exam_request(self, request: AIExamRequestRecord) -> None:
        self.ai_exam_requests[request.id] = request

    @synchronized
    def update_exam_request(self, request: AIExamRequestRecord) -> None:
        self.ai_exam_requests[request.id] = request

    # Generated Exams
    @synchronized
    def get_generated_exam(
        self, workspace_id: str, exam_id: str
    ) -> GeneratedExamRecord | None:
        exam = self.ai_generated_exams.get(exam_id)
        return exam if exam and exam.workspace_id == workspace_id else None

    @synchronized
    def list_generated_exams(
        self, workspace_id: str, course_id: str
    ) -> list[GeneratedExamRecord]:
        return sorted(
            (
                item
                for item in self.ai_generated_exams.values()
                if item.workspace_id == workspace_id and item.course_id == course_id
            ),
            key=lambda item: item.created_at,
            reverse=True,
        )

    @synchronized
    def create_generated_exam(self, exam: GeneratedExamRecord) -> None:
        self.ai_generated_exams[exam.id] = exam

    @synchronized
    def update_generated_exam(self, exam: GeneratedExamRecord) -> None:
        self.ai_generated_exams[exam.id] = exam

    # Generated Questions
    @synchronized
    def list_generated_questions(
        self, workspace_id: str, exam_id: str
    ) -> list[GeneratedQuestionRecord]:
        return sorted(
            (
                item
                for item in self.ai_generated_questions.values()
                if item.workspace_id == workspace_id and item.exam_id == exam_id
            ),
            key=lambda item: item.position,
        )

    @synchronized
    def create_generated_questions(
        self, questions: list[GeneratedQuestionRecord]
    ) -> None:
        for q in questions:
            self.ai_generated_questions[q.id] = q

    # Chat Sessions
    @synchronized
    def get_chat_session(
        self, workspace_id: str, session_id: str
    ) -> AIChatSessionRecord | None:
        session = self.ai_chat_sessions.get(session_id)
        return session if session and session.workspace_id == workspace_id else None

    @synchronized
    def list_chat_sessions(
        self, workspace_id: str, course_id: str, user_id: str
    ) -> list[AIChatSessionRecord]:
        return sorted(
            (
                item
                for item in self.ai_chat_sessions.values()
                if item.workspace_id == workspace_id
                and item.course_id == course_id
                and item.user_id == user_id
            ),
            key=lambda item: item.updated_at,
            reverse=True,
        )

    @synchronized
    def create_chat_session(self, session: AIChatSessionRecord) -> None:
        self.ai_chat_sessions[session.id] = session

    @synchronized
    def update_chat_session(self, session: AIChatSessionRecord) -> None:
        self.ai_chat_sessions[session.id] = session

    # Chat Messages
    @synchronized
    def list_chat_messages(
        self, workspace_id: str, session_id: str
    ) -> list[AIChatMessageRecord]:
        return sorted(
            (
                item
                for item in self.ai_chat_messages.values()
                if item.workspace_id == workspace_id and item.session_id == session_id
            ),
            key=lambda item: item.created_at,
        )

    @synchronized
    def create_chat_message(self, message: AIChatMessageRecord) -> None:
        self.ai_chat_messages[message.id] = message

    # Question bank writes (AI-approved questions)
    @synchronized
    def create_bank_question(self, question: QuestionRecord) -> None:
        self.questions[question.id] = question

    @synchronized
    def list_bank_questions(
        self, workspace_id: str, course_id: str
    ) -> list[QuestionRecord]:
        return [
            item
            for item in self.questions.values()
            if item.workspace_id == workspace_id and item.course_id == course_id
        ]

    # AI lesson summaries
    @synchronized
    def get_summary(self, workspace_id: str, summary_id: str) -> AISummaryRecord | None:
        summary = self.ai_summaries.get(summary_id)
        return summary if summary and summary.workspace_id == workspace_id else None

    @synchronized
    def list_summaries(self, workspace_id: str, course_id: str) -> list[AISummaryRecord]:
        return sorted(
            (
                item
                for item in self.ai_summaries.values()
                if item.workspace_id == workspace_id and item.course_id == course_id
            ),
            key=lambda item: item.created_at,
            reverse=True,
        )

    @synchronized
    def create_summary(self, summary: AISummaryRecord) -> None:
        self.ai_summaries[summary.id] = summary

    @synchronized
    def update_summary(self, summary: AISummaryRecord) -> None:
        self.ai_summaries[summary.id] = summary

    # Classrooms
    @synchronized
    def get_classroom(self, workspace_id: str, classroom_id: str) -> GroupRecord | None:
        classroom = self.classrooms.get(classroom_id)
        return (
            classroom if classroom and classroom.workspace_id == workspace_id else None
        )

    @synchronized
    def list_classrooms(self, workspace_id: str) -> list[GroupRecord]:
        return sorted(
            (
                item
                for item in self.classrooms.values()
                if item.workspace_id == workspace_id
            ),
            key=lambda item: item.created_at,
            reverse=True,
        )

    @synchronized
    def create_classroom(self, classroom: GroupRecord) -> None:
        self.classrooms[classroom.id] = classroom

    @synchronized
    def update_classroom(self, classroom: GroupRecord) -> None:
        self.classrooms[classroom.id] = classroom

    @synchronized
    def delete_classroom(self, workspace_id: str, classroom_id: str) -> None:
        self.classrooms.pop(classroom_id, None)
        self.classroom_memberships = {
            k: v
            for k, v in self.classroom_memberships.items()
            if v.group_id != classroom_id
        }

    @synchronized
    def add_member(self, membership: GroupMembershipRecord) -> None:
        self.classroom_memberships[membership.id] = membership

    @synchronized
    def remove_member(
        self, workspace_id: str, classroom_id: str, user_id: str
    ) -> None:
        to_remove = [
            k
            for k, v in self.classroom_memberships.items()
            if v.group_id == classroom_id and v.user_id == user_id
        ]
        for k in to_remove:
            self.classroom_memberships.pop(k, None)

    @synchronized
    def list_classroom_members(
        self, workspace_id: str, classroom_id: str, q: str | None = None
    ) -> list[GroupMembershipRecord]:
        needle = (q or "").strip().lower()
        return sorted(
            (
                item
                for item in self.classroom_memberships.values()
                if item.workspace_id == workspace_id
                and item.group_id == classroom_id
                and (not needle or needle in item.user_id.lower())
            ),
            key=lambda item: item.joined_at,
        )

    @synchronized
    def has_member(self, workspace_id: str, classroom_id: str, user_id: str) -> bool:
        return any(
            item.group_id == classroom_id and item.user_id == user_id
            for item in self.classroom_memberships.values()
            if item.workspace_id == workspace_id
        )

    # Administration (workspaces, audit, usage)
    @synchronized
    def list_all_workspaces(self) -> list[WorkspaceRecord]:
        return sorted(self.workspaces.values(), key=lambda item: item.name)

    @synchronized
    def save_workspace(self, workspace: WorkspaceRecord) -> None:
        self.workspaces[workspace.id] = workspace

    @synchronized
    def create_audit_log(self, record: AuditLogRecord) -> None:
        self.audit_logs[record.id] = record

    @synchronized
    def list_audit_logs(self, workspace_id: str | None = None) -> list[AuditLogRecord]:
        items = [
            item
            for item in self.audit_logs.values()
            if workspace_id is None or item.workspace_id == workspace_id
        ]
        return sorted(items, key=lambda item: item.created_at, reverse=True)

    @synchronized
    def upsert_usage_metric(self, record: UsageMetricRecord) -> None:
        self.usage_metrics[record.id] = record

    @synchronized
    def list_usage_metrics(self, workspace_id: str) -> list[UsageMetricRecord]:
        return sorted(
            (
                item
                for item in self.usage_metrics.values()
                if item.workspace_id == workspace_id
            ),
            key=lambda item: (item.period_start, item.metric_key),
        )

    @synchronized
    def count_enrollments(self, workspace_id: str) -> int:
        return sum(
            1 for item in self.enrollments.values() if item.workspace_id == workspace_id
        )

    # MFA secrets
    @synchronized
    def get_mfa_secret(self, user_id: str) -> MFASecretRecord | None:
        return self.mfa_secrets.get(user_id)

    @synchronized
    def upsert_mfa_secret(self, record: MFASecretRecord) -> None:
        self.mfa_secrets[record.user_id] = record

    # Enrollment writes (used by bulk course enrollment)
    @synchronized
    def create_enrollment(self, enrollment: EnrollmentRecord) -> None:
        self.enrollments[enrollment.id] = enrollment

    @synchronized
    def create_access_grant(self, grant: AccessGrantRecord) -> None:
        self.access_grants[grant.id] = grant

    # Course completion rules
    @synchronized
    def get_completion_rule(
        self, workspace_id: str, course_id: str
    ) -> CompletionRuleRecord | None:
        return next(
            (
                item
                for item in self.completion_rules.values()
                if item.workspace_id == workspace_id and item.course_id == course_id
            ),
            None,
        )

    @synchronized
    def upsert_completion_rule(self, rule: CompletionRuleRecord) -> None:
        self.completion_rules[rule.id] = rule

    @synchronized
    def list_user_classrooms(
        self, workspace_id: str, user_id: str
    ) -> list[GroupRecord]:
        member_classroom_ids = {
            item.group_id
            for item in self.classroom_memberships.values()
            if item.workspace_id == workspace_id and item.user_id == user_id
        }
        return sorted(
            (
                item
                for item in self.classrooms.values()
                if item.workspace_id == workspace_id
                and item.id in member_classroom_ids
            ),
            key=lambda item: item.created_at,
            reverse=True,
        )

    def _seed(self, now: datetime) -> None:
        verified = now - timedelta(days=90)
        for user_id, email, name in [
            (ids.USER_OWNER, "owner@demo.test", "Morgan Owner"),
            (ids.USER_FACULTY, "faculty@demo.test", "Farah Faculty"),
            (ids.USER_STUDENT, "student@demo.test", "Sam Student"),
            (ids.USER_SECOND_STUDENT, "aisha@demo.test", "Aisha Verma"),
            (ids.USER_BETA_STUDENT, "student@beta.test", "Beta Student"),
            (ids.USER_BETA_OWNER, "owner@beta.test", "Beta Owner"),
        ]:
            self.users[user_id] = UserRecord(
                user_id, email, name, "active", "en", "Asia/Kolkata", verified, verified
            )
        # Platform administrator is a system-level flag, not a workspace role.
        self.users[ids.USER_OWNER].is_platform_admin = True

        self.workspaces[ids.WORKSPACE_ALPHA] = WorkspaceRecord(
            ids.WORKSPACE_ALPHA,
            "organization",
            "Northstar Institute",
            "northstar-demo",
            "active",
            ids.USER_OWNER,
            "Asia/Kolkata",
            {"join_policy": "invite_only"},
            {"accent": "#4f46e5", "short_name": "NI"},
        )
        self.workspaces[ids.WORKSPACE_BETA] = WorkspaceRecord(
            ids.WORKSPACE_BETA,
            "organization",
            "Other Tenant College",
            "other-tenant-demo",
            "active",
            ids.USER_BETA_OWNER,
            "Asia/Kolkata",
            {"join_policy": "invite_only"},
            {"accent": "#0f766e", "short_name": "OT"},
        )
        staff_permissions = frozenset(
            {
                "workspace.manage",
                "member.read",
                "member.invite",
                "member.manage",
                "course.create",
                "course.read",
                "course.manage",
                "course.enroll",
                "grade.read",
                "grade.write",
                "assessment.manage",
            }
        )
        self.roles[ids.ROLE_OWNER] = RoleRecord(
            ids.ROLE_OWNER, None, "owner", "Owner", staff_permissions
        )
        self.roles[ids.ROLE_ADMIN] = RoleRecord(
            ids.ROLE_ADMIN, None, "admin", "Admin", staff_permissions
        )
        self.roles[ids.ROLE_FACULTY] = RoleRecord(
            ids.ROLE_FACULTY,
            None,
            "faculty",
            "Faculty",
            staff_permissions - {"workspace.manage", "member.invite", "member.manage"},
        )
        self.roles[ids.ROLE_STUDENT] = RoleRecord(
            ids.ROLE_STUDENT,
            None,
            "student",
            "Student",
            frozenset({"course.learn", "assessment.attempt", "grade.read.own"}),
        )
        for membership_id, workspace_id, user_id, role_id, role, external_id in [
            (
                ids.MEMBERSHIP_OWNER,
                ids.WORKSPACE_ALPHA,
                ids.USER_OWNER,
                ids.ROLE_OWNER,
                "owner",
                None,
            ),
            (
                ids.MEMBERSHIP_FACULTY,
                ids.WORKSPACE_ALPHA,
                ids.USER_FACULTY,
                ids.ROLE_FACULTY,
                "faculty",
                "FAC-01",
            ),
            (
                ids.MEMBERSHIP_STUDENT,
                ids.WORKSPACE_ALPHA,
                ids.USER_STUDENT,
                ids.ROLE_STUDENT,
                "student",
                "STU-001",
            ),
            (
                ids.MEMBERSHIP_SECOND_STUDENT,
                ids.WORKSPACE_ALPHA,
                ids.USER_SECOND_STUDENT,
                ids.ROLE_STUDENT,
                "student",
                "STU-002",
            ),
            (
                ids.MEMBERSHIP_BETA_STUDENT,
                ids.WORKSPACE_BETA,
                ids.USER_BETA_STUDENT,
                ids.ROLE_STUDENT,
                "student",
                "BETA-001",
            ),
            (
                ids.MEMBERSHIP_BETA_OWNER,
                ids.WORKSPACE_BETA,
                ids.USER_BETA_OWNER,
                ids.ROLE_OWNER,
                "owner",
                None,
            ),
        ]:
            self.memberships[membership_id] = MembershipRecord(
                membership_id, workspace_id, user_id, role_id, role, "active", external_id, verified
            )

        self._seed_groups(now)
        self._seed_courses(now)
        self._seed_access_and_progress(now)
        self._seed_assessments(now)
        self._seed_r2(now)

    def _seed_r2(self, now: datetime) -> None:
        """R2 demo seed: public catalog, prices, plans, subscription, certificate."""
        for course_id, visibility in (
            (ids.COURSE_FOUNDATIONS, "public"),
            (ids.COURSE_DATA, "public"),
        ):
            course = self.courses[course_id]
            self.courses[course_id] = replace(course, visibility=visibility)
        lessons_by_course = {
            course_id: sum(
                1 for lesson in self.lessons.values() if lesson.course_id == course_id
            )
            for course_id in (ids.COURSE_FOUNDATIONS, ids.COURSE_DATA)
        }
        products = [
            ProductRecord(
                id=ids.PRODUCT_FOUNDATIONS,
                course_id=ids.COURSE_FOUNDATIONS,
                workspace_id=ids.WORKSPACE_ALPHA,
                price_minor=49900,
                currency="INR",
                instructor="Farah Faculty",
                lesson_count=lessons_by_course[ids.COURSE_FOUNDATIONS],
                level="beginner",
                category="Engineering",
                outcomes=["Explain the R1 learning workflow", "Build a small studio course"],
            ),
            ProductRecord(
                id=ids.PRODUCT_DATA,
                course_id=ids.COURSE_DATA,
                workspace_id=ids.WORKSPACE_ALPHA,
                price_minor=29900,
                currency="INR",
                instructor="Farah Faculty",
                lesson_count=lessons_by_course[ids.COURSE_DATA],
                level="beginner",
                category="Data",
                outcomes=["Read a chart critically", "Communicate data clearly"],
            ),
        ]
        for product in products:
            self.products[product.id] = product
            self.prices[product.course_id] = product
        for plan in [
            PlanPriceRecord(
                code="starter",
                name="Starter",
                audience="teams",
                description="Core workspace and course workflow.",
                monthly_minor=0,
                annual_minor=0,
                currency="INR",
                features=["assessments.timed", "course.delivery"],
                limits={
                    "courses.max": 25,
                    "students.max": 500,
                    "storage.gb": 20,
                    "ai.quiz_generation": "false",
                },
            ),
            PlanPriceRecord(
                code="growth",
                name="Growth",
                audience="institutes",
                description="More capacity for growing institutes.",
                monthly_minor=499900,
                annual_minor=4999000,
                currency="INR",
                features=["assessments.timed", "course.delivery", "ai.quiz_generation"],
                limits={
                    "courses.max": 200,
                    "students.max": 5000,
                    "storage.gb": 100,
                    "ai.quiz_generation": "true",
                },
            ),
            PlanPriceRecord(
                code="scale",
                name="Scale",
                audience="enterprise",
                description="Organization-wide rollout and controls.",
                monthly_minor=1499900,
                annual_minor=14999000,
                currency="INR",
                features=[
                    "assessments.timed",
                    "course.delivery",
                    "ai.quiz_generation",
                    "advanced_admin",
                ],
                limits={
                    "courses.max": 2000,
                    "students.max": 50000,
                    "storage.gb": 1000,
                    "ai.quiz_generation": "true",
                },
            ),
        ]:
            self.plan_prices[plan.code] = plan
        for workspace_id in (ids.WORKSPACE_ALPHA, ids.WORKSPACE_BETA):
            self.subscriptions[workspace_id] = SubscriptionRecord(
                id=ids.SUBSCRIPTION_ALPHA if workspace_id == ids.WORKSPACE_ALPHA
                else ids.SUBSCRIPTION_BETA,
                workspace_id=workspace_id,
                plan_code="starter",
                status="active",
                current_period_end=now + timedelta(days=30),
                cancel_at_period_end=False,
                pending_plan_code=None,
                interval="monthly",
                updated_at=now,
            )
        self.invoices[ids.INVOICE_ALPHA] = InvoiceRecord(
            id=ids.INVOICE_ALPHA,
            workspace_id=ids.WORKSPACE_ALPHA,
            number="INV-DEMO-0001",
            plan_code="starter",
            amount_minor=self.plan_prices["starter"].monthly_minor,
            currency=self.plan_prices["starter"].currency,
            status="paid",
            issued_at=now,
            period="monthly",
        )
        self.certificates[ids.CERTIFICATE_FOUNDATIONS] = CertificateRecord(
            id=ids.CERTIFICATE_FOUNDATIONS,
            workspace_id=ids.WORKSPACE_ALPHA,
            course_id=ids.COURSE_FOUNDATIONS,
            user_id=ids.USER_STUDENT,
            learner_name="Sam Student",
            course_title=self.courses[ids.COURSE_FOUNDATIONS].title,
            serial="AULA-2026-DEMO0001",
            verification_code=ids.CERTIFICATE_CODE,
            issued_at=now - timedelta(days=1),
        )

    # Catalog
    @synchronized
    def list_public_courses(self) -> list[CourseRecord]:
        return sorted(
            (
                item
                for item in self.courses.values()
                if item.status == "published" and item.visibility == "public"
            ),
            key=lambda item: item.title,
        )

    @synchronized
    def get_public_course(self, course_id: str) -> CourseRecord | None:
        course = self.courses.get(course_id)
        return (
            course
            if course and course.status == "published" and course.visibility == "public"
            else None
        )

    @synchronized
    def list_public_modules(self, course_id: str) -> list[ModuleRecord]:
        return sorted(
            (
                item
                for item in self.modules.values()
                if item.course_id == course_id and item.status == "published"
            ),
            key=lambda item: item.position,
        )

    @synchronized
    def list_products(self) -> list[ProductRecord]:
        return sorted(self.products.values(), key=lambda item: item.id)

    @synchronized
    def get_product_for_course(self, course_id: str) -> ProductRecord | None:
        return self.prices.get(course_id)

    # Commerce
    @synchronized
    def find_order_by_idempotency(self, user_id: str, key: str) -> OrderRecord | None:
        order_id = self.idempotency.get(("order", user_id, key))
        return self.orders.get(order_id) if order_id else None

    @synchronized
    def get_order(self, order_id: str) -> OrderRecord | None:
        return self.orders.get(order_id)

    @synchronized
    def create_order(
        self, order: OrderRecord, item: OrderItemRecord, payment_id: str
    ) -> None:
        self.orders[order.id] = order
        self.order_items[item.id] = item
        self.idempotency[("order", order.user_id, order.idempotency_key)] = order.id
        self.payments[payment_id] = PaymentRecord(
            id=payment_id,
            order_id=order.id,
            gateway_order_id=payment_id,
            status="created",
            amount_minor=order.total_minor,
            currency=order.currency,
            created_at=order.created_at,
        )

    @synchronized
    def save_order(self, order: OrderRecord) -> None:
        self.orders[order.id] = order

    # Payments
    @synchronized
    def get_payment(self, payment_id: str) -> PaymentRecord | None:
        return self.payments.get(payment_id)

    @synchronized
    def save_payment(self, payment: PaymentRecord) -> None:
        self.payments[payment.id] = payment

    @synchronized
    def get_webhook_event(self, event_id: str) -> WebhookEventRecord | None:
        return self.webhook_events.get(event_id)

    @synchronized
    def create_webhook_event(self, event: WebhookEventRecord) -> None:
        self.webhook_events[event.event_id] = event

    @synchronized
    def create_refund(self, refund: RefundRecord) -> None:
        self.refunds[refund.id] = refund

    @synchronized
    def find_purchase_grant(
        self, workspace_id: str, course_id: str, user_id: str, now: datetime
    ) -> AccessGrantRecord | None:
        return next(
            (
                grant
                for grant in self.access_grants.values()
                if grant.workspace_id == workspace_id
                and grant.course_id == course_id
                and grant.user_id == user_id
                and grant.source_type == "purchase"
                and grant.status in {"active", "revoked"}
            ),
            None,
        )

    @synchronized
    def save_access_grant(self, grant: AccessGrantRecord) -> None:
        self.access_grants[grant.id] = grant

    # Billing
    @synchronized
    def list_plan_prices(self) -> list[PlanPriceRecord]:
        return [self.plan_prices[code] for code in ("starter", "growth", "scale")]

    @synchronized
    def get_plan_price(self, code: str) -> PlanPriceRecord | None:
        return self.plan_prices.get(code)

    @synchronized
    def get_subscription(self, workspace_id: str) -> SubscriptionRecord | None:
        return self.subscriptions.get(workspace_id)

    @synchronized
    def save_subscription(self, subscription: SubscriptionRecord) -> None:
        self.subscriptions[subscription.workspace_id] = subscription

    @synchronized
    def find_subscription_by_idempotency(
        self, user_id: str, key: str
    ) -> SubscriptionRecord | None:
        workspace_id = self.idempotency.get(("subscription", user_id, key))
        return self.subscriptions.get(workspace_id) if workspace_id else None

    @synchronized
    def list_invoices(self, workspace_id: str) -> list[InvoiceRecord]:
        return sorted(
            (item for item in self.invoices.values() if item.workspace_id == workspace_id),
            key=lambda item: item.issued_at,
            reverse=True,
        )

    @synchronized
    def create_invoice(self, invoice: InvoiceRecord) -> None:
        self.invoices[invoice.id] = invoice

    # Certificates
    @synchronized
    def list_certificates(self, workspace_id: str) -> list[CertificateRecord]:
        return sorted(
            (item for item in self.certificates.values() if item.workspace_id == workspace_id),
            key=lambda item: item.issued_at,
            reverse=True,
        )

    @synchronized
    def find_certificate(
        self, workspace_id: str, course_id: str, user_id: str
    ) -> CertificateRecord | None:
        return next(
            (
                item
                for item in self.certificates.values()
                if item.workspace_id == workspace_id
                and item.course_id == course_id
                and item.user_id == user_id
            ),
            None,
        )

    @synchronized
    def get_certificate(self, workspace_id: str, certificate_id: str) -> CertificateRecord | None:
        certificate = self.certificates.get(certificate_id)
        return certificate if certificate and certificate.workspace_id == workspace_id else None

    @synchronized
    def get_certificate_by_code(self, code: str) -> CertificateRecord | None:
        return next(
            (item for item in self.certificates.values() if item.verification_code == code),
            None,
        )

    @synchronized
    def create_certificate(self, certificate: CertificateRecord) -> None:
        self.certificates[certificate.id] = certificate

    @synchronized
    def save_certificate(self, certificate: CertificateRecord) -> None:
        self.certificates[certificate.id] = certificate

    def _seed_courses(self, now: datetime) -> None:
        for course in [
            CourseRecord(
                ids.COURSE_FOUNDATIONS,
                ids.WORKSPACE_ALPHA,
                "Product Engineering Foundations",
                "product-engineering-foundations",
                "Learn the R1 learning and assessment workflow through a small studio course.",
                "published",
                "assigned",
                ids.USER_FACULTY,
                now - timedelta(days=14),
                now + timedelta(days=90),
            ),
            CourseRecord(
                ids.COURSE_DATA,
                ids.WORKSPACE_ALPHA,
                "Data Literacy Lab",
                "data-literacy-lab",
                "Short practical lessons for reading and communicating data.",
                "published",
                "assigned",
                ids.USER_FACULTY,
                now - timedelta(days=7),
                now + timedelta(days=90),
            ),
            CourseRecord(
                ids.COURSE_BETA,
                ids.WORKSPACE_BETA,
                "Beta Tenant Course",
                "beta-tenant-course",
                "This record must never appear in Northstar responses.",
                "published",
                "assigned",
                ids.USER_BETA_OWNER,
                now - timedelta(days=1),
                now + timedelta(days=30),
            ),
        ]:
            self.courses[course.id] = course
        for module in [
            ModuleRecord(
                ids.MODULE_ORIENT,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                "Getting oriented",
                1,
                "published",
            ),
            ModuleRecord(
                ids.MODULE_SHIPPING,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                "Check your understanding",
                2,
                "published",
            ),
            ModuleRecord(
                ids.MODULE_DATA,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_DATA,
                "Data essentials",
                1,
                "published",
            ),
            ModuleRecord(
                ids.MODULE_BETA, ids.WORKSPACE_BETA, ids.COURSE_BETA, "Beta module", 1, "published"
            ),
        ]:
            self.modules[module.id] = module
        lessons = [
            LessonRecord(
                ids.LESSON_WELCOME,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                ids.MODULE_ORIENT,
                "Welcome to the studio",
                "text",
                {
                    "format": "markdown",
                    "text": "# Welcome\n\nComplete each lesson, then take the readiness quiz.",
                },
                1,
                True,
                "published",
                5,
            ),
            LessonRecord(
                ids.LESSON_ARCHITECTURE,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                ids.MODULE_ORIENT,
                "Architecture walkthrough",
                "video",
                {
                    "provider": "youtube",
                    "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                    "caption": "A twelve-minute architecture tour.",
                },
                2,
                True,
                "published",
                12,
            ),
            LessonRecord(
                ids.LESSON_QUIZ,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                ids.MODULE_SHIPPING,
                "R1 readiness check",
                "assessment",
                {
                    "assessment_id": ids.ASSESSMENT_QUIZ,
                    "text": "Three objective questions; about five minutes.",
                },
                1,
                True,
                "published",
                5,
            ),
            LessonRecord(
                ids.LESSON_DATA,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_DATA,
                ids.MODULE_DATA,
                "Reading a chart critically",
                "text",
                {
                    "format": "markdown",
                    "text": "Start with the units, denominator, and time range.",
                },
                1,
                True,
                "published",
                8,
            ),
            LessonRecord(
                ids.LESSON_BETA,
                ids.WORKSPACE_BETA,
                ids.COURSE_BETA,
                ids.MODULE_BETA,
                "Beta private lesson",
                "text",
                {"format": "markdown", "text": "Tenant isolation fixture."},
                1,
                True,
                "published",
                5,
            ),
        ]
        for lesson in lessons:
            self.lessons[lesson.id] = lesson
        for session in [
            LiveSessionRecord(
                ids.SESSION_STUDIO,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                ids.LESSON_ARCHITECTURE,
                "Studio Q&A",
                "meet",
                "https://meet.google.com/demo-studio-q-a",
                now + timedelta(days=1),
                now + timedelta(days=1, hours=1),
                now - timedelta(hours=1),
                "scheduled",
            ),
            LiveSessionRecord(
                ids.SESSION_OFFICE_HOURS,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                None,
                "Faculty office hours",
                "zoom",
                "https://zoom.us/j/00000000000",
                now + timedelta(days=2),
                now + timedelta(days=2, hours=1),
                now + timedelta(hours=12),
                "scheduled",
            ),
        ]:
            self.live_sessions[session.id] = session

    def _seed_access_and_progress(self, now: datetime) -> None:
        for enrollment in [
            EnrollmentRecord(
                ids.ENROLLMENT_FOUNDATIONS,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                ids.USER_STUDENT,
                "active",
                now - timedelta(days=7),
            ),
            EnrollmentRecord(
                ids.ENROLLMENT_DATA,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_DATA,
                ids.USER_STUDENT,
                "active",
                now - timedelta(days=7),
            ),
            EnrollmentRecord(
                ids.ENROLLMENT_BETA,
                ids.WORKSPACE_BETA,
                ids.COURSE_BETA,
                ids.USER_BETA_STUDENT,
                "active",
                now - timedelta(days=1),
            ),
        ]:
            self.enrollments[enrollment.id] = enrollment
        for grant in [
            AccessGrantRecord(
                ids.GRANT_FOUNDATIONS,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                ids.USER_STUDENT,
                ids.ENROLLMENT_FOUNDATIONS,
                "assignment",
                "active",
                now - timedelta(days=7),
                None,
            ),
            AccessGrantRecord(
                ids.GRANT_DATA,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_DATA,
                ids.USER_STUDENT,
                ids.ENROLLMENT_DATA,
                "assignment",
                "active",
                now - timedelta(days=7),
                None,
            ),
            AccessGrantRecord(
                ids.GRANT_BETA,
                ids.WORKSPACE_BETA,
                ids.COURSE_BETA,
                ids.USER_BETA_STUDENT,
                ids.ENROLLMENT_BETA,
                "assignment",
                "active",
                now - timedelta(days=1),
                None,
            ),
        ]:
            self.access_grants[grant.id] = grant
        self.progress[ids.PROGRESS_WELCOME] = LessonProgressRecord(
            ids.PROGRESS_WELCOME,
            ids.WORKSPACE_ALPHA,
            ids.ENROLLMENT_FOUNDATIONS,
            ids.USER_STUDENT,
            ids.COURSE_FOUNDATIONS,
            ids.LESSON_WELCOME,
            "completed",
            now - timedelta(days=2),
            now - timedelta(days=2),
            240,
        )
        self.progress[ids.PROGRESS_ARCHITECTURE] = LessonProgressRecord(
            ids.PROGRESS_ARCHITECTURE,
            ids.WORKSPACE_ALPHA,
            ids.ENROLLMENT_FOUNDATIONS,
            ids.USER_STUDENT,
            ids.COURSE_FOUNDATIONS,
            ids.LESSON_ARCHITECTURE,
            "in_progress",
            None,
            now - timedelta(hours=3),
            330,
        )

    def _seed_groups(self, now: datetime) -> None:
        self.classrooms[ids.CLASSROOM_DESIGN_TEAM] = GroupRecord(
            ids.CLASSROOM_DESIGN_TEAM,
            ids.WORKSPACE_ALPHA,
            "Design Classroom",
            "classroom",
            ids.USER_FACULTY,
            now - timedelta(days=30),
        )
        self.classroom_memberships[ids.CLASSROOM_MEMBERSHIP_DESIGN_LEAD] = (
            GroupMembershipRecord(
                ids.CLASSROOM_MEMBERSHIP_DESIGN_LEAD,
                ids.WORKSPACE_ALPHA,
                ids.CLASSROOM_DESIGN_TEAM,
                ids.USER_FACULTY,
                "member",
                now - timedelta(days=30),
            )
        )
        self.classroom_memberships[ids.CLASSROOM_MEMBERSHIP_DESIGN_STUDENT] = (
            GroupMembershipRecord(
                ids.CLASSROOM_MEMBERSHIP_DESIGN_STUDENT,
                ids.WORKSPACE_ALPHA,
                ids.CLASSROOM_DESIGN_TEAM,
                ids.USER_STUDENT,
                "member",
                now - timedelta(days=25),
            )
        )

    def _seed_assessments(self, now: datetime) -> None:
        questions = [
            QuestionRecord(
                ids.QUESTION_MCQ,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                "mcq",
                {
                    "stem": "Which service decides whether a learner may consume course content?",
                    "options": [
                        {"id": "option_a", "text": "The frontend route"},
                        {"id": "option_b", "text": "The centralized AccessService"},
                        {"id": "option_c", "text": "The client timer"},
                    ],
                },
                {"selected_option_id": "option_b"},
                "auto",
                2,
                "approved",
                ["architecture", "access"],
            ),
            QuestionRecord(
                ids.QUESTION_MULTI,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                "multi_select",
                {
                    "stem": "Which properties keep exam answers durable?",
                    "options": [
                        {"id": "option_a", "text": "Server-side deadlines"},
                        {"id": "option_b", "text": "Trusting the browser clock"},
                        {"id": "option_c", "text": "Versioned autosaves"},
                        {"id": "option_d", "text": "Sending answer keys at start"},
                    ],
                },
                {"selected_option_ids": ["option_a", "option_c"]},
                "auto",
                3,
                "approved",
                ["exams", "durability"],
            ),
            QuestionRecord(
                ids.QUESTION_TRUE,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                "true_false",
                {"stem": "A repeated submit call should return the original submission result."},
                {"value": True},
                "auto",
                1,
                "approved",
                ["idempotency"],
            ),
            QuestionRecord(
                ids.QUESTION_BASELINE,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                "mcq",
                {
                    "stem": "What is the primary tenant boundary?",
                    "options": [
                        {"id": "option_a", "text": "Workspace"},
                        {"id": "option_b", "text": "Browser tab"},
                    ],
                },
                {"selected_option_id": "option_a"},
                "auto",
                10,
                "approved",
                ["baseline"],
            ),
            QuestionRecord(
                ids.QUESTION_BETA,
                ids.WORKSPACE_BETA,
                ids.COURSE_BETA,
                "true_false",
                {"stem": "This question belongs to beta."},
                {"value": True},
                "auto",
                1,
                "approved",
                ["tenant-fixture"],
            ),
        ]
        for question in questions:
            self.questions[question.id] = question
        assessments = [
            AssessmentRecord(
                ids.ASSESSMENT_QUIZ,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                "R1 readiness quiz",
                "quiz",
                "published",
                now - timedelta(days=1),
                now + timedelta(days=30),
                30,
                3,
                False,
                False,
                "latest",
                "immediate",
            ),
            AssessmentRecord(
                ids.ASSESSMENT_BASELINE,
                ids.WORKSPACE_ALPHA,
                ids.COURSE_FOUNDATIONS,
                "Baseline knowledge check",
                "quiz",
                "published",
                now - timedelta(days=30),
                now + timedelta(days=30),
                10,
                1,
                False,
                False,
                "latest",
                "immediate",
            ),
            AssessmentRecord(
                ids.ASSESSMENT_BETA,
                ids.WORKSPACE_BETA,
                ids.COURSE_BETA,
                "Beta quiz",
                "quiz",
                "published",
                now - timedelta(days=1),
                now + timedelta(days=30),
                10,
                1,
                False,
                False,
                "latest",
                "immediate",
            ),
        ]
        for assessment in assessments:
            self.assessments[assessment.id] = assessment
        self.assessment_questions.extend(
            [
                AssessmentQuestionRecord(
                    ids.ASSESSMENT_QUIZ, ids.QUESTION_MCQ, ids.WORKSPACE_ALPHA, 1, 2
                ),
                AssessmentQuestionRecord(
                    ids.ASSESSMENT_QUIZ, ids.QUESTION_MULTI, ids.WORKSPACE_ALPHA, 2, 3
                ),
                AssessmentQuestionRecord(
                    ids.ASSESSMENT_QUIZ, ids.QUESTION_TRUE, ids.WORKSPACE_ALPHA, 3, 1
                ),
                AssessmentQuestionRecord(
                    ids.ASSESSMENT_BASELINE, ids.QUESTION_BASELINE, ids.WORKSPACE_ALPHA, 1, 10
                ),
                AssessmentQuestionRecord(
                    ids.ASSESSMENT_BETA, ids.QUESTION_BETA, ids.WORKSPACE_BETA, 1, 1
                ),
            ]
        )
        self.attempts[ids.ATTEMPT_BASELINE] = AttemptRecord(
            ids.ATTEMPT_BASELINE,
            ids.WORKSPACE_ALPHA,
            ids.ASSESSMENT_BASELINE,
            ids.USER_STUDENT,
            1,
            "graded",
            now - timedelta(days=2, minutes=10),
            now - timedelta(days=2),
            now - timedelta(days=2, minutes=8),
            10,
            10,
            False,
            42,
            now - timedelta(days=2, minutes=8),
        )
        baseline = self.questions[ids.QUESTION_BASELINE]
        self.attempt_questions[ids.ATTEMPT_QUESTION_BASELINE] = AttemptQuestionRecord(
            ids.ATTEMPT_QUESTION_BASELINE,
            ids.WORKSPACE_ALPHA,
            ids.ATTEMPT_BASELINE,
            ids.QUESTION_BASELINE,
            1,
            10,
            {
                "type": baseline.type,
                "grading_mode": baseline.grading_mode,
                "body": baseline.body,
                "answer_key": baseline.answer_key,
            },
        )
        self.attempt_answers[ids.ANSWER_BASELINE] = AttemptAnswerRecord(
            ids.ANSWER_BASELINE,
            ids.WORKSPACE_ALPHA,
            ids.ATTEMPT_BASELINE,
            ids.ATTEMPT_QUESTION_BASELINE,
            {"selected_option_id": "option_a"},
            1,
            now - timedelta(days=2, minutes=8),
            10,
            None,
            10,
            None,
            "auto_graded",
        )
        self.gradebook[ids.GRADE_BASELINE] = GradebookRecord(
            ids.GRADE_BASELINE,
            ids.WORKSPACE_ALPHA,
            ids.COURSE_FOUNDATIONS,
            ids.ASSESSMENT_BASELINE,
            "Baseline knowledge check",
            ids.USER_STUDENT,
            10,
            10,
            ids.ATTEMPT_BASELINE,
            "released",
            now - timedelta(days=2, minutes=8),
        )

