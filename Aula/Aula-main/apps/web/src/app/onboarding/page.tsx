"use client";

import { useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, Clock, FileText, Mail, Users, Plus } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { PageHeader } from "@/components/ui/page-header";
import {
  completeOnboardingStep,
  getOnboardingStatus,
  startOnboarding,
  type OnboardingStatusResponse,
} from "@/lib/api/onboarding";

const STEPS: Array<{ id: string; label: string; icon: any; hint: string }> = [
  {
    id: "create_workspace",
    label: "Create your workspace",
    icon: Users,
    hint: "Set up your solo instructor workspace.",
  },
  {
    id: "create_course",
    label: "Create your first course",
    icon: FileText,
    hint: "Add a course learners can join.",
  },
  {
    id: "add_material",
    label: "Add a material",
    icon: Plus,
    hint: "Share a file, link, or note with your class.",
  },
  {
    id: "publish_course",
    label: "Publish your course",
    icon: ArrowRight,
    hint: "Make the course visible to enrolled learners.",
  },
  {
    id: "invite_learner",
    label: "Invite a learner",
    icon: Mail,
    hint: "Bring your first student into the workspace.",
  },
];

export default function OnboardingPage() {
  const { role, notify } = useDemo();
  const [status, setStatus] = useState<OnboardingStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    (async () => {
      setLoading(true);
      try {
        const res = await getOnboardingStatus();
        if (active) setStatus(res);
      } catch (e) {
        if (active) setError(e instanceof Error ? e.message : "Failed to load onboarding status.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => { active = false; };
  }, []);

  const completed = new Set((status?.completed_steps ?? []) as string[]);
  const isComplete = status?.percent_complete === 100;

  const handleComplete = async (step: string) => {
    setSaving(true);
    try {
      const res = await completeOnboardingStep(step);
      setStatus(res);
      notify(`Step complete: ${STEPS.find((s) => s.id === step)?.label || step}`);
    } catch (err) {
      notify(
        "Could not complete step",
        err instanceof Error ? err.message : "Failed",
        "error",
      );
    } finally {
      setSaving(false);
    }
  };

  const handleStart = async () => {
    setSaving(true);
    try {
      const res = await startOnboarding();
      setStatus(res);
      notify("Workspace created", "Your solo instructor workspace is ready.", "success");
    } catch (err) {
      notify(
        "Could not start onboarding",
        err instanceof Error ? err.message : "Failed",
        "error",
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Solo instructor setup"
        title="Onboarding"
        description="Guided setup for independent instructors. Complete each step to launch your workspace."
      />

      {error ? <p style={{ color: "#b42318" }}>{error}</p> : null}
      {loading ? <p className="text-sm text-muted">Loading onboarding status…</p> : null}

      {!loading && status ? (
        <div className="space-y-6">
          <div className="panel" style={{ padding: 24 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
              <Clock size={18} />
              <h3 style={{ margin: 0 }}>Progress</h3>
            </div>
            <div className="flex items-center gap-2" style={{ marginBottom: 8 }}>
              <div
                className="h-2 w-full bg-surface-subtle rounded-full overflow-hidden"
              >
                <div
                  className="h-full bg-brand"
                  style={{ width: `${status.percent_complete}%` }}
                />
              </div>
              <span className="text-sm font-medium">
                {status.percent_complete}% complete
              </span>
            </div>
            {isComplete ? (
              <p style={{ color: "#0f766e" }}>
                All steps complete. Your workspace is ready to teach.
              </p>
            ) : (
              <p className="text-muted text-sm">
                Next step:
                {" "}
                <strong>
                  {STEPS.find((s) => s.id === status.next_step)?.label ||
                    status.next_step}
                </strong>
              </p>
            )}
            {!status.workspace_id && (
              <button
                className="button button-primary mt-4"
                type="button"
                onClick={handleStart}
                disabled={saving}
              >
                {saving ? "Creating…" : "Create workspace & start"}
              </button>
            )}
          </div>

          <div className="grid gap-3">
            {STEPS.map((step) => {
              const done = completed.has(step.id);
              const isNext = step.id === status.next_step;
              return (
                <div
                  key={step.id}
                  className={`panel flex items-center justify-between p-4 ${
                    done
                      ? "bg-green-soft border-green-soft"
                      : isNext
                        ? "bg-brand-soft border-brand-soft"
                        : ""
                  }`}
                >
                  <div className="flex items-center gap-3 flex-1">
                    <step.icon size={16} />
                    <div>
                      <div className="font-medium text-ink">{step.label}</div>
                      <div className="text-xs text-muted">{step.hint}</div>
                    </div>
                  </div>
                  {done ? (
                    <CheckCircle2 size={16} style={{ color: "#0f766e" }} />
                  ) : isNext ? (
                    <button
                      type="button"
                      className="button button-primary button-sm"
                      onClick={() => handleComplete(step.id)}
                      disabled={saving || !status.workspace_id}
                    >
                      {saving ? "…" : "Complete"}
                    </button>
                  ) : (
                    <span className="text-xs text-muted">Locked</span>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      ) : null}
    </div>
  );
}
