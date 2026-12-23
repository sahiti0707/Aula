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

  const loadMaterials = async () => {
    if (!courseId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await listMaterials(courseId);
      setMaterials(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load materials.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMaterials();
  }, [courseId]);

  const visibleMaterials = materials.filter((item) => {
    const matchesQuery = `${item.title} ${item.description ?? ""}`.toLowerCase().includes(query.toLowerCase());
    const matchesTab = activeTab === "all" || item.materialType === activeTab;
    return matchesQuery && matchesTab;
  });

  const canPost = role === "faculty" || role === "admin";

  // Group materials by module
  const materialsByModule = new Map<string, MaterialPublic[]>();
  const noModuleMaterials: MaterialPublic[] = [];

  visibleMaterials.forEach((m) => {
    if (m.moduleId) {
      if (!materialsByModule.has(m.moduleId)) materialsByModule.set(m.moduleId, []);
      materialsByModule.get(m.moduleId)!.push(m);
    } else {
      noModuleMaterials.push(m);
    }
  });

  const getModuleTitle = (moduleId: string | undefined) => {
    if (!moduleId) return "No topic";
    const mod = modules?.find((m) => m.id === moduleId);
    return mod ? mod.title : "No topic";
  };

  const filterTypes = ["all", "file", "link", "youtube", "text"] as const;

  const handleCreate = async (input: {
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
  }) => {
    setLoading(true);
    setError(null);
    try {
      const created = await createMaterial(courseId, {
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
      setMaterials((prev) => [created, ...prev]);
      setShowCreate(false);
      setEditingMaterial(null);
      notify("Material posted", "Your material is now available to learners.", "success");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to post material.");
    } finally {
      setLoading(false);
    }
  };

  const handleUpdate = async (materialId: string, changes: MaterialUpdateRequest) => {
    setLoading(true);
    setError(null);
    try {
      const updated = await updateMaterial(materialId, changes);
      setMaterials((prev) => prev.map((m) => (m.id === materialId ? updated : m)));
      setEditingMaterial(null);
      notify("Material updated", "Your changes have been saved.", "success");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update material.");
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (materialId: string) => {
    if (!confirm("Are you sure you want to delete this material?")) return;
    setLoading(true);
    setError(null);
    try {
      await deleteMaterial(materialId);
      setMaterials((prev) => prev.filter((m) => m.id !== materialId));
      notify("Material deleted", "The material has been removed.", "success");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete material.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Classwork"
        title="Materials"
        description={
          role === "student"
            ? "Course materials and resources shared by your instructor."
            : "Post materials, links, videos, and text for your learners."
        }
        actions={
          canPost ? (
            <div className="flex items-center gap-3">
              <button
                type="button"
                className="button button-outline"
                onClick={() => setActiveTab("all")}
              >
                <FilterIcon size={16} />
                Filter
              </button>
              <button
                type="button"
                className="button button-primary"
                onClick={() => setShowCreate(true)}
              >
                <Plus size={17} />
                Create
              </button>
            </div>
          ) : null
        }
      />

      {error && (
        <div className="p-3 rounded-md bg-red-50 border border-red-100 text-red-700 text-sm mb-4">
          {error}
        </div>
      )}

      {/* Filter chips */}
      <div className="flex flex-wrap gap-2">
        {filterTypes.map((type) => (
          <button
            key={type}
            type="button"
            onClick={() => setActiveTab(type)}
            className={cn(
              "px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors",
              activeTab === type
                ? "bg-brand text-white border-brand"
                : "border-line text-muted-dark hover:bg-surface-subtle",
            )}
          >
            {type === "all" ? "All" : TYPE_LABELS[type]}
          </button>
        ))}
      </div>

      <div className="results-meta">
        <span>
          {visibleMaterials.length} {visibleMaterials.length === 1 ? "material" : "materials"}
        </span>
      </div>

      {/* Materials organized by topic/module */}
      <div className="space-y-4">
        {noModuleMaterials.length > 0 && (
          <TopicSection title="No topic" moduleId={undefined} materials={noModuleMaterials} canPost={canPost} onEdit={setEditingMaterial} onDelete={handleDelete} />
        )}

        {Array.from(materialsByModule.entries()).map(([moduleId, moduleMaterials]) => (
          <TopicSection
            key={moduleId}
            title={getModuleTitle(moduleId)}
            moduleId={moduleId}
            materials={moduleMaterials}
            canPost={canPost}
            onEdit={setEditingMaterial}
            onDelete={handleDelete}
          />
        ))}

        {visibleMaterials.length === 0 && (
          <EmptyState
            icon={Search}
            title={query ? "No materials found" : "No materials yet"}
            description={
              query
                ? `Nothing matches “${query}”. Try another keyword.`
                : canPost
                  ? "Post your first material to share it with learners."
                  : "Your instructor hasn’t posted any materials yet."
            }
            action={
              canPost && !query ? (
                <button type="button" className="button button-primary" onClick={() => setShowCreate(true)}>
                  <Plus size={17} />
                  Create material
                </button>
              ) : null
            }
          />
        )}
      </div>

      {/* Create/Edit Material Dialog */}
      {showCreate || editingMaterial !== null ? (
        <MaterialCreateDialog
          open={showCreate || editingMaterial !== null}
          onClose={() => { setShowCreate(false); setEditingMaterial(null); } }
          courses={courses}
          modules={modules}
          initialMaterial={editingMaterial ?? null}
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
  materials,
  canPost,
  onEdit,
  onDelete,
}: {
  title: string;
  moduleId: string | undefined;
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
  canPost,
  onEdit,
  onDelete,
}: {
  material: MaterialPublic;
  canPost: boolean;
  onEdit: () => void;
  onDelete: () => void;
}) {
  const isLinkOrYoutube = material.materialType === "link" || material.materialType === "youtube";
  const iconColor = TYPE_COLORS[material.materialType] || "border-line";

  return (
    <article className="material-card border rounded-xl p-4 hover:border-brand transition-colors group">
      <div className="flex items-start justify-between gap-3 mb-2">
        <div className="flex items-center gap-3">
          <MaterialTypeIcon materialType={material.materialType} />
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold leading-tight truncate">{material.title}</h3>
            {material.description && (
              <p className="text-sm text-muted-dark mt-1 line-clamp-2">{material.description}</p>
            )}
            <div className="flex items-center gap-2 mt-2 text-xs text-muted">
              <span>{TYPE_LABELS[material.materialType]}</span>
              {material.contentType && <span>•</span>}
              {material.contentType && <span>{material.contentType}</span>}
              {material.sizeBytes > 0 && <span>• {(material.sizeBytes / 1024).toFixed(0)} KB</span>}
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
      {isLinkOrYoutube && material.externalUrl && (
        <a href={material.externalUrl} target="_blank" rel="noopener noreferrer" className="button button-ghost w-fit py-1.5 px-3 text-xs font-medium mt-2 hover:bg-surface-subtle">
          <Link2 size={14} className="mr-1.5" />
          Open link
        </a>
      )}

      {/* File download */}
      {material.materialType === "file" && (
        <button className="button button-ghost w-fit py-1.5 px-3 text-xs font-medium mt-2 hover:bg-surface-subtle">
          <Download size={14} className="mr-1.5" />
          Download
        </button>
      )}

      <div className="mt-3 pt-3 border-t border-line flex items-center justify-between text-xs text-muted">
        <span>Posted {formatDate(material.createdAt)}</span>
        <span>by instructor</span>
      </div>
    </article>
  );
}

/* ---------- Create/Edit Dialog ---------- */

function MaterialCreateDialog({
  open,
  onClose,
  courses,
  modules,
  initialMaterial,
  onSave,
}: {
  open: boolean;
  onClose: () => void;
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
  }) => void;
}) {
  const [materialType, setMaterialType] = useState<"file" | "link" | "youtube" | "text">("file");
  const [form, setForm] = useState({
    courseId: courses[0]?.id ?? "",
    moduleId: "",
    lessonId: "",
    title: initialMaterial?.title ?? "",
    description: initialMaterial?.description ?? "",
    externalUrl: initialMaterial?.externalUrl ?? "",
    storageKey: initialMaterial?.storageKey ?? "",
    sizeBytes: initialMaterial?.sizeBytes ?? 0,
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

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    if (!form.title.trim()) return;

    const input = {
      courseId: form.courseId,
      moduleId: form.moduleId || null,
      lessonId: form.lessonId || null,
      title: form.title.trim(),
      description: form.description.trim() || null,
      materialType: materialType,
      contentType: selectedFile?.type || null,
      sizeBytes: selectedFile ? selectedFile.size : form.sizeBytes,
      storageKey: selectedFile ? `materials/${Date.now()}-${selectedFile.name.replace(/\s+/g, "_")}` : form.storageKey || null,
      externalUrl: materialType === "link" || materialType === "youtube" ? form.externalUrl || null : null,
    };
    onSave(input);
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
          <button type="button" className="button button-ghost" onClick={onClose}>
            Cancel
          </button>
          <button
            type="submit"
            form="material-form"
            className="button button-primary"
            disabled={!form.title.trim() || (materialType === "file" && !selectedFile && !form.storageKey) || (materialType !== "file" && materialType !== "text" && !form.externalUrl)}
          >
            {isEditing ? "Save changes" : "Post"}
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
