import { apiPost, WORKSPACE_ID } from "./client";

export type BulkPreviewRow = {
  row: number;
  email: string;
  status: string;
  reason: string | null;
};

export type BulkEnrollmentPreviewResponse = {
  preview_token: string;
  expires_at: string;
  total_rows: number;
  to_enroll: number;
  to_invite: number;
  duplicates: number;
  invalid: number;
  rows: BulkPreviewRow[];
};

export type BulkEnrollmentConfirmRequest = {
  preview_token: string;
};

export type BulkEnrollmentResult = {
  enrolled: number;
  invited: number;
  skipped: number;
  errors: BulkPreviewRow[];
};

const base = `/api/v1/workspaces/${WORKSPACE_ID}`;

export async function previewBulkEnrollment(
  courseId: string,
  csvText: string
): Promise<BulkEnrollmentPreviewResponse> {
  return apiPost<BulkEnrollmentPreviewResponse>(
    `${base}/courses/${courseId}/enrollments/bulk/preview`,
    { csv_text: csvText }
  );
}

export async function confirmBulkEnrollment(
  courseId: string,
  previewToken: string
): Promise<BulkEnrollmentResult> {
  return apiPost<BulkEnrollmentResult>(
    `${base}/courses/${courseId}/enrollments/bulk/confirm`,
    { preview_token: previewToken }
  );
}
