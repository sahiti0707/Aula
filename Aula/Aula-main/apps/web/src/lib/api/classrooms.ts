"use client";

import { apiGet, apiPost, apiPut, apiDelete } from "./client";
import type { Classroom, ClassroomMembership } from "@/lib/types";

// Backend request bodies use snake_case field names (Pydantic schemas).
export interface ClassroomCreateRequest {
  name: string;
}

export interface ClassroomUpdateRequest {
  name?: string;
}

export interface ClassroomMemberRequest {
  user_id: string;
}

export interface ClassroomMemberBulkRequest {
  user_ids: string[];
}

export interface ClassroomMemberListResponse {
  items: ClassroomMembership[];
  total: number;
  limit: number;
  offset: number;
}

interface ClassroomListEnvelope {
  items: Classroom[];
}

const WORKSPACE_ID =
  process.env.NEXT_PUBLIC_WORKSPACE_ID || "00000000-0000-4000-8000-000000000001";

const basePath = `/api/v1/workspaces/${WORKSPACE_ID}/classrooms`;

export async function listMyClassrooms(): Promise<Classroom[]> {
  const data = await apiGet<ClassroomListEnvelope>(`${basePath}/me`);
  return data.items;
}

export async function listClassrooms(): Promise<Classroom[]> {
  const data = await apiGet<ClassroomListEnvelope>(`${basePath}`);
  return data.items;
}

export async function createClassroom(input: ClassroomCreateRequest): Promise<Classroom> {
  return apiPost<Classroom>(`${basePath}`, input);
}

export async function getClassroom(classroomId: string): Promise<Classroom> {
  return apiGet<Classroom>(`${basePath}/${classroomId}`);
}

export async function updateClassroom(
  classroomId: string,
  input: ClassroomUpdateRequest,
): Promise<Classroom> {
  return apiPut<Classroom>(`${basePath}/${classroomId}`, input);
}

export async function deleteClassroom(classroomId: string): Promise<void> {
  return apiDelete<void>(`${basePath}/${classroomId}`);
}

export async function addClassroomMember(
  classroomId: string,
  input: ClassroomMemberRequest,
): Promise<ClassroomMembership> {
  return apiPost<ClassroomMembership>(`${basePath}/${classroomId}/members`, input);
}

export async function bulkAddClassroomMembers(
  classroomId: string,
  input: ClassroomMemberBulkRequest,
): Promise<ClassroomMemberListResponse> {
  return apiPost<ClassroomMemberListResponse>(
    `${basePath}/${classroomId}/members/bulk`,
    input,
  );
}

export async function removeClassroomMember(
  classroomId: string,
  userId: string,
): Promise<void> {
  return apiDelete<void>(`${basePath}/${classroomId}/members/${userId}`);
}

export async function listClassroomMembers(
  classroomId: string,
  limit = 50,
  offset = 0,
  q?: string,
): Promise<ClassroomMemberListResponse> {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  if (q) params.set("q", q);
  return apiGet<ClassroomMemberListResponse>(
    `${basePath}/${classroomId}/members?${params.toString()}`,
  );
}
