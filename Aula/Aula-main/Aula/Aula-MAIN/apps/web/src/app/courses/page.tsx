"use client";

import { useMemo, useState } from "react";
import { Grid2X2, List, Plus, Search, SearchX, SlidersHorizontal, UserPlus } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { CourseCard } from "@/components/ui/course-card";
import { EmptyState } from "@/components/ui/empty-state";
import { Modal } from "@/components/ui/modal";
import { PageHeader } from "@/components/ui/page-header";
import { cn } from "@/lib/utils";
import { CreateCourseModal } from "@/features/courses/create-course-modal";

export default function CoursesPage() {
  const { role, courses, notify } = useDemo();
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("All courses");
  const [view, setView] = useState<"grid" | "list">("grid");
  const [createOpen, setCreateOpen] = useState(false);
  const [joinOpen, setJoinOpen] = useState(false);
  const [joinCode, setJoinCode] = useState("");
  const filters = role === "student" ? ["All courses", "In progress", "Completed", "Not started"] : ["All courses", "Published", "Drafts", "Archived"];
  const visibleCourses = useMemo(() => courses.filter((course) => {
    const matchesQuery = `${course.title} ${course.code} ${course.instructor}`.toLowerCase().includes(query.toLowerCase());
    const matchesFilter = filter === "All courses"
      || (filter === "In progress" && course.progress > 0 && course.progress < 100)
      || (filter === "Completed" && course.progress === 100)
      || (filter === "Not started" && course.progress === 0)
      || (filter === "Published" && course.status === "published")
      || (filter === "Drafts" && course.status === "draft")
      || (filter === "Archived" && course.status === "archived");
    return matchesQuery && matchesFilter;
  }), [courses, query, filter]);

  return (
    <div>
      <PageHeader
        eyebrow={role === "student" ? "Your learning library" : "Course management"}
        title={role === "student" ? "My courses" : "Courses"}
        description={role === "student" ? "Everything you’re learning, all in one place." : "Create, organize, and monitor every learning experience in your workspace."}
        actions={role === "student" ? <button className="button button-secondary" type="button" onClick={() => setJoinOpen(true)}><UserPlus size={17} />Join with code</button> : <button className="button button-primary" type="button" onClick={() => setCreateOpen(true)}><Plus size={18} />New course</button>}
      />
      <div className="course-toolbar">
        <div className="filter-tabs" role="tablist" aria-label="Course filters">{filters.map((item) => <button key={item} type="button" role="tab" aria-selected={filter === item} className={cn(filter === item && "active")} onClick={() => setFilter(item)}>{item}{item === "All courses" && <span>{courses.length}</span>}</button>)}</div>
        <div className="course-toolbar-actions"><label className="inline-search"><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search courses" aria-label="Search courses" /></label><button type="button" className="icon-button filter-button" aria-label="More filters" onClick={() => notify("You’re viewing all available courses", "Use the tabs and search to narrow this list.", "info")}><SlidersHorizontal size={18} /></button><span className="view-toggle"><button type="button" className={cn(view === "grid" && "active")} onClick={() => setView("grid")} aria-label="Grid view"><Grid2X2 size={17} /></button><button type="button" className={cn(view === "list" && "active")} onClick={() => setView("list")} aria-label="List view"><List size={18} /></button></span></div>
      </div>
      <div className="results-meta"><span>{visibleCourses.length} {visibleCourses.length === 1 ? "course" : "courses"}</span><select aria-label="Sort courses" defaultValue="recent"><option value="recent">Recently updated</option><option value="title">Title A–Z</option><option value="progress">Progress</option></select></div>
      {visibleCourses.length > 0 ? <div className={cn("course-grid courses-page-grid", view === "list" && "course-list-view")}>{visibleCourses.map((course) => <CourseCard key={course.id} course={course} />)}</div> : <EmptyState icon={SearchX} title="No courses found" description={query ? `Nothing matches “${query}”. Try another title, course code, or instructor.` : "There are no courses in this view yet."} action={<button className="button button-secondary" type="button" onClick={() => { setFilter("All courses"); setQuery(""); }}>Clear filters</button>} />}
      {role !== "student" && <CreateCourseModal open={createOpen} onClose={() => setCreateOpen(false)} />}
      <Modal open={joinOpen} onClose={() => setJoinOpen(false)} title="Join a course" description="Enter the private code shared by your instructor." size="sm">
        <form className="form-stack" onSubmit={(event) => { event.preventDefault(); if (!joinCode.trim()) return; setJoinOpen(false); setJoinCode(""); notify("Course code accepted", "Your instructor’s demo course has been added to your learning library."); }}><label className="field"><span>Course code</span><input autoFocus className="join-code-input" value={joinCode} onChange={(event) => setJoinCode(event.target.value.toUpperCase())} placeholder="e.g. DESIGN-2026" /></label><p className="form-help">Joining also means accepting the current Northstar Academy learning policy.</p><div className="modal-actions"><button type="button" className="button button-ghost" onClick={() => setJoinOpen(false)}>Cancel</button><button className="button button-primary" type="submit" disabled={!joinCode.trim()}>Join course</button></div></form>
      </Modal>
    </div>
  );
}
