"use client";

import Image from "next/image";
import Link from "next/link";
import { useParams } from "next/navigation";
import { type FormEvent, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  CalendarDays,
  Check,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Clock3,
  Download,
  File,
  FileText,
  Folder,
  Link2,
  Lock,
  MessageSquare,
  MoreHorizontal,
  Play,
  PlayCircle,
  Plus,
  Radio,
  Users,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { Avatar } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { Modal } from "@/components/ui/modal";
import { ProgressBar } from "@/components/ui/progress";
import { schedule } from "@/lib/demo-data";
import type { LessonType } from "@/lib/types";
import { cn, formatMinutes, getAllLessons, getLessonCount } from "@/lib/utils";

const lessonIcons = { video: PlayCircle, reading: FileText, file: File, material: Folder, quiz: CircleHelp, link: Link2 };

function Curriculum({ courseId }: { courseId: string }) {
  const { courses, role, addModule, addLesson, notify } = useDemo();
  const course = courses.find((item) => item.id === courseId)!;
  const [expanded, setExpanded] = useState<string[]>(course.modules.map((module) => module.id));
  const [moduleOpen, setModuleOpen] = useState(false);
  const [lessonOpen, setLessonOpen] = useState(false);
  const [moduleTitle, setModuleTitle] = useState("");
  const [selectedModule, setSelectedModule] = useState(course.modules[0]?.id ?? "");
  const [lessonTitle, setLessonTitle] = useState("");
  const [lessonType, setLessonType] = useState<LessonType>("video");
  const [duration, setDuration] = useState(15);

  function submitModule(event: FormEvent) {
    event.preventDefault();
    if (!moduleTitle.trim()) return;
    addModule(courseId, moduleTitle.trim());
    setModuleTitle(""); setModuleOpen(false);
  }

  function submitLesson(event: FormEvent) {
    event.preventDefault();
    if (!lessonTitle.trim() || !selectedModule) return;
    addLesson(courseId, selectedModule, { title: lessonTitle.trim(), type: lessonType, duration });
    setLessonTitle(""); setLessonOpen(false);
  }

  return (
    <section className="curriculum-section">
      <div className="section-heading"><div><h2>{role === "student" ? "Course curriculum" : "Modules & lessons"}</h2><p>{getLessonCount(course)} lessons · {formatMinutes(getAllLessons(course).reduce((sum, lesson) => sum + lesson.duration, 0))} total</p></div>{role !== "student" && <div className="section-actions"><button className="button button-secondary button-sm" type="button" onClick={() => setModuleOpen(true)}><Plus size={15} />Module</button><button className="button button-primary button-sm" type="button" onClick={() => setLessonOpen(true)} disabled={course.modules.length === 0}><Plus size={15} />Lesson</button></div>}</div>
      <div className="module-list">
        {course.modules.map((module, moduleIndex) => {
          const isExpanded = expanded.includes(module.id);
          const completed = module.lessons.filter((lesson) => lesson.completed).length;
          return <article className="module-card" key={module.id}>
            <button className="module-header" type="button" onClick={() => setExpanded((current) => isExpanded ? current.filter((id) => id !== module.id) : [...current, module.id])} aria-expanded={isExpanded}>
              <span className="module-number">{String(moduleIndex + 1).padStart(2, "0")}</span><span className="module-heading-copy"><strong>{module.title}</strong><small>{module.lessons.length} lessons{role === "student" && ` · ${completed} completed`}</small></span>{role === "student" && completed === module.lessons.length && module.lessons.length > 0 ? <CheckCircle2 className="module-complete" size={19} /> : <span className="module-duration">{formatMinutes(module.lessons.reduce((sum, lesson) => sum + lesson.duration, 0))}</span>}<ChevronDown size={18} className={cn("module-chevron", isExpanded && "open")} />
            </button>
            {isExpanded && <div className="lesson-list">{module.lessons.map((lesson) => {
              const Icon = lessonIcons[lesson.type];
              const content = <><span className={cn("lesson-type-icon", lesson.completed && "completed")}>{lesson.completed && role === "student" ? <Check size={16} /> : <Icon size={17} />}</span><span className="lesson-row-copy"><strong>{lesson.title}</strong><small>{lesson.type === "reading" ? "Reading" : lesson.type === "quiz" ? "Knowledge check" : lesson.type === "file" ? "Resource" : "Video"} · {lesson.duration} min</small></span>{role === "student" && !lesson.completed && lesson.id === course.nextLessonId && <Badge tone="lime">Up next</Badge>}{role !== "student" && <span className="lesson-status-text">{lesson.completed ? "Published" : "Published"}</span>}{role === "student" ? <Play size={15} className="lesson-row-arrow" /> : <MoreHorizontal size={18} />}</>;
              return role === "student" ? <Link key={lesson.id} href={`/courses/${course.id}/learn/${lesson.id}`} className={cn("lesson-row", lesson.id === course.nextLessonId && "next")}>{content}</Link> : <button key={lesson.id} type="button" className="lesson-row" onClick={() => notify("Lesson editor", "The lesson structure is saved. Rich content editing connects to TipTap in the full authoring flow.", "info")}>{content}</button>;
            })}{module.lessons.length === 0 && <div className="module-empty">No lessons yet. Add the first lesson to start building this module.</div>}</div>}
          </article>;
        })}
        {course.modules.length === 0 && <EmptyState icon={BookOpen} title="Start your curriculum" description="Add a module, then fill it with video, reading, file, and assessment lessons." />}
      </div>
      <Modal open={moduleOpen} onClose={() => setModuleOpen(false)} title="Add a module" description="Modules help learners move through related lessons in a clear sequence." size="sm"><form className="form-stack" onSubmit={submitModule}><label className="field"><span>Module title</span><input autoFocus required value={moduleTitle} onChange={(event) => setModuleTitle(event.target.value)} placeholder="e.g. Understanding your users" /></label><div className="modal-actions"><button type="button" className="button button-ghost" onClick={() => setModuleOpen(false)}>Cancel</button><button type="submit" className="button button-primary">Add module</button></div></form></Modal>
      <Modal open={lessonOpen} onClose={() => setLessonOpen(false)} title="Add a lesson" description="Choose a format and give learners a clear next step." size="sm"><form className="form-stack" onSubmit={submitLesson}><label className="field"><span>Module</span><select value={selectedModule} onChange={(event) => setSelectedModule(event.target.value)}>{course.modules.map((module) => <option value={module.id} key={module.id}>{module.title}</option>)}</select></label><label className="field"><span>Lesson title</span><input autoFocus required value={lessonTitle} onChange={(event) => setLessonTitle(event.target.value)} placeholder="e.g. How to run a useful interview" /></label><div className="form-row"><label className="field field-grow"><span>Format</span><select value={lessonType} onChange={(event) => setLessonType(event.target.value as LessonType)}><option value="video">Video</option><option value="reading">Reading</option><option value="file">File resource</option><option value="material">Material</option><option value="link">External link</option><option value="quiz">Assessment</option></select></label><label className="field field-code"><span>Minutes</span><input type="number" min={1} max={300} value={duration} onChange={(event) => setDuration(Number(event.target.value))} /></label></div><div className="modal-actions"><button type="button" className="button button-ghost" onClick={() => setLessonOpen(false)}>Cancel</button><button type="submit" className="button button-primary">Add lesson</button></div></form></Modal>
    </section>
  );
}

export default function CourseDetailPage() {
  const params = useParams();
  const courseId = params.courseId as string;
  const { courses, role, members, publishCourse, notify } = useDemo();
  const [tab, setTab] = useState(role === "student" ? "Overview" : "Curriculum");
  const course = courses.find((item) => item.id === courseId);
  if (!course) return <EmptyState icon={BookOpen} title="Course not found" description="This course may have moved, or you may not have access in this workspace." action={<Link href="/courses" className="button button-primary">Back to courses</Link>} />;

  const lessons = getAllLessons(course);
  const nextLesson = lessons.find((lesson) => lesson.id === course.nextLessonId) ?? lessons[0];
  const nextSession = schedule.find((event) => event.courseId === course.id && event.meetingUrl);
  const tabs = role === "student" ? ["Overview", "Curriculum", "Resources", "Discussion"] : ["Curriculum", "Learners", "Overview", "Settings"];

  return (
    <div className="course-detail-page">
      <div className="course-detail-back"><Link href="/courses"><ArrowLeft size={16} />{role === "student" ? "My courses" : "All courses"}</Link><span>/</span><span>{course.code}</span></div>
      <section className="course-detail-hero" style={{ backgroundColor: course.color }}>
        <div className="course-detail-hero-copy">
          <div className="course-detail-labels"><Badge tone="green">{course.category}</Badge><span>{course.code}</span>{course.status === "draft" && <Badge tone="orange">Draft</Badge>}</div>
          <h1>{course.title}</h1><p>{course.description}</p>
          <div className="course-instructor-row"><Avatar name={course.instructor} src={course.instructorAvatar} /><div><strong>{course.instructor}</strong><span>{course.instructorRole}</span></div></div>
          <div className="course-hero-actions">{role === "student" ? nextLesson && <Link href={`/courses/${course.id}/learn/${nextLesson.id}`} className="button button-primary"><Play size={16} fill="currentColor" />{course.progress ? "Continue learning" : "Start course"}<ArrowRight size={16} /></Link> : <><button className="button button-primary" type="button" onClick={() => publishCourse(course.id)} disabled={course.status === "published" || lessons.length === 0}><Radio size={16} />{course.status === "published" ? "Published" : "Publish course"}</button><button className="button button-secondary" type="button" onClick={() => setTab("Curriculum")}>Edit curriculum<ArrowRight size={16} /></button></>}<span className="course-hero-updated">Updated {course.updatedAt.toLowerCase()}</span></div>
        </div>
        <div className="course-detail-cover"><Image src={course.cover} alt="" fill sizes="(max-width: 900px) 100vw, 420px" /><span className="course-cover-pattern" /></div>
        <div className="course-detail-stats"><span><BookOpen size={17} /><strong>{lessons.length}</strong> lessons</span><span><Clock3 size={17} /><strong>{formatMinutes(lessons.reduce((sum, lesson) => sum + lesson.duration, 0))}</strong> content</span><span><Users size={17} /><strong>{course.students}</strong> learners</span>{role === "student" && <div className="course-hero-progress"><span><strong>{course.progress}%</strong> complete</span><ProgressBar value={course.progress} /></div>}</div>
      </section>

      <div className="course-detail-tabs" role="tablist">{tabs.map((item) => <button key={item} type="button" role="tab" aria-selected={tab === item} className={cn(tab === item && "active")} onClick={() => setTab(item)}>{item}{item === "Discussion" && <span>6</span>}{item === "Learners" && <span>{course.students}</span>}</button>)}</div>

      {tab === "Curriculum" && <Curriculum courseId={course.id} />}
      {tab === "Overview" && <div className="course-overview-grid"><div className="course-overview-main"><section className="content-section"><h2>About this course</h2><p>{course.description} Through short lessons, guided practice, and thoughtful feedback, you’ll build skills you can use well beyond the classroom.</p><p>The course combines core concepts with realistic examples. Move at your own pace, join the live sessions for discussion, and use each knowledge check to decide what to revisit.</p></section><section className="content-section"><h2>What you’ll learn</h2><div className="outcomes-grid">{["Build confidence with the core concepts and vocabulary", "Apply each idea to realistic, practical problems", "Evaluate your work using clear criteria and evidence", "Communicate your process and decisions effectively"].map((outcome) => <div key={outcome}><CheckCircle2 size={19} /><span>{outcome}</span></div>)}</div></section><Curriculum courseId={course.id} /></div><aside className="course-overview-side">{nextSession && <section className="panel next-live-card"><span className="live-label"><span />NEXT LIVE SESSION</span><h3>{nextSession.title}</h3><p><CalendarDays size={15} />{nextSession.dateLabel}, {nextSession.time}</p><p><Clock3 size={15} />{nextSession.time}–{nextSession.endTime}</p><button className="button button-secondary button-full" type="button" onClick={() => notify("Session reminder set", "We’ll remind you 15 minutes before the class begins.")}><CalendarDays size={16} />Add a reminder</button></section>}<section className="panel instructor-card"><p className="eyebrow">Your instructor</p><Avatar name={course.instructor} src={course.instructorAvatar} size="xl" /><h3>{course.instructor}</h3><p>Educator, researcher, and practitioner focused on making complex ideas approachable and useful.</p><button type="button" className="text-link" onClick={() => notify("Message started", "Your course message thread is ready in the full communications release.", "info")}><MessageSquare size={15} />Ask a question</button></section></aside></div>}
      {tab === "Resources" && <section className="resource-section"><div className="section-heading"><div><h2>Course resources</h2><p>Templates, readings, and references to support your learning.</p></div></div><div className="resource-grid">{["Course handbook & assessment guide", "Research synthesis worksheet", "Accessibility checklist", "Recommended reading list"].map((resource, index) => <button type="button" key={resource} onClick={() => notify("Download prepared", `${resource} is available as a demo resource.`)}><span className="resource-icon"><FileText size={22} /></span><span><strong>{resource}</strong><small>PDF · {1 + index * 2}.{index + 2} MB</small></span><Download size={18} /></button>)}</div></section>}
      {tab === "Discussion" && <section className="discussion-section"><div className="discussion-composer"><Avatar name="Dev Malhotra" /><button type="button" onClick={() => notify("Discussion composer", "Course discussions are moderated and visible only to enrolled learners.", "info")}>Ask a question or share an idea with your class…</button></div>{[{ name: "Sara Thomas", text: "How many observations should we cluster before writing our first design principle?", time: "2h ago" }, { name: "Neil Fernandes", text: "The journey map example really helped. Is there a version we can duplicate for the assignment?", time: "Yesterday" }].map((post) => <article className="discussion-post" key={post.name}><Avatar name={post.name} /><div><strong>{post.name}<small>{post.time}</small></strong><p>{post.text}</p><button type="button" onClick={() => notify("Reply opened", "Discussion replies are enabled in this demo workspace.", "info")}><MessageSquare size={14} />Reply</button></div></article>)}</section>}
      {tab === "Learners" && <section className="course-learners"><div className="section-heading"><div><h2>Enrolled learners</h2><p>{course.students} learners have access to this course.</p></div><button className="button button-primary button-sm" type="button" onClick={() => notify("Enrollment opened", "Select workspace members or import a group to enroll them.", "info")}><Plus size={15} />Enroll learners</button></div><div className="data-table-wrap"><table className="data-table"><thead><tr><th>Learner</th><th>Progress</th><th>Lessons</th><th>Last active</th></tr></thead><tbody>{members.filter((member) => member.role === "Student").map((member, index) => { const progress = [82, 68, 54, 76, 43][index % 5]; return <tr key={member.id}><td><span className="table-person"><Avatar name={member.name} size="sm" color={member.color} /><span><strong>{member.name}</strong><small>{member.email}</small></span></span></td><td><div className="table-progress"><ProgressBar value={progress} /><strong>{progress}%</strong></div></td><td>{Math.round(lessons.length * progress / 100)} / {lessons.length}</td><td>{member.lastActive}</td></tr>; })}</tbody></table></div></section>}
      {tab === "Settings" && <section className="course-settings-form"><div><h2>Course settings</h2><p>Manage how this course appears and who can access it.</p></div><label className="field"><span>Course title</span><input defaultValue={course.title} /></label><label className="field"><span>Description</span><textarea rows={4} defaultValue={course.description} /></label><label className="field"><span>Visibility</span><select defaultValue="assigned"><option value="assigned">Assigned learners only</option><option value="join_code">Private join code</option><option value="workspace_open">Everyone in this workspace</option></select></label><div className="settings-action-row"><span><Lock size={16} />Only enrolled learners with an active access grant can open lessons.</span><button className="button button-primary" type="button" onClick={() => notify("Course settings saved")}>Save changes</button></div></section>}
    </div>
  );
}
