"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Clock3,
  Loader2,
  ShieldCheck,
  Sparkles,
  UserRound,
} from "lucide-react";
import { PageHeader } from "@/components/ui/page-header";
import { getCatalogCourse } from "@/lib/api/commerce";
import type { CatalogCourse } from "@/lib/types";
import { formatMoney } from "@/lib/utils";

export default function PublicCoursePage() {
  const params = useParams<{ courseId: string }>();
  const router = useRouter();
  const courseId = params.courseId;
  const [course, setCourse] = useState<CatalogCourse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    getCatalogCourse(courseId)
      .then((data) => { if (active) setCourse(data); })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load this course.");
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [courseId]);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Public catalog"
        title="Course details"
        description="Preview the curriculum before you buy."
        actions={<Link href="/catalog" className="button button-secondary"><ArrowLeft size={16} />Back to catalog</Link>}
      />

      {loading ? (
        <div className="commerce-loading"><Loader2 size={16} className="animate-spin" />Loading course…</div>
      ) : error || !course ? (
        <div className="commerce-error">{error ?? "Course not found."}</div>
      ) : (
        <div className="course-public-hero">
          <section className="course-public-main">
            <span className="eyebrow">{course.category} · {course.level}</span>
            <h2>{course.title}</h2>
            <p>{course.summary}</p>
            <div className="catalog-meta">
              <span><UserRound size={13} />{course.instructor}</span>
              <span><BookOpen size={13} />{course.lessonCount} lessons</span>
              <span><Clock3 size={13} />Self paced</span>
            </div>

            {course.outcomes.length > 0 && (
              <ul className="outcome-list">
                {course.outcomes.map((outcome) => (
                  <li key={outcome}><CheckCircle2 size={14} />{outcome}</li>
                ))}
              </ul>
            )}

            <div className="public-module-list">
              {course.modules.map((module, index) => (
                <div key={module.id} className="public-module-row">
                  <strong>{String(index + 1).padStart(2, "0")} · {module.title}</strong>
                  <span>{module.lessonCount} lessons</span>
                </div>
              ))}
            </div>
          </section>

          <aside className="purchase-card">
            <span className="eyebrow">One-time purchase</span>
            <div className="commerce-price">{formatMoney(course.priceMinor, course.currency)}<small>lifetime access</small></div>
            <p>Includes all lessons, assessments and a verifiable certificate on completion.</p>
            <div className="demo-gateway-note">
              <ShieldCheck size={16} />
              <span>Checkout uses a local demo gateway. No real payment is taken and no card details are needed.</span>
            </div>
            <button
              type="button"
              className="button button-primary"
              onClick={() => router.push(`/checkout/${course.id}`)}
            >
              <Sparkles size={16} />Buy this course <ArrowRight size={16} />
            </button>
          </aside>
        </div>
      )}
    </div>
  );
}
