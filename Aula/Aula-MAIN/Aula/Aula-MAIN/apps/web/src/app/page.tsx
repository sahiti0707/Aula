"use client";

import Image from "next/image";
import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ChevronRight,
  CircleGauge,
  ClipboardCheck,
  Clock3,
  Flame,
  Play,
  Sparkles,
  TrendingUp,
  Trophy,
  Users,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { Avatar } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { CourseCard } from "@/components/ui/course-card";
import { PageHeader } from "@/components/ui/page-header";
import { ProgressBar, ProgressRing } from "@/components/ui/progress";
import { getAllLessons } from "@/lib/utils";
import { SchedulePanel, TeachingPulse, WeeklyActivity } from "@/features/dashboard/dashboard-widgets";

function StudentDashboard() {
  const { courses, assessments } = useDemo();
  const primaryCourse = courses.find((course) => course.id === "course-hci") ?? courses[0];
  const nextLesson = getAllLessons(primaryCourse).find((lesson) => lesson.id === primaryCourse.nextLessonId) ?? getAllLessons(primaryCourse)[0];
  const pending = assessments.filter((assessment) => ["not_started", "in_progress", "scheduled"].includes(assessment.status)).slice(0, 3);

  return (
    <div className="dashboard-page">
      <PageHeader
        eyebrow="Friday, 11 December"
        title="Good morning, Dev."
        description="You’re building great momentum. Let’s make today count."
        actions={<Link href="/courses" className="button button-secondary"><BookOpen size={17} />Browse courses</Link>}
      />

      <section className="metric-grid student-metrics" aria-label="Learning summary">
        <article className="metric-card"><span className="metric-icon metric-icon-green"><CircleGauge size={20} /></span><div><p>Weekly learning goal</p><strong>3h 48m <small>/ 6h</small></strong><ProgressBar value={63} /></div><Badge tone="green">63%</Badge></article>
        <article className="metric-card"><span className="metric-icon metric-icon-orange"><Flame size={20} /></span><div><p>Current streak</p><strong>12 days</strong><span className="metric-note">Personal best: 21 days</span></div><span className="metric-spark">↗</span></article>
        <article className="metric-card"><span className="metric-icon metric-icon-blue"><Trophy size={20} /></span><div><p>Average grade</p><strong>88.4%</strong><span className="metric-note positive"><TrendingUp size={13} />4.2% from last month</span></div><span className="metric-grade">A</span></article>
      </section>

      <div className="dashboard-main-grid">
        <div className="dashboard-primary-column">
          <section className="continue-card">
            <div className="continue-copy">
              <p className="continue-eyebrow"><span />Continue where you left off</p>
              <h2>{primaryCourse.title}</h2>
              <p className="continue-module">Module 2 · Researching people & context</p>
              <div className="continue-next"><span className="continue-play-small"><Play size={15} fill="currentColor" /></span><div><small>{nextLesson.duration} min</small><strong>{nextLesson.title}</strong></div></div>
              <div className="continue-actions"><Link href={`/courses/${primaryCourse.id}/learn/${nextLesson.id}`} className="button button-lime">Resume lesson<ArrowRight size={17} /></Link><span>{primaryCourse.progress}% complete</span></div>
            </div>
            <div className="continue-visual" aria-hidden="true">
              <div className="continue-orbit orbit-one" /><div className="continue-orbit orbit-two" />
              <div className="continue-image"><Image src={primaryCourse.cover} alt="" fill sizes="320px" loading="eager" fetchPriority="high" /></div>
              <div className="continue-progress-card"><ProgressRing value={primaryCourse.progress} size={58} stroke={5} /><span><strong>Nice progress!</strong><small>4 lessons left</small></span></div>
            </div>
          </section>

          <section className="dashboard-section">
            <div className="section-heading"><div><h2>Your courses</h2><p>Pick up something new or keep going.</p></div><Link href="/courses">View all<ArrowRight size={15} /></Link></div>
            <div className="course-grid dashboard-course-grid">{courses.slice(0, 3).map((course) => <CourseCard key={course.id} course={course} compact />)}</div>
          </section>
          <WeeklyActivity />
        </div>

        <aside className="dashboard-side-column">
          <SchedulePanel />
          <section className="panel assignments-panel">
            <div className="panel-heading"><div><p className="eyebrow">Stay on track</p><h2>Assessments</h2></div><span className="count-bubble">{pending.length}</span></div>
            <div className="assignment-list">
              {pending.map((assessment) => {
                const course = courses.find((item) => item.id === assessment.courseId);
                return <Link href={assessment.status === "scheduled" ? "/assessments" : `/assessments/${assessment.id}/take`} key={assessment.id} className="assignment-item"><span className={`assignment-icon assignment-${assessment.kind.toLowerCase()}`}><ClipboardCheck size={18} /></span><span><strong>{assessment.title}</strong><small>{course?.code} · {assessment.kind}</small><span className={assessment.dueLabel.includes("Today") ? "due-hot" : "assignment-due"}><Clock3 size={12} />{assessment.dueLabel}</span></span><ChevronRight size={16} /></Link>;
              })}
            </div>
            <Link href="/assessments" className="panel-footer-link">View all assessments<ArrowRight size={15} /></Link>
          </section>
          <section className="focus-tip"><span className="focus-tip-icon"><Sparkles size={19} /></span><div><strong>A little progress adds up.</strong><p>You learn most consistently on Thursdays. Block 30 minutes today to keep your streak alive.</p></div></section>
        </aside>
      </div>
    </div>
  );
}

