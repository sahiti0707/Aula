"use client";

import Image from "next/image";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Clock3,
  Download,
  File,
  FileText,
  Folder,
  Layers,
  Link2,
  Lock,
  Loader2,
  MessageSquare,
  Play,
  PlayCircle,
  Copy,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { Avatar } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { ProgressBar } from "@/components/ui/progress";
import { cloneCourse, getCourseDetail, type CourseDetailView } from "@/lib/api/courses";
import { cn } from "@/lib/utils";

const lessonIcons = { video: PlayCircle, reading: FileText, text: FileText, file: File, material: Folder, quiz: CircleHelp, link: Link2 };

function courseCode(slug: string): string {
  return slug.split("-").map((word) => word[0] ?? "").join("").slice(0, 4).toUpperCase();
}

function Curriculum({ course, role }: { course: CourseDetailView; role: string }) {
  const { notify } = useDemo();
  const [expanded, setExpanded] = useState<string[]>(course.modules.map((module) => module.id));

  return (
    <section className="curriculum-section">
      <div className="section-heading">
        <div><h2>{role === "student" ? "Course curriculum" : "Modules & lessons"}</h2><p>{course.lessonCount} lessons · {course.moduleCount} modules</p></div>
      </div>
      <div className="module-list">
        {course.modules.map((module, moduleIndex) => {
          const isExpanded = expanded.includes(module.id);
          const completed = module.lessons.filter((lesson) => lesson.progressStatus === "completed").length;
          return (
            <article className="module-card" key={module.id}>
              <button className="module-header" type="button" onClick={() => setExpanded((current) => isExpanded ? current.filter((id) => id !== module.id) : [...current, module.id])} aria-expanded={isExpanded}>
                <span className="module-number">{String(moduleIndex + 1).padStart(2, "0")}</span>
                <span className="module-heading-copy"><strong>{module.title}</strong><small>{module.lessons.length} lessons{role === "student" && ` · ${completed} completed`}</small></span>
                {role === "student" && completed === module.lessons.length && module.lessons.length > 0 ? <CheckCircle2 className="module-complete" size={19} /> : <ChevronDown size={18} className={cn("module-chevron", isExpanded && "open")} />}
              </button>
              {isExpanded && (
                <div className="lesson-list">
                  {module.lessons.map((lesson) => {
                    const Icon = lessonIcons[lesson.type as keyof typeof lessonIcons] ?? FileText;
                    const content = (<><span className={cn("lesson-type-icon", lesson.progressStatus === "completed" && "completed")}>{lesson.progressStatus === "completed" && role === "student" ? <CheckCircle2 size={16} /> : <Icon size={17} />}</span><span className="lesson-row-copy"><strong>{lesson.title}</strong><small>{lesson.type} · {lesson.durationMin ?? 0} min</small></span>{lesson.progressStatus !== "completed" && role === "student" && <Badge tone="lime">Up next</Badge>}</>);
                    return role === "student"
                      ? <Link key={lesson.id} href={`/courses/${course.id}/learn/${lesson.id}`} className="lesson-row">{content}</Link>
                      : <button key={lesson.id} type="button" className="lesson-row" onClick={() => notify("Lesson editor", "Rich content editing connects in the full authoring flow.", "info")}>{content}</button>;
                  })}
                  {module.lessons.length === 0 && <div className="module-empty">No lessons in this module yet.</div>}
                </div>
              )}
            </article>
          );
        })}
        {course.modules.length === 0 && <EmptyState icon={BookOpen} title="No curriculum yet" description="This course has no modules or lessons." />}
      </div>
    </section>
  );
}

