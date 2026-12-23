from __future__ import annotations

from dataclasses import dataclass

from app.adapters.demo import InMemoryDemoRepository
from app.adapters.payments.mock_gateway import MockPaymentGateway
from app.kernel.clock import Clock, SystemClock
from app.kernel.settings import Settings
from app.modules.access import AccessService
from app.modules.admin import AdminService
from app.modules.ai_assistant import AIExamGenerationService, AISummaryService, AITutorService
from app.modules.assessments import AssessmentService
from app.modules.completion import CompletionService
from app.modules.courses import CourseService
from app.modules.demo import DemoService
from app.modules.demo import constants as demo_ids
from app.modules.enrollments import EnrollmentService
from app.modules.entitlements import EntitlementService
from app.modules.groups import ClassroomService
from app.modules.identity import IdentityService
from app.modules.learning import LearningService
from app.modules.materials import MaterialService
from app.modules.mfa import MFAService
from app.modules.catalog import CatalogService
from app.modules.commerce import CheckoutService
from app.modules.billing import BillingService
from app.modules.certificates import CertificateService
from app.modules.payments import PaymentService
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
    materials: MaterialService
    ai_assistant: AIExamGenerationService
    ai_tutor: AITutorService
    ai_summaries: AISummaryService
    classrooms: ClassroomService
    completion: CompletionService
    enrollments: EnrollmentService
    mfa: MFAService
    admin: AdminService
    entitlements: EntitlementService
    catalog: CatalogService
    commerce: CheckoutService
    billing: BillingService
    certificates: CertificateService
    payments: PaymentService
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
    materials = MaterialService(repository, courses, access, clock)
    from app.adapters.llm.mock_adapter import MockLLMProvider

    llm = MockLLMProvider()
    ai_assistant = AIExamGenerationService(
        repository, courses, access, llm, clock
    )
    ai_tutor = AITutorService(
        repository, courses, access, llm, clock
    )
    ai_summaries = AISummaryService(repository, courses, access, llm, clock)
    classrooms = ClassroomService(repository, clock)
    completion = CompletionService(repository, courses, learning, assessments, clock)
    enrollments = EnrollmentService(repository, courses, clock)
    mfa = MFAService(repository, identity, clock)
    admin = AdminService(repository, entitlements, clock)
    catalog = CatalogService(repository)
    # InMemoryDemoRepository implements every repository protocol, so pass the
    # repository object itself (not its internal dicts) to the R2 services.
    gateway = MockPaymentGateway()
    commerce = CheckoutService(
        repository,
        repository,
        catalog,
        gateway,
        clock,
        settings,
    )
    billing = BillingService(
        repository,
        entitlements,
        gateway,
        clock,
    )
    certificates = CertificateService(
        repository,
        completion,
        repository.identities,
        repository.workspaces,
        clock,
    )
    payments = PaymentService(
        repository,
        repository,
        access,
        commerce,
        gateway,
        clock,
    )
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
        materials=materials,
        ai_assistant=ai_assistant,
        ai_tutor=ai_tutor,
        ai_summaries=ai_summaries,
        classrooms=classrooms,
        completion=completion,
        enrollments=enrollments,
        mfa=mfa,
        admin=admin,
        entitlements=entitlements,
        catalog=catalog,
        commerce=commerce,
        billing=billing,
        certificates=certificates,
        payments=payments,
        demo=demo,
    )
