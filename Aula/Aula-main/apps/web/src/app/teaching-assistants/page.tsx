"use client";

import { useEffect, useState } from "react";
import { UserPlus, ShieldCheck, Trash2, Clock } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { EmptyState } from "@/components/ui/empty-state";
import { PageHeader } from "@/components/ui/page-header";
import {
  assignTeachingAssistant,
  getTeachingAssistantPermissions,
  listTeachingAssistants,
  unassignTeachingAssistant,
  type TAAssignment,
} from "@/lib/api/teaching-assistants";

export default function TeachingAssistantsPage() {
  const { role, workspaceId, notify } = useDemo();
  const canManage = role !== "student";
  const [items, setItems] = useState<TAAssignment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [newUserId, setNewUserId] = useState("");
  const [newCourseIds, setNewCourseIds] = useState("");
  const [assigning, setAssigning] = useState(false);

  useEffect(() => {
    let active = true;
    (async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await listTeachingAssistants(workspaceId);
        if (active) setItems(res.items);
      } catch (e) {
        if (active) setError(e instanceof Error ? e.message : "Failed to load teaching assistants.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => { active = false; };
  }, [workspaceId]);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await listTeachingAssistants(workspaceId);
      setItems(res.items);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load teaching assistants.");
    } finally {
      setLoading(false);
    }
  };

  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newUserId.trim() || !newCourseIds.trim()) return;
    setAssigning(true);
    try {
      await assignTeachingAssistant(workspaceId, {
        user_id: newUserId.trim(),
        course_ids: newCourseIds.split(",").map((s) => s.trim()).filter(Boolean),
      });
      setNewUserId("");
      setNewCourseIds("");
      notify("Teaching assistant assigned");
      await load();
    } catch (err) {
      notify(
        "Could not assign TA",
        err instanceof Error ? err.message : "Failed",
        "error",
      );
    } finally {
      setAssigning(false);
    }
  };

  const handleRemove = async (userId: string) => {
    if (!window.confirm("Remove this teaching assistant?")) return;
    try {
      await unassignTeachingAssistant(workspaceId, userId);
      notify("Teaching assistant removed");
      await load();
    } catch (err) {
      notify(
        "Could not remove TA",
        err instanceof Error ? err.message : "Failed",
        "error",
      );
    }
  };

  const viewPermissions = async (userId: string) => {
    try {
      const res = await getTeachingAssistantPermissions(workspaceId, userId);
      notify(
        "TA permissions",
        `${res.permissions.join(", ")} across ${res.is_ta_for_courses.length} course(s)`,
        "info",
      );
    } catch (err) {
      notify(
        "Could not load permissions",
        err instanceof Error ? err.message : "Failed",
        "error",
      );
    }
  };

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Teaching team"
        title="Teaching Assistants"
        description="Assign members as teaching assistants for specific courses. TAs can manage materials, moderate discussions, and view assessments."
      />

      {error ? <p style={{ color: "#b42318" }}>{error}</p> : null}
      {loading ? <p className="text-sm text-muted">Loading teaching assistants…</p> : null}

      {canManage && (
        <form onSubmit={handleAssign} className="panel form-stack" style={{ padding: 20 }}>
          <h3 style={{ margin: 0 }}>Assign a teaching assistant</h3>
          <label className="field">
            <span>Member user ID</span>
            <input
              value={newUserId}
              onChange={(e) => setNewUserId(e.target.value)}
              placeholder="User ID"
            />
          </label>
          <label className="field">
            <span>Course IDs (comma-separated)</span>
            <input
              value={newCourseIds}
              onChange={(e) => setNewCourseIds(e.target.value)}
              placeholder="course-hci, course-data"
            />
          </label>
          <div>
            <button
              className="button button-primary"
              type="submit"
              disabled={assigning || !newUserId.trim() || !newCourseIds.trim()}
            >
              <UserPlus size={16} /> {assigning ? "Assigning…" : "Assign TA"}
            </button>
          </div>
        </form>
      )}

      {!loading && items.length === 0 ? (
        <EmptyState
          icon={ShieldCheck}
          title="No teaching assistants yet"
          description="Assign a member as a TA to give them course-level permissions."
        />
      ) : (
        <div className="space-y-3">
          {items.map((ta) => (
            <div
              key={ta.user_id}
              className="panel flex items-center justify-between p-4"
            >
              <div className="flex items-center gap-3">
                <UserPlus size={16} />
                <div>
                  <div className="font-medium text-ink">{ta.user_id}</div>
                  <div className="text-xs text-muted">
                    Courses: {ta.course_ids.join(", ") || "none"}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  className="button button-ghost button-sm"
                  onClick={() => viewPermissions(ta.user_id)}
                >
                  <ShieldCheck size={14} /> Permissions
                </button>
                {canManage && (
                  <button
                    type="button"
                    className="button button-ghost button-sm"
                    onClick={() => handleRemove(ta.user_id)}
                  >
                    <Trash2 size={14} /> Remove
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
