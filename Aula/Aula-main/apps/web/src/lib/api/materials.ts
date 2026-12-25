"use client";

import { apiDelete, apiGet, apiPatch, apiPost } from "./client";

export interface MaterialPublic {
  id: string;
  course_id: string;
  module_id: string | null;
  lesson_id: string | null;
  title: string;
  description: string | null;
  material_type: string;
  content_type: string | null;
  size_bytes: number;
  storage_key: string | null;
  external_url: string | null;
  uploaded_by: string;
  status: string;
  created_at: string;
  updated_at: string | null;
}

export interface MaterialCreateRequest {
  courseId: string;
  moduleId: string | null;
  lessonId: string | null;
  title: string;
  description: string | null;
  materialType: string;
  contentType: string | null;
  sizeBytes: number;
  storageKey: string | null;
  externalUrl: string | null;
}

export interface MaterialUpdateRequest {
  title?: string;
  description?: string | null;
  moduleId?: string | null;
  lessonId?: string | null;
  materialType?: string;
  contentType?: string | null;
  sizeBytes?: number;
  storageKey?: string | null;
  externalUrl?: string | null;
  status?: string;
}

export interface MaterialListResponse {
  items: MaterialPublic[];
}

export async function listMaterials(
  workspaceId: string,
  courseId: string,
): Promise<MaterialPublic[]> {
  const res = await apiGet<MaterialListResponse>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/courses/${encodeURIComponent(courseId)}/materials`,
  );
  return res.items;
}

export async function getMaterial(
  workspaceId: string,
  materialId: string,
): Promise<MaterialPublic> {
  return apiGet<MaterialPublic>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/materials/${encodeURIComponent(materialId)}`,
  );
}

export async function createMaterial(
  workspaceId: string,
  input: MaterialCreateRequest,
): Promise<MaterialPublic> {
  return apiPost<MaterialPublic>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/courses/${encodeURIComponent(input.courseId)}/materials`,
    {
      course_id: input.courseId,
      module_id: input.moduleId,
      lesson_id: input.lessonId,
      title: input.title,
      description: input.description,
      material_type: input.materialType,
      content_type: input.contentType,
      size_bytes: input.sizeBytes,
      storage_key: input.storageKey,
      external_url: input.externalUrl,
    },
  );
}

export async function updateMaterial(
  workspaceId: string,
  materialId: string,
  input: MaterialUpdateRequest,
): Promise<MaterialPublic> {
  const payload: Record<string, unknown> = {};
  if (input.title !== undefined) payload.title = input.title;
  if (input.description !== undefined) payload.description = input.description;
  if (input.moduleId !== undefined) payload.module_id = input.moduleId;
  if (input.lessonId !== undefined) payload.lesson_id = input.lessonId;
  if (input.materialType !== undefined) payload.material_type = input.materialType;
  if (input.contentType !== undefined) payload.content_type = input.contentType;
  if (input.sizeBytes !== undefined) payload.size_bytes = input.sizeBytes;
  if (input.storageKey !== undefined) payload.storage_key = input.storageKey;
  if (input.externalUrl !== undefined) payload.external_url = input.externalUrl;
  if (input.status !== undefined) payload.status = input.status;
  return apiPatch<MaterialPublic>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/materials/${encodeURIComponent(materialId)}`,
    payload,
  );
}

export async function deleteMaterial(
  workspaceId: string,
  materialId: string,
): Promise<void> {
  await apiDelete(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/materials/${encodeURIComponent(materialId)}`,
  );
}
