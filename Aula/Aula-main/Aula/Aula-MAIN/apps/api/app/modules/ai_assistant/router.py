from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context, require_permission
from app.modules.ai_assistant.schemas import (
    AIChatMessageRequest,
    AIChatMessagePublic,
    AIChatSessionPublic,
    AIExamApproveRequest,
    AIExamGenerateResponse,
    AIExamRequestCreate,
    AIExamRequestPublic,
    AISummaryGenerateRequest,
    AISummaryListResponse,
    AISummaryPublic,
    AISummaryUpdateRequest,
    BankQuestionPublic,
    GeneratedExamPublic,
    GeneratedQuestionPublic,
)

router = APIRouter(tags=["ai_assistant"])


# --- AI Exam Generation (faculty only) ---

@router.post(
    "/courses/{course_id}/ai/exams/generate",
    response_model=AIExamGenerateResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_exam(
    course_id: str,
    payload: AIExamRequestCreate,
    context: Annotated[RequestContext, Depends(require_permission("assessment.manage"))],
    container=Depends(get_container),
) -> AIExamGenerateResponse:
    return container.ai_assistant.generate_exam(context, course_id, payload)


@router.get(
    "/courses/{course_id}/ai/exams/requests",
    response_model=list[AIExamRequestPublic],
)
def list_exam_requests(
    course_id: str,
    context: Annotated[RequestContext, Depends(require_permission("assessment.manage"))],
    container=Depends(get_container),
) -> list[AIExamRequestPublic]:
    return container.ai_assistant.list_requests(context, course_id)


@router.get(
    "/ai/exams/requests/{request_id}",
    response_model=AIExamRequestPublic,
)
def get_exam_request(
    request_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> AIExamRequestPublic:
    return container.ai_assistant.get_request(context, request_id)


@router.post(
    "/ai/exams/requests/{request_id}/approve",
    response_model=AIExamRequestPublic,
)
def approve_exam_request(
    request_id: str,
    payload: AIExamApproveRequest,
    context: Annotated[RequestContext, Depends(require_permission("assessment.manage"))],
    container=Depends(get_container),
) -> AIExamRequestPublic:
    return container.ai_assistant.approve_request(context, request_id, payload.approve)


@router.get(
    "/courses/{course_id}/ai/exams",
    response_model=list[GeneratedExamPublic],
)
def list_generated_exams(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> list[GeneratedExamPublic]:
    return container.ai_assistant.list_generated_exams(context, course_id)


@router.get(
    "/ai/exams/{exam_id}",
    response_model=tuple[GeneratedExamPublic, list[GeneratedQuestionPublic]],
)
def get_generated_exam(
    exam_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
):
    return container.ai_assistant.get_generated_exam(context, exam_id)


# --- AI Tutor (students only) ---

@router.get(
    "/courses/{course_id}/ai/tutor/sessions",
    response_model=list[AIChatSessionPublic],
)
def list_tutor_sessions(
    course_id: str,
    context: Annotated[RequestContext, Depends(require_permission("course.learn"))],
    container=Depends(get_container),
) -> list[AIChatSessionPublic]:
    return container.ai_assistant.list_sessions(context, course_id)


@router.post(
    "/courses/{course_id}/ai/tutor/sessions",
    response_model=AIChatSessionPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_tutor_session(
    course_id: str,
    payload: dict,
    context: Annotated[RequestContext, Depends(require_permission("course.learn"))],
    container=Depends(get_container),
) -> AIChatSessionPublic:
    title = payload.get("title", "New tutoring session")
    return container.ai_assistant.create_session(context, course_id, title)


@router.post(
    "/ai/tutor/sessions/{session_id}/messages",
    response_model=tuple[AIChatMessagePublic, AIChatMessagePublic],
)
def send_tutor_message(
    session_id: str,
    payload: AIChatMessageRequest,
    context: Annotated[RequestContext, Depends(require_permission("course.learn"))],
    container=Depends(get_container),
):
    return container.ai_assistant.send_message(context, session_id, payload)


@router.get(
    "/ai/tutor/sessions/{session_id}/messages",
    response_model=list[AIChatMessagePublic],
)
def get_tutor_messages(
    session_id: str,
    context: Annotated[RequestContext, Depends(require_permission("course.learn"))],
    container=Depends(get_container),
) -> list[AIChatMessagePublic]:
    return container.ai_assistant.get_messages(context, session_id)


@router.get(
    "/courses/{course_id}/ai/questions/approved",
    response_model=list[BankQuestionPublic],
)
def list_approved_ai_questions(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> list[BankQuestionPublic]:
    return container.ai_assistant.list_approved_questions(context, course_id)


# --- AI lesson summaries (draft -> edit -> publish) ---

@router.post(
    "/courses/{course_id}/ai/summaries/generate",
    response_model=AISummaryPublic,
    status_code=status.HTTP_201_CREATED,
)
def generate_summary(
    course_id: str,
    payload: AISummaryGenerateRequest,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> AISummaryPublic:
    return container.ai_summaries.generate(context, course_id, payload)


@router.get(
    "/courses/{course_id}/ai/summaries",
    response_model=AISummaryListResponse,
)
def list_summaries(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> AISummaryListResponse:
    return container.ai_summaries.list(context, course_id)


@router.get("/ai/summaries/{summary_id}", response_model=AISummaryPublic)
def get_summary(
    summary_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> AISummaryPublic:
    return container.ai_summaries.get(context, summary_id)


@router.put("/ai/summaries/{summary_id}", response_model=AISummaryPublic)
def update_summary(
    summary_id: str,
    payload: AISummaryUpdateRequest,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> AISummaryPublic:
    return container.ai_summaries.update(context, summary_id, payload)


@router.post("/ai/summaries/{summary_id}/publish", response_model=AISummaryPublic)
def publish_summary(
    summary_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> AISummaryPublic:
    return container.ai_summaries.publish(context, summary_id)
