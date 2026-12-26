"use client";

import { useEffect, useState } from "react";
import { Loader2, ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/ui/page-header";
import { EmptyState } from "@/components/ui/empty-state";
import { listApprovedQuestions } from "@/lib/api/ai";
import type { GeneratedQuestion } from "@/lib/types";

const typeLabels: Record<string, string> = {
  mcq: "Multiple Choice",
  multi_select: "Multiple Select",
  true_false: "True / False",
  short_answer: "Short Answer",
  long_answer: "Long Answer",
};

export default function QuestionBankPage() {
  const [courseId] = useState("course-hci");
  const [questions, setQuestions] = useState<GeneratedQuestion[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const data = await listApprovedQuestions(courseId);
        if (active) setQuestions(data);
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load question bank.");
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    return () => {
      active = false;
    };
  }, [courseId]);

  const visible = questions.filter(
    (q) =>
      !query ||
      JSON.stringify(q.body).toLowerCase().includes(query.toLowerCase()) ||
      q.type.toLowerCase().includes(query.toLowerCase()),
  );

  return (
    <div className="min-h-screen bg-background p-4 md:p-8">
      <div className="max-w-4xl mx-auto">
        <PageHeader
          eyebrow="AI question bank"
          title="Approved questions"
          description="Review AI-generated questions that have been approved and added to the question bank."
          actions={
            <div className="flex items-center gap-2">
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search questions…"
                className="rounded-md border p-2 text-sm w-64"
              />
            </div>
          }
        />

        <div className="bg-white rounded-xl shadow p-6 md:p-8">
          {error && (
            <div className="p-3 rounded-md bg-red-50 border border-red-100 text-red-700 text-sm mb-4">
              {error}
            </div>
          )}

          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-lg font-semibold">
                {visible.length} approved question{visible.length !== 1 ? "s" : ""}
              </h2>
              <p className="text-sm text-muted">
                Questions approved by faculty are available for use in assessments.
              </p>
            </div>
          </div>

          {loading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 size={24} className="animate-spin" />
            </div>
          ) : visible.length === 0 ? (
            <EmptyState
              icon={ShieldCheck}
              title="No approved questions"
              description={
                query
                  ? `No questions match "${query}".`
                  : "No AI-generated questions have been approved yet. Faculty can generate and approve exams in the AI exam generator."
              }
            />
          ) : (
            <div className="space-y-2">
              {visible.map((question) => {
                const body = question.body as Record<string, unknown>;
                const stem =
                  typeof body.stem === "string"
                    ? body.stem
                    : typeof body.prompt === "string"
                      ? body.prompt
                      : `Question ${question.position}`;
                const options = Array.isArray(body.options) ? body.options : [];
                const answerKey = body.answer_key as Record<string, unknown>;

                return (
                  <div key={question.id} className="border rounded-lg p-4">
                    <div className="flex items-start justify-between gap-3 mb-2">
                      <div>
                        <span className="text-xs font-medium">{question.type}</span>
                        <span className="ml-2 text-xs font-medium text-gray-600">
                          {question.points} pts
                        </span>
                      </div>
                      <span className="badge border">{typeLabels[question.type] ?? question.type}</span>
                    </div>
                    <div className="bg-gray-50 rounded p-3 mb-3 text-sm">
                      {stem}
                    </div>
                    {options.length > 0 && (
                      <div className="space-y-1 mb-3">
                        {options.map((opt: { id: string; text: string }) => {
                          const isCorrect =
                            Array.isArray(answerKey.selected_option_ids)
                              ? answerKey.selected_option_ids.includes(opt.id)
                              : answerKey.selected_option_id === opt.id;
                          return (
                            <div key={opt.id} className="flex items-center gap-2 text-sm">
                              <span className={`w-5 h-5 rounded-full border ${isCorrect ? "bg-green-600 border-green-600" : "border-gray-300"}`}>
                                {isCorrect && <Check size={10} className="text-white" />}
                              </span>
                              <span>{opt.text}</span>
                            </div>
                          );
                        })}
                      </div>
                    )}
                    {!options.length && (
                      <div className="mb-3">
                        <p className="text-sm text-gray-600">
                          {typeof answerKey.value === "string"
                            ? answerKey.value
                            : JSON.stringify(answerKey)}
                        </p>
                      </div>
                    )}
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <span>Position: {question.position}</span>
                      <span>ID: {question.id.slice(-8)}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function Check({ size = 16, className }: { size?: number; className?: string }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="3"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <polyline points="20 6 9 17 4 12" />
    </svg>
  );
}
