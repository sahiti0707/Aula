import { apiGet, apiPatch, apiPost, WORKSPACE_ID } from "./client";

export type BackendMember = {
  id: string;
  userId: string;
  email: string;
  fullName: string;
  roleId: string;
  role: string;
  status: string;
  joinedAt: string | null;
};

type RawMember = {
  id: string;
  user_id: string;
  email: string;
  full_name: string;
  role_id: string;
  role: string;
  status: string;
  joined_at: string | null;
};

type RawInvitationResult = {
  created: { email: string; role: string; status: string }[];
  skipped: { email: string; reason: string }[];
  delivery: string;
};

export type InvitationResult = {
  created: { email: string; role: string; status: string }[];
  skipped: { email: string; reason: string }[];
  delivery: string;
};

function toMember(raw: RawMember): BackendMember {
  return {
    id: raw.id,
    userId: raw.user_id,
    email: raw.email,
    fullName: raw.full_name,
    roleId: raw.role_id,
    role: raw.role,
    status: raw.status,
    joinedAt: raw.joined_at,
  };
}

export async function getWorkspaceName(workspaceId = WORKSPACE_ID): Promise<string> {
  const data = await apiGet<{ name: string }>(`/api/v1/workspaces/${workspaceId}`);
  return data.name;
}

export async function listMembers(workspaceId = WORKSPACE_ID): Promise<BackendMember[]> {
  const data = await apiGet<{ items: RawMember[] }>(
    `/api/v1/workspaces/${workspaceId}/members`,
  );
  return data.items.map(toMember);
}

export async function updateMemberRole(
  userId: string,
  role: "admin" | "faculty" | "student",
  workspaceId = WORKSPACE_ID,
): Promise<BackendMember> {
  return toMember(
    await apiPatch<RawMember>(`/api/v1/workspaces/${workspaceId}/members/${userId}`, { role }),
  );
}

export async function invitePeople(
  emails: string[],
  role: "admin" | "faculty" | "student",
  workspaceId = WORKSPACE_ID,
): Promise<InvitationResult> {
  const data = await apiPost<RawInvitationResult>(
    `/api/v1/workspaces/${workspaceId}/invitations`,
    { emails, role },
  );
  return { created: data.created, skipped: data.skipped, delivery: data.delivery };
}
