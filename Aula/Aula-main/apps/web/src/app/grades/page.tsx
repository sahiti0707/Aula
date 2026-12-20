"use client";

import { type FormEvent, useState } from "react";
import {
  ArrowDownToLine,
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  ClipboardCheck,
  Clock3,
  Download,
  FileText,
  MessageSquareText,
  Search,
  Send,
  Sparkles,
  TrendingUp,
  Trophy,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { Avatar } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Modal } from "@/components/ui/modal";
import { PageHeader } from "@/components/ui/page-header";
import { downloadFile, WORKSPACE_ID } from "@/lib/api/client";
import { listBackendCourses } from "@/lib/api/summaries";
import { ProgressBar } from "@/components/ui/progress";
import type { GradeRecord } from "@/lib/types";
import { cn } from "@/lib/utils";

function StudentGrades() {
  const { courses, assessments } = useDemo();
  const [expanded, setExpanded] = useState<string | null>(null);
  return <div>
    <PageHeader eyebrow="Your academic record" title="My grades" description="See your results, understand your feedback, and know what to focus on next." actions={<button className="button button-secondary" type="button" onClick={() => window.print()}><Download size={16} />Download report</button>} />
    <section className="grade-overview-banner"><div className="grade-overview-main"><span className="grade-trophy"><Trophy size={28} /></span><div><p>Overall average</p><strong>88.4<span>%</span></strong><Badge tone="lime"><TrendingUp size={13} />4.2% this month</Badge></div></div><div className="grade-overview-stats"><div><strong>18</strong><span>Assessments graded</span></div><div><strong>42</strong><span>Credits earned</span></div><div><strong>4</strong><span>Active courses</span></div></div><div className="grade-overview-message"><Sparkles size={20} /><p><strong>You’re doing excellent work.</strong>Your strongest results are in research and applied analysis.</p></div></section>
    <section className="dashboard-section"><div className="section-heading"><div><h2>Course performance</h2><p>Current standing across your active courses.</p></div></div><div className="grade-course-grid">{courses.slice(0, 3).map((course, index) => { const scores = [92, 88, 81]; const weights = [40, 35, 25]; return <article className="grade-course-card" key={course.id}><div className="grade-course-head"><span className="course-health-color" style={{ background: course.accent }}>{course.code.slice(0, 3)}</span><div><strong>{course.title}</strong><span>{course.code}</span></div><span className="grade-letter">{scores[index] >= 90 ? "A" : scores[index] >= 85 ? "A−" : "B+"}</span></div><div className="grade-course-score"><strong>{scores[index]}%</strong><span>Current grade</span></div><ProgressBar value={scores[index]} /><div className="grade-course-footer"><span>{weights[index]}% of coursework graded</span><button type="button" onClick={() => setExpanded(expanded === course.id ? null : course.id)}>Details<ChevronDown size={14} /></button></div>{expanded === course.id && <div className="grade-course-breakdown"><div><span>Assessments</span><strong>{scores[index] - 3}%</strong></div><div><span>Assignments</span><strong>{scores[index] + 4}%</strong></div><div><span>Participation</span><strong>{scores[index] + 1}%</strong></div></div>}</article>; })}</div></section>
    <section className="panel grade-history-panel"><div className="panel-heading"><div><p className="eyebrow">Assessment history</p><h2>Results & feedback</h2></div><select aria-label="Filter grade history"><option>All courses</option>{courses.map((course) => <option key={course.id}>{course.code}</option>)}</select></div><div className="grade-history-list">{assessments.filter((assessment) => ["graded", "submitted", "review"].includes(assessment.status)).map((assessment) => { const course = courses.find((item) => item.id === assessment.courseId); const isExpanded = expanded === assessment.id; return <article className="grade-history-item" key={assessment.id}><button type="button" className="grade-history-row" onClick={() => setExpanded(isExpanded ? null : assessment.id)}><span className={`assignment-icon assignment-${assessment.kind.toLowerCase()}`}><ClipboardCheck size={18} /></span><span className="grade-history-title"><strong>{assessment.title}</strong><small>{course?.code} · {assessment.kind}</small></span><span className="grade-history-date">{assessment.dueLabel}</span><Badge tone={assessment.status === "graded" ? "green" : "blue"}>{assessment.status === "graded" ? "Released" : "Under review"}</Badge><span className="grade-history-score">{assessment.status === "graded" ? <><strong>{assessment.score ?? 86}%</strong><small>{assessment.totalPoints} points</small></> : <strong>—</strong>}</span><ChevronDown size={17} className={cn(isExpanded && "rotate-180")} /></button>{isExpanded && <div className="grade-feedback"><span><MessageSquareText size={18} /></span><div><strong>Faculty feedback</strong><p>{assessment.status === "graded" ? "Strong work. Your analysis is clear and grounded in specific examples. For the next attempt, make your reasoning even more explicit when comparing alternatives." : "Your submission has been received. Faculty feedback and your final score will appear here once results are released."}</p><small>{assessment.status === "graded" ? `${course?.instructor} · Dec 10, 2026` : "Usually reviewed within 3 working days"}</small></div></div>}</article>; })}</div></section>
  </div>;
}

