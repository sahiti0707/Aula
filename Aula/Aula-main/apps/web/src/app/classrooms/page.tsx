"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { Plus, Search, Users, Trash2, ChevronRight } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { PageHeader } from "@/components/ui/page-header";
import { EmptyState } from "@/components/ui/empty-state";
import { Badge } from "@/components/ui/badge";
import type { Classroom } from "@/lib/types";
import { formatDate } from "@/lib/utils";

export default function ClassroomsPage() {
  const { role, classrooms, listClassrooms, createClassroom, deleteClassroom } = useDemo();
  const [query, setQuery] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    listClassrooms();
  }, []);

  const filteredClassrooms = classrooms.filter((c) =>
    c.name.toLowerCase().includes(query.toLowerCase())
  );

  const canCreate = role === "faculty" || role === "admin";

  async function handleDelete(classroomId: string, classroomName: string) {
    if (!confirm(`Are you sure you want to delete "${classroomName}"?`)) return;
    await deleteClassroom(classroomId);
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Classroom Management"
        title="Classrooms"
        description={
          role === "student"
            ? "Your classrooms. Click a classroom to view its roster."
            : "Manage your classrooms. Create new classrooms and manage student rosters."
        }
        actions={
          canCreate ? (
            <button
              type="button"
              className="button button-primary"
              onClick={() => {
                const name = prompt("Enter classroom name:");
                if (name) {
                  createClassroom(name).then(() => setIsLoading(false));
                  setIsLoading(true);
                }
              }}
            >
              <Plus size={17} />
              Create Classroom
            </button>
          ) : null
        }
      />

      <div className="flex flex-wrap gap-2 mb-6">
        <label className="inline-search">
          <Search size={17} />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search classrooms"
            className="input"
          />
        </label>
      </div>

      <div className="results-meta">
        <span>
          {filteredClassrooms.length} {filteredClassrooms.length === 1 ? "classroom" : "classrooms"}
        </span>
      </div>

      {filteredClassrooms.length > 0 ? (
        <div className="classrooms-grid">
          {filteredClassrooms.map((classroom) => (
            <ClassroomCard
              key={classroom.id}
              classroom={classroom}
              canManage={canCreate}
              onDelete={handleDelete}
            />
          ))}
        </div>
      ) : (
        <EmptyState
          icon={Search}
          title={query ? "No classrooms found" : "No classrooms yet"}
          description={
            query
              ? `Nothing matches "${query}". Try another keyword.`
              : canCreate
                ? "Create your first classroom to get started."
                : "No classrooms available."
          }
          action={
            canCreate && !query ? (
              <button
                type="button"
                className="button button-primary"
                onClick={() => {
                  const name = prompt("Enter classroom name:");
                  if (name) {
                    createClassroom(name).then(() => setIsLoading(false));
                    setIsLoading(true);
                  }
                }}
              >
                <Plus size={17} />
                Create Classroom
              </button>
            ) : null
          }
        />
      )}

      {isLoading && (
        <div className="flex justify-center py-8">
          <div className="flex flex-col items-center gap-2">
            <div className="w-8 h-8 border-2 border-brand border-t-transparent rounded-full animate-spin"></div>
            <p className="text-sm text-muted">Loading...</p>
          </div>
        </div>
      )}
    </div>
  );
}

function ClassroomCard({
  classroom,
  canManage,
  onDelete,
}: {
  classroom: Classroom;
  canManage: boolean;
  onDelete: (id: string, name: string) => void;
}) {
  return (
    <article className="classroom-card border rounded-xl overflow-hidden hover:border-brand transition-colors">
      <div className="p-5 flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg flex items-center justify-center bg-brand-soft border border-brand/30">
            <Users size={20} className="text-brand" />
          </div>
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold leading-tight truncate">{classroom.name}</h3>
            <p className="text-sm text-muted-dark mt-1">
              Created {formatDate(classroom.created_at)}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Badge tone="blue">Active</Badge>
          {canManage && (
            <button
              type="button"
              className="icon-button text-xs p-1.5 text-red hover:bg-red-soft"
              onClick={() => onDelete(classroom.id, classroom.name)}
              aria-label="Delete classroom"
            >
              <Trash2 size={14} />
            </button>
          )}
        </div>
      </div>
      <Link
        href={`/classrooms/${classroom.id}`}
        className="flex items-center justify-between py-3 px-5 border-t border-line hover:bg-surface-subtle transition-colors"
      >
        <span className="text-sm font-medium">View roster</span>
        <ChevronRight size={14} className="text-muted" />
      </Link>
    </article>
  );
}