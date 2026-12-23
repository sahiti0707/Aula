import { apiGet, apiPost, apiPostWithIdempotency, WORKSPACE_ID } from "./client";
import type { CertificatePublic, CertificateVerification } from "@/lib/types";

// Backend responses are snake_case; the UI types are camelCase. Normalize here.
type RawCertificate = {
  id: string;
  course_id?: string;
  courseId?: string;
  learner_name?: string;
  learnerName?: string;
  course_title?: string;
  courseTitle?: string;
  serial: string;
  verification_code?: string;
  verificationCode?: string;
  issued_at?: string;
  issuedAt?: string;
  revoked_at?: string | null;
  revokedAt?: string | null;
  verification_url?: string;
  verificationUrl?: string;
};

function toCertificatePublic(raw: RawCertificate): CertificatePublic {
  return {
    id: raw.id,
    courseId: raw.course_id ?? raw.courseId ?? "",
    learnerName: raw.learner_name ?? raw.learnerName ?? "",
    courseTitle: raw.course_title ?? raw.courseTitle ?? "",
    serial: raw.serial,
    verificationCode: raw.verification_code ?? raw.verificationCode ?? "",
    issuedAt: raw.issued_at ?? raw.issuedAt ?? "",
    revokedAt: raw.revoked_at ?? raw.revokedAt ?? null,
    verificationUrl: raw.verification_url ?? raw.verificationUrl ?? "",
  };
}

export async function listCertificates(workspaceId = WORKSPACE_ID): Promise<CertificatePublic[]> {
  const data = await apiGet<{ items: RawCertificate[] }>(
    `/api/v1/workspaces/${workspaceId}/certificates`,
  );
  return data.items.map(toCertificatePublic);
}

export async function issueCertificate(
  courseId: string,
  workspaceId = WORKSPACE_ID,
): Promise<CertificatePublic> {
  const data = await apiPostWithIdempotency<RawCertificate>(
    `/api/v1/workspaces/${workspaceId}/certificates/issue`,
    { course_id: courseId },
  );
  return toCertificatePublic(data);
}

type RawVerification = {
  valid: boolean;
  serial: string;
  learner_name?: string;
  learnerName?: string;
  course_title?: string;
  courseTitle?: string;
  workspace_name?: string;
  workspaceName?: string;
  issued_at?: string;
  issuedAt?: string;
  revoked_at?: string | null;
  revokedAt?: string | null;
};

export async function verifyCertificate(code: string): Promise<CertificateVerification> {
  const raw = await apiGet<RawVerification>(
    `/api/v1/workspaces/${WORKSPACE_ID}/public/certificates/verify/${code}`,
  );
  return {
    valid: raw.valid,
    serial: raw.serial,
    learnerName: raw.learner_name ?? raw.learnerName ?? "",
    courseTitle: raw.course_title ?? raw.courseTitle ?? "",
    workspaceName: raw.workspace_name ?? raw.workspaceName ?? "",
    issuedAt: raw.issued_at ?? raw.issuedAt ?? "",
    revokedAt: raw.revoked_at ?? raw.revokedAt ?? null,
  };
}

export async function revokeCertificate(
  certificateId: string,
  workspaceId = WORKSPACE_ID,
): Promise<CertificatePublic> {
  const data = await apiPost<RawCertificate>(
    `/api/v1/workspaces/${workspaceId}/certificates/${certificateId}/revoke`,
    {},
  );
  return toCertificatePublic(data);
}
