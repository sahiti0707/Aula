"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Loader2, Copy, CheckCircle2 } from "lucide-react";
import { PageHeader } from "@/components/ui/page-header";
import { cloneCourse, type CourseSummaryView } from "@/lib/api/courses";
export default function CloneCoursePage() {
  const params = useParams();
  const router = useRouter();
  const courseId = params.courseId as string;
  const [cloned, setCloned] = useState<CourseSummaryView | null>(null);
  const [cloning, setCloning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleClone = async () => {
    setError(null);
    setCloning(true);
    try {
      const data = await cloneCourse(courseId);
      setCloned(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to clone course.");
    } finally {
      setCloning(false);
    }
  };

  return (
    <div className="min-h-screen bg-background p-4 md:p-8">
      <div className="max-w-2xl mx-auto">
        <PageHeader
          eyebrow="Clone course"
          title="Clone course"
          description="Create a copy of this course with all its modules and lessons."
        />

        <div className="bg-white rounded-xl shadow p-6 md:p-8">
          <div className="space-y-6">
            {error && (
              <div className="p-3 rounded-md bg-red-50 border border-red-100 text-red-700 text-sm">
                {error}
              </div>
            )}

            {cloning ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 size={24} className="animate-spin" />
                <span className="ml-2 text-sm text-gray-600">Cloning course…</span>
              </div>
            ) : cloned ? (
              <div className="p-4 rounded-xl bg-green-50 border border-green-100">
                <div className="flex items-start gap-3">
                  <div className="flex-shrink-0">
                    <CheckCircle2 size={24} className="text-green-600" />
                  </div>
                  <div>
                    <h2 className="text-lg font-semibold">Course cloned</h2>
                    <p className="text-sm text-gray-600 mt-1">
                      A copy of the course has been created with all its modules and lessons.
                    </p>
                  </div>
                </div>
                <div className="mt-4 p-3 rounded-md bg-white border">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium text-gray-600">New course:</span>
                    <span className="text-sm font-semibold">{cloned.title}</span>
                  </div>
                  <div className="mt-1 flex items-center gap-2">
                    <span className="text-xs text-gray-500">ID:</span>
                    <span className="text-xs font-mono text-gray-400">{cloned.id}</span>
                  </div>
                </div>
                <div className="mt-6 flex gap-3">
                  <button
                    type="button"
                    className="button button-primary"
                    onClick={() => router.push(`/courses/${cloned.id}`)}
                  >
                    <ArrowLeft size={16} />Go to new course
                  </button>
                  <button
                    type="button"
                    className="button button-ghost"
                    onClick={() => router.push(`/courses/${courseId}`)}
                  >
                    Back to original
                  </button>
                </div>
              </div>
            ) : (
              <div>
                <h2 className="text-lg font-semibold mb-4">Clone this course</h2>
                <p className="text-sm text-muted mb-4">
                  Cloning will create a new course with the same modules and lessons. The cloned
                  course will be owned by you and can be edited independently.
                </p>

                <div className="flex gap-3">
                  <button
                    type="button"
                    className="button button-primary"
                    disabled={cloning}
                    onClick={handleClone}
                  >
                    {cloning ? (
                      <Loader2 size={16} className="animate-spin" />
                    ) : (
                      <Copy size={16} />
                    )}
                    Clone course
                  </button>
                  <button
                    type="button"
                    className="button button-ghost"
                    onClick={() => router.push(`/courses/${courseId}`)}
                  >
                    <ArrowLeft size={16} />Cancel
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
