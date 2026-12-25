"use client";

import { apiDelete, apiGet, apiPost } from "./client";

export interface TAAssignment {
  id: string;
  workspace_id: string;
  user_id: string;
  course_ids: string[];
  assigned_by: string;
  created_at: string;
}

export interface TAListResponse {
  items: TAAssignment[];
  total: number;
}

export interface AssignTARequest {
  user_id: string;
  course_ids: string[];
}

export interface TAPermissionsResponse {
  user_id: string;
  workspace_id: string;
  permissions: string[];
  is_ta_for_courses: string[];
}

export async function listTeachingAssistants(
  workspaceId: string,
): Promise<TAListResponse> {
  return apiGet<TAListResponse>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/teaching-assistants`,
  );
}

export async function assignTeachingAssistant(
  workspaceId: string,
  input: AssignTARequest,
): Promise<TAAssignment> {
  return apiPost<TAAssignment>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/teaching-assistants`,
    input,
  );
}

export async function unassignTeachingAssistant(
  workspaceId: string,
  userId: string,
): Promise<void> {
  await apiDelete(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/teaching-assistants/${encodeURIComponent(userId)}`,
  );
}

export async function getTeachingAssistantPermissions(
  workspaceId: string,
  userId: string,
): Promise<TAPermissionsResponse> {
  return apiGet<TAPermissionsResponse>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/teaching-assistants/${encodeURIComponent(userId)}/permissions`,
  );
}
