"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Award, ExternalLink, Loader2, ShieldCheck } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { PageHeader } from "@/components/ui/page-header";
import { EmptyState } from "@/components/ui/empty-state";
import { getCatalog } from "@/lib/api/commerce";
import { issueCertificate, listCertificates, revokeCertificate } from "@/lib/api/certificates";
import type { CatalogItem, CertificatePublic } from "@/lib/types";
import { formatDate } from "@/lib/utils";

export default function CertificatesPage() {
  const { role, notify } = useDemo();
  const [certificates, setCertificates] = useState<CertificatePublic[]>([]);
  const [courses, setCourses] = useState<CatalogItem[]>([]);
  const [busyCourse, setBusyCourse] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([listCertificates(), getCatalog()])
      .then(([items, catalog]) => {
        if (!active) return;
        setCertificates(items);
        setCourses(catalog);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load certificates.");
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  async function handleIssue(courseId: string, title: string) {
    setBusyCourse(courseId);
    setError(null);
    try {
      const certificate = await issueCertificate(courseId);
      setCertificates((current) => [certificate, ...current.filter((item) => item.id !== certificate.id)]);
      notify("Certificate issued", `${title} is ready to share and verify.`);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Certificate could not be issued.";
      setError(message);
      notify("Certificate not issued", message, "error");
    } finally {
      setBusyCourse(null);
    }
  }

  async function handleRevoke(certificate: CertificatePublic) {
    try {
      const updated = await revokeCertificate(certificate.id);
      setCertificates((current) => current.map((item) => (item.id === updated.id ? updated : item)));
      notify("Certificate revoked", "Verification now shows this certificate as revoked.");
    } catch (err) {
      notify("Revoke failed", err instanceof Error ? err.message : "Unknown error", "error");
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Credentials"
        title="Certificates"
        description="Issue, share and verify completion credentials from your courses."
      />

      {loading ? (
        <div className="commerce-loading"><Loader2 size={16} className="animate-spin" />Loading certificates…</div>
      ) : (
        <>
          {error && <div className="commerce-error">{error}</div>}

          {certificates.length === 0 ? (
            <EmptyState
              icon={Award}
              title="No certificates yet"
              description="Complete a course to issue your first verifiable certificate."
            />
          ) : (
            <div className="certificate-grid">
              {certificates.map((certificate) => (
                <article key={certificate.id} className="certificate-card">
                  <div className="certificate-art">
                    <span className="certificate-seal"><Award size={24} /></span>
                  </div>
                  <div className="certificate-body">
                    <h3>{certificate.courseTitle}</h3>
                    <p>Awarded to {certificate.learnerName} · {formatDate(certificate.issuedAt)}</p>
                    <span className="certificate-code">Serial {certificate.serial}</span>
                    {certificate.revokedAt && <span className="badge" style={{ marginTop: 8 }}>Revoked</span>}
                    <div className="certificate-actions">
                      <Link href={certificate.verificationUrl} className="button button-secondary">
                        <ExternalLink size={14} />Verify
                      </Link>
                      {role !== "student" && !certificate.revokedAt && (
                        <button type="button" className="button button-ghost" onClick={() => handleRevoke(certificate)}>
                          Revoke
                        </button>
                      )}
                    </div>
                  </div>
                </article>
              ))}
            </div>
          )}

          {role === "student" && (
            <section className="issue-panel" style={{ marginTop: 20 }}>
              <h2>Issue a certificate</h2>
              <p>Certificates are issued only when the workspace completion rules are satisfied.</p>
              {courses.map((course) => (
                <div key={course.id} className="issue-course-row">
                  <strong>{course.title}</strong>
                  <button
                    type="button"
                    className="button button-primary"
                    onClick={() => handleIssue(course.id, course.title)}
                    disabled={busyCourse !== null}
                  >
                    {busyCourse === course.id ? <Loader2 size={14} className="animate-spin" /> : <ShieldCheck size={14} />}
                    Issue
                  </button>
                </div>
              ))}
            </section>
          )}
        </>
      )}
    </div>
  );
}
