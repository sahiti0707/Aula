"use client";

import { apiGet, apiPost } from "./client";

export interface BackendCourse {
  id: string;
  title: string;
}

export interface ExamConfig {
  courseId: string;
  materialId?: string | null;
  testPattern: string;
  numQuestions: number;
  totalMarks: number;
  difficulty: string;
}

export interface TutorSession {
  id: string;
  courseId: string;
  title: string;
  createdAt: string;
  updatedAt: string;
}

export interface TutorMessage {
  id: string;
  sessionId: string;
  role: string;
  content: string;
  createdAt: string;
}

export interface AIExamRequest {
  id: string;
  courseId: string;
  materialId: string | null;
  testPattern: string;
  numQuestions: number;
  totalMarks: number;
  difficulty: string;
  status: string;
  createdAt: string;
  approvedAt: string | null;
  approvedBy: string | null;
}

export interface GeneratedQuestion {
  id: string;
  type: string;
  position: number;
  points: number;
  body: Record<string, unknown>;
  answerKey: unknown | null;
}

export interface GenerateExamResult {
  request: AIExamRequest;
  questions: GeneratedQuestion[];
}

function toCamelCase(obj: Record<string, unknown>): Record<string, unknown> {
  const result: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(obj)) {
    const camelKey = key.replace(/_([a-z])/g, (_, char) => char.toUpperCase());
    result[camelKey] = value;
  }
  return result;
}

function toSnakeCase(obj: Record<string, unknown>): Record<string, unknown> {
  const result: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(obj)) {
    const snakeKey = key.replace(/[A-Z]/g, (char) => `_${char.toLowerCase()}`);
    result[snakeKey] = value;
  }
  return result;
}

/** List all courses for the workspace (id + title only). */
export async function listBackendCourses(
  workspaceId: string,
): Promise<BackendCourse[]> {
  const res = await apiGet<{ items: BackendCourse[] }>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/courses`,
  );
  return res.items.map((c) => ({ id: c.id, title: c.title }));
}

/** AI Tutor - sessions */

export async function listTutorSessions(
  workspaceId: string,
  courseId: string,
): Promise<TutorSession[]> {
  const items = await apiGet<Record<string, unknown>[]>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/courses/${encodeURIComponent(courseId)}/ai/tutor/sessions`,
  );
  return items.map((item) => ({
    id: item.id as string,
    courseId: item.course_id as string,
    title: item.title as string,
    createdAt: item.created_at as string,
    updatedAt: item.updated_at as string,
  }));
}

export async function createTutorSession(
  workspaceId: string,
  courseId: string,
  title: string,
): Promise<TutorSession> {
  const item = await apiPost<Record<string, unknown>>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/courses/${encodeURIComponent(courseId)}/ai/tutor/sessions`,
    { title },
  );
  return {
    id: item.id as string,
    courseId: item.course_id as string,
    title: item.title as string,
    createdAt: item.created_at as string,
    updatedAt: item.updated_at as string,
  };
}

export async function listTutorMessages(
  workspaceId: string,
  sessionId: string,
): Promise<TutorMessage[]> {
  const items = await apiGet<Record<string, unknown>[]>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/ai/tutor/sessions/${encodeURIComponent(sessionId)}/messages`,
  );
  return items.map((item) => ({
    id: item.id as string,
    sessionId: item.session_id as string,
    role: item.role as string,
    content: item.content as string,
    createdAt: item.created_at as string,
  }));
}

export async function sendTutorMessage(
  workspaceId: string,
  sessionId: string,
  courseId: string,
  text: string,
): Promise<TutorMessage[]> {
  const [userMsg, assistantMsg] = await apiPost<[Record<string, unknown>, Record<string, unknown>]>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/ai/tutor/sessions/${encodeURIComponent(sessionId)}/messages`,
    toSnakeCase({ courseId, message: text }),
  );
  return [
    {
      id: userMsg.id as string,
      sessionId: userMsg.session_id as string,
      role: userMsg.role as string,
      content: userMsg.content as string,
      createdAt: userMsg.created_at as string,
    },
    {
      id: assistantMsg.id as string,
      sessionId: assistantMsg.session_id as string,
      role: assistantMsg.role as string,
      content: assistantMsg.content as string,
      createdAt: assistantMsg.created_at as string,
    },
  ];
}

/** AI Exam Generation */

export async function listExamRequests(
  workspaceId: string,
  courseId: string,
): Promise<AIExamRequest[]> {
  const items = await apiGet<Record<string, unknown>[]>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/courses/${encodeURIComponent(courseId)}/ai/exams/requests`,
  );
  return items.map((item) => ({
    id: item.id as string,
    courseId: item.course_id as string,
    materialId: item.material_id as string | null,
    testPattern: item.test_pattern as string,
    numQuestions: item.num_questions as number,
    totalMarks: item.total_marks as number,
    difficulty: item.difficulty as string,
    status: item.status as string,
    createdAt: item.created_at as string,
    approvedAt: item.approved_at as string | null,
    approvedBy: item.approved_by as string | null,
  }));
}

export async function generateExam(
  workspaceId: string,
  config: ExamConfig,
): Promise<GenerateExamResult> {
  const res = await apiPost<{
    request_id: string;
    exam_id: string;
    status: string;
    questions: Record<string, unknown>[];
  }>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/courses/${encodeURIComponent(config.courseId)}/ai/exams/generate`,
    toSnakeCase({
      testPattern: config.testPattern,
      numQuestions: config.numQuestions,
      totalMarks: config.totalMarks,
      difficulty: config.difficulty,
      materialId: config.materialId ?? null,
    }),
  );

  // Fetch the created request to return a full AIExamRequest.
  const request = await apiGet<AIExamRequest>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/ai/exams/requests/${encodeURIComponent(res.request_id)}`,
  );

  return {
    request,
    questions: res.questions.map((q) => ({
      id: q.id as string,
      type: q.type as string,
      position: q.position as number,
      points: q.points as number,
      body: q.body as Record<string, unknown>,
      answerKey: q.answer_key as unknown | null,
    })),
  };
}

export async function approveExam(
  workspaceId: string,
  requestId: string,
  approve: boolean,
): Promise<AIExamRequest> {
  const item = await apiPost<Record<string, unknown>>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/ai/exams/requests/${encodeURIComponent(requestId)}/approve`,
    { approve },
  );
  return {
    id: item.id as string,
    courseId: item.course_id as string,
    materialId: item.material_id as string | null,
    testPattern: item.test_pattern as string,
    numQuestions: item.num_questions as number,
    totalMarks: item.total_marks as number,
    difficulty: item.difficulty as string,
    status: item.status as string,
    createdAt: item.created_at as string,
    approvedAt: item.approved_at as string | null,
    approvedBy: item.approved_by as string | null,
  };
}

export async function listApprovedQuestions(
  workspaceId: string,
  courseId: string,
): Promise<GeneratedQuestion[]> {
  const items = await apiGet<Record<string, unknown>[]>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/courses/${encodeURIComponent(courseId)}/ai/questions/approved`,
  );
  return items.map((item) => ({
    id: item.id as string,
    type: item.type as string,
    position: item.position as number,
    points: item.points as number,
    body: item.body as Record<string, unknown>,
    answerKey: item.answer_key as unknown | null,
  }));
}
