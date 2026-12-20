import { apiGet, apiPost, apiPostWithIdempotency, WORKSPACE_ID } from "./client";
import type { CertificatePublic, CertificateVerification } from "@/lib/types";

export async function listCertificates(workspaceId = WORKSPACE_ID): Promise<CertificatePublic[]> {
  const data = await apiGet<{ items: CertificatePublic[] }>(
    `/api/v1/workspaces/${workspaceId}/certificates`,
  );
  return data.items;
}

export async function issueCertificate(
  courseId: string,
  workspaceId = WORKSPACE_ID,
): Promise<CertificatePublic> {
  return apiPostWithIdempotency<CertificatePublic>(
    `/api/v1/workspaces/${workspaceId}/certificates/issue`,
    { courseId },
  );
}

export async function verifyCertificate(code: string): Promise<CertificateVerification> {
  return apiGet<CertificateVerification>(`/api/v1/public/certificates/verify/${code}`);
}

export async function revokeCertificate(
  certificateId: string,
  workspaceId = WORKSPACE_ID,
): Promise<CertificatePublic> {
  return apiPost<CertificatePublic>(
    `/api/v1/workspaces/${workspaceId}/certificates/${certificateId}/revoke`,
    {},
  );
}
