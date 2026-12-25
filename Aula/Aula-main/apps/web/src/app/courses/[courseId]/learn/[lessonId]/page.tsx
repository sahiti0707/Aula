"use client";

import Image from "next/image";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  CircleHelp,
  Clock3,
  Download,
  File,
  FileText,
  Lightbulb,
  ListVideo,
  Maximize2,
  MessageSquareText,
  Pause,
  Play,
  Settings,
  SkipBack,
  SkipForward,
  Volume2,
  X,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { Avatar } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { ProgressBar } from "@/components/ui/progress";
import {
  getCourseDetail,
  markLessonProgress,
  type CourseDetailView,
  type LessonView,
} from "@/lib/api/courses";
import { cn } from "@/lib/utils";

function courseCode(slug: string): string {
  return slug.split("-").map((word) => word[0] ?? "").join("").slice(0, 4).toUpperCase();
}

function lessonMinutes(lesson: LessonView): number {
  return lesson.durationMin ?? 0;
}

export default function LessonPlayerPage() {
  const params = useParams();
  const router = useRouter();
  const courseId = params.courseId as string;
  const lessonId = params.lessonId as string;
  const { workspaceId, notify } = useDemo();
  const [course, setCourse] = useState<CourseDetailView | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [tab, setTab] = useState("Lesson");
  const [notes, setNotes] = useState("");
  const [expandedModules, setExpandedModules] = useState<string[]>([]);

  useEffect(() => {
    let active = true;
    getCourseDetail(workspaceId, courseId)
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

  const lessons = useMemo(
    () => (course ? course.modules.flatMap((module) => module.lessons) : []),
    [course],
  );
  const lesson = lessons.find((item) => item.id === lessonId);
  const currentIndex = lesson ? lessons.findIndex((item) => item.id === lesson.id) : -1;
  const nextLesson = currentIndex >= 0 ? lessons[currentIndex + 1] : undefined;
  const previousLesson = currentIndex > 0 ? lessons[currentIndex - 1] : undefined;
  const currentModule = course?.modules.find((module) =>
    module.lessons.some((item) => item.id === lessonId),
  );

  if (loading) {
    return <div className="commerce-loading">Loading lesson…</div>;
  }
  if (error || !course || !lesson) {
    return (
      <EmptyState
        icon={BookOpen}
        title="Lesson not found"
        description={error ?? "Return to the course outline to choose an available lesson."}
        action={<Link href={`/courses/${courseId}`} className="button button-primary">Back to course</Link>}
      />
    );
  }

  const code = courseCode(course.slug);
  const completed = lesson.progressStatus === "completed";
  const contentParagraphs = Object.values(lesson.content).filter(
    (value): value is string => typeof value === "string" && value.trim().length > 0,
  );

  async function completeAndContinue() {
    if (!lesson) return;
    try {
      await markLessonProgress(workspaceId, lesson.id, "completed");
      setCourse((current) =>
        current
          ? {
              ...current,
              modules: current.modules.map((module) => ({
                ...module,
                lessons: module.lessons.map((item) =>
                  item.id === lesson.id ? { ...item, progressStatus: "completed" } : item,
                ),
              })),
            }
          : current,
      );
      notify("Lesson completed", "Your progress has been saved.");
      if (nextLesson) router.push(`/courses/${courseId}/learn/${nextLesson.id}`);
    } catch (err) {
      notify("Could not save progress", err instanceof Error ? err.message : "Unknown error");
    }
  }

  return (
    <div className="lesson-player-page">
      <div className="player-topline">
        <div><Link href={`/courses/${course.id}`}><ArrowLeft size={16} />Back to course</Link><span>/</span><span>{code}</span></div>
        <div className="player-course-progress"><span>{course.progressPercent}% complete</span><ProgressBar value={course.progressPercent} /><button type="button" className="button button-secondary button-sm player-outline-toggle" onClick={() => setSidebarOpen(!sidebarOpen)}>{sidebarOpen ? <X size={16} /> : <ListVideo size={16} />}<span>Outline</span></button></div>
      </div>
      <div className={cn("player-layout", !sidebarOpen && "outline-hidden")}>
        <div className="player-main">
          <div className="lesson-context"><Badge tone="green">{currentModule?.title ?? "Course"}</Badge><span>Lesson {currentIndex + 1} of {lessons.length}</span></div>
          <h1>{lesson.title}</h1>
          <p className="lesson-subtitle">{lesson.isRequired ? "Required lesson" : "Optional lesson"} · {lessonMinutes(lesson)} min</p>

          {lesson.type === "video" ? (
            <div className={cn("video-player", playing && "is-playing")}>
              <Image src="/images/course-design.jpg" alt="" fill sizes="(max-width: 1100px) 100vw, 850px" className="video-poster" />
              <div className="video-shade" />
              {!playing ? <button className="video-big-play" type="button" onClick={() => setPlaying(true)} aria-label="Play lesson"><Play size={28} fill="currentColor" /></button> : <button className="video-center-pause" type="button" onClick={() => setPlaying(false)} aria-label="Pause lesson"><Pause size={26} fill="currentColor" /></button>}
              <div className="video-title-overlay"><span>NOW PLAYING</span><strong>{lesson.title}</strong></div>
              <div className="video-controls"><button type="button" onClick={() => setPlaying(!playing)} aria-label={playing ? "Pause" : "Play"}>{playing ? <Pause size={18} fill="currentColor" /> : <Play size={18} fill="currentColor" />}</button><button type="button" aria-label="Skip backward" onClick={() => notify("Skipped back 10 seconds", undefined, "info")}><SkipBack size={17} /></button><button type="button" aria-label="Skip forward" onClick={() => notify("Skipped forward 10 seconds", undefined, "info")}><SkipForward size={17} /></button><span className="video-time">{playing ? "04:18" : "00:00"} / {lessonMinutes(lesson)}:00</span><div className="video-scrub"><span style={{ width: playing ? "24%" : "0%" }} /></div><button type="button" aria-label="Volume"><Volume2 size={18} /></button><button type="button" aria-label="Playback settings"><Settings size={17} /></button><button type="button" aria-label="Fullscreen" onClick={() => notify("Fullscreen tip", "Use your browser’s fullscreen command for a distraction-free demo.", "info")}><Maximize2 size={17} /></button></div>
            </div>
          ) : (
            <div className="reading-lesson-hero"><span className="reading-lesson-icon">{lesson.type === "file" ? <File size={30} /> : lesson.type === "quiz" ? <CircleHelp size={30} /> : <FileText size={30} />}</span><div><span>{lesson.type === "file" ? "COURSE RESOURCE" : lesson.type === "quiz" ? "KNOWLEDGE CHECK" : "GUIDED READING"}</span><h2>{lesson.title}</h2><p>About {lessonMinutes(lesson)} minutes</p></div></div>
          )}

          <div className="lesson-content-tabs" role="tablist">{["Lesson", "Notes", "Transcript"].map((item) => <button key={item} role="tab" aria-selected={tab === item} className={cn(tab === item && "active")} type="button" onClick={() => setTab(item)}>{item === "Lesson" ? <BookOpen size={16} /> : item === "Notes" ? <MessageSquareText size={16} /> : <ListVideo size={16} />}{item}</button>)}<button type="button" className="lesson-resource-download" onClick={() => notify("Lesson notes prepared", "A printable version of this lesson is ready in the demo.")}><Download size={16} />Lesson notes</button></div>

          {tab === "Lesson" && <article className="lesson-prose">{contentParagraphs.length > 0 ? contentParagraphs.map((paragraph, index) => <p key={index} className={index === 0 ? "lesson-lead" : undefined}>{paragraph}</p>) : <p className="lesson-lead">This lesson has no written content yet.</p>}<h2>Turn understanding into a decision</h2><p>A useful way to practice is to choose one example from your own experience. Write down the context, the people involved, and the decision that needs to be made. Then apply the framework from this lesson without trying to find a perfect answer.</p><blockquote><Lightbulb size={22} /><p><strong>Reflection prompt</strong>What would you observe or measure to know whether this idea improved the experience?</p></blockquote><h2>Key takeaways</h2><ul><li>Start with the context and the outcome, not the tool.</li><li>Make your assumptions visible so they can be tested.</li><li>Use the smallest useful experiment before adding complexity.</li></ul></article>}
          {tab === "Notes" && <section className="lesson-notes"><div><h2>Your private notes</h2><p>Only you can see these notes. They stay attached to this lesson.</p></div><textarea value={notes} onChange={(event) => setNotes(event.target.value)} placeholder="Capture an idea, a question, or something to revisit…" rows={9} /><div><span>{notes.length} characters</span><button className="button button-primary button-sm" type="button" onClick={() => notify("Notes saved", "Your notes are attached to this lesson.")} disabled={!notes.trim()}>Save notes</button></div></section>}
          {tab === "Transcript" && <article className="lesson-prose transcript"><p><strong>00:00</strong>Welcome back. In this lesson, we’re going to take what you observed and turn it into something your team can use to make a decision.</p><p><strong>01:24</strong>The most important shift is moving from a collection of interesting quotes to a clear statement about what is happening, why it matters, and what you might do next.</p><p><strong>04:18</strong>Let’s look at an example. Notice how this principle gives the team direction without prescribing one final interface.</p></article>}

          <div className="lesson-navigation"><button className="button button-ghost" type="button" disabled={!previousLesson} onClick={() => previousLesson && router.push(`/courses/${course.id}/learn/${previousLesson.id}`)}><ArrowLeft size={16} />Previous</button><div>{completed ? <span className="completed-label"><CheckCircle2 size={18} />Lesson completed</span> : <span><Clock3 size={14} />{lessonMinutes(lesson)} min lesson</span>}<button className="button button-primary" type="button" onClick={completeAndContinue}>{completed ? nextLesson ? "Next lesson" : "Finish course" : nextLesson ? "Complete & continue" : "Mark complete"}<ArrowRight size={16} /></button></div></div>
        </div>

        {sidebarOpen && <aside className="player-outline">
          <div className="player-outline-header"><div><p className="eyebrow">Course content</p><h2>{course.title}</h2></div><button type="button" className="icon-button" onClick={() => setSidebarOpen(false)} aria-label="Close course outline"><ChevronRight size={18} /></button></div>
          <div className="outline-progress"><div><span>Your progress</span><strong>{course.progressPercent}%</strong></div><ProgressBar value={course.progressPercent} /></div>
          <div className="outline-modules">{course.modules.map((module, index) => {
            const expanded = expandedModules.length ? expandedModules.includes(module.id) : module.id === currentModule?.id;
            return <section key={module.id} className="outline-module"><button type="button" className="outline-module-heading" onClick={() => setExpandedModules((current) => expanded ? current.filter((id) => id !== module.id) : [...current, module.id])}><span>MODULE {index + 1}</span><ChevronDown size={15} className={cn(expanded && "open")} /><strong>{module.title}</strong></button>{expanded && <div className="outline-lessons">{module.lessons.map((item) => <Link href={`/courses/${course.id}/learn/${item.id}`} key={item.id} className={cn(item.id === lesson.id && "current")}><span className={cn("outline-lesson-check", item.progressStatus === "completed" && "completed")}>{item.progressStatus === "completed" ? <Check size={12} /> : item.type === "video" ? <Play size={11} fill="currentColor" /> : item.type === "file" ? <File size={12} /> : <FileText size={12} />}</span><span><strong>{item.title}</strong><small>{lessonMinutes(item)} min</small></span>{item.id === lesson.id && <span className="playing-indicator"><i /><i /><i /></span>}</Link>)}</div>}</section>;
          })}</div>
          <div className="outline-instructor"><Avatar name="Aula" size="sm" /><div><span>Need help?</span><strong>Ask your instructor a question</strong></div><MessageSquareText size={17} /></div>
        </aside>}
      </div>
      {nextLesson && <div className="mobile-next-lesson"><span>Up next</span><Link href={`/courses/${course.id}/learn/${nextLesson.id}`}>{nextLesson.title}<ArrowRight size={16} /></Link></div>}
    </div>
  );
}
