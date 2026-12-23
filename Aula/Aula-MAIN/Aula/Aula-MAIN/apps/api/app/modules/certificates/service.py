from __future__ import annotations

from dataclasses import replace

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.certificates.models import CertificateRecord
from app.modules.certificates.repository import CertificateRepository
from app.modules.certificates.schemas import (
    CertificateIssueRequest,
    CertificateListResponse,
    CertificatePublic,
    VerificationPublic,
)
from app.modules.completion import CompletionService
from app.modules.identity.repository import IdentityRepository
from app.modules.workspaces.repository import WorkspaceRepository


class CertificateService:
    def __init__(
        self,
        repository: CertificateRepository,
        completion: CompletionService,
        identities: IdentityRepository,
        workspaces: WorkspaceRepository,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.completion = completion
        self.identities = identities
        self.workspaces = workspaces
        self.clock = clock

    @staticmethod
    def public(certificate: CertificateRecord) -> CertificatePublic:
        return CertificatePublic(
            id=certificate.id,
            course_id=certificate.course_id,
            learner_name=certificate.learner_name,
            course_title=certificate.course_title,
            serial=certificate.serial,
            verification_code=certificate.verification_code,
            issued_at=certificate.issued_at,
            revoked_at=certificate.revoked_at,
            verification_url=f"/verify/{certificate.verification_code}",
        )

    def list(self, context: RequestContext) -> CertificateListResponse:
        items = self.repository.list_certificates(context.workspace_id)
        if not context.is_staff:
            items = [item for item in items if item.user_id == context.user_id]
        return CertificateListResponse(items=[self.public(item) for item in items])

    def issue(
        self, context: RequestContext, payload: CertificateIssueRequest
    ) -> CertificatePublic:
        existing = self.repository.find_certificate(
            context.workspace_id, payload.course_id, context.user_id
        )
        if existing is not None:
            return self.public(existing)
        # CompletionService is the only eligibility authority.
        if not self.completion.status(context, payload.course_id).completed:
            raise APIError(
                409,
                "course_not_completed",
                "Complete the course before requesting a certificate.",
            )
        course = self.completion.courses.get_course(context, payload.course_id)
        user = self.identities.get_user(context.user_id)
        if course is None or user is None:
            raise APIError(404, "not_found", "Course or learner not found.")
        now = self.clock.now()
        certificate = CertificateRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            course_id=payload.course_id,
            user_id=context.user_id,
            learner_name=user.full_name,
            course_title=course.title,
            serial=f"AULA-{now:%Y}-{new_id()[:8].upper()}",
            verification_code=new_id().replace("-", ""),
            issued_at=now,
        )
        with self.repository.transaction():
            self.repository.create_certificate(certificate)
        return self.public(certificate)

    def verify(self, code: str) -> VerificationPublic:
        certificate = self.repository.get_certificate_by_code(code)
        if certificate is None:
            raise APIError(404, "not_found", "Certificate not found.")
        workspace = self.workspaces.get_workspace(certificate.workspace_id)
        return VerificationPublic(
            valid=certificate.revoked_at is None,
            serial=certificate.serial,
            learner_name=certificate.learner_name,
            course_title=certificate.course_title,
            workspace_name=workspace.name if workspace is not None else "",
            issued_at=certificate.issued_at,
            revoked_at=certificate.revoked_at,
        )

    def revoke(self, context: RequestContext, certificate_id: str) -> CertificatePublic:
        if not context.is_staff:
            raise APIError(403, "permission_denied", "Only staff can revoke certificates.")
        certificate = self.repository.get_certificate(context.workspace_id, certificate_id)
        if certificate is None:
            raise APIError(404, "not_found", "Certificate not found.")
        certificate = replace(certificate, revoked_at=self.clock.now())
        with self.repository.transaction():
            self.repository.save_certificate(certificate)
        return self.public(certificate)
