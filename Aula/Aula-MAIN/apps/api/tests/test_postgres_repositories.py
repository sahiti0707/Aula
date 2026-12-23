"""Protocol-conformance checks for the PostgreSQL repository adapters.

These run without a live PostgreSQL server: they assert that each adapter
exposes every member of its repository protocol. Behaviour against a real
database (queries, RLS, transactions) is NOT covered here and remains
unverified without PostgreSQL.
"""

from __future__ import annotations

from app.adapters.postgres import (
    PostgreSQLAccessRepository,
    PostgreSQLAdminRepository,
    PostgreSQLCompletionRepository,
    PostgreSQLEntitlementRepository,
    PostgreSQLGroupRepository,
    PostgreSQLIdentityRepository,
    PostgreSQLLearningRepository,
    PostgreSQLMFARepository,
    PostgreSQLWorkspaceRepository,
)
from app.modules.access.repository import AccessRepository
from app.modules.admin.repository import AdminRepository
from app.modules.completion.repository import CompletionRepository
from app.modules.entitlements.repository import EntitlementRepository
from app.modules.groups.repository import GroupRepository
from app.modules.identity.repository import IdentityRepository
from app.modules.learning.repository import LearningRepository
from app.modules.mfa.repository import MFARepository
from app.modules.workspaces.repository import WorkspaceRepository


def _protocol_members(protocol: type) -> set[str]:
    try:
        from typing import get_protocol_members

        return set(get_protocol_members(protocol))
    except Exception:  # pragma: no cover - older Python without the helper
        return {name for name in dir(protocol) if not name.startswith("_")}


def _assert_implements(adapter: type, protocol: type) -> None:
    missing = sorted(
        member for member in _protocol_members(protocol) if not hasattr(adapter, member)
    )
    assert not missing, f"{adapter.__name__} is missing {missing} of {protocol.__name__}"


def test_access_repository_conforms() -> None:
    _assert_implements(PostgreSQLAccessRepository, AccessRepository)


def test_entitlement_repository_conforms() -> None:
    _assert_implements(PostgreSQLEntitlementRepository, EntitlementRepository)


def test_group_repository_conforms() -> None:
    _assert_implements(PostgreSQLGroupRepository, GroupRepository)


def test_learning_repository_conforms() -> None:
    _assert_implements(PostgreSQLLearningRepository, LearningRepository)


def test_completion_repository_conforms() -> None:
    _assert_implements(PostgreSQLCompletionRepository, CompletionRepository)


def test_mfa_repository_conforms() -> None:
    _assert_implements(PostgreSQLMFARepository, MFARepository)


def test_identity_repository_conforms() -> None:
    _assert_implements(PostgreSQLIdentityRepository, IdentityRepository)


def test_admin_repository_conforms() -> None:
    _assert_implements(PostgreSQLAdminRepository, AdminRepository)


def test_workspace_repository_conforms() -> None:
    _assert_implements(PostgreSQLWorkspaceRepository, WorkspaceRepository)


def test_course_repository_conforms() -> None:
    from app.adapters.postgres import PostgreSQLCourseRepository
    from app.modules.courses.repository import CourseRepository

    _assert_implements(PostgreSQLCourseRepository, CourseRepository)


def test_assessment_repository_conforms() -> None:
    from app.adapters.postgres import PostgreSQLAssessmentRepository
    from app.modules.assessments.repository import AssessmentRepository

    _assert_implements(PostgreSQLAssessmentRepository, AssessmentRepository)
