"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  Building2,
  ClipboardList,
  Loader2,
  PauseCircle,
  PlayCircle,
  ShieldAlert,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { ensureBackendSession } from "@/lib/api/client";
import {
  type AdminWorkspace,
  type AuditLog,
  type UsageDashboard,
  getWorkspaceUsage,
  listAdminWorkspaces,
  listAuditLogs,
  reactivateWorkspace,
  suspendWorkspace,
} from "@/lib/api/admin";
import { EmptyState } from "@/components/ui/empty-state";
import { PageHeader } from "@/components/ui/page-header";
import { Badge } from "@/components/ui/badge";
import { formatDateTime } from "@/lib/utils";

export default function AdminPage() {
  const { role } = useDemo();
  const [workspaces, setWorkspaces] = useState<AdminWorkspace[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [usage, setUsage] = useState<UsageDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchAdminData() {
      setLoading(true);
      setError(null);
      try {
        await ensureBackendSession(role);
        const [ws, logs, currentUsage] = await Promise.all([
          listAdminWorkspaces(),
          listAuditLogs(),
          getWorkspaceUsage(),
        ]);
        setWorkspaces(ws);
        setAuditLogs(logs);
        setUsage(currentUsage);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load admin data");
      } finally {
        setLoading(false);
      }
    }
    fetchAdminData();
  }, [role]);

  async function toggleWorkspace(workspace: AdminWorkspace) {
    try {
      if (workspace.status === "active") {
        await suspendWorkspace(workspace.id);
      } else {
        await reactivateWorkspace(workspace.id);
      }
      async function fetchAdminData() {
        setLoading(true);
        setError(null);
        try {
          await ensureBackendSession(role);
          const [ws, logs, currentUsage] = await Promise.all([
            listAdminWorkspaces(),
            listAuditLogs(),
            getWorkspaceUsage(),
          ]);
          setWorkspaces(ws);
          setAuditLogs(logs);
          setUsage(currentUsage);
        } catch (err) {
          setError(err instanceof Error ? err.message : "Failed to load admin data");
        } finally {
          setLoading(false);
        }
      }
      await fetchAdminData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Platform administration"
        title="Admin console"
        description="Manage workspaces, monitor usage against plan limits, and review the audit trail."
      />

      {error && (
        <div className="panel flex items-center gap-2 text-sm" role="alert">
          <ShieldAlert size={16} />
          {error}
          {error.toLowerCase().includes("permission") && (
            <span className="text-muted">
              (switch to the Administrator role to use this page)
            </span>
          )}
        </div>
      )}

      {loading && (
        <div className="flex justify-center py-8">
          <Loader2 className="w-8 h-8 animate-spin" />
        </div>
      )}

      {!loading && usage && (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Workspace usage</p>
              <h2>Usage & quotas</h2>
            </div>
          </div>
          {usage.warnings.length > 0 && (
            <div className="space-y-2 mb-4">
              {usage.warnings.map((warning) => (
                <div
                  key={warning}
                  className="flex items-center gap-2 rounded-lg border border-line bg-surface-subtle px-3 py-2 text-sm"
                >
                  <AlertTriangle size={15} />
                  {warning}
                </div>
              ))}
            </div>
          )}
          <div className="grid gap-3 md:grid-cols-3">
            {usage.metrics.map((metric) => (
              <div key={metric.metric_key} className="rounded-xl border border-line p-4">
                <p className="text-xs text-muted">{metric.metric_key}</p>
                <p className="text-xl font-semibold mt-1">
                  {metric.value}
                  {metric.limit !== null && (
                    <span className="text-sm text-muted"> / {metric.limit}</span>
                  )}
                </p>
                {metric.percent !== null && (
                  <div className="mt-2 h-1.5 rounded-full bg-surface-subtle overflow-hidden">
                    <div
                      className="h-full rounded-full bg-brand"
                      style={{ width: `${Math.min(100, metric.percent)}%` }}
                    />
                  </div>
                )}
                {metric.warning && (
                  <p className="text-xs mt-2 text-muted">{metric.warning}</p>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {!loading && workspaces.length > 0 && (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Tenants</p>
              <h2>Workspaces</h2>
            </div>
          </div>
          <div className="space-y-3">
            {workspaces.map((workspace) => (
              <div
                key={workspace.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-line p-3"
              >
                <div className="flex items-center gap-3">
                  <Building2 size={18} className="text-muted" />
                  <div>
                    <strong className="block text-sm">{workspace.name}</strong>
                    <small className="text-muted">
                      {workspace.slug} · {workspace.type}
                    </small>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <Badge tone={workspace.status === "active" ? "green" : "orange"} dot>
                    {workspace.status}
                  </Badge>
                  <button
                    type="button"
                    className="button button-secondary button-sm"
                    onClick={() => toggleWorkspace(workspace)}
                  >
                    {workspace.status === "active" ? (
                      <>
                        <PauseCircle size={15} /> Suspend
                      </>
                    ) : (
                      <>
                        <PlayCircle size={15} /> Reactivate
                      </>
                    )}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {!loading && (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Audit trail</p>
              <h2>Recent admin actions</h2>
            </div>
          </div>
          {auditLogs.length > 0 ? (
            <div className="space-y-2">
              {auditLogs.slice(0, 20).map((log) => (
                <div
                  key={log.id}
                  className="flex flex-wrap items-center justify-between gap-2 border-b border-line py-2 text-sm last:border-0"
                >
                  <span className="flex items-center gap-2">
                    <ClipboardList size={15} className="text-muted" />
                    <strong>{log.action}</strong>
                    <span className="text-muted">
                      {log.entity_type}
                      {log.entity_id ? ` · ${log.entity_id.slice(0, 8)}` : ""}
                    </span>
                  </span>
                  <span className="text-xs text-muted">
                    {formatDateTime(log.created_at)}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted">No audit entries yet.</p>
          )}
        </section>
      )}

      {!loading && !error && workspaces.length === 0 && (
        <EmptyState
          icon={Building2}
          title="No workspaces"
          description="There are no workspaces to administer."
        />
      )}
    </div>
  );
}
