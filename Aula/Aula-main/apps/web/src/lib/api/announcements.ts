"use client";

import { apiDelete, apiGet, apiPatch, apiPost } from "./client";

export interface Announcement {
  id: string;
  workspace_id: string;
  course_id: string | null;
  title: string;
  body: string;
  status: "draft" | "published";
  pinned: boolean;
  author_id: string;
  created_at: string;
  published_at: string | null;
}

export interface ListAnnouncementsResponse {
  items: Announcement[];
  total: number;
}

export interface CreateAnnouncementRequest {
  title: string;
  body: string;
  course_id?: string;
  status?: "draft" | "published";
  pinned?: boolean;
}

export interface PatchAnnouncementRequest {
  title?: string;
  body?: string;
  status?: "draft" | "published";
  pinned?: boolean;
}

export async function listAnnouncements(
  workspaceId: string,
  { course_id }: { course_id?: string } = {},
): Promise<ListAnnouncementsResponse> {
  const params = new URLSearchParams();
  if (course_id) params.set("course_id", course_id);
  const query = params.toString() ? `?${params.toString()}` : "";
  return apiGet<ListAnnouncementsResponse>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/announcements${query}`,
  );
}

export async function createAnnouncement(
  workspaceId: string,
  input: CreateAnnouncementRequest,
): Promise<Announcement> {
  return apiPost<Announcement>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/announcements`,
    input,
  );
}

export async function getAnnouncement(
  workspaceId: string,
  announcementId: string,
): Promise<Announcement> {
  return apiGet<Announcement>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/announcements/${encodeURIComponent(announcementId)}`,
  );
}

export async function patchAnnouncement(
  workspaceId: string,
  announcementId: string,
  input: PatchAnnouncementRequest,
): Promise<Announcement> {
  return apiPatch<Announcement>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/announcements/${encodeURIComponent(announcementId)}`,
    input,
  );
}

export async function deleteAnnouncement(
  workspaceId: string,
  announcementId: string,
): Promise<void> {
  await apiDelete(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/announcements/${encodeURIComponent(announcementId)}`,
  );
}
