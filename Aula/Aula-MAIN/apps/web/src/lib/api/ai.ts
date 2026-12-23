import { apiGet, apiPost, WORKSPACE_ID } from "./client";
import type { AIExamRequest, GeneratedQuestion } from "@/lib/types";

export { listBackendCourses } from "./summaries";

const base = `/api/v1/workspaces/${WORKSPACE_ID}`;

export type ExamConfig = {
  courseId: string;
  materialId: string;
  testPattern: string;
  numQuestions: number;
  totalMarks: number;
  difficulty: "easy" | "medium" | "hard";
};

type RawRequest = {
  id: string;
  course_id: string;
  material_id: string | null;
  test_pattern: string;
  num_questions: number;
  total_marks: number;
  difficulty: string;
  status: string;
  created_at: string;
  approved_at: string | null;
  approved_by: string | null;
};

type RawQuestion = {
  id: string;
  type: string;
  position: number;
  points: number;
  body: Record<string, unknown>;
  answer_key: unknown;
};

type RawGenerate = {
  request_id: string;
  exam_id: string;
  status: string;
  questions: RawQuestion[];
};

function toRequest(raw: RawRequest): AIExamRequest {
  return {
    id: raw.id,
    courseId: raw.course_id,
    materialId: raw.material_id,
    testPattern: raw.test_pattern,
    numQuestions: raw.num_questions,
    totalMarks: raw.total_marks,
    difficulty: raw.difficulty as AIExamRequest["difficulty"],
    status: raw.status as AIExamRequest["status"],
    createdAt: raw.created_at,
    approvedAt: raw.approved_at,
    approvedBy: raw.approved_by,
  };
}

function toQuestion(raw: RawQuestion): GeneratedQuestion {
  return {
    id: raw.id,
    type: raw.type,
    position: raw.position,
    points: raw.points,
    body: raw.body,
    answerKey: raw.answer_key,
  };
}

export async function getExamRequest(requestId: string): Promise<AIExamRequest> {
  return toRequest(await apiGet<RawRequest>(`${base}/ai/exams/requests/${requestId}`));
}

export async function listExamRequests(courseId: string): Promise<AIExamRequest[]> {
  const raw = await apiGet<RawRequest[]>(`${base}/courses/${courseId}/ai/exams/requests`);
  return raw.map(toRequest);
}

export async function generateExam(
  config: ExamConfig,
): Promise<{ request: AIExamRequest; questions: GeneratedQuestion[] }> {
  const raw = await apiPost<RawGenerate>(`${base}/courses/${config.courseId}/ai/exams/generate`, {
    material_id: config.materialId || null,
    test_pattern: config.testPattern,
    num_questions: config.numQuestions,
    total_marks: config.totalMarks,
    difficulty: config.difficulty,
  });
  const request = await getExamRequest(raw.request_id);
  return { request, questions: raw.questions.map(toQuestion) };
}

export async function approveExam(requestId: string, approve: boolean): Promise<AIExamRequest> {
  return toRequest(
    await apiPost<RawRequest>(`${base}/ai/exams/requests/${requestId}/approve`, { approve }),
  );
}

export async function listApprovedQuestions(courseId: string): Promise<GeneratedQuestion[]> {
  const raw = await apiGet<RawQuestion[]>(`${base}/courses/${courseId}/ai/questions/approved`);
  return raw.map(toQuestion);
}

export type TutorSession = {
  id: string;
  courseId: string;
  title: string;
  createdAt: string;
  updatedAt: string;
};

export type TutorMessage = {
  id: string;
  sessionId: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
};

type RawSession = {
  id: string;
  course_id: string;
  title: string;
  created_at: string;
  updated_at: string;
};

type RawMessage = {
  id: string;
  role: string;
  content: string;
  created_at: string;
};

function toSession(raw: RawSession): TutorSession {
  return {
    id: raw.id,
    courseId: raw.course_id,
    title: raw.title,
    createdAt: raw.created_at,
    updatedAt: raw.updated_at,
  };
}

function toMessage(raw: RawMessage, sessionId: string): TutorMessage {
  return {
    id: raw.id,
    sessionId,
    role: raw.role === "user" ? "user" : "assistant",
    content: raw.content,
    createdAt: raw.created_at,
  };
}

export async function listTutorSessions(courseId: string): Promise<TutorSession[]> {
  const raw = await apiGet<RawSession[]>(`${base}/courses/${courseId}/ai/tutor/sessions`);
  return raw.map(toSession);
}

export async function createTutorSession(courseId: string, title: string): Promise<TutorSession> {
  return toSession(
    await apiPost<RawSession>(`${base}/courses/${courseId}/ai/tutor/sessions`, { title }),
  );
}

export async function listTutorMessages(sessionId: string): Promise<TutorMessage[]> {
  const raw = await apiGet<RawMessage[]>(`${base}/ai/tutor/sessions/${sessionId}/messages`);
  return raw.map((item) => toMessage(item, sessionId));
}

export async function sendTutorMessage(
  sessionId: string,
  courseId: string,
  message: string,
): Promise<TutorMessage[]> {
  const raw = await apiPost<RawMessage[]>(`${base}/ai/tutor/sessions/${sessionId}/messages`, {
    course_id: courseId,
    message,
  });
  return raw.map((item) => toMessage(item, sessionId));
}
