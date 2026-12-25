from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from app.adapters.demo import InMemoryDemoRepository
from app.adapters.email import SMTPEmailProvider
from app.adapters.payments.mock_gateway import MockPaymentGateway
from app.kernel.clock import Clock, SystemClock
from app.kernel.context import RequestContext
from app.kernel.settings import Settings
from app.modules.access import AccessService
from app.modules.admin import AdminService
from app.modules.ai_assistant import AIExamGenerationService, AISummaryService, AITutorService
from app.modules.announcements.service import AnnouncementService
from app.modules.assessments import AssessmentService
from app.modules.catalog import CatalogService
from app.modules.billing import BillingService
from app.modules.certificates import CertificateService
from app.modules.commerce import CheckoutService
from app.modules.completion import CompletionService
from app.modules.courses import CourseService
from app.modules.demo import DemoService
from app.modules.demo import constants as demo_ids
from app.modules.discussions.service import DiscussionService
from app.modules.enrollments import EnrollmentService
from app.modules.entitlements import EntitlementService
from app.modules.groups import ClassroomService
from app.modules.identity import IdentityService
from app.modules.learning import LearningService
from app.modules.materials import MaterialService
from app.modules.mfa import MFAService
from app.modules.onboarding.service import OnboardingService
from app.modules.payments import PaymentService
from app.modules.storage.service import StorageService
from app.modules.teaching_assistants.service import TeachingAssistantService
from app.modules.workspaces import WorkspaceService
from app.ports.providers import StoragePort

if TYPE_CHECKING:
    from app.adapters.postgres.runtime import PostgresRuntime


@dataclass(slots=True)
class Container:
    settings: Settings
    repository: Any
    identity: IdentityService
    email_provider: SMTPEmailProvider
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
    announcements: AnnouncementService
    discussions: DiscussionService
    teaching_assistants: TeachingAssistantService
    onboarding: OnboardingService
    storage: StorageService
    storage_adapter: StoragePort


def _build_storage_adapter(settings: Settings, base_url: str) -> StoragePort:
    from app.adapters.storage import LocalStorageAdapter, S3StorageAdapter

    backend = settings.storage_backend.strip().lower()
    if backend == "s3":
        return S3StorageAdapter(settings)
    return LocalStorageAdapter(settings, base_url)


def build_container(
    settings: Settings,
    clock: Clock | None = None,
    *,
    context: RequestContext | None = None,
    postgres_runtime: PostgresRuntime | None = None,
) -> Container:
    clock = clock or SystemClock()
    if postgres_runtime is not None:
        repository = postgres_runtime.repository_for(
            context or postgres_runtime.bootstrap_context()
        )
    else:
        repository = InMemoryDemoRepository(clock)

    email_provider = SMTPEmailProvider(settings=settings, repository=repository)
    identity = IdentityService(
        repository,
        clock,
        default_demo_user_id=demo_ids.USER_STUDENT,
        cookie_secure=settings.demo_cookie_secure,
        email_provider=email_provider,
        settings=settings,
    )
    entitlements = EntitlementService(repository)
    workspaces = WorkspaceService(repository, clock, entitlements)
    access = AccessService(repository, clock)
    courses = CourseService(repository, access, clock)
    learning = LearningService(repository, courses, access, clock)
    assessments = AssessmentService(repository, courses, access, entitlements, clock)
    materials = MaterialService(repository, courses, access, clock)
    from app.adapters.llm.mock_adapter import MockLLMProvider

    llm = MockLLMProvider(settings)
    ai_assistant = AIExamGenerationService(repository, courses, access, llm, clock)
    ai_tutor = AITutorService(repository, courses, access, llm, clock)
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
    billing = BillingService(repository, entitlements, gateway, clock)
    certificates = CertificateService(
        repository,
        completion,
        repository.identities,
        repository.workspaces,
        clock,
    )
    payments = PaymentService(repository, repository, access, commerce, gateway, clock)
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

    # Production capability modules
    teaching_assistants = TeachingAssistantService(repository, clock)
    announcements = AnnouncementService(repository, clock, teaching_assistants)
    discussions = DiscussionService(repository, clock, teaching_assistants)
    onboarding = OnboardingService(repository, clock)
    storage_adapter = _build_storage_adapter(settings, settings.public_base_url)
    storage = StorageService(repository, storage_adapter, clock, settings)

    return Container(
        settings=settings,
        repository=repository,
        identity=identity,
        email_provider=email_provider,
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
        announcements=announcements,
        discussions=discussions,
        teaching_assistants=teaching_assistants,
        onboarding=onboarding,
        storage=storage,
        storage_adapter=storage_adapter,
    )
