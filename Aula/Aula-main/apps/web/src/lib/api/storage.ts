"use client";

import { apiGet, apiPost } from "./client";

export interface PresignUploadResponse {
  url: string;
  method: string;
  headers: Record<string, string>;
  storage_key: string;
  expires_at: string;
}

export interface PresignUploadRequest {
  filename: string;
  content_type: string;
  size_bytes: number;
}

export interface PresignDownloadResponse {
  url: string;
  storage_key: string;
  expires_at: string;
}

export async function presignUpload(
  workspaceId: string,
  input: PresignUploadRequest,
): Promise<PresignUploadResponse> {
  return apiPost<PresignUploadResponse>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/storage/presign-upload`,
    input,
  );
}

export async function presignDownload(
  workspaceId: string,
  key: string,
): Promise<PresignDownloadResponse> {
  const params = new URLSearchParams({ key });
  return apiGet<PresignDownloadResponse>(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/storage/presign-download?${params.toString()}`,
  );
}

export async function uploadFileToSignedUrl(
  url: string,
  file: File,
  headers: Record<string, string>,
): Promise<void> {
  const response = await fetch(url, {
    method: "PUT",
    body: file,
    headers: {
      ...(headers["Content-Type"] ? { "Content-Type": headers["Content-Type"] } : {}),
    },
  });
  if (!response.ok) {
    throw new Error(`Upload failed: ${response.status}`);
  }
}

export async function downloadFromSignedUrl(url: string): Promise<Blob> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Download failed: ${response.status}`);
  }
  return response.blob();
}
