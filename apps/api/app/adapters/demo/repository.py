from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta
from functools import wraps
from threading import RLock

from app.kernel.clock import Clock
from app.modules.access.models import AccessGrantRecord, EnrollmentRecord
from app.modules.assessments.models import (
    AssessmentQuestionRecord,
    AssessmentRecord,
    AttemptAnswerRecord,
    AttemptQuestionRecord,
    AttemptRecord,
    GradebookRecord,
    QuestionRecord,
)
from app.modules.courses.models import CourseRecord, LessonRecord, LiveSessionRecord, ModuleRecord
from app.modules.demo import constants as ids
from app.modules.entitlements.models import FeatureRecord
from app.modules.identity.models import SessionRecord, UserRecord
from app.modules.learning.models import LessonProgressRecord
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
            yield

    @synchronized
    def reset_demo(self) -> None:
        self.users: dict[str, UserRecord] = {}
        self.sessions: dict[str, SessionRecord] = {}
        self.workspaces: dict[str, WorkspaceRecord] = {}
        self.roles: dict[str, RoleRecord] = {}
        self.memberships: dict[str, MembershipRecord] = {}
        self.invitations: dict[str, InvitationRecord] = {}
        self.courses: dict[str, CourseRecord] = {}
        self.modules: dict[str, ModuleRecord] = {}
        self.lessons: dict[str, LessonRecord] = {}
        self.live_sessions: dict[str, LiveSessionRecord] = {}
        self.enrollments: dict[str, EnrollmentRecord] = {}
        self.access_grants: dict[str, AccessGrantRecord] = {}
        self.progress: dict[str, LessonProgressRecord] = {}
        self.questions: dict[str, QuestionRecord] = {}
        self.assessments: dict[str, AssessmentRecord] = {}
        self.assessment_questions: list[AssessmentQuestionRecord] = []
        self.attempts: dict[str, AttemptRecord] = {}
        self.attempt_questions: dict[str, AttemptQuestionRecord] = {}
        self.attempt_answers: dict[str, AttemptAnswerRecord] = {}
        self.gradebook: dict[str, GradebookRecord] = {}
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

        self._seed_courses(now)
        self._seed_access_and_progress(now)
        self._seed_assessments(now)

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
