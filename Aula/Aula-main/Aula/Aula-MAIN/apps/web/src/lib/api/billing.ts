import { apiGet, apiPostWithIdempotency, WORKSPACE_ID } from "./client";
import type { PlanPublic, SubscriptionPublic } from "@/lib/types";

export async function getPlans(): Promise<PlanPublic[]> {
  const data = await apiGet<{ items: PlanPublic[] }>("/api/v1/public/plans");
  return data.items;
}

export async function getSubscription(workspaceId = WORKSPACE_ID): Promise<SubscriptionPublic> {
  return apiGet<SubscriptionPublic>(`/api/v1/workspaces/${workspaceId}/billing/subscription`);
}

export async function subscribe(
  planCode: string,
  interval: "monthly" | "annual",
  idempotencyKey: string,
  workspaceId = WORKSPACE_ID,
): Promise<SubscriptionPublic> {
  return apiPostWithIdempotency<SubscriptionPublic>(
    `/api/v1/workspaces/${workspaceId}/billing/subscribe`,
    { planCode, interval },
    idempotencyKey,
  );
}
