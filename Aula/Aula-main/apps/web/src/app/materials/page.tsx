"use client";

import { useEffect, useMemo, useState } from "react";
import {
  CheckCircle2,
  CloudUpload,
  Copy,
  Download,
  FileText,
  Image as ImageIcon,
  Link2,
  MoreHorizontal,
  PlayCircle,
  Plus,
  Search,
  Trash2,
  Pencil,
  Video,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { EmptyState } from "@/components/ui/empty-state";
import { PageHeader } from "@/components/ui/page-header";
import { cn, formatDate } from "@/lib/utils";
import type { Material } from "@/lib/types";
import {
  listMaterials,
  getMaterial,
  createMaterial,
  updateMaterial,
  deleteMaterial,
  type MaterialPublic,
  type MaterialCreateRequest,
  type MaterialUpdateRequest,
} from "@/lib/api/materials";

import { presignDownload, presignUpload, uploadFileToSignedUrl } from "@/lib/api/storage";


const TYPE_ICONS: Record<string, typeof FileText> = {
  file: FileText,
  link: Link2,
  youtube: PlayCircle,
  text: CheckCircle2,
};

const TYPE_LABELS: Record<string, string> = {
  file: "File",
  link: "Link",
  youtube: "YouTube video",
  text: "Text description",
};

const TYPE_COLORS: Record<string, string> = {
  file: "border-brand",
  link: "border-blue-soft",
  youtube: "border-red-soft",
  text: "border-purple-soft",
};

const materialTypes: ReadonlyArray<{
  id: "file" | "link" | "youtube" | "text";
  label: string;
  icon: typeof CloudUpload;
}> = [
  { id: "file", label: "File", icon: CloudUpload },
  { id: "link", label: "Link", icon: Link2 },
  { id: "youtube", label: "YouTube", icon: PlayCircle },
  { id: "text", label: "Text", icon: CheckCircle2 },
];

function MaterialTypeIcon({ materialType }: { materialType: string }) {
  const Icon = TYPE_ICONS[materialType] || FileText;
  return <div className="w-8 h-8 rounded-lg flex items-center justify-center bg-surface-subtle border border-line"><Icon size={18} /></div>;
}

export default function MaterialsPage() {
  const {
    role,
    workspaceId,
    courses,
    modules,
    notify,
  } = useDemo();
  const [query, setQuery] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [editingMaterial, setEditingMaterial] = useState<MaterialPublic | null>(null);
  const [activeTab, setActiveTab] = useState<"all" | "file" | "link" | "youtube" | "text">("all");
  const [materials, setMaterials] = useState<MaterialPublic[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [courseId, setCourseId] = useState(courses[0]?.id ?? "");

  useEffect(() => {
    if (!courseId) return;
    let active = true;
    (async () => {
      setLoading(true);
      setError(null);
      try {
        const data = await listMaterials(workspaceId, courseId);
        if (active) setMaterials(data);
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load materials.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => { active = false; };
  }, [courseId]);

  const loadMaterials = async () => {
    if (!courseId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await listMaterials(workspaceId, courseId);
      setMaterials(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load materials.");
    } finally {
      setLoading(false);
    }
  };

  const visibleMaterials = materials.filter((item) => {
    const matchesQuery = `${item.title} ${item.description ?? ""}`.toLowerCase().includes(query.toLowerCase());
    const matchesTab = activeTab === "all" || item.material_type === activeTab;
    return matchesQuery && matchesTab;
  });

  const canPost = role === "faculty" || role === "admin";

  const handleCreate = async (input: MaterialCreateRequest) => {
    try {
      await createMaterial(workspaceId, input);
      notify("Material posted", "Your material is now visible to the class.");
      await loadMaterials();
    } catch (err) {
      notify("Could not post material", err instanceof Error ? err.message : "Upload failed.", "error");
    }
  };

  const handleUpdate = async (id: string, input: MaterialUpdateRequest) => {
    try {
      await updateMaterial(workspaceId, id, input);
      notify("Material updated");
      await loadMaterials();
    } catch (err) {
      notify("Could not update material", err instanceof Error ? err.message : "Update failed.", "error");
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await deleteMaterial(workspaceId, id);
      notify("Material deleted");
      await loadMaterials();
    } catch (err) {
      notify("Could not delete material", err instanceof Error ? err.message : "Delete failed.", "error");
    }
  };

  // Group materials by module
  const materialsByModule = new Map<string, MaterialPublic[]>();
  const noModuleMaterials: MaterialPublic[] = [];

  visibleMaterials.forEach((m) => {
    if (m.module_id) {
      const list = materialsByModule.get(m.module_id) || [];
      list.push(m);
      materialsByModule.set(m.module_id, list);
    } else {
      noModuleMaterials.push(m);
    }
  });

  const groupedSections: { moduleId: string | undefined; title: string; items: MaterialPublic[] }[] = [];
  materialsByModule.forEach((items, moduleId) => {
    const mod = modules.find((mo) => mo.id === moduleId);
    groupedSections.push({ moduleId, title: mod?.title || "Untitled topic", items });
  });
  if (noModuleMaterials.length > 0) {
    groupedSections.push({ moduleId: undefined, title: "General", items: noModuleMaterials });
  }

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Teaching workspace"
        title="Materials"
        description="Share class materials, links, and videos organized by topic. Learners see what you post, in one place."
        actions={
          canPost ? (
            <button className="button button-primary" type="button" onClick={() => { setEditingMaterial(null); setShowCreate(true); }}>
              <Plus size={17} />
              Create
            </button>
          ) : null
        }
      />

      <div className="toolbar">
        <label className="search-field" aria-label="Search materials">
          <Search size={17} />
          <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search materials" />
        </label>
        <div className="toolbar-actions flex-wrap">
          <select className="button button-secondary" value={courseId} onChange={(e) => setCourseId(e.target.value)} aria-label="Filter by course">
            {courses.map((course) => (
              <option key={course.id} value={course.id}>
                {course.code} · {course.title}
              </option>
            ))}
          </select>
          <button className="button button-secondary" type="button" onClick={() => notify("Filters", "More filters will be available here.")}>
            <FilterIcon />
            Filter
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-1 border-b border-line mb-4">
        {(["all", "file", "link", "youtube", "text"] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={cn(
              "px-3 py-2 text-sm font-medium border-b-2 transition-colors -mb-px",
              activeTab === tab
                ? "border-brand text-brand"
                : "border-transparent text-muted-dark hover:text-ink hover:border-line",
            )}
          >
            {tab === "all" ? "All" : TYPE_LABELS[tab]}
          </button>
        ))}
      </div>

      {error ? <p className="text-sm" style={{ color: "#b42318" }}>{error}</p> : null}
      {loading ? <p className="text-sm text-muted">Loading materials…</p> : null}

      {groupedSections.length > 0 ? (
        <div className="space-y-6">
          {groupedSections.map((section) => (
            <TopicSection
              key={section.moduleId ?? "general"}
              workspaceId={workspaceId}
              title={section.title}
              moduleId={section.moduleId}
              materials={section.items}
              canPost={canPost}
              onEdit={(material) => {
                setEditingMaterial(material);
                setShowCreate(true);
              }}
              onDelete={handleDelete}
            />
          ))}
        </div>
      ) : (
        <EmptyState
          icon={CloudUpload}
          title="No materials shared yet"
          description="Post notes, files, and links here so learners always know where to look."
          action={canPost ? <button className="button button-primary" type="button" onClick={() => setShowCreate(true)}><Plus size={16} />Create material</button> : undefined}
        />
      )}

      {showCreate ? (
        <MaterialCreateDialog
          open={showCreate}
          onClose={() => { setShowCreate(false); setEditingMaterial(null); }}
          workspaceId={workspaceId}
          courses={courses}
          modules={modules}
          initialMaterial={editingMaterial}
          onSave={(input) => {
            if (editingMaterial) {
              handleUpdate(editingMaterial.id, {
                title: input.title,
                description: input.description,
                moduleId: input.moduleId,
                lessonId: input.lessonId,
                materialType: input.materialType,
                contentType: input.contentType,
                sizeBytes: input.sizeBytes,
                storageKey: input.storageKey,
                externalUrl: input.externalUrl,
                status: undefined,
              });
            } else {
              handleCreate({
                courseId: input.courseId,
                moduleId: input.moduleId,
                lessonId: input.lessonId,
                title: input.title,
                description: input.description,
                materialType: input.materialType,
                contentType: input.contentType,
                sizeBytes: input.sizeBytes,
                storageKey: input.storageKey,
                externalUrl: input.externalUrl,
              });
            }
            setShowCreate(false);
            setEditingMaterial(null);
          }}
        />
      ) : null}
    </div>
  );
}

/* ---------- Topic Section ---------- */

function TopicSection({
  title,
  moduleId,
  workspaceId,
  materials,
  canPost,
  onEdit,
  onDelete,
}: {
  title: string;
  moduleId: string | undefined;
  workspaceId: string;
  materials: MaterialPublic[];
  canPost: boolean;
  onEdit: (material: MaterialPublic | null) => void;
  onDelete: (id: string) => void;
}) {
  return (
    <section className="topic-section border rounded-xl overflow-hidden">
      <div className="topic-header bg-surface-subtle border-b border-line px-4 py-3 flex items-center justify-between">
        <h3 className="font-semibold text-ink">{title}</h3>
        <span className="text-xs font-medium text-muted">{materials.length} material{materials.length !== 1 ? "s" : ""}</span>
      </div>
      <div className="p-4 space-y-3">
        {materials.map((material) => (
          <MaterialCard
            key={material.id}
            workspaceId={workspaceId}
            material={material}
            canPost={canPost}
            onEdit={() => onEdit(material)}
            onDelete={() => onDelete(material.id)}
          />
        ))}
      </div>
    </section>
  );
}

/* ---------- Material Card ---------- */

function MaterialCard({
  material,
  workspaceId,
  canPost,
  onEdit,
  onDelete,
}: {
  material: MaterialPublic;
  workspaceId: string;
  canPost: boolean;
  onEdit: () => void;
  onDelete: () => void;
}) {
  const isLinkOrYoutube = material.material_type === "link" || material.material_type === "youtube";
  const iconColor = TYPE_COLORS[material.material_type] || "border-line";

  return (
    <article className="material-card border rounded-xl p-4 hover:border-brand transition-colors group">
      <div className="flex items-start justify-between gap-3 mb-2">
        <div className="flex items-center gap-3">
          <MaterialTypeIcon materialType={material.material_type} />
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold leading-tight truncate">{material.title}</h3>
            {material.description && (
              <p className="text-sm text-muted-dark mt-1 line-clamp-2">{material.description}</p>
            )}
            <div className="flex items-center gap-2 mt-2 text-xs text-muted">
              <span>{TYPE_LABELS[material.material_type]}</span>
              {material.content_type && <span>•</span>}
              {material.content_type && <span>{material.content_type}</span>}
              {material.size_bytes > 0 && <span>• {(material.size_bytes / 1024).toFixed(0)} KB</span>}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-1">
          {canPost && (
            <button type="button" className="icon-button text-xs p-1.5" onClick={onEdit} aria-label="Edit material">
              <Pencil size={14} />
            </button>
          )}
          {canPost && (
            <button type="button" className="icon-button text-xs p-1.5 text-red-soft hover:bg-red-soft/50" onClick={onDelete} aria-label="Delete material">
              <Trash2 size={14} />
            </button>
          )}
          <button type="button" className="icon-button text-xs p-1.5" aria-label="More options">
            <MoreHorizontal size={14} />
          </button>
        </div>
      </div>

      {/* Link/YouTube action */}
      {isLinkOrYoutube && material.external_url && (
        <a href={material.external_url} target="_blank" rel="noopener noreferrer" className="button button-ghost w-fit py-1.5 px-3 text-xs font-medium mt-2 hover:bg-surface-subtle">
          <Link2 size={14} className="mr-1.5" />
          Open link
        </a>
      )}

      {/* File download */}
      {material.material_type === "file" && material.storage_key && (
        <button
          className="button button-ghost w-fit py-1.5 px-3 text-xs font-medium mt-2 hover:bg-surface-subtle"
          onClick={async () => {
            try {
              const presign = await presignDownload(workspaceId, material.storage_key!);
              window.open(presign.url, "_blank", "noopener,noreferrer");
            } catch (err) {
              alert(err instanceof Error ? err.message : "Download failed");
            }
          }}
        >
          <Download size={14} className="mr-1.5" />
          Download
        </button>
      )}

      <div className="mt-3 pt-3 border-t border-line flex items-center justify-between text-xs text-muted">
        <span>Posted {formatDate(material.created_at)}</span>
        <span>by instructor</span>
      </div>
    </article>
  );
}

/* ---------- Create/Edit Dialog ---------- */

function MaterialCreateDialog({
  open,
  onClose,
  workspaceId,
  courses,
  modules,
  initialMaterial,
  onSave,
}: {
  open: boolean;
  onClose: () => void;
  workspaceId: string;
  courses: { id: string; title: string; code: string }[];
  modules: { id: string; title: string; course_id: string }[];
  initialMaterial: MaterialPublic | null;
  onSave: (input: {
    courseId: string;
    moduleId: string | null;
    lessonId: string | null;
    title: string;
    description: string | null;
    materialType: "file" | "link" | "youtube" | "text";
    contentType: string | null;
    sizeBytes: number;
    storageKey: string | null;
    externalUrl: string | null;
  }) => Promise<void> | void;
}) {
  const [materialType, setMaterialType] = useState<"file" | "link" | "youtube" | "text">("file");
  const [form, setForm] = useState({
    courseId: courses[0]?.id ?? "",
    moduleId: "",
    lessonId: "",
    title: initialMaterial?.title ?? "",
    description: initialMaterial?.description ?? "",
    externalUrl: initialMaterial?.external_url ?? "",
    storageKey: initialMaterial?.storage_key ?? "",
    sizeBytes: initialMaterial?.size_bytes ?? 0,
  });
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const courseModules = modules?.filter((m) => m.course_id === form.courseId) ?? [];

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0] ?? null;
    if (!file) return;
    setSelectedFile(file);
    setForm((prev) => ({
      ...prev,
      title: prev.title || file.name.replace(/\.[^/.]+$/, ""),
      sizeBytes: file.size,
      storageKey: `materials/${Date.now()}-${file.name.replace(/\s+/g, "_")}`,
    }));
  };

  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!form.title.trim()) return;
    setUploadError(null);

    let storageKey = form.storageKey || null;
    let contentType = selectedFile?.type || null;
    let sizeBytes = selectedFile ? selectedFile.size : form.sizeBytes;

    try {
      if (materialType === "file" && selectedFile) {
        setUploading(true);
        const presign = await presignUpload(workspaceId, {
          filename: selectedFile.name,
          content_type: selectedFile.type || "application/octet-stream",
          size_bytes: selectedFile.size,
        });
        await uploadFileToSignedUrl(presign.url, selectedFile, presign.headers);
        storageKey = presign.storage_key;
        contentType = selectedFile.type || "application/octet-stream";
        sizeBytes = selectedFile.size;
      }

      const input = {
        courseId: form.courseId,
        moduleId: form.moduleId || null,
        lessonId: form.lessonId || null,
        title: form.title.trim(),
        description: form.description.trim() || null,
        materialType: materialType,
        contentType,
        sizeBytes,
        storageKey,
        externalUrl: materialType === "link" || materialType === "youtube" ? form.externalUrl || null : null,
      };
      await onSave(input as any);
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const isEditing = initialMaterial !== null;

  return (
    <div
      className={cn("fixed inset-0 z-50 flex items-center justify-center", open ? "" : "hidden")}
    >
      <div className="fixed inset-0 bg-black/50 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-surface border rounded-2xl p-6 w-full max-w-2xl shadow-md max-h-[90vh] flex flex-col">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">{isEditing ? "Edit material" : "Create material"}</h2>
          <button type="button" className="icon-button" onClick={onClose}>
            <span className="sr-only">Close</span>
            <span>×</span>
          </button>
        </div>

        <div className="flex-1 overflow-y-auto">
          <form id="material-form" className="form-stack space-y-5" onSubmit={handleSubmit}>
            {/* Material type selector */}
            <div className="space-y-2">
              <label className="field-label">Material type</label>
              <div className="grid grid-cols-4 gap-2">
                {materialTypes.map((t) => (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => setMaterialType(t.id)}
                    className={cn(
                      "flex flex-col items-center gap-1.5 p-3 rounded-lg border transition-colors",
                      materialType === t.id
                        ? "bg-brand-soft border-brand text-brand"
                        : "border-line text-muted-dark hover:border-brand hover:bg-brand-soft/30",
                    )}
                  >
                    <t.icon size={16} />
                    <span className="text-xs font-medium">{t.label}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Course */}
            <label className="field">
              <span>Course</span>
              <select
                value={form.courseId}
                onChange={(event) => setForm((prev) => ({ ...prev, courseId: event.target.value, moduleId: "", lessonId: "" }))}
                className="input"
              >
                {courses.map((course) => (
                  <option key={course.id} value={course.id}>
                    {course.code} · {course.title}
                  </option>
                ))}
              </select>
            </label>

            {/* Module / Topic */}
            <label className="field">
              <span>Topic (module)</span>
              <select
                value={form.moduleId}
                onChange={(event) => setForm((prev) => ({ ...prev, moduleId: event.target.value, lessonId: "" }))}
                className="input"
              >
                <option value="">No topic (course level)</option>
                {courseModules.map((module) => (
                  <option key={module.id} value={module.id}>
                    {module.title}
                  </option>
                ))}
              </select>
            </label>

            {/* Title */}
            <label className="field">
              <span>Title</span>
              <input
                value={form.title}
                onChange={(event) => setForm((prev) => ({ ...prev, title: event.target.value }))}
                placeholder="e.g. Week 3 reading"
                className="input"
              />
            </label>

            {/* Description */}
            <label className="field">
              <span>Description</span>
              <textarea
                value={form.description}
                onChange={(event) => setForm((prev) => ({ ...prev, description: event.target.value }))}
                rows={3}
                placeholder="Add a description for your learners"
                className="input"
              />
            </label>

            {/* Type-specific fields */}
            {materialType === "file" && (
              <div className="file-upload-zone border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-colors" onClick={() => {
                const input = document.getElementById("material-file-input") as HTMLInputElement | null;
                input?.click();
              }}>
                {selectedFile ? (
                  <div className="flex items-center justify-center gap-3">
                    <FileText size={24} className="text-muted-dark" />
                    <div className="text-left">
                      <div className="text-sm font-medium truncate max-w-xs">{selectedFile.name}</div>
                      <div className="text-xs text-muted">{(selectedFile.size / 1024).toFixed(1)} KB · {selectedFile.type}</div>
                    </div>
                    <button type="button" className="icon-button text-xs p-1.5 text-red-soft" onClick={(e) => {
                      e.stopPropagation();
                      setSelectedFile(null);
                      setForm((prev) => ({ ...prev, sizeBytes: 0, storageKey: "" }));
                    }}>
                      <span className="sr-only">Remove file</span>
                      <span>×</span>
                    </button>
                  </div>
                ) : (
                  <>
                    <CloudUpload size={28} className="mx-auto mb-2 text-muted-dark" />
                    <p className="text-sm font-medium">Click to upload a file</p>
                    <p className="text-xs text-muted">PDF, images, Markdown, video</p>
                  </>
                )}
                <input
                  id="material-file-input"
                  type="file"
                  className="sr-only"
                  onChange={handleFileSelect}
                  accept=".pdf,.png,.jpg,.jpeg,.md,.mp4,.txt,.doc,.docx"
                />
              </div>
            )}

            {(materialType === "link" || materialType === "youtube") && (
              <label className="field">
                <span>{materialType === "youtube" ? "YouTube URL" : "Link URL"}</span>
                <input
                  value={form.externalUrl}
                  onChange={(event) => setForm((prev) => ({ ...prev, externalUrl: event.target.value }))}
                  placeholder="https://..."
                  className="input"
                />
              </label>
            )}

            {materialType === "text" && (
              <label className="field">
                <span>Text content</span>
                <textarea
                  value={form.description}
                  onChange={(event) => setForm((prev) => ({ ...prev, description: event.target.value }))}
                  rows={6}
                  placeholder="Write your text material here…"
                  className="input"
                />
              </label>
            )}
          </form>
        </div>

        <div className="modal-actions border-t border-line pt-4">
          {uploadError ? <p className="text-sm mr-auto" style={{ color: "#b42318" }}>{uploadError}</p> : null}
          <button type="button" className="button button-ghost" onClick={onClose} disabled={uploading}>
            Cancel
          </button>
          <button
            type="submit"
            form="material-form"
            className="button button-primary"
            disabled={uploading || !form.title.trim() || (materialType === "file" && !selectedFile && !form.storageKey) || (materialType !== "file" && materialType !== "text" && !form.externalUrl)}
          >
            {uploading ? "Uploading…" : isEditing ? "Save changes" : "Post"}
          </button>
        </div>
      </div>
    </div>
  );
}

/* ---------- Small filter icon ---------- */

function FilterIcon({ size = 16 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" className="mr-1.5">
      <line x1="3" x2="21" y1="6" y2="6" />
      <line x1="7" x2="21" y1="12" y2="12" />
      <line x1="5" x2="21" y1="18" y2="18" />
    </svg>
  );
}
