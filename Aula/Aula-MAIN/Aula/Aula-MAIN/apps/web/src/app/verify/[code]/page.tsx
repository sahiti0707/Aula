"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Award, BadgeCheck, CircleX, Loader2 } from "lucide-react";
import { PageHeader } from "@/components/ui/page-header";
import { verifyCertificate } from "@/lib/api/certificates";
import type { CertificateVerification } from "@/lib/types";
import { formatDate } from "@/lib/utils";

export default function VerifyCertificatePage() {
  const params = useParams<{ code: string }>();
  const [result, setResult] = useState<CertificateVerification | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    verifyCertificate(params.code)
      .then((data) => { if (active) setResult(data); })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Verification failed.");
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [params.code]);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Public verification"
        title="Verify a certificate"
        description="Check the authenticity of an Aula completion certificate."
      />

      <div className="verify-hero">
        {loading ? (
          <div className="commerce-loading"><Loader2 size={16} className="animate-spin" />Verifying certificate…</div>
        ) : error || !result ? (
          <>
            <span className="verify-icon invalid"><CircleX size={30} /></span>
            <h2>Certificate not found</h2>
            <p>{error ?? "This verification code is invalid."}</p>
          </>
        ) : result.valid ? (
          <>
            <span className="verify-icon"><BadgeCheck size={32} /></span>
            <h2>Verified certificate</h2>
            <p>This credential was issued by an Aula workspace and has not been revoked.</p>
            <div className="verify-details">
              <div><span>Learner</span><strong>{result.learnerName}</strong></div>
              <div><span>Course</span><strong>{result.courseTitle}</strong></div>
              <div><span>Workspace</span><strong>{result.workspaceName}</strong></div>
              <div><span>Serial</span><strong>{result.serial}</strong></div>
              <div><span>Issued</span><strong>{formatDate(result.issuedAt)}</strong></div>
            </div>
          </>
        ) : (
          <>
            <span className="verify-icon invalid"><Award size={30} /></span>
            <h2>Certificate revoked</h2>
            <p>This certificate was issued but is no longer valid.</p>
            <div className="verify-details">
              <div><span>Learner</span><strong>{result.learnerName}</strong></div>
              <div><span>Course</span><strong>{result.courseTitle}</strong></div>
              <div><span>Revoked</span><strong>{result.revokedAt ? formatDate(result.revokedAt) : "—"}</strong></div>
            </div>
          </>
        )}
        <div style={{ marginTop: 22 }}>
          <Link href="/catalog" className="button button-secondary">Explore Aula courses</Link>
        </div>
      </div>
    </div>
  );
}
