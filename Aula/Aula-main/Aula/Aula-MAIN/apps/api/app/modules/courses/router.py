from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context
from app.modules.courses.schemas import (
    CourseDetail,
    CoursesResponse,
    CourseSummary,
    LiveSessionsResponse,
)

router = APIRouter(tags=["courses"])


@router.get("/courses", response_model=CoursesResponse)
def courses(
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> CoursesResponse:
    return container.courses.list_courses(context)


@router.get("/courses/{course_id}", response_model=CourseDetail)
def course(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> CourseDetail:
    return container.courses.get_course(context, course_id)

@router.post("/courses/{course_id}/clone", response_model=CourseSummary)
def clone_course(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> CourseSummary:
    return container.courses.clone_course(context, course_id)

@router.post("/courses/{course_id}/clone", response_model=CourseSummary)
def clone_course(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> CourseSummary:
    # Clone course - new course owned by the workspace
    original = container.courses.get_course(context, course_id)
    if not original:
        raise APIError(404, "not_found", f"Course {course_id} not found.")
    
    # Verify user has access
    if not context.is_staff and original.uploaded_by != context.user_id:
        raise APIError(403, "permission_denied", "Only course owner or staff can clone courses.")
    
    # Create cloned course
    cloned = container.courses.clone_course(context, course_id)
    if not cloned:
        raise APIError(500, "clone_failed", "Failed to clone course.")
    return cloned


@router.get("/courses/{course_id}/sessions/upcoming", response_model=LiveSessionsResponse)
def upcoming_sessions(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> LiveSessionsResponse:
    return container.courses.upcoming_sessions(context, course_id)