export default function CourseDetailPage() {
  const params = useParams();
  const router = useRouter();
  const courseId = params.courseId as string;
  const { role, notify } = useDemo();
  const [course, setCourse] = useState<CourseDetailView | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState(role === "student" ? "Overview" : "Curriculum");
  const [isCloning, setIsCloning] = useState(false);

  useEffect(() => {
    let active = true;
    getCourseDetail(courseId)
      .then((data) => {
        if (active) setCourse(data);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load this course.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [courseId]);

  const handleClone = async () => {
    setError(null);
    setIsCloning(true);
    try {
      const data = await cloneCourse(courseId);
      router.push(`/courses/${data.id}/clone`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to clone course.");
    } finally {
      setIsCloning(false);
    }
  };

  if (loading) return <div className="commerce-loading">Loading course…</div>;
  if (error || !course) {
    return <EmptyState icon={BookOpen} title="Course not found" description={error ?? "This course may have moved, or you may not have access in this workspace."} action={<Link href="/courses" className="button button-primary">Back to courses</Link>} />;
  }

  const code = courseCode(course.slug);
  const lessons = course.modules.flatMap((module) => module.lessons);
  const nextLesson = lessons.find((lesson) => lesson.progressStatus !== "completed") ?? lessons[0];
  const totalMinutes = lessons.reduce((sum, lesson) => sum + (lesson.durationMin ?? 0), 0);
  const tabs = role === "student" ? ["Overview", "Curriculum", "Resources", "Discussion"] : ["Curriculum", "Overview", "Settings"];

  return (
    <div className="course-detail-page">
      <div className="course-detail-back"><Link href="/courses"><ArrowLeft size={16} />{role === "student" ? "My courses" : "All courses"}</Link><span>/</span><span>{code}</span></div>
      <section className="course-detail-hero">
        <div className="course-detail-hero-copy">
          <div className="course-detail-labels"><Badge tone="green">{course.visibility}</Badge><span>{code}</span>{course.status === "draft" && <Badge tone="orange">Draft</Badge>}</div>
          <h1>{course.title}</h1>
          <p>{course.summary}</p>
          <div className="course-instructor-row"><Avatar name="Aula" /><div><strong>Course instructor</strong><span>{course.ownerUserId ? "Workspace owner" : "Faculty"}</span></div></div>
          <div className="course-hero-actions">
            {role === "student"
              ? nextLesson && <Link href={`/courses/${course.id}/learn/${nextLesson.id}`} className="button button-primary"><Play size={16} fill="currentColor" />{course.progressPercent > 0 ? "Continue learning" : "Start course"}<ArrowRight size={16} /></Link>
              : <button className="button button-secondary" type="button" onClick={() => setTab("Curriculum")}>View curriculum<ArrowRight size={16} /></button>}
          </div>
        </div>
        <div className="course-detail-cover"><Image src="/images/course-design.jpg" alt="" fill sizes="(max-width: 900px) 100vw, 420px" /><span className="course-cover-pattern" /></div>
        <div className="course-detail-stats">
          <span><BookOpen size={17} /><strong>{lessons.length}</strong> lessons</span>
          <span><Clock3 size={17} /><strong>{totalMinutes} min</strong> content</span>
          <span><Layers size={17} /><strong>{course.moduleCount}</strong> modules</span>
          {role === "student" && <div className="course-hero-progress"><span><strong>{course.progressPercent}%</strong> complete</span><ProgressBar value={course.progressPercent} /></div>}
        </div>
      </section>

      <div className="course-detail-tabs" role="tablist">
        {tabs.map((item) => <button key={item} type="button" role="tab" aria-selected={tab === item} className={cn(tab === item && "active")} onClick={() => setTab(item)}>{item}</button>)}
      </div>

      {tab === "Curriculum" && <Curriculum course={course} role={role} />}
      {tab === "Overview" && (
        <div className="course-overview-grid">
          <div className="course-overview-main">
            <section className="content-section"><h2>About this course</h2><p>{course.summary}</p></section>
            <section className="content-section"><h2>What you’ll learn</h2><div className="outcomes-grid">{["Build confidence with the core concepts and vocabulary", "Apply each idea to realistic, practical problems", "Evaluate your work using clear criteria and evidence", "Communicate your process and decisions effectively"].map((outcome) => <div key={outcome}><CheckCircle2 size={19} /><span>{outcome}</span></div>)}</div></section>
            <Curriculum course={course} role={role} />
          </div>
          <aside className="course-overview-side">
            <section className="panel instructor-card"><p className="eyebrow">Your instructor</p><Avatar name="Aula" size="xl" /><h3>Course instructor</h3><p>Educator and practitioner focused on making complex ideas approachable and useful.</p><button type="button" className="text-link" onClick={() => notify("Message started", "Your course message thread is ready in the full communications release.", "info")}><MessageSquare size={15} />Send a message</button></section>
          </aside>
        </div>
      )}

      {tab === "Resources" && (
        <section className="resource-section"><div className="section-heading"><div><h2>Course resources</h2><p>Templates, readings, and references to support your learning.</p></div></div><div className="resource-grid">{["Course handbook & assessment guide", "Research synthesis worksheet", "Accessibility checklist", "Recommended reading list"].map((resource, index) => <button type="button" key={resource} onClick={() => notify("Download prepared", `${resource} is available as a demo resource.`)}><span className="resource-icon"><FileText size={22} /></span><span><strong>{resource}</strong><small>PDF · {1 + index * 2}.{index + 2} MB</small></span><Download size={18} /></button>)}</div></section>
      )}

      {tab === "Discussion" && (
        <section className="discussion-section"><div className="discussion-composer"><Avatar name="Dev Malhotra" /><button type="button" onClick={() => notify("Discussion composer", "Course discussions are moderated and visible only to enrolled learners.", "info")}>Ask a question or share an idea with your class…</button></div>{[{ name: "Sara Thomas", text: "How many observations should we cluster before writing our first design principle?", time: "2h ago" }, { name: "Neil Fernandes", text: "The journey map example really helped. Is there a version we can duplicate for the assignment?", time: "Yesterday" }].map((post) => <article className="discussion-post" key={post.name}><Avatar name={post.name} /><div><strong>{post.name}<small>{post.time}</small></strong><p>{post.text}</p><button type="button" onClick={() => notify("Reply opened", "Discussion replies are enabled in this demo workspace.", "info")}><MessageSquare size={14} />Reply</button></div></article>)}</section>
      )}

      {tab === "Settings" && (
        <section className="course-settings-form"><div><h2>Course settings</h2><p>Manage how this course appears and who can access it.</p></div><label className="field"><span>Course title</span><input defaultValue={course.title} /></label><label className="field"><span>Summary</span><textarea rows={4} defaultValue={course.summary} /></label><label className="field"><span>Visibility</span><select defaultValue={course.visibility}><option value="assigned">Assigned learners only</option><option value="join_code">Private join code</option><option value="workspace_open">Everyone in this workspace</option><option value="public">Public catalog</option></select></label><div className="settings-action-row"><span><Lock size={16} />Only enrolled learners with an active access grant can open lessons.</span><button className="button button-primary" type="button" onClick={() => notify("Course settings saved")}>Save changes</button><button className="button button-secondary" type="button" onClick={handleClone} disabled={isCloning}>{isCloning ? <Loader2 size={16} className="animate-spin" /> : <Copy size={16} />}{isCloning ? "Cloning…" : "Clone course"}</button></div></section>
      )}
    </div>
  );
}
