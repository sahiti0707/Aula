import { apiGet, apiPost, apiPut, apiPostWithIdempotency, WORKSPACE_ID } from "./client";

export type AssessmentSummaryView = {
  id: string;
  courseId: string;
  title: string;
  kind: string;
  status: string;
  durationMin: number | null;
  maxAttempts: number | null;
  questionCount: number;
  totalPoints: number;
  releasePolicy: string;
};

export type AssessmentStatusView = {
  attemptsUsed: number;
  maxAttempts: number | null;
  canStart: boolean;
  reason: string | null;
  openAttemptId: string | null;
};

export type AttemptView = {
  id: string;
  assessmentId: string;
  attemptNo: number;
  status: string;
  startedAt: string;
  deadlineAt: string | null;
  submittedAt: string | null;
  score: number | null;
  maxScore: number;
  serverTime: string;
};

export type AttemptQuestionView = {
  id: string;
  type: string;
  position: number;
  points: number;
  prompt: string;
  options?: { id: string; text: string }[];
  hint?: string;
  answer: unknown;
  version: number;
};

export type AttemptDetailView = { attempt: AttemptView; questions: AttemptQuestionView[] };

type RawAssessmentCreate = {
  title: string;
  kind: string;
  duration_min?: number | null;
  max_attempts?: number | null;
  available_from?: string | null;
  available_until?: string | null;
  randomize_questions?: boolean;
  randomize_options?: boolean;
  scoring_policy?: string;
  release_policy?: string;
};

type RawSummary = {
  id: string;
  course_id: string;
  title: string;
  kind: string;
  status: string;
  duration_min: number | null;
  max_attempts: number | null;
  question_count: number;
  total_points: number;
  release_policy: string;
};

type RawStatus = {
  attempts_used: number;
  max_attempts: number | null;
  can_start: boolean;
  reason: string | null;
  open_attempt_id: string | null;
};

type RawAttempt = {
  id: string;
  assessment_id: string;
  attempt_no: number;
  status: string;
  started_at: string;
  deadline_at: string | null;
  submitted_at: string | null;
  score: number | null;
  max_score: number;
  server_time: string;
};

type RawAttemptQuestion = {
  id: string;
  type: string;
  position: number;
  points: number;
  body: Record<string, unknown>;
  answer: { answer: unknown; version: number };
};

type RawAttemptDetail = { attempt: RawAttempt; questions: RawAttemptQuestion[] };

function toSummary(raw: RawSummary): AssessmentSummaryView {
  return {
    id: raw.id,
    courseId: raw.course_id,
    title: raw.title,
    kind: raw.kind,
    status: raw.status,
    durationMin: raw.duration_min,
    maxAttempts: raw.max_attempts,
    questionCount: raw.question_count,
    totalPoints: raw.total_points,
    releasePolicy: raw.release_policy,
  };
}

function toAttempt(raw: RawAttempt): AttemptView {
  return {
    id: raw.id,
    assessmentId: raw.assessment_id,
    attemptNo: raw.attempt_no,
    status: raw.status,
    startedAt: raw.started_at,
    deadlineAt: raw.deadline_at,
    submittedAt: raw.submitted_at,
    score: raw.score,
    maxScore: raw.max_score,
    serverTime: raw.server_time,
  };
}

function toQuestion(raw: RawAttemptQuestion): AttemptQuestionView {
  const body = raw.body ?? {};
  const options = Array.isArray(body.options) ? (body.options as { id: string; text: string }[]) : undefined;
  return {
    id: raw.id,
    type: raw.type,
    position: raw.position,
    points: raw.points,
    prompt: typeof body.stem === "string" ? body.stem : typeof body.prompt === "string" ? body.prompt : `Question ${raw.position}`,
    options:
      raw.type === "true_false" && !options
        ? [{ id: "true", text: "True" }, { id: "false", text: "False" }]
        : options,
    hint: typeof body.hint === "string" ? body.hint : undefined,
    answer: raw.answer?.answer ?? null,
    version: raw.answer?.version ?? 0,
  };
}

const base = `/api/v1/workspaces/${WORKSPACE_ID}`;

export async function getAssessmentSummary(assessmentId: string): Promise<AssessmentSummaryView> {
  return toSummary(await apiGet<RawSummary>(`${base}/assessments/${assessmentId}`));
}

