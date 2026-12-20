"use client";

import { apiGet, apiPut, WORKSPACE_ID } from "./client";

export interface AdminWorkspace {
  id: string;
  name: string;
  slug: string;
  type: string;
  status: string;
  owner_user_id: string;
}

export interface AuditLog {
  id: string;
  workspace_id: string | null;
  user_id: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface UsageMetric {
  metric_key: string;
  value: number;
  limit: number | null;
  percent: number | null;
  warning: string | null;
}

export interface UsageDashboard {
  workspace_id: string;
  metrics: UsageMetric[];
  warnings: string[];
}

export async function listAdminWorkspaces(): Promise<AdminWorkspace[]> {
  const data = await apiGet<{ items: AdminWorkspace[] }>("/api/v1/admin/workspaces");
  return data.items;
}

export async function suspendWorkspace(workspaceId: string): Promise<AdminWorkspace> {
  return apiPut<AdminWorkspace>(`/api/v1/admin/workspaces/${workspaceId}/suspend`, {});
}

export async function reactivateWorkspace(workspaceId: string): Promise<AdminWorkspace> {
  return apiPut<AdminWorkspace>(`/api/v1/admin/workspaces/${workspaceId}/reactivate`, {});
}

export async function listAuditLogs(workspaceId?: string): Promise<AuditLog[]> {
  const suffix = workspaceId ? `?workspace_id=${encodeURIComponent(workspaceId)}` : "";
  const data = await apiGet<{ items: AuditLog[] }>(`/api/v1/admin/audit-logs${suffix}`);
  return data.items;
}

export async function getWorkspaceUsage(): Promise<UsageDashboard> {
  return apiGet<UsageDashboard>(`/api/v1/workspaces/${WORKSPACE_ID}/usage`);
}
