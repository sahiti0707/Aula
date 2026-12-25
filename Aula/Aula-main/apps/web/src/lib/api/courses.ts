"use client";

import { apiGet, apiPost } from "./client";

export interface CourseSummaryView {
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
}

export interface CoursesResponse {
  items: Array<{
    id: string;
    title: string;
    slug: string;
    summary: string;
    status: string;
    visibility: string;
    owner_user_id: string;
    start_at: string | null;
    end_at: string | null;
    module_count: number;
    lesson_count: number;
    progress_percent: number;
  }>;
  next_cursor: string | null;
}

/** List all courses for the workspace. */
export async function listCourses(
  workspaceId: string,
): Promise<CourseSummaryView[]> {
  const res = await apiGet<CoursesResponse>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/courses`,
  );
  return res.items.map((item) => ({
    id: item.id,
    title: item.title,
    slug: item.slug,
    summary: item.summary,
    status: item.status,
    visibility: item.visibility,
    ownerUserId: item.owner_user_id,
    startAt: item.start_at,
    endAt: item.end_at,
    moduleCount: item.module_count,
    lessonCount: item.lesson_count,
    progressPercent: item.progress_percent,
  }));
}

/** Get a single course detail. */
export interface LessonView {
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
}

export interface CourseDetailView {
  id: string;
  title: string;
  slug: string;
  summary: string;
  status: string;
  visibility: string;
  ownerUserId: string;
  moduleCount: number;
  lessonCount: number;
  progressPercent: number;
  modules: Array<{
    id: string;
    title: string;
    lessons: LessonView[];
  }>;
}

export async function getCourseDetail(
  workspaceId: string,
  courseId: string,
): Promise<CourseDetailView> {
  const item = await apiGet<{
    id: string;
    title: string;
    slug: string;
    summary: string;
    status: string;
    visibility: string;
    owner_user_id: string;
    module_count: number;
    lesson_count: number;
    progress_percent: number;
    modules: Array<{
      id: string;
      title: string;
      lessons: Array<{
        id: string;
        module_id: string;
        course_id: string;
        title: string;
        type: string;
        content: Record<string, unknown>;
        position: number;
        is_required: boolean;
        status: string;
        duration_min: number | null;
        progress_status: string;
      }>;
    }>;
  }>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/courses/${encodeURIComponent(courseId)}`,
  );
  return {
    id: item.id,
    title: item.title,
    slug: item.slug,
    summary: item.summary,
    status: item.status,
    visibility: item.visibility,
    ownerUserId: item.owner_user_id,
    moduleCount: item.module_count,
    lessonCount: item.lesson_count,
    progressPercent: item.progress_percent,
    modules: item.modules.map((module) => ({
      id: module.id,
      title: module.title,
      lessons: module.lessons.map((lesson) => ({
        id: lesson.id,
        moduleId: lesson.module_id,
        courseId: lesson.course_id,
        title: lesson.title,
        type: lesson.type,
        content: lesson.content,
        position: lesson.position,
        isRequired: lesson.is_required,
        status: lesson.status,
        durationMin: lesson.duration_min,
        progressStatus: lesson.progress_status,
      })),
    })),
  };
}

/** Clone a course. */
export async function cloneCourse(
  workspaceId: string,
  courseId: string,
): Promise<{ id: string; title: string }> {
  return apiPost<{ id: string; title: string }>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/courses/${encodeURIComponent(courseId)}/clone`,
    {},
  );
}

/** Live session types. */
export interface LiveSessionPublic {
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
}

export interface LiveSessionsResponse {
  items: Array<{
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
  }>;
}

/** List upcoming live sessions for a course. */
export async function listUpcomingSessions(
  workspaceId: string,
  courseId: string,
): Promise<LiveSessionPublic[]> {
  const res = await apiGet<LiveSessionsResponse>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/courses/${encodeURIComponent(courseId)}/sessions/upcoming`,
  );
  return res.items.map((item) => ({
    id: item.id,
    courseId: item.course_id,
    lessonId: item.lesson_id,
    title: item.title,
    provider: item.provider,
    joinUrl: item.join_url,
    startsAt: item.starts_at,
    endsAt: item.ends_at,
    visibleFrom: item.visible_from,
    status: item.status,
  }));
}

/** Mark a lesson's completion progress. */
export async function markLessonProgress(
  workspaceId: string,
  lessonId: string,
  status: string,
): Promise<void> {
  await apiPost(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/lessons/${encodeURIComponent(lessonId)}/progress`,
    { status },
  );
}