function FacultyDashboard({ admin = false }: { admin?: boolean }) {
  const { courses, grades, members, assessments } = useDemo();
  const reviewQueue = grades.filter((grade) => grade.status === "Needs review" || grade.status === "Submitted").slice(0, 4);
  const name = admin ? "Leena" : "Dr. Kapoor";

  return (
    <div className="dashboard-page">
      <PageHeader
        eyebrow="Friday, 11 December"
        title={`Good morning, ${name}.`}
        description={admin ? "Here’s the pulse of Northstar Academy today." : "Your learners are making progress. Here’s what needs your attention."}
        actions={<Link href={admin ? "/people" : "/courses"} className="button button-primary">{admin ? <Users size={17} /> : <BookOpen size={17} />}{admin ? "Manage people" : "Manage courses"}<ArrowRight size={16} /></Link>}
      />
      <section className="metric-grid faculty-metrics" aria-label="Workspace summary">
        <article className="metric-card"><span className="metric-icon metric-icon-green"><Users size={20} /></span><div><p>Active learners</p><strong>278</strong><span className="metric-note positive"><TrendingUp size={13} />12% this month</span></div><span className="mini-bars"><i /><i /><i /><i /><i /></span></article>
        <article className="metric-card"><span className="metric-icon metric-icon-blue"><CheckCircle2 size={20} /></span><div><p>Avg. completion</p><strong>74%</strong><ProgressBar value={74} tone="blue" /></div><Badge tone="blue">+6%</Badge></article>
        <article className="metric-card"><span className="metric-icon metric-icon-orange"><ClipboardCheck size={20} /></span><div><p>Awaiting review</p><strong>14</strong><span className="metric-note">Across 3 assessments</span></div><Link href="/grades" className="metric-action">Review<ArrowRight size={14} /></Link></article>
        <article className="metric-card"><span className="metric-icon metric-icon-purple"><Trophy size={20} /></span><div><p>Average score</p><strong>84.2%</strong><span className="metric-note positive"><TrendingUp size={13} />2.8% this term</span></div><span className="metric-grade">B+</span></article>
      </section>

      <div className="faculty-dashboard-grid">
        <TeachingPulse />
        <SchedulePanel limit={3} />
      </div>

      <div className="faculty-dashboard-grid faculty-bottom-grid">
        <section className="panel review-panel">
          <div className="panel-heading"><div><p className="eyebrow">Grading queue</p><h2>Ready for review</h2></div><Link href="/grades" className="text-link">Open gradebook<ArrowRight size={15} /></Link></div>
          <div className="review-table-wrap"><table className="review-table"><thead><tr><th>Learner</th><th>Assessment</th><th>Submitted</th><th>Status</th><th><span className="sr-only">Action</span></th></tr></thead><tbody>
            {reviewQueue.map((grade) => {
              const member = members.find((item) => item.id === grade.studentId);
              const assessment = assessments.find((item) => item.id === grade.assessmentId);
              if (!member || !assessment) return null;
              return <tr key={grade.id}><td><span className="table-person"><Avatar name={member.name} size="sm" color={member.color} /><span><strong>{member.name}</strong><small>{member.email}</small></span></span></td><td><strong>{assessment.title}</strong><small>{courses.find((course) => course.id === assessment.courseId)?.code}</small></td><td>{grade.submittedAt}</td><td><Badge tone={grade.status === "Needs review" ? "orange" : "blue"} dot>{grade.status}</Badge></td><td><Link href="/grades" className="table-action">Grade<ChevronRight size={14} /></Link></td></tr>;
            })}
          </tbody></table></div>
        </section>
        <section className="panel course-health-panel">
          <div className="panel-heading"><div><p className="eyebrow">This semester</p><h2>Course health</h2></div><Link href="/analytics" className="icon-link"><ArrowRight size={17} /></Link></div>
          <div className="course-health-list">{courses.slice(0, 3).map((course, index) => <Link href={`/courses/${course.id}`} key={course.id}><span className="course-health-color" style={{ background: course.accent }}>{course.code.slice(0, 3)}</span><span><strong>{course.title}</strong><small>{course.students} learners</small></span><div><strong>{[82, 68, 74][index]}%</strong><ProgressBar value={[82, 68, 74][index]} /></div></Link>)}</div>
        </section>
      </div>

      <section className="dashboard-section faculty-courses-section"><div className="section-heading"><div><h2>Your courses</h2><p>Recently updated teaching spaces.</p></div><Link href="/courses">View all<ArrowRight size={15} /></Link></div><div className="course-grid dashboard-course-grid">{courses.slice(0, 3).map((course) => <CourseCard key={course.id} course={course} compact />)}</div></section>
    </div>
  );
}

export default function DashboardPage() {
  const { role } = useDemo();
  return role === "student" ? <StudentDashboard /> : <FacultyDashboard admin={role === "admin"} />;
}
