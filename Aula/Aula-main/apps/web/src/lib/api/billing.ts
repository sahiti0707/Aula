import { apiGet, apiPostWithIdempotency, WORKSPACE_ID } from "./client";
import type { PlanPublic, SubscriptionPublic } from "@/lib/types";

type RawPlan = {
  code: string;
  name: string;
  audience: string;
  description: string;
  monthly_minor?: number;
  monthlyMinor?: number;
  annual_minor?: number;
  annualMinor?: number;
  currency: string;
  features: string[];
  limits: Record<string, number | string>;
};

export async function getPlans(workspaceId = WORKSPACE_ID): Promise<PlanPublic[]> {
  const data = await apiGet<{ items: RawPlan[] }>(
    `/api/v1/workspaces/${workspaceId}/public/plans`,
  );
  return data.items.map((plan) => ({
    code: plan.code,
    name: plan.name,
    audience: plan.audience,
    description: plan.description,
    monthlyMinor: plan.monthly_minor ?? plan.monthlyMinor ?? 0,
    annualMinor: plan.annual_minor ?? plan.annualMinor ?? 0,
    currency: plan.currency,
    features: plan.features,
    limits: plan.limits,
  }));
}

export async function getSubscription(workspaceId = WORKSPACE_ID): Promise<SubscriptionPublic> {
  return toSubscription(
    await apiGet<RawSubscription>(`/api/v1/workspaces/${workspaceId}/billing/subscription`),
  );
}

export async function subscribe(
  planCode: string,
  interval: "monthly" | "annual",
  idempotencyKey: string,
  workspaceId = WORKSPACE_ID,
): Promise<SubscriptionPublic> {
  return toSubscription(
    await apiPostWithIdempotency<RawSubscription>(
      `/api/v1/workspaces/${workspaceId}/billing/subscribe`,
      { plan_code: planCode, interval },
      idempotencyKey,
    ),
  );
}

type RawInvoice = {
  id: string;
  number: string;
  plan_code?: string;
  planCode?: string;
  amount_minor?: number;
  amountMinor?: number;
  currency: string;
  status: string;
  issued_at?: string;
  issuedAt?: string;
  period: string;
};

type RawSubscription = {
  plan_code?: string;
  planCode?: string;
  plan_name?: string;
  planName?: string;
  status: string;
  current_period_end?: string;
  currentPeriodEnd?: string;
  cancel_at_period_end?: boolean;
  cancelAtPeriodEnd?: boolean;
  pending_plan_code?: string | null;
  pendingPlanCode?: string | null;
  invoices: RawInvoice[];
};

function toSubscription(raw: RawSubscription): SubscriptionPublic {
  return {
    planCode: raw.plan_code ?? raw.planCode ?? "",
    planName: raw.plan_name ?? raw.planName ?? "",
    status: raw.status,
    currentPeriodEnd: raw.current_period_end ?? raw.currentPeriodEnd ?? "",
    cancelAtPeriodEnd: raw.cancel_at_period_end ?? raw.cancelAtPeriodEnd ?? false,
    pendingPlanCode: raw.pending_plan_code ?? raw.pendingPlanCode ?? null,
    invoices: (raw.invoices ?? []).map((invoice) => ({
      id: invoice.id,
      number: invoice.number,
      planCode: invoice.plan_code ?? invoice.planCode ?? "",
      amountMinor: invoice.amount_minor ?? invoice.amountMinor ?? 0,
      currency: invoice.currency,
      status: invoice.status,
      issuedAt: invoice.issued_at ?? invoice.issuedAt ?? "",
      period: invoice.period,
    })),
  };
}
