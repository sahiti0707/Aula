from __future__ import annotations

from dataclasses import dataclass

from app.adapters.demo import InMemoryDemoRepository
from app.kernel.clock import Clock, SystemClock
from app.kernel.settings import Settings
from app.modules.access import AccessService
from app.modules.assessments import AssessmentService
from app.modules.courses import CourseService
from app.modules.demo import DemoService
from app.modules.demo import constants as demo_ids
from app.modules.entitlements import EntitlementService
from app.modules.identity import IdentityService
from app.modules.learning import LearningService
from app.modules.workspaces import WorkspaceService


@dataclass(slots=True)
class Container:
    settings: Settings
    repository: InMemoryDemoRepository
    identity: IdentityService
    workspaces: WorkspaceService
    courses: CourseService
    access: AccessService
    learning: LearningService
    assessments: AssessmentService
    entitlements: EntitlementService
    demo: DemoService


def build_container(settings: Settings, clock: Clock | None = None) -> Container:
    clock = clock or SystemClock()
    repository = InMemoryDemoRepository(clock)
    identity = IdentityService(
        repository,
        clock,
        default_demo_user_id=demo_ids.USER_STUDENT,
        cookie_secure=settings.demo_cookie_secure,
    )
    entitlements = EntitlementService(repository)
    workspaces = WorkspaceService(repository, clock, entitlements)
    access = AccessService(repository, clock)
    courses = CourseService(repository, access, clock)
    learning = LearningService(repository, courses, access, clock)
    assessments = AssessmentService(repository, courses, access, entitlements, clock)
    demo = DemoService(
        repository,
        identity,
        workspaces,
        courses,
        learning,
        assessments,
        entitlements,
        clock,
    )
    return Container(
        settings=settings,
        repository=repository,
        identity=identity,
        workspaces=workspaces,
        courses=courses,
        access=access,
        learning=learning,
        assessments=assessments,
        entitlements=entitlements,
        demo=demo,
    )
