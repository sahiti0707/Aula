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


@router.get("/assessments/{assessment_id}/status", response_model=AssessmentStatusResponse)
def assessment_status(
    assessment_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> AssessmentStatusResponse:
    return container.assessments.status(context, assessment_id)


@router.post("/assessments/{assessment_id}/attempts", response_model=AttemptDetailResponse)
def start_attempt(
    response: Response,
    assessment_id: str,
    payload: AttemptStartRequest | None = None,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key", max_length=128)] = None,
    context: RequestContext = Depends(workspace_context),
    container=Depends(get_container),
) -> AttemptDetailResponse:
    detail, created = container.assessments.start_attempt(
        context,
        assessment_id,
        practice=payload.practice if payload else False,
        idempotency_key=idempotency_key,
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


@router.put(
    "/attempts/{attempt_id}/answers/{attempt_question_id}",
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


@router.get("/attempts/{attempt_id}/result", response_model=SubmissionResponse)
def attempt_result(
    attempt_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> SubmissionResponse:
    return container.assessments.result(context, attempt_id)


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
