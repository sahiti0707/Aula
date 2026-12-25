"use client";

import { apiDelete, apiGet, apiPatch, apiPost } from "./client";

export interface DiscussionPost {
  id: string;
  workspace_id: string;
  thread_id: string;
  author_id: string;
  body: string;
  created_at: string;
  parent_post_id: string | null;
}

export interface DiscussionThread {
  id: string;
  workspace_id: string;
  course_id: string;
  title: string;
  body: string;
  author_id: string;
  created_at: string;
  locked: boolean;
  post_count: number;
}

export interface DiscussionThreadWithPosts extends DiscussionThread {
  posts: DiscussionPost[];
}

export interface ListDiscussionsResponse {
  items: DiscussionThread[];
  total: number;
}

export interface CreateDiscussionRequest {
  course_id: string;
  title: string;
  body: string;
}

export interface CreateDiscussionPostRequest {
  body: string;
  parent_post_id?: string;
}

export interface PatchDiscussionRequest {
  title?: string;
  body?: string;
  locked?: boolean;
}

export async function listDiscussions(
  workspaceId: string,
  { course_id }: { course_id?: string } = {},
): Promise<ListDiscussionsResponse> {
  const params = new URLSearchParams();
  if (course_id) params.set("course_id", course_id);
  const query = params.toString() ? `?${params.toString()}` : "";
  return apiGet<ListDiscussionsResponse>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/discussions${query}`,
  );
}

export async function createDiscussion(
  workspaceId: string,
  input: CreateDiscussionRequest,
): Promise<DiscussionThread> {
  return apiPost<DiscussionThread>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/discussions`,
    input,
  );
}

export async function getDiscussion(
  workspaceId: string,
  threadId: string,
): Promise<DiscussionThreadWithPosts> {
  return apiGet<DiscussionThreadWithPosts>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/discussions/${encodeURIComponent(threadId)}`,
  );
}

export async function createDiscussionPost(
  workspaceId: string,
  threadId: string,
  input: CreateDiscussionPostRequest,
): Promise<DiscussionPost> {
  return apiPost<DiscussionPost>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/discussions/${encodeURIComponent(threadId)}/posts`,
    input,
  );
}

export async function patchDiscussion(
  workspaceId: string,
  threadId: string,
  input: PatchDiscussionRequest,
): Promise<DiscussionThread> {
  return apiPatch<DiscussionThread>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/discussions/${encodeURIComponent(threadId)}`,
    input,
  );
}

export async function deleteDiscussionPost(
  workspaceId: string,
  threadId: string,
  postId: string,
): Promise<void> {
  await apiDelete(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/discussions/${encodeURIComponent(threadId)}/posts/${encodeURIComponent(postId)}`,
  );
}
