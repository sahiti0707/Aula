"use client";

import { useEffect, useState } from "react";
import { Loader2, Check, AlertCircle, Clock, GraduationCap } from "lucide-react";
import { PageHeader } from "@/components/ui/page-header";
import {
  getCompletionRule,
  configureCompletionRule,
  getCompletionStatus,
  type CompletionRuleUpsert,
  type CompletionRulePublic,
  type CompletionStatusPublic,
} from "@/lib/api/completion";

export default function CompletionRulesPage() {
  const [courseId] = useState("course-hci");
  const [rule, setRule] = useState<CompletionRulePublic | null>(null);
  const [status, setStatus] = useState<CompletionStatusPublic | null>(null);
  const [loading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    getCompletionRule(courseId)
      .then((ruleData) => {
        if (active) setRule(ruleData);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load completion rule.");
      });
    getCompletionStatus(courseId)
      .then((statusData) => {
        if (active) setStatus(statusData);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load completion status.");
      });
    return () => {
      active = false;
    };
  }, [courseId]);

  const handleConfigure = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rule) return;
    setError(null);
    setSaving(true);
    try {
      const payload: CompletionRuleUpsert = {
        minProgressPct: rule.minProgressPct,
        requireAllLessons: rule.requireAllLessons,
        requireAllAssessments: rule.requireAllAssessments,
      };
      const data = await configureCompletionRule(courseId, payload);
      setRule(data);
      setSuccess("Completion rule saved successfully.");
      setTimeout(() => setSuccess(null), 4000);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save completion rule.");
    } finally {
      setSaving(false);
    }
  };

  const minProgressPct = rule?.minProgressPct ?? 100;
  const requireAllLessons = rule?.requireAllLessons ?? true;
  const requireAllAssessments = rule?.requireAllAssessments ?? false;

  return (
    <div className="min-h-screen bg-background p-4 md:p-8">
      <div className="max-w-3xl mx-auto">
        <PageHeader
          eyebrow="Completion rules"
          title="Completion rules"
          description="Define the criteria a learner must meet to complete a course and become eligible for a certificate."
        />

        <div className="bg-white rounded-xl shadow p-6 md:p-8">
          <div className="space-y-6">
            {error && (
              <div className="p-3 rounded-md bg-red-50 border border-red-100 text-red-700 text-sm">
                {error}
              </div>
            )}
            {success && (
              <div className="p-3 rounded-md bg-green-50 border border-green-100 text-green-700 text-sm">
                {success}
              </div>
            )}

            {/* Faculty configuration section */}
            <section>
              <h2 className="text-lg font-semibold mb-4">Configure completion rule</h2>
              <p className="text-sm text-muted mb-4">
                Set the minimum progress and requirements that learners must satisfy
                to complete this course.
              </p>

              <form onSubmit={handleConfigure} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <div>
                    <label className="block text-sm font-medium mb-2">
                      Minimum progress threshold
                    </label>
                    <input
                      type="number"
                      min={0}
                      max={100}
                      value={minProgressPct}
                      onChange={(e) =>
                        setRule((prev) =>
                          prev ? { ...prev, minProgressPct: Number(e.target.value) } : prev
                        )
                      }
                      className="w-full rounded-md border p-2 text-sm"
                      placeholder="100"
                    />
                    <p className="text-xs text-muted mt-1">
                      Minimum percentage of required lessons a learner must complete.
                    </p>
                  </div>
                  <div>
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={requireAllLessons}
                        onChange={(e) =>
                          setRule((prev) =>
                            prev ? { ...prev, requireAllLessons: e.target.checked } : prev
                          )
                        }
                        className="rounded border"
                      />
                      <span className="text-sm">Require all lessons</span>
                    </label>
                    <p className="text-xs text-muted mt-1">
                      Learners must complete every required lesson.
                    </p>
                  </div>
                  <div>
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={requireAllAssessments}
                        onChange={(e) =>
                          setRule((prev) =>
                            prev
                              ? { ...prev, requireAllAssessments: e.target.checked }
                              : prev
                          )
                        }
                        className="rounded border"
                      />
                      <span className="text-sm">Require all assessments</span>
                    </label>
                    <p className="text-xs text-muted mt-1">
                      Learners must complete every published assessment.
                    </p>
                  </div>
                </div>

                <div className="pt-4">
                  <button
                    type="submit"
                    className="button button-primary"
                    disabled={saving || !rule}
                  >
                    {saving ? <Loader2 size={16} className="animate-spin" /> : <Check size={16} />}
                    {saving ? "Saving…" : "Save completion rule"}
                  </button>
                </div>
              </form>
            </section>

            {/* Learner status section */}
            <section>
              <h2 className="text-lg font-semibold mb-4">Learner completion status</h2>
              <p className="text-sm text-muted mb-4">
                View whether you meet the completion criteria for this course.
              </p>

              {loading ? (
                <div className="flex items-center gap-2 text-sm text-gray-500">
                  <Loader2 size={16} className="animate-spin" />
                  Loading status…
                </div>
              ) : status ? (
                <div className="rounded-xl border p-4">
                  <div className="flex items-start gap-3">
                    <div className="flex-shrink-0">
                      {status.completed ? (
                        <GraduationCap size={24} className="text-green-600" />
                      ) : (
                        <Clock size={24} className="text-gray-500" />
                      )}
                    </div>
                    <div>
                      <h3 className="font-semibold">
                        {status.completed ? "Course completed" : "Not yet completed"}
                      </h3>
                      <p className="text-sm text-gray-600 mt-1">
                        {status.reason ? status.reason.replace(/_/g, " ") : "All requirements met."}
                      </p>
                    </div>
                  </div>

                  <div className="mt-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Progress</span>
                      <span className="text-sm font-medium">
                        {status.progressPercent.toFixed(0)}%
                      </span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div
                        className="bg-green-600 h-2 rounded-full transition-all"
                        style={{ width: `${Math.min(status.progressPercent, 100)}%` }}
                      />
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                      <div className="p-3 rounded-md bg-gray-50 border">
                        <div className="text-xs text-gray-500 uppercase tracking-wider">Minimum required</div>
                        <div className="text-lg font-bold">{status.minProgressPct.toFixed(0)}%</div>
                      </div>
                      <div className="p-3 rounded-md bg-gray-50 border">
                        <div className="text-xs text-gray-500 uppercase tracking-wider">Assessments</div>
                        <div className="text-lg font-bold">
                          {status.assessmentsCompleted}/{status.assessmentsRequired}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 text-xs text-gray-500 mt-2">
                      <span className="flex items-center gap-1">
                        <span className="w-2 h-2 rounded-full bg-green-600" />
                        Require all lessons: {status.requireAllLessons ? "Yes" : "No"}
                      </span>
                      <span className="flex items-center gap-1">
                        <span className="w-2 h-2 rounded-full bg-green-600" />
                        Require all assessments: {status.requireAllAssessments ? "Yes" : "No"}
                      </span>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="p-4 rounded-xl border border-dashed text-center">
                  <AlertCircle size={24} className="mx-auto text-gray-400 mb-2" />
                  <p className="text-sm text-gray-500">No completion status available.</p>
                </div>
              )}
            </section>
          </div>
        </div>
      </div>
    </div>
  );
}
