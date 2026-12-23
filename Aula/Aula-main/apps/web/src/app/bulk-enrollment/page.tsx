"use client";

import { useState } from "react";
import { Loader2, Mail, UserPlus, Check, LoaderCircle } from "lucide-react";
import { PageHeader } from "@/components/ui/page-header";
import {
  previewBulkEnrollment,
  confirmBulkEnrollment,
  type BulkEnrollmentPreviewResponse,
  type BulkEnrollmentResult,
} from "@/lib/api/enrollments";

export default function BulkEnrollmentPage() {
  const [csvText, setCsvText] = useState("");
  const [preview, setPreview] = useState<BulkEnrollmentPreviewResponse | null>(null);
  const [result, setResult] = useState<BulkEnrollmentResult | null>(null);
  const [previewing, setPreviewing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handlePreview = async () => {
    if (!csvText.trim()) {
      setError("Please paste email addresses or CSV content.");
      return;
    }
    setError(null);
    setPreviewing(true);
    try {
      const data = await previewBulkEnrollment("course-hci", csvText);
      setPreview(data);
      setResult(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Preview failed.");
    } finally {
      setPreviewing(false);
    }
  };

  const handleConfirm = async () => {
    if (!preview?.preview_token) return;
    setConfirming(true);
    setError(null);
    try {
      const data = await confirmBulkEnrollment("course-hci", preview.preview_token);
      setResult(data);
      setPreview(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Confirm failed.");
    } finally {
      setConfirming(false);
    }
  };

  const statusColor = (status: string) => {
    switch (status) {
      case "enroll": return "bg-green-50 text-green-700 border-green-100";
      case "invite": return "bg-blue-50 text-blue-700 border-blue-100";
      case "duplicate": return "bg-orange-50 text-orange-700 border-orange-100";
      case "invalid": return "bg-red-50 text-red-700 border-red-100";
      default: return "bg-gray-50 text-gray-700 border-gray-100";
    }
  };

  return (
    <div className="min-h-screen bg-background p-4 md:p-8">
      <div className="max-w-4xl mx-auto">
        <PageHeader
          eyebrow="Bulk enrollment"
          title="Bulk enrollment"
          description="Invite multiple students to your course at once using a CSV list of email addresses."
        />

        <div className="bg-white rounded-xl shadow p-6 md:p-8">
          <div className="space-y-6">
            <div>
              <h2 className="text-lg font-semibold mb-2">1. Paste email addresses</h2>
              <p className="text-sm text-muted mb-3">
                Enter one email address per line, or paste CSV content with an optional header row.
              </p>
              <textarea
                value={csvText}
                onChange={(e) => setCsvText(e.target.value)}
                rows={8}
                className="w-full rounded-md border p-3 text-sm font-mono"
                placeholder="ada@northstar.edu\ngrace@northstar.edu\n...
Or paste CSV:\nemail\nuser@demo.test\nuser2@demo.test"
              />
              <p className="text-xs text-muted mt-2">
                Only faculty and workspace administrators can perform bulk enrollment.
              </p>
            </div>

            <div className="flex gap-3">
              <button
                type="button"
                className="button button-primary"
                disabled={previewing || !csvText.trim()}
                onClick={handlePreview}
              >
                {previewing ? <Loader2 size={16} className="animate-spin" /> : <Mail size={16} />}
                {previewing ? "Previewing…" : "Preview"}
              </button>
              <button
                type="button"
                className="button button-ghost"
                onClick={() => setCsvText("")}
                disabled={previewing || !csvText.trim()}
              >
                Clear
              </button>
            </div>

            {error && (
              <div className="p-3 rounded-md bg-red-50 border border-red-100 text-red-700 text-sm">
                {error}
              </div>
            )}

            {preview && (
              <div className="space-y-4">
                <div>
                  <h2 className="text-lg font-semibold mb-2">2. Preview results</h2>
                  <p className="text-sm text-muted mb-3">
                    Review the enrollment plan before confirming. This action is single-use.
                  </p>
                </div>

                <div className="grid grid-cols-4 gap-4 mb-6">
                  <div className="p-3 rounded-md bg-blue-50 border border-blue-100">
                    <div className="text-xs text-blue-600 font-semibold uppercase tracking-wider">To enroll</div>
                    <div className="text-xl font-bold">{preview.to_enroll}</div>
                  </div>
                  <div className="p-3 rounded-md bg-green-50 border border-green-100">
                    <div className="text-xs text-green-600 font-semibold uppercase tracking-wider">To invite</div>
                    <div className="text-xl font-bold">{preview.to_invite}</div>
                  </div>
                  <div className="p-3 rounded-md bg-orange-50 border border-orange-100">
                    <div className="text-xs text-orange-600 font-semibold uppercase tracking-wider">Duplicates</div>
                    <div className="text-xl font-bold">{preview.duplicates}</div>
                  </div>
                  <div className="p-3 rounded-md bg-red-50 border border-red-100">
                    <div className="text-xs text-red-600 font-semibold uppercase tracking-wider">Invalid</div>
                    <div className="text-xl font-bold">{preview.invalid}</div>
                  </div>
                </div>

                <div className="rounded-md border overflow-hidden">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b bg-gray-50">
                        <th className="p-3 text-left font-semibold text-gray-600">#</th>
                        <th className="p-3 text-left font-semibold text-gray-600">Email</th>
                        <th className="p-3 text-left font-semibold text-gray-600">Status</th>
                        <th className="p-3 text-left font-semibold text-gray-600">Reason</th>
                      </tr>
                    </thead>
                    <tbody>
                      {preview.rows.map((row) => (
                        <tr key={`${row.row}-${row.email}`} className="border-b last:border-0">
                          <td className="p-3 font-mono text-gray-500">{row.row}</td>
                          <td className="p-3 font-medium">{row.email}</td>
                          <td className="p-3">
                            <span className={`px-2 py-1 rounded text-xs font-semibold border ${statusColor(row.status)}`}>
                              {row.status}
                            </span>
                          </td>
                          <td className="p-3 text-sm text-gray-500">{row.reason ?? "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="flex gap-3 mt-6">
                  <button
                    type="button"
                    className="button button-ghost"
                    onClick={() => setPreview(null)}
                    disabled={confirming}
                  >
                    <UserPlus size={16} /> Start over
                  </button>
                  <button
                    type="button"
                    className="button button-primary"
                    disabled={confirming || (preview.to_enroll === 0 && preview.to_invite === 0)}
                    onClick={handleConfirm}
                  >
                    {confirming ? (
                      <>
                        <LoaderCircle size={16} className="animate-spin" /> Confirming…
                      </>
                    ) : (
                      <>
                        <Check size={16} /> Confirm enrollment
                      </>
                    )}
                  </button>
                </div>
              </div>
            )}

            {result && (
              <div className="p-4 rounded-xl bg-green-50 border border-green-100">
                <div className="flex items-start gap-3">
                  <div className="flex-shrink-0">
                    <Check size={24} className="text-green-600" />
                  </div>
                  <div>
                    <h2 className="text-lg font-semibold">Enrollment complete</h2>
                    <p className="text-sm text-gray-600 mt-1">
                      Your bulk enrollment has been processed.
                    </p>
                  </div>
                </div>
                <div className="grid grid-cols-3 gap-4 mt-4">
                  <div className="p-3 rounded-md bg-white border">
                    <div className="text-xs text-gray-500 uppercase tracking-wider">Enrolled</div>
                    <div className="text-xl font-bold">{result.enrolled}</div>
                  </div>
                  <div className="p-3 rounded-md bg-white border">
                    <div className="text-xs text-gray-500 uppercase tracking-wider">Invited</div>
                    <div className="text-xl font-bold">{result.invited}</div>
                  </div>
                  <div className="p-3 rounded-md bg-white border">
                    <div className="text-xs text-gray-500 uppercase tracking-wider">Skipped</div>
                    <div className="text-xl font-bold">{result.skipped}</div>
                  </div>
                </div>
                {result.errors.length > 0 && (
                  <div className="mt-4">
                    <h3 className="text-sm font-semibold text-gray-700 mb-2">Skipped rows</h3>
                    <ul className="text-sm text-gray-600 space-y-1">
                      {result.errors.map((row) => (
                        <li key={`${row.row}-${row.email}`}>
                          {row.email} — {row.reason}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                <button
                  type="button"
                  className="button button-ghost mt-6"
                  onClick={() => { setResult(null); setCsvText(""); }}
                >
                  <Mail size={16} /> Start another batch
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
