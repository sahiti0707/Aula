"use client";

import { apiGet, apiPost, apiPut } from "./client";

const WORKSPACE_ID =
  process.env.NEXT_PUBLIC_WORKSPACE_ID || "00000000-0000-4000-8000-000000000001";

const base = `/api/v1/workspaces/${WORKSPACE_ID}`;

export interface BackendCourse {
  id: string;
  title: string;
  slug: string;
  status: string;
  summary: string;
}

export interface AISummary {
  id: string;
  course_id: string;
  material_id: string | null;
  lesson_id: string | null;
  title: string;
  content: string;
  status: "draft" | "published";
  created_at: string;
  published_at: string | null;
}

export async function listBackendCourses(): Promise<BackendCourse[]> {
  const data = await apiGet<{ items: BackendCourse[] }>(`${base}/courses`);
  return data.items;
}

export async function listSummaries(courseId: string): Promise<AISummary[]> {
  const data = await apiGet<{ items: AISummary[] }>(
    `${base}/courses/${courseId}/ai/summaries`,
  );
  return data.items;
}

export async function generateSummary(
  courseId: string,
  payload: { title?: string; material_id?: string | null; lesson_id?: string | null },
): Promise<AISummary> {
  return apiPost<AISummary>(`${base}/courses/${courseId}/ai/summaries/generate`, payload);
}

export async function updateSummary(
  summaryId: string,
  payload: { title?: string; content?: string },
): Promise<AISummary> {
  return apiPut<AISummary>(`${base}/ai/summaries/${summaryId}`, payload);
}

export async function publishSummary(summaryId: string): Promise<AISummary> {
  return apiPost<AISummary>(`${base}/ai/summaries/${summaryId}/publish`, {});
}
