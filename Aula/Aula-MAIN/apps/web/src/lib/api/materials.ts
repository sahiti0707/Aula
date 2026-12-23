import { apiGet, apiPost, apiPut, apiDelete, WORKSPACE_ID } from "./client";

export type MaterialPublic = {
  id: string;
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
  uploadedBy: string;
  status: string;
  createdAt: string;
  updatedAt: string | null;
};

export type MaterialCreateRequest = {
  courseId: string;
  moduleId: string | null;
  lessonId: string | null;
  title: string;
  description: string | null;
  materialType: "file" | "link" | "youtube" | "text";
  contentType: string | null;
  sizeBytes: number;
  storageKey: string | null;
  externalUrl: string | null;
};

export type MaterialUpdateRequest = {
  title?: string;
  description?: string | null;
  moduleId?: string | null;
  lessonId?: string | null;
  materialType?: "file" | "link" | "youtube" | "text";
  contentType?: string | null;
  sizeBytes?: number;
  storageKey?: string | null;
  externalUrl?: string | null;
  status?: string;
};

type RawMaterial = {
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
};

function toMaterial(raw: RawMaterial): MaterialPublic {
  return {
    id: raw.id,
    courseId: raw.course_id,
    moduleId: raw.module_id,
    lessonId: raw.lesson_id,
    title: raw.title,
    description: raw.description,
    materialType: raw.material_type,
    contentType: raw.content_type,
    sizeBytes: raw.size_bytes,
    storageKey: raw.storage_key,
    externalUrl: raw.external_url,
    uploadedBy: raw.uploaded_by,
    status: raw.status,
    createdAt: raw.created_at,
    updatedAt: raw.updated_at,
  };
}

const base = `/api/v1/workspaces/${WORKSPACE_ID}`;

export async function listMaterials(
  courseId: string,
): Promise<MaterialPublic[]> {
  const data = await apiGet<{ items: RawMaterial[] }>(
    `${base}/courses/${courseId}/materials`,
  );
  return data.items.map(toMaterial);
}

export async function getMaterial(
  materialId: string,
): Promise<MaterialPublic> {
  return toMaterial(await apiGet<RawMaterial>(`${base}/materials/${materialId}`));
}

export async function createMaterial(
  courseId: string,
  payload: MaterialCreateRequest,
): Promise<MaterialPublic> {
  return toMaterial(
    await apiPost<RawMaterial>(`${base}/courses/${courseId}/materials`, {
      course_id: courseId,
      module_id: payload.moduleId,
      lesson_id: payload.lessonId,
      title: payload.title,
      description: payload.description,
      material_type: payload.materialType,
      content_type: payload.contentType,
      size_bytes: payload.sizeBytes,
      storage_key: payload.storageKey,
      external_url: payload.externalUrl,
    }),
  );
}

export async function updateMaterial(
  materialId: string,
  payload: MaterialUpdateRequest,
): Promise<MaterialPublic> {
  const rawPayload: Record<string, unknown> = {};
  if (payload.title !== undefined) rawPayload.title = payload.title;
  if (payload.description !== undefined) rawPayload.description = payload.description;
  if (payload.moduleId !== undefined) rawPayload.module_id = payload.moduleId;
  if (payload.lessonId !== undefined) rawPayload.lesson_id = payload.lessonId;
  if (payload.materialType !== undefined) rawPayload.material_type = payload.materialType;
  if (payload.contentType !== undefined) rawPayload.content_type = payload.contentType;
  if (payload.sizeBytes !== undefined) rawPayload.size_bytes = payload.sizeBytes;
  if (payload.storageKey !== undefined) rawPayload.storage_key = payload.storageKey;
  if (payload.externalUrl !== undefined) rawPayload.external_url = payload.externalUrl;
  if (payload.status !== undefined) rawPayload.status = payload.status;

  return toMaterial(await apiPut<RawMaterial>(`${base}/materials/${materialId}`, rawPayload));
}

export async function deleteMaterial(materialId: string): Promise<void> {
  await apiDelete(`${base}/materials/${materialId}`);
}
