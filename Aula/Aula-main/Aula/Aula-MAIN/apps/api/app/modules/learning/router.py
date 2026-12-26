from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context
from app.modules.courses.schemas import CourseDetail, CoursesResponse
from app.modules.learning.schemas import (
    LessonProgressPublic,
    LessonProgressUpdate,
    LessonViewResponse,
)

router = APIRouter(tags=["learning"])


@router.get("/me/courses", response_model=CoursesResponse)
def my_courses(
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> CoursesResponse:
    return container.learning.my_courses(context)


@router.get("/courses/{course_id}/outline", response_model=CourseDetail)
def outline(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> CourseDetail:
    return container.learning.outline(context, course_id)


@router.get("/lessons/{lesson_id}/view", response_model=LessonViewResponse)
def view_lesson(
    lesson_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> LessonViewResponse:
    return container.learning.view_lesson(context, lesson_id)


@router.put("/lessons/{lesson_id}/progress", response_model=LessonProgressPublic)
def update_progress(
    lesson_id: str,
    payload: LessonProgressUpdate,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> LessonProgressPublic:
    return container.learning.update_progress(context, lesson_id, payload)
