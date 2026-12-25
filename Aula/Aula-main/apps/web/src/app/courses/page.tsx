"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  BookOpen,
  Grid2X2,
  Layers,
  List,
  Loader2,
  Plus,
  Search,
  SearchX,
  SlidersHorizontal,
  UserPlus,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { EmptyState } from "@/components/ui/empty-state";
import { Modal } from "@/components/ui/modal";
import { PageHeader } from "@/components/ui/page-header";
import { ProgressBar } from "@/components/ui/progress";
import { CreateCourseModal } from "@/features/courses/create-course-modal";
import { listCourses, type CourseSummaryView } from "@/lib/api/courses";
import { cn } from "@/lib/utils";

const ACCENTS = ["#4f46e5", "#0f766e", "#b45309", "#be123c", "#4338ca", "#0369a1"];

function courseCode(slug: string): string {
  return slug
    .split("-")
    .map((word) => word[0] ?? "")
    .join("")
    .slice(0, 4)
    .toUpperCase();
}

export default function CoursesPage() {
  const { role, workspaceId, notify } = useDemo();
  const [courses, setCourses] = useState<CourseSummaryView[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("All courses");
  const [view, setView] = useState<"grid" | "list">("grid");
  const [createOpen, setCreateOpen] = useState(false);
  const [joinOpen, setJoinOpen] = useState(false);
  const [joinCode, setJoinCode] = useState("");

  useEffect(() => {
    let active = true;
    listCourses(workspaceId)
      .then((items) => {
        if (active) setCourses(items);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load courses.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const filters =
    role === "student"
      ? ["All courses", "In progress", "Completed", "Not started"]
      : ["All courses", "Published", "Drafts", "Archived"];

  const visibleCourses = useMemo(
    () =>
      courses.filter((course) => {
        const matchesQuery = `${course.title} ${course.slug}`
          .toLowerCase()
          .includes(query.toLowerCase());
        const matchesFilter =
          filter === "All courses" ||
          (filter === "In progress" && course.progressPercent > 0 && course.progressPercent < 100) ||
          (filter === "Completed" && course.progressPercent === 100) ||
          (filter === "Not started" && course.progressPercent === 0) ||
          (filter === "Published" && course.status === "published") ||
          (filter === "Drafts" && course.status === "draft") ||
          (filter === "Archived" && course.status === "archived");
        return matchesQuery && matchesFilter;
      }),
    [courses, query, filter],
  );

  return (
    <div>
      <PageHeader
        eyebrow={role === "student" ? "Your learning library" : "Course management"}
        title={role === "student" ? "My courses" : "Courses"}
        description={
          role === "student"
            ? "Everything you’re learning, all in one place."
            : "Create, organize, and monitor every learning experience in your workspace."
        }
        actions={
          role === "student" ? (
            <button className="button button-secondary" type="button" onClick={() => setJoinOpen(true)}>
              <UserPlus size={17} />Join with code
            </button>
          ) : (
            <button className="button button-primary" type="button" onClick={() => setCreateOpen(true)}>
              <Plus size={18} />New course
            </button>
          )
        }
      />

      <div className="course-toolbar">
        <div className="filter-tabs" role="tablist" aria-label="Course filters">
          {filters.map((item) => (
            <button key={item} type="button" role="tab" aria-selected={filter === item} className={cn(filter === item && "active")} onClick={() => setFilter(item)}>
              {item}
              {item === "All courses" && <span>{courses.length}</span>}
            </button>
          ))}
        </div>
        <div className="course-toolbar-actions">
          <label className="inline-search">
            <Search size={17} />
            <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search courses" aria-label="Search courses" />
          </label>
          <button type="button" className="icon-button filter-button" aria-label="More filters" onClick={() => notify("You’re viewing all available courses", "Use the tabs and search to narrow this list.", "info")}>
            <SlidersHorizontal size={18} />
          </button>
          <span className="view-toggle">
            <button type="button" className={cn(view === "grid" && "active")} onClick={() => setView("grid")} aria-label="Grid view"><Grid2X2 size={17} /></button>
            <button type="button" className={cn(view === "list" && "active")} onClick={() => setView("list")} aria-label="List view"><List size={18} /></button>
          </span>
        </div>
      </div>

      {loading ? (
        <div className="commerce-loading"><Loader2 size={16} className="animate-spin" />Loading courses…</div>
      ) : error ? (
        <div className="commerce-error">{error}</div>
      ) : visibleCourses.length > 0 ? (
        <>
          <div className="results-meta"><span>{visibleCourses.length} {visibleCourses.length === 1 ? "course" : "courses"}</span></div>
          <div className={cn("course-grid courses-page-grid", view === "list" && "course-list-view")}>
            {visibleCourses.map((course, index) => (
              <article className="course-card" key={course.id}>
                <div className="course-cover" style={{ backgroundColor: ACCENTS[index % ACCENTS.length] }}>
                  <Link href={`/courses/${course.id}`} aria-label={`Open ${course.title}`} />
                  <span className="course-code">{courseCode(course.slug)}</span>
                </div>
                <div className="course-card-body">
                  <div className="course-card-eyebrow"><span>{course.status}</span><span>{course.lessonCount} lessons</span></div>
                  <Link href={`/courses/${course.id}`} className="course-title-link"><h3>{course.title}</h3><ArrowUpRight size={18} /></Link>
                  <p className="course-instructor">{course.summary}</p>
                  {role === "student" ? (
                    <div className="course-progress-block">
                      <div className="course-progress-label"><span>{course.progressPercent}% complete</span><span>{course.progressPercent === 0 ? "Not started" : "Keep going"}</span></div>
                      <ProgressBar value={course.progressPercent} />
                    </div>
                  ) : (
                    <div className="course-faculty-meta">
                      <span><Layers size={15} />{course.moduleCount} modules</span>
                      <span><BookOpen size={15} />{course.lessonCount} lessons</span>
                    </div>
                  )}
                </div>
              </article>
            ))}
          </div>
        </>
      ) : (
        <EmptyState
          icon={SearchX}
          title="No courses found"
          description={query ? `Nothing matches “${query}”. Try another title or course code.` : "There are no courses in this view yet."}
          action={<button className="button button-secondary" type="button" onClick={() => { setFilter("All courses"); setQuery(""); }}>Clear filters</button>}
        />
      )}

      {role !== "student" && <CreateCourseModal open={createOpen} onClose={() => setCreateOpen(false)} />}
      <Modal open={joinOpen} onClose={() => setJoinOpen(false)} title="Join a course" description="Enter the private code shared by your instructor." size="sm">
        <form className="form-stack" onSubmit={(event) => { event.preventDefault(); if (!joinCode.trim()) return; setJoinOpen(false); setJoinCode(""); notify("Course code accepted", "Your instructor’s demo course has been added to your learning library."); }}>
          <label className="field"><span>Course code</span><input autoFocus className="join-code-input" value={joinCode} onChange={(event) => setJoinCode(event.target.value.toUpperCase())} placeholder="e.g. DESIGN-2026" /></label>
          <p className="form-help">Joining also means accepting the current Northstar Academy learning policy.</p>
          <div className="modal-actions">
            <button type="button" className="button button-ghost" onClick={() => setJoinOpen(false)}>Cancel</button>
            <button className="button button-primary" type="submit" disabled={!joinCode.trim()}>Join course</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
