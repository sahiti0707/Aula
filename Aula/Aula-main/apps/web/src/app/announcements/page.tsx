"use client";

import { useEffect, useState } from "react";
import { Megaphone, Pin, Plus, Trash2 } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { EmptyState } from "@/components/ui/empty-state";
import { PageHeader } from "@/components/ui/page-header";
import {
  createAnnouncement,
  deleteAnnouncement,
  listAnnouncements,
  patchAnnouncement,
  type Announcement,
} from "@/lib/api/announcements";

export default function AnnouncementsPage() {
  const { role, workspaceId, notify } = useDemo();
  const canManage = role !== "student";
  const [items, setItems] = useState<Announcement[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [posting, setPosting] = useState(false);

  useEffect(() => {
    let active = true;
    (async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await listAnnouncements(workspaceId);
        if (active) setItems(res.items);
      } catch (e) {
        if (active) setError(e instanceof Error ? e.message : "Failed to load announcements.");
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
      const res = await listAnnouncements(workspaceId);
      setItems(res.items);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load announcements.");
    } finally {
      setLoading(false);
    }
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !body.trim()) return;
    setPosting(true);
    try {
      await createAnnouncement(workspaceId, {
        title: title.trim(),
        body: body.trim(),
        status: "published",
      });
      setTitle("");
      setBody("");
      notify("Announcement posted");
      await load();
    } catch (err) {
      notify(
        "Could not post announcement",
        err instanceof Error ? err.message : "Failed",
        "error",
      );
    } finally {
      setPosting(false);
    }
  };

  const togglePin = async (a: Announcement) => {
    try {
      await patchAnnouncement(workspaceId, a.id, { pinned: !a.pinned });
      await load();
    } catch (err) {
      notify("Update failed", err instanceof Error ? err.message : "Failed", "error");
    }
  };

  const remove = async (id: string) => {
    try {
      await deleteAnnouncement(workspaceId, id);
      notify("Announcement deleted");
      await load();
    } catch (err) {
      notify("Delete failed", err instanceof Error ? err.message : "Failed", "error");
    }
  };

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Workspace"
        title="Announcements"
        description="Workspace-wide updates for learners and staff."
      />
      {canManage && (
        <form onSubmit={submit} className="panel form-stack" style={{ padding: 20 }}>
          <h3 style={{ margin: 0 }}>New announcement</h3>
          <label className="field">
            <span>Title</span>
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Announcement title"
            />
          </label>
          <label className="field">
            <span>Message</span>
            <textarea
              value={body}
              onChange={(e) => setBody(e.target.value)}
              rows={4}
              placeholder="Write an update…"
            />
          </label>
          <div>
            <button
              className="button button-primary"
              type="submit"
              disabled={posting || !title.trim() || !body.trim()}
            >
              <Plus size={16} /> {posting ? "Posting…" : "Publish announcement"}
            </button>
          </div>
        </form>
      )}

      {error ? <p style={{ color: "#b42318" }}>{error}</p> : null}
      {loading ? <p className="text-sm text-muted">Loading announcements…</p> : null}
      {!loading && items.length === 0 ? (
        <EmptyState
          icon={Megaphone}
          title="No announcements yet"
          description="Workspace announcements will appear here."
        />
      ) : (
        <div className="discussion-section">
          {items.map((a) => (
            <article className="discussion-post" key={a.id}>
              <div className="avatar" aria-hidden="true" style={{ display: "grid", placeItems: "center" }}>
                <Megaphone size={16} />
              </div>
              <div style={{ flex: 1 }}>
                <strong>
                  {a.pinned ? "📌 " : ""}{a.title}
                  <small>{new Date(a.created_at).toLocaleString()}</small>
                </strong>
                <p>{a.body}</p>
                {canManage && (
                  <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
                    <button
                      type="button"
                      className="button button-ghost"
                      onClick={() => togglePin(a)}
                    >
                      <Pin size={14} /> {a.pinned ? "Unpin" : "Pin"}
                    </button>
                    <button
                      type="button"
                      className="button button-ghost"
                      onClick={() => remove(a.id)}
                    >
                      <Trash2 size={14} /> Delete
                    </button>
                  </div>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
