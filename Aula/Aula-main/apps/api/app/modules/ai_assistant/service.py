from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.access import AccessService
from app.modules.ai_assistant.models import (
    AIChatMessageRecord,
    AIChatSessionRecord,
    AIExamRequestRecord,
    AISummaryRecord,
    GeneratedExamRecord,
    GeneratedQuestionRecord,
)
from app.modules.ai_assistant.repository import AIRepository
from app.modules.ai_assistant.schemas import (
    AIChatMessagePublic,
    AIChatSessionPublic,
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
from app.modules.courses import CourseService
from app.ports.providers import LLMProvider


def _exam_request_public(req: AIExamRequestRecord) -> AIExamRequestPublic:
    return AIExamRequestPublic(
        id=req.id,
        course_id=req.course_id,
        material_id=req.material_id,
        test_pattern=req.test_pattern,
        num_questions=req.num_questions,
        total_marks=req.total_marks,
        difficulty=req.difficulty,
        status=req.status,
        created_at=req.created_at,
        approved_at=req.approved_at,
        approved_by=req.approved_by,
    )


def _generated_exam_public(
    exam: GeneratedExamRecord, questions: list[GeneratedQuestionRecord]
) -> GeneratedExamPublic:
    return GeneratedExamPublic(
        id=exam.id,
        course_id=exam.course_id,
        ai_request_id=exam.ai_request_id,
        title=exam.title,
        description=exam.description,
        duration_min=exam.duration_min,
        max_attempts=exam.max_attempts,
        release_policy=exam.release_policy,
        status=exam.status,
        created_at=exam.created_at,
        published_at=exam.published_at,
        question_count=len(questions),
        total_points=sum(q.default_points for q in questions),
    )


class AIExamGenerationService:
    def __init__(
        self,
        repository: AIRepository,
        courses: CourseService,
        access: AccessService,
        llm: LLMProvider,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.courses = courses
        self.access = access
        self.llm = llm
        self.clock = clock

    def list_requests(
        self, context: RequestContext, course_id: str
    ) -> list[AIExamRequestPublic]:
        self.courses.get_course(context, course_id)
        if context.is_staff:
            items = self.repository.list_exam_requests(
                context.workspace_id, course_id, context.user_id
            )
        else:
            items = self.repository.list_exam_requests(
                context.workspace_id, course_id, None
            )
            items = [i for i in items if i.status == "approved"]
        return [_exam_request_public(i) for i in items]

    def generate_exam(
        self, context: RequestContext, course_id: str, payload: AIExamRequestCreate
    ) -> AIExamGenerateResponse:
        if not context.is_staff:
            raise APIError(403, "permission_denied", "Only faculty can generate exams.")
        self.courses.get_course(context, course_id)
        now = self.clock.now()

        # Build prompt from material context if provided
        material_context = ""
        if payload.material_id:
            material_context = (
                f"\nSource material ID: {payload.material_id}\n"
                "Use the uploaded course material as the primary reference for question content."
            )

        prompt = (
            f"You are an expert assessment designer. Generate a {payload.test_pattern} exam "
            f"for a university-level course.\n"
            f"Requirements:\n"
            f"- Number of questions: {payload.num_questions}\n"
            f"- Total marks: {payload.total_marks}\n"
            f"- Difficulty level: {payload.difficulty}\n"
            f"- Test pattern: {payload.test_pattern}\n"
            f"{material_context}\n"
            "Return a JSON object matching the provided schema. Each question must include "
            "type, body, answer_key, grading_mode, default_points, and position. "
            "Do not include answer keys in the visible question body for students."
        )

        schema = {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "description": {"type": "string"},
                "questions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "type": {
                                "type": "string",
                                "enum": ["mcq", "multi_select", "true_false", "short_answer", "long_answer"],
                            },
                            "body": {"type": "object"},
                            "answer_key": {},
                            "grading_mode": {"type": "string"},
                            "default_points": {"type": "number"},
                            "position": {"type": "integer"},
                        },
                        "required": ["type", "body", "answer_key", "grading_mode", "default_points", "position"],
                    },
                },
            },
            "required": ["title", "description", "questions"],
        }

        llm_result = self.llm.generate_structured(
            capability="ai.exam_generation", prompt=prompt, schema=schema
        )

        request = AIExamRequestRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            course_id=course_id,
            faculty_id=context.user_id,
            material_id=payload.material_id,
            test_pattern=payload.test_pattern,
            num_questions=payload.num_questions,
            total_marks=payload.total_marks,
            difficulty=payload.difficulty,
            status="draft",
            created_at=now,
            approved_at=None,
            approved_by=None,
        )

        questions_data = llm_result.get("questions", [])[: payload.num_questions]
        generated_questions: list[GeneratedQuestionRecord] = []
        for idx, q in enumerate(questions_data, start=1):
            generated_questions.append(
                GeneratedQuestionRecord(
                    id=new_id(),
                    workspace_id=context.workspace_id,
                    exam_id="",  # set after exam creation
                    type=q.get("type", "mcq"),
                    body=q.get("body", {}),
                    answer_key=q.get("answer_key"),
                    grading_mode=q.get("grading_mode", "auto"),
                    default_points=float(q.get("default_points", 1.0)),
                    position=idx,
                )
            )

        exam = GeneratedExamRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            course_id=course_id,
            ai_request_id=request.id,
            title=llm_result.get("title", f"AI-generated {payload.test_pattern} exam"),
            description=llm_result.get("description", ""),
            duration_min=payload.num_questions * 2,
            max_attempts=1,
            release_policy="manual",
            status="draft",
            created_at=now,
            published_at=None,
        )

        with self.repository.transaction():
            self.repository.create_exam_request(request)
            for q in generated_questions:
                q.exam_id = exam.id
            self.repository.create_generated_exam(exam)
            self.repository.create_generated_questions(generated_questions)

        return AIExamGenerateResponse(
            request_id=request.id,
            exam_id=exam.id,
            status="draft",
            questions=[
                GeneratedQuestionPublic(
                    id=q.id,
                    type=q.type,
                    position=q.position,
                    points=q.default_points,
                    body=q.body,
                    answer_key=q.answer_key,
                )
                for q in generated_questions
            ],
        )

    def get_request(
        self, context: RequestContext, request_id: str
    ) -> AIExamRequestPublic:
        req = self.repository.get_exam_request(context.workspace_id, request_id)
        if req is None:
            raise APIError(404, "not_found", "AI exam request not found.")
        if not context.is_staff and req.status != "approved":
            raise APIError(404, "not_found", "AI exam request not found.")
        return _exam_request_public(req)

    def approve_request(
        self, context: RequestContext, request_id: str, approve: bool
    ) -> AIExamRequestPublic:
        if not context.is_staff:
            raise APIError(403, "permission_denied", "Only faculty can approve exam requests.")
        now = self.clock.now()
        req = self.repository.get_exam_request(context.workspace_id, request_id)
        if req is None:
            raise APIError(404, "not_found", "AI exam request not found.")
        if req.status != "draft":
            raise APIError(409, "conflict", "Only draft requests can be approved or rejected.")
        req.status = "approved" if approve else "rejected"
        if approve:
            req.approved_at = now
            req.approved_by = context.user_id
        self.repository.update_exam_request(req)
        if approve:
            # Approved AI questions enter the usable question bank.
            from app.modules.assessments.models import QuestionRecord

            for exam in self.repository.list_generated_exams(
                context.workspace_id, req.course_id
            ):
                if exam.ai_request_id != req.id:
                    continue
                for question in self.repository.list_generated_questions(
                    context.workspace_id, exam.id
                ):
                    self.repository.create_bank_question(
                        QuestionRecord(
                            id=new_id(),
                            workspace_id=context.workspace_id,
                            course_id=req.course_id,
                            type=question.type,
                            body=question.body,
                            answer_key=question.answer_key,
                            grading_mode=question.grading_mode,
                            default_points=question.default_points,
                            status="approved",
                            tags=["ai-generated"],
                        )
                    )
        return _exam_request_public(req)

    def list_approved_questions(
        self, context: RequestContext, course_id: str
    ) -> list[BankQuestionPublic]:
        if not context.is_staff:
            raise APIError(403, "permission_denied", "Only faculty can view the question bank.")
        self.courses.get_course(context, course_id)
        items = self.repository.list_bank_questions(context.workspace_id, course_id)
        return [
            BankQuestionPublic(
                id=item.id,
                type=item.type,
                points=item.default_points,
                body=item.body,
                answer_key=item.answer_key,
            )
            for item in items
        ]

    def list_generated_exams(
        self, context: RequestContext, course_id: str
    ) -> list[GeneratedExamPublic]:
        self.courses.get_course(context, course_id)
        items = self.repository.list_generated_exams(context.workspace_id, course_id)
        if not context.is_staff:
            items = [i for i in items if i.status == "published"]
        result = []
        for exam in items:
            questions = self.repository.list_generated_questions(
                context.workspace_id, exam.id
            )
            result.append(_generated_exam_public(exam, questions))
        return result

    def get_generated_exam(
        self, context: RequestContext, exam_id: str
    ) -> tuple[GeneratedExamPublic, list[GeneratedQuestionPublic]]:
        exam = self.repository.get_generated_exam(context.workspace_id, exam_id)
        if exam is None:
            raise APIError(404, "not_found", "Generated exam not found.")
        if not context.is_staff and exam.status != "published":
            raise APIError(404, "not_found", "Generated exam not found.")
        questions = self.repository.list_generated_questions(
            context.workspace_id, exam_id
        )
        return (
            _generated_exam_public(exam, questions),
            [
                GeneratedQuestionPublic(
                    id=q.id,
                    type=q.type,
                    position=q.position,
                    points=q.default_points,
                    body=q.body,
                    answer_key=None if not context.is_staff else q.answer_key,
                )
                for q in sorted(questions, key=lambda x: x.position)
            ],
        )