function FacultyGrades() {
  const { courses, assessments, members, grades, gradeSubmission, releaseGrades, notify } = useDemo();
  const [courseId, setCourseId] = useState("course-hci");
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<GradeRecord | null>(null);
  const [score, setScore] = useState("");
  const [feedback, setFeedback] = useState("");
  const students = members.filter((member) => member.role === "Student" && member.name.toLowerCase().includes(query.toLowerCase()));
  const visibleAssessments = assessments.filter((assessment) => assessment.courseId === courseId && assessment.questions.length >= 0).slice(0, 3);
  const selectedMember = members.find((member) => member.id === selected?.studentId);
  const selectedAssessment = assessments.find((assessment) => assessment.id === selected?.assessmentId);

  function openGrade(grade: GradeRecord) {
    if (grade.status === "Not submitted") { notify("No submission yet", "This learner can still submit before the deadline.", "info"); return; }
    setSelected(grade); setScore(grade.score?.toString() ?? ""); setFeedback(grade.feedback ?? "");
  }

  function saveGrade(event: FormEvent) {
    event.preventDefault();
    if (!selected || score === "") return;
    gradeSubmission(selected.id, Math.min(100, Math.max(0, Number(score))), feedback.trim());
    setSelected(null);
  }

  async function exportCsv() {
    // Prefer the persisted server gradebook; fall back to local demo data.
    try {
      const backendCourses = await listBackendCourses();
      if (backendCourses.length === 0) throw new Error("No server courses");
      for (const course of backendCourses) {
        await downloadFile(
          `/api/v1/workspaces/${WORKSPACE_ID}/courses/${course.id}/gradebook/export`,
          `gradebook-${course.slug || course.id}.csv`,
        );
      }
      notify("Gradebook exported", "Server gradebook CSV downloaded.");
      return;
    } catch {
      const rows = [["Learner", "Email", ...visibleAssessments.map((assessment) => assessment.title)], ...students.map((student) => [student.name, student.email, ...visibleAssessments.map((assessment) => grades.find((grade) => grade.studentId === student.id && grade.assessmentId === assessment.id)?.score?.toString() ?? "—")])];
      const blob = new Blob([rows.map((row) => row.map((cell) => `"${cell.replaceAll('"', '""')}"`).join(",")).join("\n")], { type: "text/csv" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a"); anchor.href = url; anchor.download = `${courses.find((course) => course.id === courseId)?.code.replace(" ", "-")}-gradebook.csv`; anchor.click(); URL.revokeObjectURL(url);
      notify("Gradebook exported", "Your CSV download is ready (local demo data).");
    }
  }

  return <div>
    <PageHeader eyebrow="Assessment & feedback" title="Gradebook" description="Review submissions, give useful feedback, and release results with confidence." actions={<><button className="button button-secondary" type="button" onClick={exportCsv}><ArrowDownToLine size={17} />Export CSV</button><button className="button button-primary" type="button" onClick={() => releaseGrades("assessment-hci")}><Send size={16} />Release results</button></>} />
    <section className="metric-grid gradebook-metrics"><article className="metric-card"><span className="metric-icon metric-icon-green"><Trophy size={20} /></span><div><p>Class average</p><strong>84.2%</strong><span className="metric-note positive"><TrendingUp size={13} />2.8% this term</span></div></article><article className="metric-card"><span className="metric-icon metric-icon-orange"><Clock3 size={20} /></span><div><p>Needs review</p><strong>14</strong><span className="metric-note">From 3 assessments</span></div></article><article className="metric-card"><span className="metric-icon metric-icon-blue"><CheckCircle2 size={20} /></span><div><p>Grading completion</p><strong>76%</strong><ProgressBar value={76} tone="blue" /></div></article></section>
    <div className="gradebook-toolbar"><div><label className="field"><span>Course</span><select value={courseId} onChange={(event) => setCourseId(event.target.value)}>{courses.map((course) => <option key={course.id} value={course.id}>{course.code} · {course.title}</option>)}</select></label><label className="inline-search"><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Find a learner" /></label></div><div><span className="gradebook-legend"><i className="grade-cell-graded" />Graded</span><span className="gradebook-legend"><i className="grade-cell-review" />Needs review</span><span className="gradebook-legend"><i className="grade-cell-empty" />No submission</span></div></div>
    <section className="gradebook-table-wrap"><table className="gradebook-table"><thead><tr><th>Learner</th>{visibleAssessments.map((assessment) => <th key={assessment.id}><span>{assessment.title}</span><small>{assessment.totalPoints} points · {assessment.kind}</small></th>)}<th>Average</th><th>Progress</th></tr></thead><tbody>{students.map((student, studentIndex) => { const studentGrades = visibleAssessments.map((assessment) => grades.find((grade) => grade.studentId === student.id && grade.assessmentId === assessment.id)); const numericScores = studentGrades.filter((grade) => grade?.score != null); const average = numericScores.length ? Math.round(numericScores.reduce((sum, grade) => sum + (grade?.score ?? 0), 0) / numericScores.length) : null; return <tr key={student.id}><td><span className="table-person"><Avatar name={student.name} size="sm" color={student.color} /><span><strong>{student.name}</strong><small>{student.email}</small></span></span></td>{visibleAssessments.map((assessment, index) => { const grade = studentGrades[index]; return <td key={assessment.id}>{grade ? <button type="button" className={cn("gradebook-cell", grade.status === "Graded" && "graded", (grade.status === "Needs review" || grade.status === "Submitted") && "review", grade.status === "Not submitted" && "empty")} onClick={() => openGrade(grade)}><strong>{grade.score != null ? `${grade.score}%` : grade.status === "Not submitted" ? "—" : "Review"}</strong><small>{grade.status}</small></button> : <span className="gradebook-na">N/A</span>}</td>; })}<td><strong className="gradebook-average">{average ? `${average}%` : "—"}</strong></td><td><div className="gradebook-progress"><ProgressBar value={[82, 68, 54, 76, 43][studentIndex % 5]} /><span>{[82, 68, 54, 76, 43][studentIndex % 5]}%</span></div></td></tr>; })}</tbody></table>{students.length === 0 && <div className="table-empty">No learners match “{query}”.</div>}</section>
    <div className="gradebook-bottom-note"><CircleHelp size={17} /><p>Scores remain hidden from learners until you select <strong>Release results</strong>. Every grade change is recorded in the workspace audit log.</p></div>
    <Modal open={Boolean(selected)} onClose={() => setSelected(null)} title="Review submission" description={selectedMember && selectedAssessment ? `${selectedMember.name} · ${selectedAssessment.title}` : undefined} size="lg">{selected && <form className="form-stack" onSubmit={saveGrade}><div className="submission-preview"><div className="submission-preview-head"><FileText size={18} /><strong>Written response</strong><Badge tone="blue">Autosaved</Badge></div><p>“I would begin by observing where people hesitate and what they expect the permission screen to explain. The design principle would be: ask for access only after the person understands the value they will receive. I would test a just-in-time explanation with five first-time users and compare completion and confidence…”</p><button type="button" className="text-link" onClick={() => notify("Original response opened", "This is the immutable answer snapshot submitted by the learner.", "info")}>Open full response<ArrowRight size={14} /></button></div><div className="form-row"><label className="field field-score"><span>Score (percentage)</span><div className="score-input"><input autoFocus required type="number" min={0} max={100} value={score} onChange={(event) => setScore(event.target.value)} placeholder="0–100" /><span>%</span></div></label><div className="rubric-preview"><span>Suggested rubric</span><p>Insight 40% · Evidence 30% · Experiment 30%</p></div></div><label className="field"><span>Feedback for learner</span><textarea rows={4} value={feedback} onChange={(event) => setFeedback(event.target.value)} placeholder="Highlight what worked and give one clear next step…" /></label><div className="modal-actions"><button type="button" className="button button-ghost" onClick={() => setSelected(null)}>Cancel</button><button className="button button-primary" type="submit" disabled={score === ""}><CheckCircle2 size={16} />Save grade</button></div></form>}</Modal>
  </div>;
}

export default function GradesPage() {
  const { role } = useDemo();
  return role === "student" ? <StudentGrades /> : <FacultyGrades />;
}
