import { apiGet, apiPost, apiPut, WORKSPACE_ID } from "./client";

// Backend serializes CourseSummary in snake_case; the UI uses camelCase.
export type CourseSummaryView = {
  id: string;
  title: string;
  slug: string;
  summary: string;
  status: string;
  visibility: string;
  ownerUserId: string;
  startAt: string | null;
  endAt: string | null;
  moduleCount: number;
  lessonCount: number;
  progressPercent: number;
};

type RawCourseSummary = {
  id: string;
  title: string;
  slug: string;
  summary: string;
  status: string;
  visibility: string;
  owner_user_id?: string;
  ownerUserId?: string;
  start_at?: string | null;
  startAt?: string | null;
  end_at?: string | null;
  endAt?: string | null;
  module_count?: number;
  moduleCount?: number;
  lesson_count?: number;
  lessonCount?: number;
  progress_percent?: number;
  progressPercent?: number;
};

function toSummary(raw: RawCourseSummary): CourseSummaryView {
  return {
    id: raw.id,
    title: raw.title,
    slug: raw.slug,
    summary: raw.summary,
    status: raw.status,
    visibility: raw.visibility,
    ownerUserId: raw.owner_user_id ?? raw.ownerUserId ?? "",
    startAt: raw.start_at ?? raw.startAt ?? null,
    endAt: raw.end_at ?? raw.endAt ?? null,
    moduleCount: raw.module_count ?? raw.moduleCount ?? 0,
    lessonCount: raw.lesson_count ?? raw.lessonCount ?? 0,
    progressPercent: raw.progress_percent ?? raw.progressPercent ?? 0,
  };
}

export async function listCourses(
  workspaceId = WORKSPACE_ID,
): Promise<CourseSummaryView[]> {
  const data = await apiGet<{ items: RawCourseSummary[] }>(
    `/api/v1/workspaces/${workspaceId}/courses`,
  );
  return data.items.map(toSummary);
}

export type LessonView = {
  id: string;
  moduleId: string;
  courseId: string;
  title: string;
  type: string;
  content: Record<string, unknown>;
  position: number;
  isRequired: boolean;
  status: string;
  durationMin: number | null;
  progressStatus: string;
};

export type ModuleView = {
  id: string;
  title: string;
  position: number;
  status: string;
  lessons: LessonView[];
};

export type CourseDetailView = CourseSummaryView & { modules: ModuleView[] };

type RawLesson = {
  id: string;
  module_id?: string;
  moduleId?: string;
  course_id?: string;
  courseId?: string;
  title: string;
  type: string;
  content: Record<string, unknown>;
  position: number;
  is_required?: boolean;
  isRequired?: boolean;
  status: string;
  duration_min?: number | null;
  durationMin?: number | null;
  progress_status?: string;
  progressStatus?: string;
};

type RawModule = { id: string; title: string; position: number; status: string; lessons: RawLesson[] };

type RawCourseDetail = RawCourseSummary & { modules: RawModule[] };

function toLesson(raw: RawLesson): LessonView {
  return {
    id: raw.id,
    moduleId: raw.module_id ?? raw.moduleId ?? "",
    courseId: raw.course_id ?? raw.courseId ?? "",
    title: raw.title,
    type: raw.type,
    content: raw.content ?? {},
    position: raw.position,
    isRequired: raw.is_required ?? raw.isRequired ?? true,
    status: raw.status,
    durationMin: raw.duration_min ?? raw.durationMin ?? null,
    progressStatus: raw.progress_status ?? raw.progressStatus ?? "not_started",
  };
}

export async function getCourseDetail(
  courseId: string,
  workspaceId = WORKSPACE_ID,
): Promise<CourseDetailView> {
  const raw = await apiGet<RawCourseDetail>(
    `/api/v1/workspaces/${workspaceId}/courses/${courseId}`,
  );
  return {
    ...toSummary(raw),
    modules: (raw.modules ?? []).map((module) => ({
      id: module.id,
      title: module.title,
      position: module.position,
      status: module.status,
      lessons: (module.lessons ?? []).map(toLesson),
    })),
  };
}

export async function markLessonProgress(
  lessonId: string,
  status = "completed",
  workspaceId = WORKSPACE_ID,
): Promise<void> {
  await apiPut<void>(`/api/v1/workspaces/${workspaceId}/lessons/${lessonId}/progress`, {
    status,
  });
}

export async function cloneCourse(
  courseId: string,
  workspaceId = WORKSPACE_ID,
): Promise<CourseSummaryView> {
  const data = await apiPost<RawCourseSummary>(
    `/api/v1/workspaces/${workspaceId}/courses/${courseId}/clone`,
    {},
  );
  return toSummary(data);
}

export type LiveSessionPublic = {
  id: string;
  courseId: string;
  lessonId: string | null;
  title: string;
  provider: string;
  joinUrl: string | null;
  startsAt: string;
  endsAt: string | null;
  visibleFrom: string | null;
  status: string;
};

type RawLiveSession = {
  id: string;
  course_id: string;
  lesson_id: string | null;
  title: string;
  provider: string;
  join_url: string | null;
  starts_at: string;
  ends_at: string | null;
  visible_from: string | null;
  status: string;
};

function toLiveSession(raw: RawLiveSession): LiveSessionPublic {
  return {
    id: raw.id,
    courseId: raw.course_id,
    lessonId: raw.lesson_id,
    title: raw.title,
    provider: raw.provider,
    joinUrl: raw.join_url,
    startsAt: raw.starts_at,
    endsAt: raw.ends_at,
    visibleFrom: raw.visible_from,
    status: raw.status,
  };
}

const base = `/api/v1/workspaces/${WORKSPACE_ID}`;

export async function listUpcomingSessions(courseId: string): Promise<LiveSessionPublic[]> {
  const data = await apiGet<{ items: RawLiveSession[] }>(
    `${base}/courses/${courseId}/sessions/upcoming`,
  );
  return data.items.map(toLiveSession);
}
