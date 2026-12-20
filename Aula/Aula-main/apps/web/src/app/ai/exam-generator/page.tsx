"use client";

import { useState } from "react";
import { FileText, HelpCircle, Play, Save, ShieldCheck, TrendingUp } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { EmptyState } from "@/components/ui/empty-state";
import { PageHeader } from "@/components/ui/page-header";
import { cn } from "@/lib/utils";
import type { AIExamRequest, GeneratedExam, GeneratedQuestion } from "@/lib/types";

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

export default function AIExamGeneratorPage() {
  const {
    role,
    materials,
    aiExamRequests,
    generatedExams,
    generatedQuestions,
    generateAIExam,
    approveAIExam,
    notify,
  } = useDemo();
  const [step, setStep] = useState<"config" | "review" | "done">("config");
  const [config, setConfig] = useState({
    courseId: "course-hci" as string,
    materialId: "" as string,
    testPattern: "mcq" as string,
    numQuestions: 5,
    totalMarks: 20,
    difficulty: "medium" as "easy" | "medium" | "hard",
  });
  const [generatedRequest, setGeneratedRequest] = useState<AIExamRequest | null>(null);
  const [generatedQuestionsSet, setGeneratedQuestionsSet] = useState<GeneratedQuestion[]>([]);
  const [questionDrafts, setQuestionDrafts] = useState<Record<number, string>>({});
  const [editingQuestion, setEditingQuestion] = useState<number | null>(null);

  const canGenerate = role === "faculty" || role === "admin";

  if (step === "done" && generatedRequest) {
    const questions = generatedQuestionsSet.length > 0 ? generatedQuestionsSet : [];

    return (
      <div className="space-y-6">
        <PageHeader
          eyebrow="AI exam generator"
          title="Exam generated"
          description="Your AI-generated draft is ready for review before students can see it."
        />
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <div className="bg-surface-subtle rounded-xl p-4">
            <div className="text-xs text-muted-foreground uppercase tracking-wider mb-2">Request ID</div>
            <div className="font-mono text-sm">{generatedRequest.id}</div>
          </div>
          <div className="bg-surface-subtle rounded-xl p-4">
            <div className="text-xs text-muted-foreground uppercase tracking-wider mb-2">Status</div>
            <span className="badge border">{generatedRequest.status}</span>
          </div>
          <div className="bg-surface-subtle rounded-xl p-4">
            <div className="text-xs text-muted-foreground uppercase tracking-wider mb-2">Questions</div>
            <div className="font-mono text-sm">{generatedRequest.numQuestions}</div>
          </div>
        </div>
        <div className="panel rounded-xl">
          <h3 className="font-semibold mb-4">Draft questions</h3>
          <div className="space-y-3">
            {questions.slice(0, generatedRequest.numQuestions).map((q) => (
              <div key={q.id} className="border rounded-lg p-3">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium">Question {q.position}</span>
                  <span className="badge border">{q.type}</span>
                </div>
                <p className="text-sm">
                  {typeof q.body === "object" && q.body !== null && "stem" in q.body
                    ? (q.body as { stem: string }).stem
                    : "Sample question"}
                </p>
                <div className="text-xs text-muted-foreground mt-2">
                  Points: {q.points} ·{" "}
                  {q.type === "mcq" || q.type === "multi_select"
                    ? "Answer key hidden from students"
                    : "Faculty review required"}
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="flex gap-3">
          <button type="button" className="button button-ghost" onClick={() => setStep("review")}>
            Back to review
          </button>
          <button
            type="button"
            className="button button-primary"
            onClick={() => notify("Draft saved", "Your AI-generated exam draft is stored and ready for faculty approval.")}
          >
            <Save size={17} />
            Save draft
          </button>
        </div>
      </div>
    );
  }

  if (step === "review") {
    return (
      <div className="space-y-6">
        <PageHeader
          eyebrow="AI exam generator"
          title="Review generated exam"
          description="Review the AI-generated questions before publishing to students."
        />
        <div className="panel rounded-xl p-6">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="font-semibold">
                {config.testPattern === "mcq" ? "AI-generated MCQ exam" : `AI-generated ${config.testPattern} exam`}
              </h3>
              <p className="text-sm text-muted-foreground">
                {config.numQuestions} questions · {config.totalMarks} marks · {difficultyLabels[config.difficulty]}
              </p>
            </div>
            <span className="badge border">Draft</span>
          </div>
          <div className="space-y-4">
            {Array.from({ length: config.numQuestions }, (_, i) => i + 1).map((position) => (
              <div key={position} className="border rounded-lg p-4">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium">Question {position}</span>
                  <span className="badge border">{config.testPattern}</span>
                </div>
                <div className="bg-surface-subtle rounded p-3 mb-3">
                  {editingQuestion === position ? (
                    <textarea
                      className="field-input"
                      rows={2}
                      value={questionDrafts[position] ?? `[AI Draft] Sample question ${position} based on the uploaded material.`}
                      onChange={(event) =>
                        setQuestionDrafts((current) => ({ ...current, [position]: event.target.value }))
                      }
                      autoFocus
                    />
                  ) : (
                    <p className="text-sm">
                      {questionDrafts[position] ?? `[AI Draft] Sample question ${position} based on the uploaded material.`}
                    </p>
                  )}
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    className="button button-ghost flex-1"
                    onClick={() => setEditingQuestion(editingQuestion === position ? null : position)}
                  >
                    {editingQuestion === position ? "Done" : "Edit"}
                  </button>
                  <button
                    type="button"
                    className="button button-ghost flex-1"
                    onClick={() => {
                      setQuestionDrafts((current) => ({
                        ...current,
                        [position]: `[AI Draft] Regenerated question ${position} · variant ${Math.floor(Math.random() * 900 + 100)} based on the uploaded material.`,
                      }));
                      notify("Question regenerated", `Question ${position} has a new draft variant.`);
                    }}
                  >
                    Regenerate
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="flex gap-3">
          <button type="button" className="button button-ghost" onClick={() => setStep("config")}>
            Back
          </button>
          <button
            type="button"
            className="button button-primary"
            onClick={() => {
              const request = generateAIExam(config);
              setGeneratedRequest(request);
              setGeneratedQuestionsSet(
                generatedQuestions.filter((q) => q.position <= config.numQuestions),
              );
              setStep("done");
            }}
          >
            <Play size={17} />
            Generate draft
          </button>
        </div>
      </div>
    );
  }

  // config step
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="AI exam generator"
        title="Create exam from material"
        description={
          role === "student"
            ? "The AI exam generator is available to faculty only."
            : "Upload course material, then ask the AI assistant to generate a draft exam. You specify the pattern, number of questions, total marks, and difficulty level."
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
              <div className="space-y-5">
                <div className="space-y-2">
                  <label className="field-label">Course</label>
                  <select
                    value={config.courseId}
                    onChange={(event) => setConfig({ ...config, courseId: event.target.value })}
                    className="input w-full"
                  >
                    <option value="course-hci">Human–Computer Interaction</option>
                    <option value="course-data">Data Analysis with Python</option>
                    <option value="course-business">Entrepreneurship Essentials</option>
                    <option value="course-science">Environmental Science</option>
                  </select>
                </div>
                <div className="space-y-2">
                  <label className="field-label">Source material (optional)</label>
                  <select
                    value={config.materialId}
                    onChange={(event) => setConfig({ ...config, materialId: event.target.value })}
                    className="input w-full"
                  >
                    <option value="">None — generate from general knowledge</option>
                    {materials.map((material) => (
                      <option key={material.id} value={material.id}>
                        {material.title}
                      </option>
                    ))}
                  </select>
                  <p className="form-help">
                    The AI will use this material as the primary reference for question content.
                  </p>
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
                        <option key={key} value={key}>
                          {label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2">
                    <label className="field-label">Difficulty</label>
                    <select
                      value={config.difficulty}
                      onChange={(event) =>
                        setConfig({ ...config, difficulty: event.target.value as "easy" | "medium" | "hard" })}
                      className="input w-full"
                    >
                      {Object.entries(difficultyLabels).map(([key, label]) => (
                        <option key={key} value={key}>
                          {label}
                        </option>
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
                      onChange={(event) =>
                        setConfig({
                          ...config,
                          numQuestions: Math.min(50, Math.max(1, parseInt(event.target.value) || 1)),
                        })}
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
                      onChange={(event) =>
                        setConfig({
                          ...config,
                          totalMarks: Math.min(500, Math.max(1, parseInt(event.target.value) || 1)),
                        })}
                      className="input w-full"
                    />
                  </div>
                </div>
              </div>
              <div className="mt-8 flex gap-3">
                <button
                  type="button"
                  className="button button-ghost"
                  onClick={() => notify("Preview not available", "Generate a draft to see the question preview.", "info")}
                >
                  <HelpCircle size={17} />
                  Help
                </button>
                <button
                  type="button"
                  className="button button-primary"
                  onClick={() => setStep("review")}
                >
                  <Play size={17} />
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
                  <div>
                    <h4 className="font-medium">Upload material</h4>
                    <p className="text-sm text-muted-foreground">
                      Share a syllabus, reading, or notes with your class first.
                    </p>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <TrendingUp size={18} className="text-muted-foreground shrink-0" />
                  <div>
                    <h4 className="font-medium">Configure the exam</h4>
                    <p className="text-sm text-muted-foreground">
                      Choose pattern, question count, marks, and difficulty.
                    </p>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <Play size={18} className="text-muted-foreground shrink-0" />
                  <div>
                    <h4 className="font-medium">AI generates a draft</h4>
                    <p className="text-sm text-muted-foreground">
                      Questions are created from the material and shown to you for review.
                    </p>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <ShieldCheck size={18} className="text-muted-foreground shrink-0" />
                  <div>
                    <h4 className="font-medium">Approve and publish</h4>
                    <p className="text-sm text-muted-foreground">
                      Only after your approval can students see and attempt the exam.
                    </p>
                  </div>
                </div>
              </div>
            </div>
            <div className="panel rounded-xl p-5 bg-surface-subtle">
              <h3 className="font-semibold mb-3">Your drafts</h3>
              {aiExamRequests.length === 0 ? (
                <p className="text-sm text-muted-foreground">No AI-generated exam drafts yet.</p>
              ) : (
                <div className="space-y-3">
                  {aiExamRequests.slice(0, 5).map((request) => (
                    <div key={request.id} className="border rounded-lg p-3">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-sm font-medium">{request.testPattern.toUpperCase()} exam</span>
                        <span className="badge border">{request.status}</span>
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {request.numQuestions} questions · {request.totalMarks} marks · {request.difficulty}
                      </p>
                      {request.status === "draft" && (
                        <button
                          type="button"
                          className="button button-ghost mt-2 text-xs"
                          onClick={() => {
                            approveAIExam(request.id, true);
                            notify("Exam approved", "Students can now see this exam.");
                          }}
                        >
                          Approve
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