class AITutorService:
    def __init__(
        self,
        repository: AIRepository,
        courses: CourseService,
        access: AccessService,
        llm: LLMProvider,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.courses = courses
        self.access = access
        self.llm = llm
        self.clock = clock

    def list_sessions(
        self, context: RequestContext, course_id: str
    ) -> list[AIChatSessionPublic]:
        self.courses.get_course(context, course_id)
        items = self.repository.list_chat_sessions(
            context.workspace_id, course_id, context.user_id
        )
        return [
            AIChatSessionPublic(
                id=s.id,
                course_id=s.course_id,
                title=s.title,
                created_at=s.created_at,
                updated_at=s.updated_at,
            )
            for s in items
        ]

    def create_session(
        self, context: RequestContext, course_id: str, title: str
    ) -> AIChatSessionPublic:
        self.courses.get_course(context, course_id)
        if not context.can("course.learn"):
            raise APIError(403, "permission_denied", "Only enrolled learners can use the AI tutor.")
        now = self.clock.now()
        session = AIChatSessionRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            course_id=course_id,
            user_id=context.user_id,
            title=title,
            created_at=now,
            updated_at=now,
        )
        self.repository.create_chat_session(session)
        return AIChatSessionPublic(
            id=session.id,
            course_id=session.course_id,
            title=session.title,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )

    def send_message(
        self, context: RequestContext, session_id: str, payload
    ) -> tuple[AIChatMessagePublic, AIChatMessagePublic]:
        now = self.clock.now()
        session = self.repository.get_chat_session(context.workspace_id, session_id)
        if session is None:
            raise APIError(404, "not_found", "Chat session not found.")
        if session.user_id != context.user_id:
            raise APIError(403, "permission_denied", "You do not own this session.")
        course = self.courses.get_course(context, session.course_id)

        user_message = AIChatMessageRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            session_id=session_id,
            role="user",
            content=payload.message,
            created_at=now,
        )
        self.repository.create_chat_message(user_message)

        # Build conversation history for the LLM
        history = self.repository.list_chat_messages(context.workspace_id, session_id)
        conversation = "\n".join(
            f"{msg.role}: {msg.content}" for msg in history[-10:]
        )

        # Extract lesson content from the course to give the tutor context
        lesson_texts: list[str] = []
        for module in course.modules:
            for lesson in module.lessons:
                if isinstance(lesson.content, dict):
                    text = lesson.content.get("text", "")
                    if text:
                        lesson_texts.append(
                            f"### {lesson.title}\n{text}"
                        )
        course_context = "\n\n".join(lesson_texts[:12]) if lesson_texts else ""
        context_section = (
            f"\n\nCourse content reference:\n{course_context}"
            if course_context
            else "\n\nNo course content available for this course yet."
        )

        tutor_prompt = (
            "You are an AI tutor for a university course. Answer the student's question "
            "helpfully based on the course context below. Be encouraging, concise, and "
            "accurate. Do not reveal answer keys for assessments. If the answer is not in "
            "the course content, say so and offer general guidance.\n\n"
            f"{context_section}"
            f"\n\nConversation:\n{conversation}"
        )

        llm_result = self.llm.generate_structured(
            capability="ai.tutor",
            prompt=tutor_prompt,
            schema={
                "type": "object",
                "properties": {
                    "reply": {"type": "string"},
                },
                "required": ["reply"],
            },
        )

        assistant_message = AIChatMessageRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            session_id=session_id,
            role="assistant",
            content=llm_result.get("reply", "I'm sorry, I couldn't generate a response."),
            created_at=now,
        )
        self.repository.create_chat_message(assistant_message)

        session.updated_at = now
        self.repository.update_chat_session(session)

        return (
            AIChatMessagePublic(
                id=user_message.id,
                role=user_message.role,
                content=user_message.content,
                created_at=user_message.created_at,
            ),
            AIChatMessagePublic(
                id=assistant_message.id,
                role=assistant_message.role,
                content=assistant_message.content,
                created_at=assistant_message.created_at,
            ),
        )

    def get_messages(
        self, context: RequestContext, session_id: str
    ) -> list[AIChatMessagePublic]:
        session = self.repository.get_chat_session(context.workspace_id, session_id)
        if session is None:
            raise APIError(404, "not_found", "Chat session not found.")
        if session.user_id != context.user_id:
            raise APIError(403, "permission_denied", "You do not own this session.")
        messages = self.repository.list_chat_messages(context.workspace_id, session_id)
        return [
            AIChatMessagePublic(
                id=m.id,
                role=m.role,
                content=m.content,
                created_at=m.created_at,
            )
            for m in messages
        ]


