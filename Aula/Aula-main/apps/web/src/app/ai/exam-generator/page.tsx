"use client";

import { useEffect, useState } from "react";
import { FileText, Loader2, Play, ShieldCheck, TrendingUp } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { EmptyState } from "@/components/ui/empty-state";
import { PageHeader } from "@/components/ui/page-header";
import {
  approveExam,
  generateExam,
  listApprovedQuestions,
  listBackendCourses,
  listExamRequests,
  type AIExamRequest,
  type ExamConfig,
  type GeneratedQuestion,
} from "@/lib/api/ai";

const patternLabels: Record<string, string> = {
  mcq: "Multiple Choice",
  multi_select: "Multiple Select",
  true_false: "True / False",
  short_answer: "Short Answer",
  long_answer: "Long Answer",
};

const difficultyLabels: Record<string, string> = {
  easy: "Easy",
  medium: "Medium",
  hard: "Hard",
};

type BackendCourse = { id: string; title: string };

function questionStem(question: GeneratedQuestion): string {
  const stem = question.body?.stem;
  return typeof stem === "string" ? stem : `Question ${question.position}`;
}

export default function AIExamGeneratorPage() {
  const { role, workspaceId, notify } = useDemo();
  const [courses, setCourses] = useState<BackendCourse[]>([]);
  const [config, setConfig] = useState<ExamConfig>({
    courseId: "",
    materialId: "",
    testPattern: "mcq",
    numQuestions: 5,
    totalMarks: 20,
    difficulty: "medium",
  });
  const [drafts, setDrafts] = useState<AIExamRequest[]>([]);
  const [bank, setBank] = useState<GeneratedQuestion[]>([]);
  const [request, setRequest] = useState<AIExamRequest | null>(null);
  const [questions, setQuestions] = useState<GeneratedQuestion[]>([]);
  const [step, setStep] = useState<"config" | "review">("config");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canGenerate = role !== "student";

  useEffect(() => {
    if (!canGenerate) return;
    let active = true;
    listBackendCourses(workspaceId)
      .then((items) => {
        if (!active) return;
        setCourses(items);
        setConfig((current) => ({ ...current, courseId: current.courseId || items[0]?.id || "" }));
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load courses.");
      });
    return () => {
      active = false;
    };
  }, [canGenerate]);

  useEffect(() => {
    if (!canGenerate || !config.courseId) return;
    let active = true;
    Promise.all([listExamRequests(workspaceId, config.courseId), listApprovedQuestions(workspaceId, config.courseId)])
      .then(([requests, approved]) => {
        if (!active) return;
        setDrafts(requests);
        setBank(approved);
      })
      .catch(() => {
        /* surfaced by the generate/approve actions */
      });
    return () => {
      active = false;
    };
  }, [canGenerate, config.courseId]);

  async function handleGenerate() {
    if (!config.courseId) return;
    setBusy(true);
    setError(null);
    try {
      const result = await generateExam(workspaceId, config);
      setRequest(result.request);
      setQuestions(result.questions);
      setStep("review");
      setDrafts(await listExamRequests(workspaceId, config.courseId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Generation failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleApprove(target: AIExamRequest, approve: boolean) {
    setBusy(true);
    setError(null);
    try {
      const updated = await approveExam(workspaceId, target.id, approve);
      setDrafts((current) => current.map((item) => (item.id === updated.id ? updated : item)));
      if (request?.id === updated.id) setRequest(updated);
      setBank(await listApprovedQuestions(workspaceId, config.courseId));
      notify(approve ? "Exam approved" : "Exam rejected", approve ? "Questions were added to the question bank." : "The draft was rejected.");
      if (step === "review") setStep("config");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval failed.");
    } finally {
      setBusy(false);
    }
  }

  if (step === "review" && request) {
    return (
      <div className="space-y-6">
        <PageHeader
          eyebrow="AI exam generator"
          title="Review generated exam"
          description="Review the AI-generated questions before approving them into the question bank."
        />
        {error && <div className="commerce-error">{error}</div>}
        <div className="panel rounded-xl p-6">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="font-semibold">{patternLabels[request.testPattern] ?? request.testPattern} exam</h3>
              <p className="text-sm text-muted-foreground">
                {request.numQuestions} questions · {request.totalMarks} marks · {difficultyLabels[request.difficulty]}
              </p>
            </div>
            <span className="badge border">{request.status}</span>
          </div>
          <div className="space-y-4">
            {questions.map((question) => (
              <div key={question.id} className="border rounded-lg p-4">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium">Question {question.position}</span>
                  <span className="badge border">{question.type}</span>
                </div>
                <div className="bg-surface-subtle rounded p-3">
                  <p className="text-sm">{questionStem(question)}</p>
                </div>
                <div className="text-xs text-muted-foreground mt-2">Points: {question.points}</div>
              </div>
            ))}
          </div>
        </div>
        <div className="flex gap-3">
          <button type="button" className="button button-ghost" onClick={() => setStep("config")} disabled={busy}>
            Back
          </button>
          <button type="button" className="button button-ghost" onClick={() => handleApprove(request, false)} disabled={busy}>
            Reject
          </button>
          <button type="button" className="button button-primary" onClick={() => handleApprove(request, true)} disabled={busy}>
            {busy ? <Loader2 size={17} className="animate-spin" /> : <ShieldCheck size={17} />}
            Approve into question bank
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="AI exam generator"
        title="Create exam from material"
        description={
          role === "student"
            ? "The AI exam generator is available to faculty only."
            : "Configure the pattern, question count, marks and difficulty, then generate a draft exam with the AI assistant."
        }
      />

      {!canGenerate && (
        <EmptyState
          icon={ShieldCheck}
          title="Faculty only"
          description="Only faculty and workspace owners can generate AI exams."
        />
      )}

      {canGenerate && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <div className="panel rounded-xl p-6">
              <h3 className="font-semibold mb-6">Exam configuration</h3>
              {error && <div className="commerce-error mb-4">{error}</div>}
              <div className="space-y-5">
                <div className="space-y-2">
                  <label className="field-label">Course</label>
                  <select
                    value={config.courseId}
                    onChange={(event) => setConfig({ ...config, courseId: event.target.value })}
                    className="input w-full"
                  >
                    {courses.length === 0 && <option value="">No courses available</option>}
                    {courses.map((course) => (
                      <option key={course.id} value={course.id}>{course.title}</option>
                    ))}
                  </select>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <label className="field-label">Test pattern</label>
                    <select
                      value={config.testPattern}
                      onChange={(event) => setConfig({ ...config, testPattern: event.target.value })}
                      className="input w-full"
                    >
                      {Object.entries(patternLabels).map(([key, label]) => (
                        <option key={key} value={key}>{label}</option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2">
                    <label className="field-label">Difficulty</label>
                    <select
                      value={config.difficulty}
                      onChange={(event) => setConfig({ ...config, difficulty: event.target.value as ExamConfig["difficulty"] })}
                      className="input w-full"
                    >
                      {Object.entries(difficultyLabels).map(([key, label]) => (
                        <option key={key} value={key}>{label}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <label className="field-label">Number of questions</label>
                    <input
                      type="number"
                      min={1}
                      max={50}
                      value={config.numQuestions}
                      onChange={(event) => setConfig({ ...config, numQuestions: Math.min(50, Math.max(1, parseInt(event.target.value) || 1)) })}
                      className="input w-full"
                    />
                  </div>
                  <div className="space-y-2">
                    <label className="field-label">Total marks</label>
                    <input
                      type="number"
                      min={1}
                      max={500}
                      value={config.totalMarks}
                      onChange={(event) => setConfig({ ...config, totalMarks: Math.min(500, Math.max(1, parseInt(event.target.value) || 1)) })}
                      className="input w-full"
                    />
                  </div>
                </div>
              </div>
              <div className="mt-8 flex gap-3">
                <button type="button" className="button button-primary" onClick={handleGenerate} disabled={busy || !config.courseId}>
                  {busy ? <Loader2 size={17} className="animate-spin" /> : <Play size={17} />}
                  Generate draft
                </button>
              </div>
            </div>
          </div>
          <div className="space-y-4">
            <div className="panel rounded-xl p-5">
              <h3 className="font-semibold mb-3">How it works</h3>
              <div className="space-y-3">
                <div className="flex items-start gap-3">
                  <FileText size={18} className="text-muted-foreground shrink-0" />
                  <div><h4 className="font-medium">Configure the exam</h4><p className="text-sm text-muted-foreground">Choose pattern, question count, marks, and difficulty.</p></div>
                </div>
                <div className="flex items-start gap-3">
                  <TrendingUp size={18} className="text-muted-foreground shrink-0" />
                  <div><h4 className="font-medium">AI generates a draft</h4><p className="text-sm text-muted-foreground">Questions are created and shown to you for review.</p></div>
                </div>
                <div className="flex items-start gap-3">
                  <ShieldCheck size={18} className="text-muted-foreground shrink-0" />
                  <div><h4 className="font-medium">Approve and publish</h4><p className="text-sm text-muted-foreground">Only after approval do questions enter the bank.</p></div>
                </div>
              </div>
            </div>
            <div className="panel rounded-xl p-5 bg-surface-subtle">
              <h3 className="font-semibold mb-3">Your drafts</h3>
              {drafts.length === 0 ? (
                <p className="text-sm text-muted-foreground">No AI-generated exam drafts yet.</p>
              ) : (
                <div className="space-y-3">
                  {drafts.slice(0, 5).map((draft) => (
                    <div key={draft.id} className="border rounded-lg p-3">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-sm font-medium">{draft.testPattern.toUpperCase()} exam</span>
                        <span className="badge border">{draft.status}</span>
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {draft.numQuestions} questions · {draft.totalMarks} marks · {draft.difficulty}
                      </p>
                      {draft.status === "draft" && (
                        <button type="button" className="button button-ghost mt-2 text-xs" onClick={() => handleApprove(draft, true)} disabled={busy}>
                          Approve
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
            <div className="panel rounded-xl p-5 bg-surface-subtle">
              <h3 className="font-semibold mb-3">Question bank</h3>
              {bank.length === 0 ? (
                <p className="text-sm text-muted-foreground">No approved questions yet.</p>
              ) : (
                <ul className="space-y-2 text-sm">
                  {bank.slice(0, 5).map((question) => (
                    <li key={question.id} className="border rounded p-2">{questionStem(question)}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
