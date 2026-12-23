from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response, status

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context
from app.modules.assessments.schemas import (
    AnswerSaveRequest,
    AnswerSaveResponse,
    AssessmentsResponse,
    AssessmentStatusResponse,
    AssessmentSummary,
    AttemptDetailResponse,
    AttemptStartRequest,
    GradebookResponse,
    QuestionTypePublic,
    SubmissionResponse,
)

router = APIRouter(tags=["assessments"])

@router.get("/question-types", response_model=list[QuestionTypePublic])
def question_types(
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> list[QuestionTypePublic]:
    return container.assessments.question_types()

@router.get("/courses/{course_id}/assessments", response_model=AssessmentsResponse)
def assessments(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> AssessmentsResponse:
    return container.assessments.list_assessments(context, course_id)

@router.get("/assessments/{assessment_id}", response_model=AssessmentSummary)
def assessment(
    assessment_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> AssessmentSummary:
    return container.assessments.get_assessment(context, assessment_id)

@router.get("/assessments/{assessment_id}/status", response_model=AssessmentStatusResponse)
def assessment_status(
    assessment_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> AssessmentStatusResponse:
    return container.assessments.status(context, assessment_id)

@router.post("/assessments/{assessment_id}/attempts", response_model=AttemptDetailResponse)
def start_attempt(
    assessment_id: str,
    payload: AttemptStartRequest,
    response: Response,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
    idempotency_key: Annotated[str | None, Header()] = None,
) -> AttemptDetailResponse:
    detail, created = container.assessments.start_attempt(
        context, assessment_id, practice=payload.practice, idempotency_key=idempotency_key
    )
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return detail

@router.get("/attempts/{attempt_id}", response_model=AttemptDetailResponse)
def get_attempt(
    attempt_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> AttemptDetailResponse:
    return container.assessments.get_attempt(context, attempt_id)

@router.put("/attempts/{attempt_id}/answers/{attempt_question_id}",
    response_model=AnswerSaveResponse,
)
def save_answer(
    attempt_id: str,
    attempt_question_id: str,
    payload: AnswerSaveRequest,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> AnswerSaveResponse:
    return container.assessments.save_answer(context, attempt_id, attempt_question_id, payload)

@router.post("/attempts/{attempt_id}/submit", response_model=SubmissionResponse)
def submit_attempt(
    attempt_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> SubmissionResponse:
    return container.assessments.submit(context, attempt_id)

@router.get("/me/grades", response_model=GradebookResponse)
def my_grades(
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> GradebookResponse:
    return container.assessments.my_grades(context)

@router.get("/courses/{course_id}/gradebook", response_model=GradebookResponse)
def course_gradebook(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> GradebookResponse:
    return container.assessments.course_gradebook(context, course_id)

@router.get("/courses/{course_id}/gradebook/export")
def export_gradebook(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> Response:
    csv_content = container.assessments.export_gradebook_csv(context, course_id)
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=gradebook-" + course_id + ".csv"
    },
)

@router.get("/leaderboard/{course_id}")
def course_leaderboard(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> dict:
    # Simple leaderboard using gradebook data
    grades = container.assessments.leaderboard(context, course_id)
    # Filter to valid entries and sort by score descending
    valid_grades = [g for g in grades if g and g.get("score") is not None]
    sorted_grades = sorted(valid_grades, key=lambda x: x.get("score", 0) or 0, reverse=True)[:20]
    return {
        "course_id": course_id,
        "leaderboard": sorted_grades,
        "total_students": len(valid_grades),
    }