import { apiGet, apiPost, WORKSPACE_ID } from "./client";

export type CompletionRulePublic = {
  id: string;
  courseId: string;
  minProgressPct: number;
  requireAllLessons: boolean;
  requireAllAssessments: boolean;
  createdAt: string;
  updatedAt: string | null;
};

export type CompletionRuleUpsert = {
  minProgressPct: number;
  requireAllLessons: boolean;
  requireAllAssessments: boolean;
};

export type CompletionStatusPublic = {
  courseId: string;
  progressPercent: number;
  minProgressPct: number;
  requireAllLessons: boolean;
  requireAllAssessments: boolean;
  assessmentsCompleted: number;
  assessmentsRequired: number;
  completed: boolean;
  reason: string | null;
};

const base = `/api/v1/workspaces/${WORKSPACE_ID}`;

export async function getCompletionRule(
  courseId: string
): Promise<CompletionRulePublic | null> {
  return apiGet<CompletionRulePublic | null>(
    `${base}/courses/${courseId}/completion-rule`
  );
}

export async function configureCompletionRule(
  courseId: string,
  payload: CompletionRuleUpsert
): Promise<CompletionRulePublic> {
  return apiPost<CompletionRulePublic>(
    `${base}/courses/${courseId}/completion-rule`,
    {
      min_progress_pct: payload.minProgressPct,
      require_all_lessons: payload.requireAllLessons,
      require_all_assessments: payload.requireAllAssessments,
    }
  );
}

export async function getCompletionStatus(
  courseId: string
): Promise<CompletionStatusPublic> {
  return apiGet<CompletionStatusPublic>(
    `${base}/courses/${courseId}/completion-status`
  );
}
