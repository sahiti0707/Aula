"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Check,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Circle,
  Clock3,
  CloudCheck,
  FileQuestion,
  Flag,
  Info,
  ListChecks,
  LoaderCircle,
  LockKeyhole,
  ShieldCheck,
  Sparkles,
  Trophy,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { EmptyState } from "@/components/ui/empty-state";
import { Logo } from "@/components/ui/logo";
import { Modal } from "@/components/ui/modal";
import { ProgressRing } from "@/components/ui/progress";
import { newIdempotencyKey } from "@/lib/api/client";
import {
  getAssessmentStatus,
  getAssessmentSummary,
  getAttempt,
  saveAttemptAnswer,
  startAttempt,
  submitAttempt,
  type AssessmentStatusView,
  type AssessmentSummaryView,
  type AttemptDetailView,
  type AttemptQuestionView,
} from "@/lib/api/assessments";
import type { AnswerMap, Question } from "@/lib/types";
import { cn } from "@/lib/utils";

function formatTimer(seconds: number) {
  const safe = Math.max(0, seconds);
  const hours = Math.floor(safe / 3600);
  const minutes = Math.floor((safe % 3600) / 60);
  const remainder = safe % 60;
  return `${hours ? `${String(hours).padStart(2, "0")}:` : ""}${String(minutes).padStart(2, "0")}:${String(remainder).padStart(2, "0")}`;
}

function toUiQuestion(question: AttemptQuestionView): Question {
  return {
    id: question.id,
    type: question.type as Question["type"],
    prompt: question.prompt,
    options: question.options,
    points: question.points,
    hint: question.hint,
  };
}

function uiAnswerFromBackend(type: string, answer: unknown): string | string[] {
  if (answer == null) return type === "multi_select" ? [] : "";
  const value = answer as Record<string, unknown>;
  if (type === "mcq") return (value.selected_option_id as string) ?? "";
  if (type === "multi_select") return (value.selected_option_ids as string[]) ?? [];
  if (type === "true_false") return value.value ? "true" : "false";
  return (value.text as string) ?? "";
}

function backendAnswerFromUi(type: string, ui: string | string[]): unknown {
  if (type === "mcq") return { selected_option_id: ui };
  if (type === "multi_select") return { selected_option_ids: Array.isArray(ui) ? ui : [] };
  if (type === "true_false") return { value: ui === "true" };
  return { text: typeof ui === "string" ? ui : "" };
}

function QuestionInput({ question, answers, onAnswer }: { question: Question; answers: AnswerMap; onAnswer: (answer: string | string[]) => void }) {
  const value = answers[question.id];
  if (question.type === "short_answer" || question.type === "long_answer") {
    return <div className="written-answer"><textarea value={typeof value === "string" ? value : ""} onChange={(event) => onAnswer(event.target.value)} rows={question.type === "long_answer" ? 9 : 4} placeholder={question.type === "long_answer" ? "Develop your answer here. Use examples and explain your reasoning…" : "Write a concise answer…"} maxLength={question.type === "long_answer" ? 3000 : 800} /><div><span>{typeof value === "string" ? value.length : 0} characters</span><span>{question.type === "long_answer" ? "Up to 3,000 characters" : "Up to 800 characters"}</span></div></div>;
  }
  const multi = question.type === "multi_select";
  return <div className="answer-options">{question.options?.map((option, index) => {
    const checked = multi ? Array.isArray(value) && value.includes(option.id) : value === option.id;
    return <label key={option.id} className={cn("answer-option", checked && "selected")}><input type={multi ? "checkbox" : "radio"} name={question.id} checked={checked} onChange={() => {
      if (multi) {
        const current = Array.isArray(value) ? value : [];
        onAnswer(checked ? current.filter((id) => id !== option.id) : [...current, option.id]);
      } else onAnswer(option.id);
    }} /><span className="option-control">{checked && <Check size={14} strokeWidth={3} />}</span><span className="option-letter">{String.fromCharCode(65 + index)}</span><span className="option-text">{option.text}</span></label>;
  })}</div>;
}