export async function getAssessmentStatus(assessmentId: string): Promise<AssessmentStatusView> {
  const raw = await apiGet<RawStatus>(`${base}/assessments/${assessmentId}/status`);
  return {
    attemptsUsed: raw.attempts_used,
    maxAttempts: raw.max_attempts,
    canStart: raw.can_start,
    reason: raw.reason,
    openAttemptId: raw.open_attempt_id,
  };
}

export async function startAttempt(
  assessmentId: string,
  idempotencyKey: string,
): Promise<AttemptDetailView> {
  const raw = await apiPostWithIdempotency<RawAttemptDetail>(
    `${base}/assessments/${assessmentId}/attempts`,
    { practice: false },
    idempotencyKey,
  );
  return { attempt: toAttempt(raw.attempt), questions: raw.questions.map(toQuestion) };
}

export async function getAttempt(attemptId: string): Promise<AttemptDetailView> {
  const raw = await apiGet<RawAttemptDetail>(`${base}/attempts/${attemptId}`);
  return { attempt: toAttempt(raw.attempt), questions: raw.questions.map(toQuestion) };
}

export async function saveAttemptAnswer(
  attemptId: string,
  attemptQuestionId: string,
  answer: unknown,
  version: number,
): Promise<{ version: number; savedAt: string | null }> {
  const raw = await apiPut<{ version: number; saved_at: string | null }>(
    `${base}/attempts/${attemptId}/answers/${attemptQuestionId}`,
    { answer, version },
  );
  return { version: raw.version, savedAt: raw.saved_at };
}

export async function submitAttempt(attemptId: string): Promise<{
  status: string;
  score: number | null;
  maxScore: number;
  gradingStatus: string;
}> {
  const raw = await apiPost<{
    status: string;
    score: number | null;
    max_score: number;
    grading_status: string;
  }>(`${base}/attempts/${attemptId}/submit`, {});
  return {
    status: raw.status,
    score: raw.score,
    maxScore: raw.max_score,
    gradingStatus: raw.grading_status,
  };
}

export async function listAssessments(courseId: string): Promise<AssessmentSummaryView[]> {
  const data = await apiGet<{ items: RawSummary[] }>(
    `${base}/courses/${courseId}/assessments`,
  );
  return data.items.map(toSummary);
}

export async function createAssessment(
  courseId: string,
  payload: {
    title: string;
    kind: string;
    duration_min?: number | null;
    max_attempts?: number | null;
    available_from?: string | null;
    available_until?: string | null;
    release_policy?: string;
  },
): Promise<AssessmentSummaryView> {
  const raw = await apiPost<RawSummary>(
    `${base}/courses/${courseId}/assessments`,
    {
      title: payload.title,
      kind: payload.kind,
      duration_min: payload.duration_min,
      max_attempts: payload.max_attempts,
      available_from: payload.available_from,
      available_until: payload.available_until,
      release_policy: payload.release_policy,
    },
  );
  return toSummary(raw);
}

export type GradebookEntryPublic = {
  id: string;
  courseId: string;
  assessmentId: string;
  assessmentTitle: string;
  userId: string;
  score: number | null;
  maxScore: number;
  bestAttemptId: string | null;
  status: string;
  computedAt: string;
};

type RawGradebookEntry = {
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
};

function toGradebookEntry(raw: RawGradebookEntry): GradebookEntryPublic {
  return {
    id: raw.id,
    courseId: raw.course_id,
    assessmentId: raw.assessment_id,
    assessmentTitle: raw.assessment_title,
    userId: raw.user_id,
    score: raw.score,
    maxScore: raw.max_score,
    bestAttemptId: raw.best_attempt_id,
    status: raw.status,
    computedAt: raw.computed_at,
  };
}

export async function listGradebook(courseId: string): Promise<GradebookEntryPublic[]> {
  const data = await apiGet<{ items: RawGradebookEntry[] }>(
    `${base}/courses/${courseId}/gradebook`,
  );
  return data.items.map(toGradebookEntry);
}

export async function gradeSubmission(
  attemptQuestionId: string,
  score: number,
  feedback?: string,
): Promise<void> {
  await apiPut(`${base}/attempt-answers/${attemptQuestionId}/grade`, {
    score,
    feedback,
  });
}

export async function releaseGrades(assessmentId: string): Promise<void> {
  await apiPost(`${base}/assessments/${assessmentId}/release`, {});
}
