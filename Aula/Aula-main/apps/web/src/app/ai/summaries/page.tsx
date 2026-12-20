"use client";

import { useCallback, useEffect, useState } from "react";
import { Check, FileText, Loader2, Sparkles, X } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { ensureBackendSession } from "@/lib/api/client";
import { EmptyState } from "@/components/ui/empty-state";
import { PageHeader } from "@/components/ui/page-header";
import {
  type AISummary,
  type BackendCourse,
  generateSummary,
  listBackendCourses,
  listSummaries,
  publishSummary,
  updateSummary,
} from "@/lib/api/summaries";

export default function AISummariesPage() {
  const { role } = useDemo();
  const isFaculty = role === "faculty" || role === "admin";
  const [courses, setCourses] = useState<BackendCourse[]>([]);
  const [selectedCourseId, setSelectedCourseId] = useState<string>("");
  const [summaries, setSummaries] = useState<AISummary[]>([]);
  const [editing, setEditing] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadSummaries = useCallback(async (courseId: string) => {
    setLoading(true);
    setError(null);
    try {
      setSummaries(await listSummaries(courseId));
    } catch (err) {
      setSummaries([]);
      setError(err instanceof Error ? err.message : "Failed to load summaries");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        await ensureBackendSession(role);
        const items = await listBackendCourses();
        if (!active) return;
        setCourses(items);
        if (items.length > 0) {
          setSelectedCourseId(items[0].id);
          await loadSummaries(items[0].id);
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load courses");
      }
    })();
    return () => {
      active = false;
    };
  }, [loadSummaries]);

  async function onCourseChange(courseId: string) {
    setSelectedCourseId(courseId);
    await loadSummaries(courseId);
  }

  async function onGenerate() {
    if (!selectedCourseId) return;
    setLoading(true);
    setError(null);
    try {
      await generateSummary(selectedCourseId, { title: "Lesson summary" });
      await loadSummaries(selectedCourseId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Generation failed");
      setLoading(false);
    }
  }

  async function onSave(summary: AISummary) {
    const content = editing[summary.id];
    if (content === undefined) return;
    try {
      await updateSummary(summary.id, { content });
      setEditing((prev) => {
        const next = { ...prev };
        delete next[summary.id];
        return next;
      });
      await loadSummaries(selectedCourseId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Save failed");
    }
  }

  async function onPublish(summary: AISummary) {
    try {
      await publishSummary(summary.id);
      await loadSummaries(selectedCourseId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Publish failed");
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="AI assistance"
        title="Lesson summaries"
        description={
          isFaculty
            ? "Generate summaries from course material, edit them, and publish to learners."
            : "Summaries published by your instructor for your courses."
        }
        actions={
          isFaculty ? (
            <button
              type="button"
              className="button button-primary"
              onClick={onGenerate}
              disabled={!selectedCourseId || loading}
            >
              <Sparkles size={17} />
              Generate summary
            </button>
          ) : null
        }
      />

      {courses.length > 0 && (
        <label className="field max-w-sm">
          <span>Course</span>
          <select
            value={selectedCourseId}
            onChange={(event) => onCourseChange(event.target.value)}
            className="input"
          >
            {courses.map((course) => (
              <option key={course.id} value={course.id}>
                {course.title}
              </option>
            ))}
          </select>
        </label>
      )}

      {error && (
        <div className="panel text-sm" role="alert">
          {error}
        </div>
      )}

      {loading && (
        <div className="flex justify-center py-6">
          <Loader2 className="w-6 h-6 animate-spin" />
        </div>
      )}

      {!loading && summaries.length === 0 && (
        <EmptyState
          icon={FileText}
          title="No summaries yet"
          description={
            isFaculty
              ? "Generate a summary from your course material to get started."
              : "Your instructor hasn’t published any summaries for this course."
          }
        />
      )}

      <div className="space-y-3">
        {summaries.map((summary) => (
          <article key={summary.id} className="panel">
            <div className="flex items-start justify-between gap-3 mb-2">
              <h3 className="font-semibold">{summary.title}</h3>
              <span className="badge border">{summary.status}</span>
            </div>
            {isFaculty && summary.status === "draft" ? (
              <>
                <textarea
                  className="input w-full"
                  rows={4}
                  value={editing[summary.id] ?? summary.content}
                  onChange={(event) =>
                    setEditing((prev) => ({ ...prev, [summary.id]: event.target.value }))
                  }
                />
                <div className="flex gap-2 mt-3">
                  <button
                    type="button"
                    className="button button-secondary button-sm"
                    onClick={() => onSave(summary)}
                  >
                    <Check size={15} /> Save
                  </button>
                  <button
                    type="button"
                    className="button button-primary button-sm"
                    onClick={() => onPublish(summary)}
                  >
                    Publish
                  </button>
                </div>
              </>
            ) : (
              <p className="text-sm">{summary.content}</p>
            )}
          </article>
        ))}
      </div>
    </div>
  );
}
