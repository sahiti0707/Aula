"use client";

import { apiGet, apiPost, downloadFile } from "./client";

export interface GradebookEntryPublic {
  id: string;
  course_id: string;
  assessment_id: string;
  assessment_title: string;
  user_id: string;
  score: number | null;
  max_score: number;
  best_attempt_id: string | null;
  status: string;
  computed_at: string;
}

export interface GradebookResponse {
  items: GradebookEntryPublic[];
}

export interface SubmissionResponse {
  attempt_id: string;
  status: string;
  submitted_at: string;
  score: number | null;
  max_score: number;
  grading_status: string;
  released: boolean;
}

export interface LeaderboardEntry {
  user_id: string;
  user_name: string;
  score: number;
  max_score: number;
  percentage: number;
  rank: number;
}

/** Submit an assessment attempt for grading. */
export async function gradeSubmission(
  attemptId: string,
): Promise<SubmissionResponse> {
  return apiPost<SubmissionResponse>(
    `/api/v1/attempts/${encodeURIComponent(attemptId)}/submit`,
    {},
  );
}

/** List gradebook entries for a course. */
export async function listGradebook(
  courseId: string,
): Promise<GradebookEntryPublic[]> {
  const res = await apiGet<GradebookResponse>(
    `/api/v1/courses/${encodeURIComponent(courseId)}/gradebook`,
  );
  return res.items;
}

/** Release grades for a course/assessment. */
export async function releaseGrades(
  courseId: string,
): Promise<void> {
  await apiPost<void>(
    `/api/v1/courses/${encodeURIComponent(courseId)}/gradebook/release`,
    {},
  );
}

/** Export gradebook as CSV. */
export async function exportGradebook(
  courseId: string,
): Promise<void> {
  await downloadFile(
    `/api/v1/courses/${encodeURIComponent(courseId)}/gradebook/export`,
    `gradebook-${courseId}.csv`,
  );
}

/** Get leaderboard for a course. */
export async function listLeaderboard(
  courseId: string,
): Promise<LeaderboardEntry[]> {
  const res = await apiGet<{ leaderboard: LeaderboardEntry[] }>(
    `/api/v1/leaderboard/${encodeURIComponent(courseId)}`,
  );
  return res.leaderboard;
}
