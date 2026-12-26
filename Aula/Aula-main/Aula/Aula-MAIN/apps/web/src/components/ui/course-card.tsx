"use client";

import Image from "next/image";
import Link from "next/link";
import { useState } from "react";
import { ArrowUpRight, Bookmark, Clock3, Users } from "lucide-react";
import type { Course } from "@/lib/types";
import { getLessonCount } from "@/lib/utils";
import { useDemo } from "@/components/providers/demo-provider";
import { ProgressBar } from "./progress";
import { Badge } from "./badge";

export function CourseCard({ course, compact = false }: { course: Course; compact?: boolean }) {
  const { role, notify } = useDemo();
  const [saved, setSaved] = useState(false);
  const lessonCount = getLessonCount(course);

  return (
    <article className={compact ? "course-card course-card-compact" : "course-card"}>
      <div className="course-cover" style={{ backgroundColor: course.color }}>
        <Link href={`/courses/${course.id}`} aria-label={`Open ${course.title}`}>
          <Image src={course.cover} alt="" fill sizes="(max-width: 700px) 100vw, 360px" className="course-cover-image" />
        </Link>
        <span className="course-code">{course.code}</span>
        <button
          type="button"
          className={saved ? "course-save is-saved" : "course-save"}
          aria-label={saved ? "Remove course bookmark" : "Bookmark course"}
          onClick={() => {
            setSaved(!saved);
            notify(saved ? "Bookmark removed" : "Course saved", saved ? undefined : "Find it quickly from your course list.", "info");
          }}
        >
          <Bookmark size={17} fill={saved ? "currentColor" : "none"} />
        </button>
        {role !== "student" && course.status === "draft" && <span className="course-draft"><Badge tone="orange">Draft</Badge></span>}
      </div>
      <div className="course-card-body">
        <div className="course-card-eyebrow"><span>{course.category}</span><span>{lessonCount} lessons</span></div>
        <Link href={`/courses/${course.id}`} className="course-title-link"><h3>{course.title}</h3><ArrowUpRight size={18} /></Link>
        {!compact && <p className="course-instructor">{course.instructor}</p>}
        {role === "student" ? (
          <div className="course-progress-block">
            <div className="course-progress-label"><span>{course.progress}% complete</span><span>{course.progress === 0 ? "Not started" : "Keep going"}</span></div>
            <ProgressBar value={course.progress} />
          </div>
        ) : (
          <div className="course-faculty-meta">
            <span><Users size={15} />{course.students} learners</span>
            <span><Clock3 size={15} />{course.updatedAt}</span>
          </div>
        )}
      </div>
    </article>
  );
}
