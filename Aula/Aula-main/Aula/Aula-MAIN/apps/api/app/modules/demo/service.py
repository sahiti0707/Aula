from __future__ import annotations

from app.kernel.clock import Clock
from app.kernel.errors import APIError
from app.modules.assessments import AssessmentService
from app.modules.courses import CourseService
from app.modules.demo.repository import DemoRepository
from app.modules.demo.schemas import DemoBootstrapResponse
from app.modules.entitlements import EntitlementService
from app.modules.identity import IdentityService
from app.modules.learning import LearningService
from app.modules.workspaces import WorkspaceService


class DemoService:
    """Composition-only orchestrator for a coherent frontend fixture."""

    def __init__(
        self,
        repository: DemoRepository,
        identity: IdentityService,
        workspaces: WorkspaceService,
        courses: CourseService,
        learning: LearningService,
        assessments: AssessmentService,
        entitlements: EntitlementService,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.identity = identity
        self.workspaces = workspaces
        self.courses = courses
        self.learning = learning
        self.assessments = assessments
        self.entitlements = entitlements
        self.clock = clock

    def bootstrap(
        self, raw_session_token: str | None = None, user_id: str | None = None
    ) -> tuple[str, DemoBootstrapResponse]:
        self.repository.ensure_seeded()
        current = self.identity.authenticate_optional(raw_session_token) if not user_id else None
        token, session = self.identity.issue_demo_session(
            user_id or (current.id if current else None)
        )
        return token, self._state(session)

    def reset(self, user_id: str | None = None) -> tuple[str, DemoBootstrapResponse]:
        self.repository.reset_demo()
        token, session = self.identity.issue_demo_session(user_id)
        return token, self._state(session)

    def _state(self, session) -> DemoBootstrapResponse:
        workspace_id = self.repository.get_primary_workspace_id(session.user.id)
        if workspace_id is None:
            raise APIError(404, "not_found", "The demo user has no workspace membership.")
        context = self.workspaces.resolve_context(workspace_id, session.user.id)
        workspace = self.workspaces.get_workspace(context)
        course_summaries = self.learning.my_courses(context).items
        course_details = [self.learning.outline(context, course.id) for course in course_summaries]
        assessment_items = [
            assessment
            for course in course_details
            for assessment in self.assessments.list_assessments(context, course.id).items
        ]
        schedule = [
            session_item
            for course in course_details
            for session_item in self.courses.upcoming_sessions(context, course.id).items
        ]
        return DemoBootstrapResponse(
            workspace=workspace,
            user=session.user,
            courses=course_details,
            assessments=assessment_items,
            members=self.workspaces.demo_bootstrap_members(workspace_id),
            grades=self.assessments.my_grades(context).items,
            schedule=schedule,
            entitlements=self.entitlements.effective(context),
            session=session,
            server_time=self.clock.now(),
        )
