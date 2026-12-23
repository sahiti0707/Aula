"use client";

import Link from "next/link";
import { type FormEvent, useMemo, useState } from "react";
import {
  ArrowRight,
  Braces,
  Check,
  CheckCircle2,
  ChevronRight,
  CircleHelp,
  ClipboardCheck,
  Clock3,
  FileQuestion,
  FileUp,
  ListChecks,
  ListFilter,
  MessageSquareText,
  MoreHorizontal,
  PenLine,
  Plus,
  Search,
  ToggleLeft,
  Trophy,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { Modal } from "@/components/ui/modal";
import { PageHeader } from "@/components/ui/page-header";
import { cn, formatDateShort } from "@/lib/utils";
import { useEffect } from "react";
import {
  createAssessment,
  listAssessments,
} from "@/lib/api/assessments";
import { listBackendCourses } from "@/lib/api/summaries";

type AssessmentCardProps = {
  assessment: {
    id: string;
    courseId: string;
    title: string;
    kind: string;
    status: string;
    durationMin?: number | null;
    maxAttempts?: number | null;
    questionCount: number;
    totalPoints: number;
    releasePolicy: string;
    dueLabel?: string;
  };
};

function AssessmentCard({ assessment }: AssessmentCardProps) {
  const { courses, notify } = useDemo();
  const course = courses.find((item) => item.id === assessment.courseId);
  const completed = ["graded", "submitted", "review"].includes(assessment.status);
  const scheduled = assessment.status === "scheduled";
  return (
    <article className="assessment-card">
      <div className={`assessment-card-icon assessment-card-${assessment.kind.toLowerCase()}`}><ClipboardCheck size={22} /></div>
      <div className="assessment-card-main"><div className="assessment-card-labels"><Badge tone={assessment.kind === "Exam" ? "purple" : assessment.kind === "Assignment" ? "blue" : "green"}>{assessment.kind}</Badge><span>{course?.code}</span></div><h2>{assessment.title}</h2><p>{course?.title}</p><div className="assessment-card-meta"><span><Clock3 size={14} />{assessment.durationMin ? `${assessment.durationMin} min` : "Untimed"}</span><span><FileQuestion size={14} />{assessment.questionCount || (assessment.kind === "Assignment" ? 1 : 10)} questions</span><span><Trophy size={14} />{assessment.totalPoints} points</span></div></div>
      <div className="assessment-card-side"><Badge tone={assessment.status === "graded" ? "green" : assessment.status === "not_started" ? "orange" : assessment.status === "scheduled" ? "neutral" : "blue"} dot>{statusLabels[assessment.status]}</Badge><strong className={!completed && assessment.dueLabel && assessment.dueLabel.includes("Today") ? "assessment-due-hot" : ""}>{assessment.dueLabel}</strong>{assessment.status === "graded" && <span className="assessment-score">Score: <b>{Math.round(assessment.totalPoints || 0)}%</b></span>}{scheduled ? <button className="button button-secondary button-sm" type="button" onClick={() => notify("Assessment scheduled", `This ${assessment.kind.toLowerCase()} opens on ${assessment.dueLabel}.`, "info")}>View details</button> : completed ? <Link href={assessment.status === "graded" ? "/grades" : `/assessments/${assessment.id}/take`} className="button button-secondary button-sm">{assessment.status === "graded" ? "View feedback" : "View submission"}<ChevronRight size={15} /></Link> : <Link href={`/assessments/${assessment.id}/take`} className="button button-primary button-sm">{assessment.status === "in_progress" ? "Resume" : "Start assessment"}<ArrowRight size={15} /></Link>}</div>
    </article>
  );
}

const statusLabels: Record<string, string> = {
  not_started: "Not started",
  in_progress: "In progress",
  submitted: "Submitted",
  graded: "Graded",
  scheduled: "Scheduled",
  review: "Awaiting review",
};

const questionTypes = [
  { type: "Multiple choice", icon: ListChecks, color: "green", description: "One correct answer", count: 18 },
  { type: "Multi-select", icon: ListFilter, color: "blue", description: "One or more answers", count: 9 },
  { type: "True or false", icon: ToggleLeft, color: "orange", description: "Binary choice", count: 12 },
  { type: "Short answer", icon: MessageSquareText, color: "purple", description: "Concise written response", count: 7 },
  { type: "Long answer", icon: PenLine, color: "green", description: "Essay with manual grading", count: 5 },
  { type: "Coding", icon: Braces, color: "blue", description: "Text-based code response", count: 4 },
  { type: "File upload", icon: FileUp, color: "orange", description: "Document or project file", count: 3 },
];

export default function AssessmentsPage() {
  const { role, courses, notify } = useDemo();
  const [coursesList, setCourses] = useState<{ id: string; title: string; code: string }[]>([]);
  const [assessments, setAssessments] = useState<any[]>([]);
  const [filter, setFilter] = useState("To do");
  const [query, setQuery] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [bankOpen, setBankOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [courseSelectId, setCourseId] = useState("");
  const [kind, setKind] = useState<"Quiz" | "Exam" | "Assignment">("Quiz");
  const [duration, setDuration] = useState(30);
  const [due, setDue] = useState("2026-12-18");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [courseData, assessmentData] = await Promise.all([
        listBackendCourses(),
        courseSelectId ? listAssessments(courseSelectId) : Promise.resolve([]),
      ]);
      setCourses(courseData.map((c: any) => ({ id: c.id, title: c.title, code: c.id })));
      setAssessments(assessmentData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load assessments.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [courseSelectId]);

  const visible = useMemo(() => assessments.filter((assessment: any) => {
    const matchesQuery = assessment.title.toLowerCase().includes(query.toLowerCase());
    if (role !== "student") return matchesQuery;
    if (filter === "To do") return matchesQuery && ["not_started", "in_progress", "scheduled"].includes(assessment.status);
    if (filter === "Completed") return matchesQuery && ["graded", "submitted", "review"].includes(assessment.status);
    return matchesQuery;
  }), [assessments, filter, query, role]);

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!title.trim() || !courseSelectId) return;
    const dueLabel = formatDateShort(`${due}T12:00:00`);
    createAssessment(courseSelectId, {
      title: title.trim(),
      kind,
      duration_min: duration,
      max_attempts: 1,
      release_policy: "manual",
    })
      .then(() => {
        setTitle("");
        setCreateOpen(false);
        loadData();
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to create assessment.");
      });
  }

  return (
    <div>
      <PageHeader eyebrow={role === "student" ? "Checks for understanding" : "Assessment studio"} title="Assessments" description={role === "student" ? "Plan your next attempt, resume saved work, and review feedback." : "Build thoughtful assessments, monitor attempts, and keep grading moving."} actions={role !== "student" && <div className="page-actions"><button className="button button-secondary" type="button" onClick={() => setBankOpen(true)}><CircleHelp size={17} />Question bank</button><button className="button button-primary" type="button" onClick={() => setCreateOpen(true)}><Plus size={18} />New assessment</button></div>} />
      {role === "student" ? <>
        <section className="assessment-summary-banner"><div><span className="assessment-summary-icon"><CheckCircle2 size={22} /></span><div><strong>You’re on top of things.</strong><p>2 assessments need your attention this week.</p></div></div><div><span>Completed this term</span><strong>18</strong></div><div><span>Average score</span><strong>88.4%</strong></div></section>
        <div className="list-toolbar"><div className="filter-tabs" role="tablist">{["To do", "Completed", "All"].map((item) => <button key={item} type="button" role="tab" aria-selected={filter === item} className={cn(filter === item && "active")} onClick={() => setFilter(item)}>{item}<span>{item === "To do" ? assessments.filter((a: any) => ["not_started", "in_progress", "scheduled"].includes(a.status)).length : item === "Completed" ? assessments.filter((a: any) => ["graded", "submitted", "review"].includes(a.status)).length : assessments.length}</span></button>)}</div><label className="inline-search"><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search assessments" /></label></div>
        <div className="assessment-list">{visible.map((assessment: any) => <AssessmentCard key={assessment.id} assessment={assessment} />)}{visible.length === 0 && <EmptyState icon={ClipboardCheck} title="Nothing here right now" description="Try another view or search for a different assessment." />}</div>
      </> : <>
        <section className="metric-grid assessment-faculty-metrics"><article className="metric-card"><span className="metric-icon metric-icon-green"><ClipboardCheck size={20} /></span><div><p>Active assessments</p><strong>{assessments.filter((a: any) => !["graded", "submitted"].includes(a.status)).length}</strong><span className="metric-note">Across {courses.length} courses</span></div></article><article className="metric-card"><span className="metric-icon metric-icon-orange"><Clock3 size={20} /></span><div><p>Awaiting review</p><strong>14</strong><span className="metric-note">Oldest: 2 days ago</span></div></article><article className="metric-card"><span className="metric-icon metric-icon-blue"><CircleHelp size={20} /></span><div><p>Question bank</p><strong>58</strong><span className="metric-note">7 question types</span></div></article></section>
        <div className="list-toolbar"><div className="filter-tabs"><button className="active" type="button">All assessments<span>{assessments.length}</span></button><button type="button" onClick={() => notify("Filtered to published assessments", "Use search to find a specific title.", "info")}>Published</button><button type="button" onClick={() => notify("Filtered to drafts", "Your newly created assessment appears at the top.", "info")}>Drafts</button></div><label className="inline-search"><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search assessments" /></label></div>
        <div className="data-table-wrap assessment-table-wrap"><table className="data-table assessment-table"><thead><tr><th>Assessment</th><th>Course</th><th>Availability</th><th>Attempts</th><th>Avg. score</th><th>Status</th><th><span className="sr-only">Actions</span></th></tr></thead><tbody>{visible.map((assessment: any, index: number) => { const course = courses.find((item: any) => item.id === assessment.courseId); return <tr key={assessment.id}><td><span className="assessment-table-title"><span className={`assignment-icon assignment-${assessment.kind.toLowerCase()}`}><ClipboardCheck size={17} /></span><span><strong>{assessment.title}</strong><small>{assessment.kind} · {assessment.durationMin ? `${assessment.durationMin} min` : "Untimed"}</small></span></span></td><td><strong>{course?.code}</strong><small>{course?.title}</small></td><td>{assessment.dueLabel}</td><td>{[64, 112, 48, 0][index % 4]}</td><td>{assessment.status === "scheduled" ? "—" : `${[82, 88, 86, 0][index % 4]}%`}</td><td><Badge tone={assessment.status === "scheduled" ? "neutral" : assessment.status === "graded" ? "green" : "orange"} dot>{assessment.status === "scheduled" ? "Draft" : assessment.status === "graded" ? "Closed" : "Active"}</Badge></td><td><button className="icon-button" type="button" aria-label={`Actions for ${assessment.title}`} onClick={() => notify("Assessment actions", "Edit, duplicate, preview, and close actions are available to course staff.", "info")}><MoreHorizontal size={18} /></button></td></tr>; })}</tbody></table></div>
      </>} 
      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Create an assessment" description="Set the essentials now, then attach approved questions from your bank." size="lg"><form className="form-stack" onSubmit={submit}><label className="field"><span>Assessment title</span><input autoFocus required value={title} onChange={(event) => setTitle(event.target.value)} placeholder="e.g. Module 3 knowledge check" /></label><div className="form-row"><label className="field field-grow"><span>Course</span><select value={courseSelectId} onChange={(event) => setCourseId(event.target.value)}>{courses.map((course: any) => <option value={course.id} key={course.id}>{course.code} · {course.title}</option>)}</select></label><label className="field field-code"><span>Type</span><select value={kind} onChange={(event) => setKind(event.target.value as "Quiz" | "Exam" | "Assignment")}><option>Quiz</option><option>Exam</option><option>Assignment</option></select></label></div><div className="form-row"><label className="field field-grow"><span>Available until</span><input type="date" value={due} onChange={(event) => setDue(event.target.value)} /></label><label className="field field-code"><span>Duration (min)</span><input type="number" min={0} max={300} value={duration} onChange={(event) => setDuration(Number(event.target.value))} /></label></div><div className="form-note"><span>Secure attempt engine</span><p>Deadlines, question snapshots, autosave versions, and auto-submission are handled by the assessment service.</p></div><div className="modal-actions"><button type="button" className="button button-ghost" onClick={() => setCreateOpen(false)}>Cancel</button><button type="submit" className="button button-primary">Create draft<ArrowRight size={16} /></button></div></form></Modal>
      <Modal open={bankOpen} onClose={() => setBankOpen(false)} title="Question type registry" description="A flexible bank for every kind of evidence. New types plug into the same registry." size="lg"><div className="question-type-grid">{questionTypes.map((item) => <button type="button" key={item.type} onClick={() => notify(`${item.type} selected`, `${item.count} approved questions are available in your demo bank.`, "info")}><span className={`metric-icon metric-icon-${item.color}`}><item.icon size={20} /></span><span><strong>{item.type}</strong><small>{item.description}</small></span><Badge>{item.count}</Badge></button>)}</div><div className="modal-actions"><button type="button" className="button button-secondary" onClick={() => notify("AI draft generation", "AI generation is an R1.1 capability and always creates drafts for faculty review.", "info")}>Generate with AI</button><button type="button" className="button button-primary" onClick={() => setBankOpen(false)}>Done<Check size={16} /></button></div></Modal>
    </div>
  );
}