def _summary_public(summary: AISummaryRecord) -> AISummaryPublic:
    return AISummaryPublic(
        id=summary.id,
        course_id=summary.course_id,
        material_id=summary.material_id,
        lesson_id=summary.lesson_id,
        title=summary.title,
        content=summary.content,
        status=summary.status,
        created_at=summary.created_at,
        published_at=summary.published_at,
    )


class AISummaryService:
    """AI lesson summaries: draft -> edit -> publish (faculty controlled)."""

    def __init__(
        self,
        repository: AIRepository,
        courses: CourseService,
        access: AccessService,
        llm: LLMProvider,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.courses = courses
        self.access = access
        self.llm = llm
        self.clock = clock

    def generate(
        self, context: RequestContext, course_id: str, payload: AISummaryGenerateRequest
    ) -> AISummaryPublic:
        if not context.can("course.manage"):
            raise APIError(403, "permission_denied", "Only faculty can generate summaries.")
        self.courses.get_course(context, course_id)
        result = self.llm.generate_structured(
            capability="ai.summary",
            prompt=(
                "Summarize the following course material for learners.\n"
                f"Title: {payload.title or 'Lesson summary'}\n"
                f"Material: {payload.material_id or 'general course content'}\n"
                f"Lesson: {payload.lesson_id or 'n/a'}"
            ),
            schema={
                "type": "object",
                "properties": {"summary": {"type": "string"}},
                "required": ["summary"],
            },
        )
        now = self.clock.now()
        summary = AISummaryRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            course_id=course_id,
            material_id=payload.material_id,
            lesson_id=payload.lesson_id,
            faculty_id=context.user_id,
            title=payload.title or "Lesson summary",
            content=str(result.get("summary", "")),
            status="draft",
            created_at=now,
            published_at=None,
        )
        with self.repository.transaction():
            self.repository.create_summary(summary)
        return _summary_public(summary)

    def list(self, context: RequestContext, course_id: str) -> AISummaryListResponse:
        self.courses.get_course(context, course_id)
        if not context.is_staff:
            self.access.require(context, course_id)
        items = self.repository.list_summaries(context.workspace_id, course_id)
        if not context.is_staff:
            items = [item for item in items if item.status == "published"]
        return AISummaryListResponse(items=[_summary_public(item) for item in items])

    def get(self, context: RequestContext, summary_id: str) -> AISummaryPublic:
        summary = self.repository.get_summary(context.workspace_id, summary_id)
        if summary is None:
            raise APIError(404, "not_found", "Summary not found.")
        self.courses.get_course(context, summary.course_id)
        if not context.is_staff:
            self.access.require(context, summary.course_id)
            if summary.status != "published":
                raise APIError(404, "not_found", "Summary not found.")
        return _summary_public(summary)

    def update(
        self, context: RequestContext, summary_id: str, payload: AISummaryUpdateRequest
    ) -> AISummaryPublic:
        if not context.can("course.manage"):
            raise APIError(403, "permission_denied", "Only faculty can edit summaries.")
        summary = self._owned(context, summary_id)
        if payload.title is not None:
            summary.title = payload.title
        if payload.content is not None:
            summary.content = payload.content
        with self.repository.transaction():
            self.repository.update_summary(summary)
        return _summary_public(summary)

    def publish(self, context: RequestContext, summary_id: str) -> AISummaryPublic:
        if not context.can("course.manage"):
            raise APIError(403, "permission_denied", "Only faculty can publish summaries.")
        summary = self._owned(context, summary_id)
        summary.status = "published"
        summary.published_at = self.clock.now()
        with self.repository.transaction():
            self.repository.update_summary(summary)
        return _summary_public(summary)

    def _owned(self, context: RequestContext, summary_id: str) -> AISummaryRecord:
        summary = self.repository.get_summary(context.workspace_id, summary_id)
        if summary is None:
            raise APIError(404, "not_found", "Summary not found.")
        self.courses.get_course(context, summary.course_id)
        if summary.faculty_id != context.user_id and not context.can("workspace.manage"):
            raise APIError(403, "permission_denied", "You do not own this summary.")
        return summary
