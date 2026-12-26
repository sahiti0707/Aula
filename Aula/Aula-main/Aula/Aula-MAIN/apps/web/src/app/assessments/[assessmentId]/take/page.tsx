"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle,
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
  HelpCircle,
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
import type { AnswerMap, Question } from "@/lib/types";
import { cn } from "@/lib/utils";

function formatTimer(seconds: number) {
  const safe = Math.max(0, seconds);
  const hours = Math.floor(safe / 3600);
  const minutes = Math.floor((safe % 3600) / 60);
  const remainder = safe % 60;
  return `${hours ? `${String(hours).padStart(2, "0")}:` : ""}${String(minutes).padStart(2, "0")}:${String(remainder).padStart(2, "0")}`;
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
  const { courses, assessments, answers, saveAnswer, submitAssessment, resetAttempt, notify } = useDemo();
  const assessment = assessments.find((item) => item.id === assessmentId);
  const course = courses.find((item) => item.id === assessment?.courseId);
  const [started, setStarted] = useState(false);
  const [agreed, setAgreed] = useState(false);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [flagged, setFlagged] = useState<string[]>([]);
  const [saveState, setSaveState] = useState<"saved" | "saving">("saved");
  const [deadline, setDeadline] = useState<number | null>(null);
  const [secondsLeft, setSecondsLeft] = useState((assessment?.duration ?? 0) * 60);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [result, setResult] = useState<{ score: number; autoPoints: number; autoMax: number; hasManual: boolean } | null>(null);
  const [submitted, setSubmitted] = useState(false);
  const submitRef = useRef<() => void>(() => undefined);
  const saveTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const attemptAnswers = useMemo(() => answers[assessmentId] ?? {}, [answers, assessmentId]);
  const answeredCount = assessment?.questions.filter((question) => {
    const answer = attemptAnswers[question.id];
    return Array.isArray(answer) ? answer.length > 0 : Boolean(answer?.trim());
  }).length ?? 0;

  function finishAttempt(auto = false) {
    if (submitted) return;
    const submission = submitAssessment(assessmentId);
    setResult(submission);
    setSubmitted(true);
    setStarted(false);
    setConfirmOpen(false);
    window.localStorage.removeItem(`aula-deadline-${assessmentId}`);
    if (auto) notify("Time is up", "Your saved answers were submitted automatically.", "info");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  useEffect(() => {
    submitRef.current = () => finishAttempt(true);
  });

  function beginAttempt() {
    const resumed = assessment?.status === "in_progress" && answeredCount > 0;
    if (!assessment) return;
    if (!resumed) resetAttempt(assessment.id);
    const storageKey = `aula-deadline-${assessment.id}`;
    // eslint-disable-next-line react-hooks/purity -- Read the wall clock once in this explicit start/resume event.
    const now = Date.now();
    const existing = resumed ? Number(window.localStorage.getItem(storageKey)) : 0;
    const nextDeadline = existing > now ? existing : now + assessment.duration * 60 * 1000;
    window.localStorage.setItem(storageKey, String(nextDeadline));
    setDeadline(nextDeadline);
    setSecondsLeft(Math.ceil((nextDeadline - now) / 1000));
    setStarted(true);
  }

  useEffect(() => {
    if (!started || !deadline || submitted) return;
    const tick = () => {
      const remaining = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
      setSecondsLeft(remaining);
      if (remaining <= 0) submitRef.current();
    };
    tick();
    const timer = window.setInterval(tick, 1000);
    return () => window.clearInterval(timer);
  }, [started, deadline, submitted]);

  if (!assessment || !course) return <div className="exam-standalone"><header className="exam-start-header"><Logo /></header><EmptyState icon={FileQuestion} title="Assessment not found" description="Return to your assessments and choose an available attempt." action={<Link className="button button-primary" href="/assessments">Back to assessments</Link>} /></div>;

  if (!assessment.questions.length) return <div className="exam-standalone"><header className="exam-start-header"><Logo /><Link href="/assessments" className="button button-ghost"><ArrowLeft size={16} />Assessments</Link></header><EmptyState icon={Clock3} title="This assessment isn’t open yet" description={`${assessment.title} is ${assessment.status === "scheduled" ? `scheduled for ${assessment.dueLabel}` : "being prepared by your instructor"}.`} action={<Link className="button button-primary" href="/assessments">Back to assessments</Link>} /></div>;

  if (submitted && result) {
    return <div className="exam-result-page"><header className="exam-start-header"><Logo /><span className="exam-secure"><ShieldCheck size={16} />Attempt securely submitted</span></header><main className="result-container"><div className="result-decoration"><span /><span /><span /></div><span className="result-check"><Check size={36} strokeWidth={2.5} /></span><p className="eyebrow">Submission received</p><h1>You did it, Dev.</h1><p className="result-lead">Your answers for <strong>{assessment.title}</strong> are safely submitted.</p><section className="result-card"><div className="result-card-head"><span>{course.code}</span><span>Attempt {assessment.attemptsUsed} of {assessment.maxAttempts}</span></div><div className="result-score-grid"><div><span className="result-score-icon"><ListChecks size={22} /></span><strong>{result.autoPoints}<small> / {result.autoMax}</small></strong><p>Objective points</p></div><div><span className="result-score-icon result-score-manual"><FileQuestion size={22} /></span><strong>{assessment.questions.filter((q) => q.type === "short_answer" || q.type === "long_answer").length}</strong><p>Responses to review</p></div><div><span className="result-score-icon result-score-time"><Clock3 size={22} /></span><strong>{formatTimer((assessment.duration * 60) - secondsLeft)}</strong><p>Time used</p></div></div><div className="result-review-note"><Info size={18} /><p>{result.hasManual ? "Your objective answers have been scored. Written responses go to faculty review, and your final result will appear after grades are released." : "Your responses were graded automatically and the result is now available."}</p></div></section><div className="result-actions"><Link href="/assessments" className="button button-primary">Back to assessments<ArrowRight size={16} /></Link><Link href={`/courses/${course.id}`} className="button button-secondary">Return to course</Link></div><p className="result-footnote"><CloudCheck size={15} />A confirmation has been added to your assessment history.</p></main></div>;
  }

  if (!started) {
    const resumed = assessment.status === "in_progress" && answeredCount > 0;
    return <div className="exam-start-page"><header className="exam-start-header"><Logo /><div><span>{course.code}</span><Link href="/assessments" className="button button-ghost button-sm"><ArrowLeft size={15} />Exit</Link></div></header><main className="exam-start-main"><div className="exam-start-breadcrumb"><span>{course.title}</span><ChevronRight size={14} /><span>{assessment.kind}</span></div><section className="exam-intro"><div className="exam-intro-icon"><BookOpen size={28} /></div><BadgeRow kind={assessment.kind} /><h1>{assessment.title}</h1><p>{assessment.description}</p><div className="exam-facts"><div><Clock3 size={20} /><span><strong>{assessment.duration} minutes</strong><small>Time limit</small></span></div><div><FileQuestion size={20} /><span><strong>{assessment.questions.length} questions</strong><small>Mixed formats</small></span></div><div><Trophy size={20} /><span><strong>{assessment.totalPoints} points</strong><small>Total score</small></span></div><div><ListChecks size={20} /><span><strong>{assessment.maxAttempts - assessment.attemptsUsed} attempt</strong><small>Remaining</small></span></div></div></section><div className="exam-start-grid"><section className="exam-instructions"><h2>Before you begin</h2><ul><li><span>1</span><p><strong>Your time is fixed by the server.</strong> The countdown continues even if you close this tab or lose connection.</p></li><li><span>2</span><p><strong>Answers save automatically.</strong> Move freely between questions and use flags to mark anything you want to revisit.</p></li><li><span>3</span><p><strong>Submit before time runs out.</strong> At zero, your latest saved answers are submitted automatically.</p></li></ul><div className="exam-policy"><ShieldCheck size={19} /><p>By taking this assessment, you agree to follow Northstar Academy’s academic integrity policy.</p></div><label className="exam-agree"><input type="checkbox" checked={agreed} onChange={(event) => setAgreed(event.target.checked)} /><span className="checkbox-control">{agreed && <Check size={13} />}</span><span>I’ve read the instructions and I’m ready to begin.</span></label><button className="button button-primary button-lg button-full" type="button" disabled={!agreed} onClick={beginAttempt}>{resumed ? "Resume attempt" : "Start assessment"}<ArrowRight size={18} /></button>{resumed && <p className="resume-note"><CloudCheck size={14} />{answeredCount} saved {answeredCount === 1 ? "answer" : "answers"} will be restored.</p>}</section><aside className="exam-help-card"><HelpCircle size={22} /><h3>Need help during the exam?</h3><p>If something goes wrong, your answers remain saved. Reopen this page to resume with the time you have left.</p><span>Demo support: assessment-help@aula.demo</span></aside></div></main></div>;
  }

  const question = assessment.questions[currentIndex];
  const progress = Math.round((answeredCount / assessment.questions.length) * 100);
  const currentValue = attemptAnswers[question.id];
  const currentAnswered = Array.isArray(currentValue) ? currentValue.length > 0 : Boolean(currentValue?.trim());

  return <div className="exam-runner"><header className="exam-runner-header"><div className="exam-runner-brand"><Logo compact /><div><strong>{assessment.title}</strong><span>{course.code} · {assessment.kind}</span></div></div><div className="exam-save-state">{saveState === "saving" ? <><LoaderCircle size={15} className="spin" />Saving changes…</> : <><CloudCheck size={16} />All changes saved</>}</div><div className={cn("exam-timer", secondsLeft < 300 && "urgent")}><Clock3 size={18} /><div><span>Time remaining</span><strong>{formatTimer(secondsLeft)}</strong></div></div></header><div className="exam-mobile-progress"><span>{answeredCount} of {assessment.questions.length} answered</span><strong>{formatTimer(secondsLeft)}</strong></div><main className="exam-runner-main"><section className="exam-question-area"><div className="exam-question-meta"><div><span>Question {currentIndex + 1} of {assessment.questions.length}</span><span className="question-type-label">{question.type.replace("_", " ")}</span></div><div><span>{question.points} points</span><button type="button" className={cn("flag-button", flagged.includes(question.id) && "flagged")} onClick={() => setFlagged((current) => current.includes(question.id) ? current.filter((id) => id !== question.id) : [...current, question.id])}><Flag size={15} fill={flagged.includes(question.id) ? "currentColor" : "none"} />{flagged.includes(question.id) ? "Flagged" : "Flag for review"}</button></div></div><article className="exam-question-card"><h1>{question.prompt}</h1>{question.type === "multi_select" && <p className="question-instruction">Select all answers that apply.</p>}{question.hint && <p className="question-hint"><Sparkles size={15} />{question.hint}</p>}<QuestionInput question={question} answers={attemptAnswers} onAnswer={(answer) => {
    setSaveState("saving");
    saveAnswer(assessment.id, question.id, answer);
    if (saveTimer.current) clearTimeout(saveTimer.current);
    saveTimer.current = setTimeout(() => setSaveState("saved"), 650);
  }} /></article><div className="exam-question-nav"><button className="button button-ghost" type="button" disabled={currentIndex === 0} onClick={() => setCurrentIndex(currentIndex - 1)}><ChevronLeft size={17} />Previous</button><span>{currentAnswered ? <><CheckCircle2 size={15} />Answered</> : <><Circle size={15} />Not answered yet</>}</span>{currentIndex < assessment.questions.length - 1 ? <button className="button button-primary" type="button" onClick={() => setCurrentIndex(currentIndex + 1)}>Save & next<ChevronRight size={17} /></button> : <button className="button button-primary" type="button" onClick={() => setConfirmOpen(true)}>Review & submit<ArrowRight size={16} /></button>}</div></section><aside className="exam-question-sidebar"><section className="exam-progress-card"><div className="exam-progress-ring"><ProgressRing value={progress} size={78} stroke={6}><strong>{progress}%</strong></ProgressRing><div><strong>Your progress</strong><span>{answeredCount} of {assessment.questions.length} answered</span></div></div><div className="exam-question-grid">{assessment.questions.map((item, index) => {
    const value = attemptAnswers[item.id];
    const answered = Array.isArray(value) ? value.length > 0 : Boolean(value?.trim());
    return <button type="button" key={item.id} className={cn(index === currentIndex && "current", answered && "answered", flagged.includes(item.id) && "flagged")} onClick={() => setCurrentIndex(index)} aria-label={`Question ${index + 1}${answered ? ", answered" : ""}`}>{index + 1}{flagged.includes(item.id) && <span />}</button>;
  })}</div><div className="exam-grid-legend"><span><i className="legend-current" />Current</span><span><i className="legend-answered" />Answered</span><span><i className="legend-flagged" />Flagged</span></div><button className="button button-secondary button-full" type="button" onClick={() => setConfirmOpen(true)}>Review & submit</button></section><section className="exam-autosave-note"><CloudCheck size={18} /><div><strong>Your work is safe</strong><p>Answers autosave on every change. You can leave and resume before the deadline.</p></div></section></aside></main><Modal open={confirmOpen} onClose={() => setConfirmOpen(false)} title="Ready to submit?" description="Once submitted, you won’t be able to change your answers for this attempt." size="sm"><div className="submit-summary"><div><span>Answered</span><strong>{answeredCount} / {assessment.questions.length}</strong></div><div><span>Still unanswered</span><strong>{assessment.questions.length - answeredCount}</strong></div><div><span>Flagged for review</span><strong>{flagged.length}</strong></div><div><span>Time remaining</span><strong>{formatTimer(secondsLeft)}</strong></div></div>{answeredCount < assessment.questions.length && <div className="submit-warning"><AlertCircle size={17} />You still have {assessment.questions.length - answeredCount} unanswered {assessment.questions.length - answeredCount === 1 ? "question" : "questions"}. You can go back or submit as is.</div>}<div className="modal-actions"><button className="button button-ghost" type="button" onClick={() => setConfirmOpen(false)}>Keep working</button><button className="button button-primary" type="button" onClick={() => finishAttempt(false)}><LockKeyhole size={16} />Submit attempt</button></div></Modal></div>;
}

function BadgeRow({ kind }: { kind: string }) {
  return <div className="exam-kind-row"><span className="badge badge-green">{kind}</span><span className="exam-secure"><ShieldCheck size={14} />Secure attempt</span></div>;
}
