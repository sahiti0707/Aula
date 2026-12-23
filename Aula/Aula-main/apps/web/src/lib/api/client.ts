"use client";

// Empty base keeps calls same-origin; next.config.ts rewrites /api to the
// FastAPI service. This avoids localhost/127.0.0.1 cookie-host mismatches.
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "";

// Demo identities (see apps/api/app/modules/demo/constants.py).
// Faculty/admin map to the Owner demo user because, in the current demo seed,
// only the Owner role holds member.manage/member.invite. Role permissions are
// Person A's domain; this mapping is a demo limitation until then.
const DEMO_USER_BY_ROLE: Record<string, string> = {
  student: "00000000-0000-4000-8000-000000000103",
  faculty: "00000000-0000-4000-8000-000000000101",
  admin: "00000000-0000-4000-8000-000000000101",
};

let backendSessionRole: string | null = null;
let activeRole: string = "student";
let pendingBootstrap: Promise<void> | null = null;
let pendingRole: string | null = null;

/**
 * Tell the API client which demo identity to use. The provider calls this on
 * every render so even effects that run before the provider effect use the
 * current role.
 */
export function setBackendRole(role: string): void {
  if (activeRole === role) return;
  activeRole = role;
  backendSessionRole = null;
  pendingBootstrap = null;
}

/**
 * Ensure the backend demo session cookie exists for the active UI role.
 * Concurrent callers share one bootstrap request, and every API request awaits
 * it so no request can race ahead with a missing/expired cookie.
 */
export async function ensureBackendSession(role?: string): Promise<void> {
  const targetRole = role ?? activeRole;
  if (backendSessionRole === targetRole) return;
  if (pendingBootstrap && pendingRole === targetRole) return pendingBootstrap;

  pendingRole = targetRole;
  pendingBootstrap = (async () => {
    try {
      const userId = DEMO_USER_BY_ROLE[targetRole] ?? DEMO_USER_BY_ROLE.student;
      const response = await fetch(
        `${API_BASE}/api/v1/demo/bootstrap?user_id=${userId}`,
        { method: "POST", credentials: "include" },
      );
      if (response.ok) backendSessionRole = targetRole;
    } catch {
      // API offline: the following request will surface the real error.
    }
  })();

  try {
    await pendingBootstrap;
  } finally {
    if (pendingRole === targetRole) {
      pendingBootstrap = null;
      pendingRole = null;
    }
  }
}

export interface ApiError {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  requestId?: string;
}

export class ApiErrorClass extends Error {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  requestId?: string;

  constructor(message: string, code?: string, details?: Record<string, unknown>, requestId?: string) {
    super(message);
    this.name = "ApiError";
    this.code = code || "unknown";
    this.message = message;
    this.details = details;
    this.requestId = requestId;
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as {
      error?: { code: string; message: string; details?: Record<string, unknown>; request_id?: string };
    };
    const err: {
      code?: string;
      message?: string;
      details?: Record<string, unknown>;
      request_id?: string;
    } = body.error ?? {};
    throw new ApiErrorClass(
      err.message || "Request failed",
      err.code || "unknown",
      err.details,
      err.request_id,
    );
  }
  // 204 No Content (e.g. DELETE) has no body to parse.
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function apiRequest<T>(
  method: string,
  path: string,
  body?: unknown,
): Promise<T> {
  await ensureBackendSession();
  const headers: HeadersInit = {
    "Content-Type": "application/json",
  };

  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
    credentials: "include",
  });

  return handleResponse<T>(response);
}

export async function apiGet<T>(path: string): Promise<T> {
  return apiRequest<T>("GET", path, undefined);
}

export async function apiPost<T>(path: string, body: unknown): Promise<T> {
  return apiRequest<T>("POST", path, body);
}

/** Payment/subscription mutations must carry a stable idempotency key. */
export function newIdempotencyKey() {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) return crypto.randomUUID();
  return `idem-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export async function apiPostWithIdempotency<T>(
  path: string,
  body: unknown,
  idempotencyKey: string = newIdempotencyKey(),
): Promise<T> {
  await ensureBackendSession();
  const response = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Idempotency-Key": idempotencyKey,
    },
    body: JSON.stringify(body),
    credentials: "include",
  });
  return handleResponse<T>(response);
}

export async function apiPut<T>(path: string, body: unknown): Promise<T> {
  return apiRequest<T>("PUT", path, body);
}

export async function apiPatch<T>(path: string, body: unknown): Promise<T> {
  return apiRequest<T>("PATCH", path, body);
}

export async function apiDelete<T>(path: string): Promise<T> {
  return apiRequest<T>("DELETE", path, undefined);
}

/** Download a file (e.g. CSV export) using the demo session cookie. */
export async function downloadFile(path: string, filename: string): Promise<void> {
  await ensureBackendSession();
  const response = await fetch(`${API_BASE}${path}`, { credentials: "include" });
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as {
      error?: { message?: string; code?: string };
    };
    throw new ApiErrorClass(
      body.error?.message || "Download failed",
      body.error?.code || "unknown",
    );
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export const WORKSPACE_ID =
  process.env.NEXT_PUBLIC_WORKSPACE_ID || "00000000-0000-4000-8000-000000000001";
