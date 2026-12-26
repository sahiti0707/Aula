"use client";

import { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import { Plus, Trash2, Search, Users, UserPlus, Loader2 } from "lucide-react";
import Link from "next/link";
import { useDemo } from "@/components/providers/demo-provider";
import { PageHeader } from "@/components/ui/page-header";
import { EmptyState } from "@/components/ui/empty-state";
import { Modal } from "@/components/ui/modal";
import { Badge } from "@/components/ui/badge";
import type { ClassroomMember } from "@/lib/types";

export default function ClassroomDetailPage() {
  const params = useParams();
  const classroomId = params.classroomId as string;
  const {
    role,
    classrooms,
    listClassrooms,
    classroomMembers,
    classroomMembersTotal,
    addClassroomMember,
    bulkAddClassroomMembers,
    removeClassroomMember,
    listClassroomMembers,
  } = useDemo();
  const PAGE_SIZE = 20;
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(0);
  // Starts true so the initial load shows a spinner without setState-in-effect.
  const [isLoading, setIsLoading] = useState(true);
  const [showAddMember, setShowAddMember] = useState(false);
  const [showBulkAdd, setShowBulkAdd] = useState(false);
  const [bulkUserIds, setBulkUserIds] = useState("");
  const [singleUserId, setSingleUserId] = useState("");

  const classroom = classrooms.find((c) => c.id === classroomId);

  useEffect(() => {
    if (!classroomId) return;
    let cancelled = false;
    // Load the classroom list (for direct navigation) and its roster page.
    // While searching, load the largest supported page so the filter covers
    // the whole roster; otherwise load the current pagination window.
    listClassrooms();
    // Roster search is server-side; pagination applies to the filtered set.
    listClassroomMembers(classroomId, PAGE_SIZE, page * PAGE_SIZE, query || undefined).finally(
      () => {
        if (!cancelled) setIsLoading(false);
      },
    );
    return () => {
      cancelled = true;
    };
     
  }, [classroomId, page, query, listClassrooms, listClassroomMembers]);

  const pageCount = Math.max(1, Math.ceil(classroomMembersTotal / PAGE_SIZE));

  function handleCsvImport(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const text = String(reader.result ?? "");
      // Accept a plain list or a CSV with an optional header row.
      const ids = text
        .split(/\r?\n/)
        .map((row) => row.split(",")[0].trim())
        .filter((cell) => cell && cell.toLowerCase() !== "user_id" && cell.toLowerCase() !== "email");
      setBulkUserIds((current) =>
        [current.trim(), ids.join("\n")].filter(Boolean).join("\n"),
      );
    };
    reader.readAsText(file);
    // Allow re-selecting the same file.
    event.target.value = "";
  }

  const canManage = role === "faculty" || role === "admin";

  const filteredMembers = classroomMembers.filter((m) =>
    m.name.toLowerCase().includes(query.toLowerCase()) ||
    m.email.toLowerCase().includes(query.toLowerCase())
  );

  async function handleAddMember() {
    if (!singleUserId.trim()) return;
    try {
      await addClassroomMember(classroomId, singleUserId);
      setSingleUserId("");
      await listClassroomMembers(classroomId);
    } catch (error) {
      // Error already notified by provider
    }
  }

  async function handleBulkAdd() {
    if (!bulkUserIds.trim()) return;
    const userIds = bulkUserIds
      .split(/[,\n]/)
      .map((id) => id.trim())
      .filter(Boolean);
    try {
      await bulkAddClassroomMembers(classroomId, userIds);
      setBulkUserIds("");
      await listClassroomMembers(classroomId);
    } catch (error) {
      // Error already notified by provider
    }
  }

  async function handleRemoveMember(userId: string, name: string) {
    if (!confirm(`Remove "${name}" from this classroom?`)) return;
    try {
      await removeClassroomMember(classroomId, userId);
      await listClassroomMembers(classroomId);
    } catch (error) {
      // Error already notified by provider
    }
  }

  if (!classroom) {
    return (
      <div className="space-y-6">
        <PageHeader
          eyebrow="Classrooms"
          title="Classroom Not Found"
          description="The classroom you're looking for doesn't exist or you don't have access to it."
        />
        <EmptyState
          icon={Users}
          title="Classroom Not Found"
          description="This classroom may have been deleted or you don't have access to it."
          action={
            <Link href="/classrooms" className="button button-primary">
              Back to Classrooms
            </Link>
          }
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Classroom"
        title={classroom.name}
        description="Manage students and course materials for this classroom."
        actions={
          canManage ? (
            <div className="flex items-center gap-3">
              <button
                type="button"
                className="button button-primary"
                onClick={() => setShowAddMember(true)}
              >
                <UserPlus size={17} />
                Add Student
              </button>
              <button
                type="button"
                className="button button-secondary"
                onClick={() => setShowBulkAdd(true)}
              >
                <Plus size={17} />
                Bulk Add
              </button>
            </div>
          ) : null
        }
      />

      <div className="flex flex-wrap gap-2 mb-6">
        <label className="inline-search">
          <Search size={17} />
          <input
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(0);
            }}
            placeholder="Search students"
            className="input"
          />
        </label>
      </div>

      <div className="results-meta">
        <span>
          {classroomMembersTotal} {classroomMembersTotal === 1 ? "student" : "students"}
          {query ? " matching" : ""}
        </span>
      </div>

      {filteredMembers.length > 0 ? (
        <div className="students-grid">
          {filteredMembers.map((member) => (
            <MemberCard
              key={member.id}
              member={member}
              canManage={canManage}
              onRemove={handleRemoveMember}
            />
          ))}
        </div>
      ) : (
        <EmptyState
          icon={Users}
          title={query ? "No students found" : "No students yet"}
          description={
            query
              ? `Nothing matches "${query}". Try another keyword.`
              : canManage
                ? "Add students to this classroom to get started."
                : "No students in this classroom."
          }
          action={
            canManage ? (
              <button
                type="button"
                className="button button-primary"
                onClick={() => setShowAddMember(true)}
              >
                <UserPlus size={17} />
                Add Student
              </button>
            ) : null
          }
        />
      )}

      {isLoading && (
        <div className="flex justify-center py-8">
          <Loader2 className="w-8 h-8 animate-spin" />
        </div>
      )}

      {pageCount > 1 && (
        <div className="flex items-center justify-between pt-2">
          <span className="text-sm text-muted">
            Page {page + 1} of {pageCount}
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              className="button button-secondary button-sm"
              disabled={page === 0}
              onClick={() => {
                setIsLoading(true);
                setPage((p) => Math.max(0, p - 1));
              }}
            >
              Previous
            </button>
            <button
              type="button"
              className="button button-secondary button-sm"
              disabled={page >= pageCount - 1}
              onClick={() => {
                setIsLoading(true);
                setPage((p) => Math.min(pageCount - 1, p + 1));
              }}
            >
              Next
            </button>
          </div>
        </div>
      )}

      {showAddMember && (
        <Modal open={showAddMember} onClose={() => setShowAddMember(false)} title="Add Student">
          <div className="form-stack space-y-4">
            <label className="field">
              <span>Student User ID</span>
              <input
                value={singleUserId}
                onChange={(e) => setSingleUserId(e.target.value)}
                placeholder="Enter user ID"
                className="input"
              />
            </label>
            <div className="modal-actions">
              <button type="button" className="button button-ghost" onClick={() => setShowAddMember(false)}>
                Cancel
              </button>
              <button type="button" className="button button-primary" onClick={handleAddMember}>
                Add Student
              </button>
            </div>
          </div>
        </Modal>
      )}

      {showBulkAdd && (
        <Modal open={showBulkAdd} onClose={() => setShowBulkAdd(false)} title="Bulk Add Students">
          <div className="form-stack space-y-4">
            <label className="field">
              <span>Import from CSV</span>
              <input
                type="file"
                accept=".csv,.txt"
                onChange={handleCsvImport}
                className="input"
              />
            </label>
            <p className="text-sm text-muted">
              The CSV may contain a single column of user IDs (an optional
              &quot;user_id&quot; header is ignored). You can also paste IDs below.
            </p>
            <label className="field">
              <span>Student User IDs</span>
              <textarea
                value={bulkUserIds}
                onChange={(e) => setBulkUserIds(e.target.value)}
                rows={5}
                placeholder="Enter user IDs separated by commas or newlines"
                className="input"
              />
            </label>
            <div className="modal-actions">
              <button type="button" className="button button-ghost" onClick={() => setShowBulkAdd(false)}>
                Cancel
              </button>
              <button type="button" className="button button-primary" onClick={handleBulkAdd}>
                Add Students
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}

function MemberCard({
  member,
  canManage,
  onRemove,
}: {
  member: ClassroomMember;
  canManage: boolean;
  onRemove: (userId: string, name: string) => void;
}) {
  // The classroom roster API returns user_id only; display a readable fallback.
  const displayName = member.name || `Student ${member.user_id.slice(-6)}`;
  const displayEmail = member.email || `User ID: ${member.user_id}`;
  const displayInitials =
    member.initials || member.user_id.slice(-2).toUpperCase();
  return (
    <article className="member-card border rounded-xl p-4 flex items-center justify-between hover:border-brand transition-colors group">
      <div className="flex items-center gap-3 flex-1">
        <div className="w-10 h-10 rounded-lg flex items-center justify-center bg-brand-soft border border-brand/30">
          <span className="text-sm font-semibold">{displayInitials}</span>
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold leading-tight">{displayName}</h3>
          <p className="text-sm text-muted-dark">{displayEmail}</p>
          <Badge tone="blue" className="text-xs">
            {member.role}
          </Badge>
        </div>
      </div>
      <div className="flex items-center gap-2">
        <button
          type="button"
          className="flex items-center gap-2 text-xs text-muted hover:text-brand transition-colors"
          onClick={() => onRemove(member.user_id, displayName)}
          disabled={!canManage}
        >
          <Trash2 size={14} />
          <span>Remove</span>
        </button>
      </div>
    </article>
  );
}