from typing import Annotated

from fastapi import APIRouter, Depends

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context
from app.modules.certificates.schemas import (
    CertificateIssueRequest,
    CertificateListResponse,
    CertificatePublic,
    VerificationPublic,
)

router = APIRouter(tags=["certificates"])


@router.get("/certificates", response_model=CertificateListResponse)
def list_certificates(
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> CertificateListResponse:
    return container.certificates.list(context)


@router.post("/certificates/issue", response_model=CertificatePublic)
def issue_certificate(
    payload: CertificateIssueRequest,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> dict:
    return container.certificates.issue(context, payload).public()


@router.post("/certificates/{certificate_id}/revoke", response_model=CertificatePublic)
def revoke_certificate(
    certificate_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> dict:
    return container.certificates.revoke(context, certificate_id).public()


public_router = APIRouter(tags=["certificates"])


@router.get("/public/certificates/verify/{code}", response_model=VerificationPublic)
def verify_certificate(code: str, container=Depends(get_container)) -> dict:
    return container.certificates.verify(code).public()
