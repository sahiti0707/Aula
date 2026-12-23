import { apiGet, apiPost, apiPostWithIdempotency, WORKSPACE_ID } from "./client";
import type { CatalogCourse, CatalogItem, OrderPublic } from "@/lib/types";

// Commerce routes are mounted without a workspace path segment, but the
// backend resolves the workspace via the workspace_context dependency, which
// reads `workspace_id` from the query string when it is absent from the path.
const WS_QUERY = `?workspace_id=${WORKSPACE_ID}`;

// Backend (FastAPI/Pydantic) serializes order responses in snake_case while the
// UI types use camelCase, so normalize at the client boundary.
type RawOrder = {
  id: string;
  course_id?: string;
  courseId?: string;
  workspace_id?: string;
  workspaceId?: string;
  status: string;
  amount_minor?: number;
  amountMinor?: number;
  tax_minor?: number;
  taxMinor?: number;
  total_minor?: number;
  totalMinor?: number;
  currency: string;
  created_at?: string;
  createdAt?: string;
  checkout_url?: string;
  checkoutUrl?: string;
  access_granted?: boolean;
  accessGranted?: boolean;
};

function toOrderPublic(raw: RawOrder): OrderPublic {
  return {
    id: raw.id,
    courseId: raw.course_id ?? raw.courseId ?? "",
    workspaceId: raw.workspace_id ?? raw.workspaceId ?? "",
    status: raw.status,
    amountMinor: raw.amount_minor ?? raw.amountMinor ?? 0,
    taxMinor: raw.tax_minor ?? raw.taxMinor ?? 0,
    totalMinor: raw.total_minor ?? raw.totalMinor ?? 0,
    currency: raw.currency,
    createdAt: raw.created_at ?? raw.createdAt ?? "",
    checkoutUrl: raw.checkout_url ?? raw.checkoutUrl ?? "",
    accessGranted: raw.access_granted ?? raw.accessGranted,
  };
}

type RawCatalogItem = {
  id: string;
  workspace_id?: string;
  workspaceId?: string;
  title: string;
  summary: string;
  slug: string;
  price_minor?: number;
  priceMinor?: number;
  currency: string;
  instructor: string;
  lesson_count?: number;
  lessonCount?: number;
  level: string;
  category: string;
};

type RawCatalogCourse = RawCatalogItem & {
  outcomes: string[];
  modules: { id: string; title: string; lesson_count?: number; lessonCount?: number }[];
};

function toCatalogItem(raw: RawCatalogItem): CatalogItem {
  return {
    id: raw.id,
    workspaceId: raw.workspace_id ?? raw.workspaceId ?? "",
    title: raw.title,
    summary: raw.summary,
    slug: raw.slug,
    priceMinor: raw.price_minor ?? raw.priceMinor ?? 0,
    currency: raw.currency,
    instructor: raw.instructor,
    lessonCount: raw.lesson_count ?? raw.lessonCount ?? 0,
    level: raw.level,
    category: raw.category,
  };
}

export async function getCatalog(): Promise<CatalogItem[]> {
  const data = await apiGet<{ items: RawCatalogItem[] }>("/api/v1/public/catalog");
  return data.items.map(toCatalogItem);
}

export async function getCatalogCourse(courseId: string): Promise<CatalogCourse> {
  const raw = await apiGet<RawCatalogCourse>(`/api/v1/public/catalog/${courseId}`);
  return {
    ...toCatalogItem(raw),
    outcomes: raw.outcomes ?? [],
    modules: (raw.modules ?? []).map((module) => ({
      id: module.id,
      title: module.title,
      lessonCount: module.lesson_count ?? module.lessonCount ?? 0,
    })),
  };
}

export async function startCheckout(courseId: string, idempotencyKey: string): Promise<OrderPublic> {
  const order = await apiPostWithIdempotency<RawOrder>(
    `/api/v1/public/checkout${WS_QUERY}`,
    { course_id: courseId },
    idempotencyKey,
  );
  return toOrderPublic(order);
}

export async function getOrder(orderId: string): Promise<OrderPublic> {
  return toOrderPublic(await apiGet<RawOrder>(`/api/v1/public/orders/${orderId}${WS_QUERY}`));
}

export async function demoPay(orderId: string): Promise<{ order: OrderPublic; eventId: string }> {
  const data = await apiPost<{ order: RawOrder; eventId: string }>(
    `/api/v1/public/orders/${orderId}/demo-pay${WS_QUERY}`,
    {},
  );
  return { order: toOrderPublic(data.order), eventId: data.eventId };
}