export default function AssessmentRunnerPage() {
  const params = useParams();
  const assessmentId = params.assessmentId as string;
  const { notify } = useDemo();

  const [summary, setSummary] = useState<AssessmentSummaryView | null>(null);
  const [statusInfo, setStatusInfo] = useState<AssessmentStatusView | null>(null);
  const [detail, setDetail] = useState<AttemptDetailView | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [agreed, setAgreed] = useState(false);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answers, setAnswers] = useState<AnswerMap>({});
  const [versions, setVersions] = useState<Record<string, number>>({});
  const [flagged, setFlagged] = useState<string[]>([]);
  const [saveState, setSaveState] = useState<"saved" | "saving">("saved");
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [result, setResult] = useState<{ status: string; score: number | null; maxScore: number; gradingStatus: string } | null>(null);
  const endTimeRef = useRef<number | null>(null);
  const submitRef = useRef<() => void>(() => undefined);

  useEffect(() => {
    let active = true;
    Promise.all([getAssessmentSummary(assessmentId), getAssessmentStatus(assessmentId)])
      .then(async ([assessment, status]) => {
        if (!active) return;
        setSummary(assessment);
        setStatusInfo(status);
        if (status.openAttemptId) {
          const attempt = await getAttempt(status.openAttemptId);
          if (active) hydrateAttempt(attempt);
        }
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load this assessment.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [assessmentId]);

  useEffect(() => {
    if (!detail || result) return;
    const tick = () => {
      if (endTimeRef.current === null) return;
      const remaining = Math.max(0, Math.ceil((endTimeRef.current - Date.now()) / 1000));
      setSecondsLeft(remaining);
      if (remaining <= 0) submitRef.current();
    };
    tick();
    const timer = window.setInterval(tick, 1000);
    return () => window.clearInterval(timer);
  }, [detail, result]);

  function hydrateAttempt(attempt: AttemptDetailView) {
    setDetail(attempt);
    const initialAnswers: AnswerMap = {};
    const initialVersions: Record<string, number> = {};
    for (const question of attempt.questions) {
      initialAnswers[question.id] = uiAnswerFromBackend(question.type, question.answer);
      initialVersions[question.id] = question.version;
    }
    setAnswers(initialAnswers);
    setVersions(initialVersions);
    const remainingMs = attempt.attempt.deadlineAt
      ? new Date(attempt.attempt.deadlineAt).getTime() - new Date(attempt.attempt.serverTime).getTime()
      : 0;
    endTimeRef.current = Date.now() + Math.max(0, remainingMs);
    setSecondsLeft(Math.max(0, Math.ceil(remainingMs / 1000)));
  }

  async function beginAttempt() {
    setError(null);
    try {
      const attempt = await startAttempt(assessmentId, newIdempotencyKey());
      hydrateAttempt(attempt);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start the attempt.");
    }
  }

  async function handleAnswer(question: AttemptQuestionView, ui: string | string[]) {
    if (!detail) return;
    const attemptId = detail.attempt.id;
    setAnswers((current) => ({ ...current, [question.id]: ui }));
    setSaveState("saving");
    const nextVersion = (versions[question.id] ?? 0) + 1;
    try {
      const saved = await saveAttemptAnswer(attemptId, question.id, backendAnswerFromUi(question.type, ui), nextVersion);
      setVersions((current) => ({ ...current, [question.id]: saved.version }));
      setSaveState("saved");
    } catch (err) {
      const code = (err as { code?: string }).code;
      if (code === "stale_version") {
        const fresh = await getAttempt(attemptId);
        const freshQuestion = fresh.questions.find((item) => item.id === question.id);
        if (freshQuestion) {
          setVersions((current) => ({ ...current, [question.id]: freshQuestion.version }));
        }
      } else if (code === "attempt_closed") {
        notify("Time is up", "Your attempt was closed on the server.", "info");
      }
      setSaveState("saved");
    }
  }

  async function finishAttempt(auto = false) {
    if (!detail || result) return;
    try {
      const submission = await submitAttempt(detail.attempt.id);
      setResult(submission);
      setConfirmOpen(false);
      if (auto) notify("Time is up", "Your saved answers were submitted automatically.", "info");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      notify("Submit failed", err instanceof Error ? err.message : "Unknown error");
    }
  }

  useEffect(() => {
    submitRef.current = () => {
      void finishAttempt(true);
    };
  });

  if (loading) return <div className="commerce-loading">Loading assessment…</div>;
  if (error && !summary) return <div className="exam-standalone"><header className="exam-start-header"><Logo /></header><EmptyState icon={FileQuestion} title="Assessment not found" description={error} action={<Link className="button button-primary" href="/assessments">Back to assessments</Link>} /></div>;
  if (!summary) return <div className="exam-standalone"><header className="exam-start-header"><Logo /></header><EmptyState icon={FileQuestion} title="Assessment not found" description="Return to your assessments and choose an available attempt." action={<Link className="button button-primary" href="/assessments">Back to assessments</Link>} /></div>;

  if (result) {
    return <div className="exam-result-page"><header className="exam-start-header"><Logo /><span className="exam-secure"><ShieldCheck size={16} />Attempt securely submitted</span></header><main className="result-container"><span className="result-check"><Check size={36} strokeWidth={2.5} /></span><p className="eyebrow">Submission received</p><h1>Attempt submitted</h1><p className="result-lead">Your answers for <strong>{summary.title}</strong> are safely submitted.</p><section className="result-card"><div className="result-score-grid"><div><span className="result-score-icon"><ListChecks size={22} /></span><strong>{result.score ?? "—"}<small> / {result.maxScore}</small></strong><p>Score</p></div><div><span className="result-score-icon"><Trophy size={22} /></span><strong>{result.gradingStatus}</strong><p>Grading</p></div></div><div className="result-review-note"><Info size={18} /><p>Your final result will appear after grades are released.</p></div></section><div className="result-actions"><Link href="/assessments" className="button button-primary">Back to assessments<ArrowRight size={16} /></Link></div></main></div>;
  }

  if (!detail) {
    return <div className="exam-start-page"><header className="exam-start-header"><Logo /><div><span>{summary.kind}</span><Link href="/assessments" className="button button-ghost button-sm"><ArrowLeft size={15} />Exit</Link></div></header><main className="exam-start-main"><section className="exam-intro"><div className="exam-intro-icon"><BookOpen size={28} /></div><h1>{summary.title}</h1><p>This assessment opens a secure, timed attempt. Answers autosave as you go.</p><div className="exam-facts"><div><Clock3 size={20} /><span><strong>{summary.durationMin ?? 0} minutes</strong><small>Time limit</small></span></div><div><FileQuestion size={20} /><span><strong>{summary.questionCount} questions</strong><small>Mixed formats</small></span></div><div><Trophy size={20} /><span><strong>{summary.totalPoints} points</strong><small>Total score</small></span></div><div><ListChecks size={20} /><span><strong>{summary.maxAttempts == null ? "Unlimited" : Math.max(0, summary.maxAttempts - (statusInfo?.attemptsUsed ?? 0))} attempts</strong><small>Remaining</small></span></div></div></section>{error && <div className="commerce-error">{error}</div>}<div className="exam-start-grid"><section className="exam-instructions"><h2>Before you begin</h2><ul><li><span>1</span><p><strong>Your time is fixed by the server.</strong> The countdown continues even if you close this tab.</p></li><li><span>2</span><p><strong>Answers save automatically.</strong> Move freely between questions and flag anything to revisit.</p></li><li><span>3</span><p><strong>Submit before time runs out.</strong> At zero, your latest saved answers are submitted automatically.</p></li></ul><div className="exam-policy"><ShieldCheck size={19} /><p>By taking this assessment you agree to follow the workspace academic integrity policy.</p></div><label className="exam-agree"><input type="checkbox" checked={agreed} onChange={(event) => setAgreed(event.target.checked)} /><span className="checkbox-mark">{agreed && <Check size={13} />}</span><p>I understand the time limit and the integrity policy.</p></label><button className="button button-primary button-full" type="button" disabled={!agreed} onClick={beginAttempt}>Begin attempt<ArrowRight size={16} /></button></section></div></main></div>;
  }

  const questions = detail.questions;
  const question = questions[currentIndex];
  const answeredCount = questions.filter((item) => {
    const value = answers[item.id];
    return Array.isArray(value) ? value.length > 0 : Boolean(value?.trim());
  }).length;
  const progress = questions.length ? Math.round((answeredCount / questions.length) * 100) : 0;
  const currentValue = answers[question.id];
  const currentAnswered = Array.isArray(currentValue) ? currentValue.length > 0 : Boolean(currentValue?.trim());

  return (
    <div className="exam-runner">
      <header className="exam-runner-header"><div className="exam-runner-brand"><Logo compact /><div><strong>{summary.title}</strong><span>{summary.kind}</span></div></div><div className="exam-save-state">{saveState === "saving" ? <><LoaderCircle size={15} className="spin" />Saving changes…</> : <><CloudCheck size={16} />All changes saved</>}</div><div className={cn("exam-timer", secondsLeft < 300 && "urgent")}><Clock3 size={18} /><div><span>Time remaining</span><strong>{formatTimer(secondsLeft)}</strong></div></div></header>
      <div className="exam-mobile-progress"><span>{answeredCount} of {questions.length} answered</span><strong>{formatTimer(secondsLeft)}</strong></div>
      <main className="exam-runner-main">
        <section className="exam-question-area">
          <div className="exam-question-meta"><div><span>Question {currentIndex + 1} of {questions.length}</span><span className="question-type-label">{question.type.replace("_", " ")}</span></div><div><span>{question.points} points</span><button type="button" className={cn("flag-button", flagged.includes(question.id) && "flagged")} onClick={() => setFlagged((current) => current.includes(question.id) ? current.filter((id) => id !== question.id) : [...current, question.id])}><Flag size={15} fill={flagged.includes(question.id) ? "currentColor" : "none"} />{flagged.includes(question.id) ? "Flagged" : "Flag for review"}</button></div></div>
          <article className="exam-question-card"><h1>{question.prompt}</h1>{question.type === "multi_select" && <p className="question-instruction">Select all answers that apply.</p>}{question.hint && <p className="question-hint"><Sparkles size={15} />{question.hint}</p>}<QuestionInput question={toUiQuestion(question)} answers={answers} onAnswer={(answer) => handleAnswer(question, answer)} /></article>
          <div className="exam-question-nav"><button className="button button-ghost" type="button" disabled={currentIndex === 0} onClick={() => setCurrentIndex(currentIndex - 1)}><ChevronLeft size={17} />Previous</button><span>{currentAnswered ? <><CheckCircle2 size={15} />Answered</> : <><Circle size={15} />Not answered yet</>}</span>{currentIndex < questions.length - 1 ? <button className="button button-primary" type="button" onClick={() => setCurrentIndex(currentIndex + 1)}>Save & next<ChevronRight size={17} /></button> : <button className="button button-primary" type="button" onClick={() => setConfirmOpen(true)}>Review & submit<ArrowRight size={16} /></button>}</div>
        </section>
        <aside className="exam-question-sidebar"><section className="exam-progress-card"><div className="exam-progress-ring"><ProgressRing value={progress} size={78} stroke={6}><strong>{progress}%</strong></ProgressRing><div><strong>Your progress</strong><span>{answeredCount} of {questions.length} answered</span></div></div><div className="exam-question-grid">{questions.map((item, index) => {
          const value = answers[item.id];
          const answered = Array.isArray(value) ? value.length > 0 : Boolean(value?.trim());
          return <button type="button" key={item.id} className={cn(index === currentIndex && "current", answered && "answered", flagged.includes(item.id) && "flagged")} onClick={() => setCurrentIndex(index)} aria-label={`Question ${index + 1}${answered ? ", answered" : ""}`}>{index + 1}{flagged.includes(item.id) && <span />}</button>;
        })}</div><button className="button button-secondary button-full" type="button" onClick={() => setConfirmOpen(true)}>Review & submit</button></section></aside>
      </main>
      <Modal open={confirmOpen} onClose={() => setConfirmOpen(false)} title="Ready to submit?" description="Once submitted, you won’t be able to change your answers for this attempt." size="sm"><div className="submit-summary"><div><span>Answered</span><strong>{answeredCount} / {questions.length}</strong></div><div><span>Still unanswered</span><strong>{questions.length - answeredCount}</strong></div><div><span>Flagged for review</span><strong>{flagged.length}</strong></div><div><span>Time remaining</span><strong>{formatTimer(secondsLeft)}</strong></div></div><div className="modal-actions"><button className="button button-ghost" type="button" onClick={() => setConfirmOpen(false)}>Keep working</button><button className="button button-primary" type="button" onClick={() => finishAttempt(false)}><LockKeyhole size={16} />Submit attempt</button></div></Modal>
    </div>
  );
}
