"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowRight, BookOpen, CalendarDays, ClipboardCheck, FileText, Search, Users } from "lucide-react";
import { Modal } from "@/components/ui/modal";
import { useDemo } from "@/components/providers/demo-provider";

export function SearchPalette({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { courses, assessments, role } = useDemo();
  const [query, setQuery] = useState("");
  const normalized = query.trim().toLowerCase();
  const results = useMemo(() => {
    const courseResults = courses.filter((course) => !normalized || `${course.title} ${course.code} ${course.instructor}`.toLowerCase().includes(normalized)).map((course) => ({ id: course.id, title: course.title, meta: `${course.code} · ${course.instructor}`, href: `/courses/${course.id}`, type: "Course" }));
    const assessmentResults = assessments.filter((assessment) => normalized && `${assessment.title} ${assessment.kind}`.toLowerCase().includes(normalized)).map((assessment) => ({ id: assessment.id, title: assessment.title, meta: `${assessment.kind} · ${assessment.dueLabel}`, href: "/assessments", type: "Assessment" }));
    return [...courseResults, ...assessmentResults].slice(0, 6);
  }, [courses, assessments, normalized]);

  return (
    <Modal open={open} onClose={onClose} title="Search Aula" size="lg">
      <div className="command-search"><Search size={20} /><input autoFocus value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search courses, lessons, assessments…" aria-label="Search" /><kbd>ESC</kbd></div>
      <div className="command-results">
        <p className="popover-label">{normalized ? `${results.length} results` : "Jump back in"}</p>
        {results.map((result) => (
          <Link key={`${result.type}-${result.id}`} href={result.href} onClick={onClose} className="command-result">
            <span className="command-result-icon">{result.type === "Course" ? <BookOpen size={18} /> : <ClipboardCheck size={18} />}</span>
            <span><strong>{result.title}</strong><small>{result.meta}</small></span><span className="command-result-type">{result.type}</span><ArrowRight size={16} />
          </Link>
        ))}
        {normalized && results.length === 0 && <div className="command-empty"><FileText size={24} /><strong>No results for “{query}”</strong><p>Try a course title, code, instructor, or assessment.</p></div>}
        {!normalized && (
          <div className="command-shortcuts">
            <Link href="/calendar" onClick={onClose}><CalendarDays size={17} />Calendar<ArrowRight size={15} /></Link>
            {role !== "student" && <Link href="/people" onClick={onClose}><Users size={17} />People<ArrowRight size={15} /></Link>}
          </div>
        )}
      </div>
      <footer className="command-footer"><span><kbd>↵</kbd> to open</span><span><kbd>⌘</kbd><kbd>K</kbd> to search anywhere</span><span>Searches only this workspace</span></footer>
    </Modal>
  );
}
