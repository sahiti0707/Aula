from app.adapters.postgres.access_repository import PostgreSQLAccessRepository
from app.adapters.postgres.admin_repository import PostgreSQLAdminRepository
from app.adapters.postgres.assessment_repository import PostgreSQLAssessmentRepository
from app.adapters.postgres.completion_repository import PostgreSQLCompletionRepository
from app.adapters.postgres.course_repository import PostgreSQLCourseRepository
from app.adapters.postgres.entitlement_repository import PostgreSQLEntitlementRepository
from app.adapters.postgres.group_repository import PostgreSQLGroupRepository
from app.adapters.postgres.identity_repository import PostgreSQLIdentityRepository
from app.adapters.postgres.learning_repository import PostgreSQLLearningRepository
from app.adapters.postgres.mfa_repository import PostgreSQLMFARepository
from app.adapters.postgres.workspace_repository import PostgreSQLWorkspaceRepository

__all__ = [
    "PostgreSQLAccessRepository",
    "PostgreSQLAdminRepository",
    "PostgreSQLAssessmentRepository",
    "PostgreSQLCompletionRepository",
    "PostgreSQLCourseRepository",
    "PostgreSQLEntitlementRepository",
    "PostgreSQLGroupRepository",
    "PostgreSQLIdentityRepository",
    "PostgreSQLLearningRepository",
    "PostgreSQLMFARepository",
    "PostgreSQLWorkspaceRepository",
]
