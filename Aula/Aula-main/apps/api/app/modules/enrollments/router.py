from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context
from app.modules.enrollments.schemas import (
    BulkEnrollmentConfirmRequest,
    BulkEnrollmentPreviewRequest,
    BulkEnrollmentPreviewResponse,
    BulkEnrollmentResult,
)

router = APIRouter(tags=["enrollments"])


# The service enforces course.manage authorization for both endpoints.
@router.post(
    "/courses/{course_id}/enrollments/bulk/preview",
    response_model=BulkEnrollmentPreviewResponse,
)
def preview_bulk_enrollment(
    course_id: str,
    payload: BulkEnrollmentPreviewRequest,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> BulkEnrollmentPreviewResponse:
    return container.enrollments.preview(context, course_id, payload)


@router.post(
    "/courses/{course_id}/enrollments/bulk/confirm",
    response_model=BulkEnrollmentResult,
)
def confirm_bulk_enrollment(
    course_id: str,
    payload: BulkEnrollmentConfirmRequest,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> BulkEnrollmentResult:
    return container.enrollments.confirm(context, course_id, payload)
