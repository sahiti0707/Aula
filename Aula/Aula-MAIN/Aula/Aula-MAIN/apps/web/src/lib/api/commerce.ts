import { apiGet, apiPost, apiPostWithIdempotency } from "./client";
import type { CatalogCourse, CatalogItem, OrderPublic } from "@/lib/types";

export async function getCatalog(): Promise<CatalogItem[]> {
  const data = await apiGet<{ items: CatalogItem[] }>("/api/v1/public/catalog");
  return data.items;
}

export async function getCatalogCourse(courseId: string): Promise<CatalogCourse> {
  return apiGet<CatalogCourse>(`/api/v1/public/catalog/${courseId}`);
}

export async function startCheckout(courseId: string, idempotencyKey: string): Promise<OrderPublic> {
  return apiPostWithIdempotency<OrderPublic>(
    "/api/v1/public/checkout",
    { courseId },
    idempotencyKey,
  );
}

export async function getOrder(orderId: string): Promise<OrderPublic> {
  return apiGet<OrderPublic>(`/api/v1/public/orders/${orderId}`);
}

export async function demoPay(orderId: string): Promise<{ order: OrderPublic; eventId: string }> {
  return apiPost<{ order: OrderPublic; eventId: string }>(
    `/api/v1/public/orders/${orderId}/demo-pay`,
    {},
  );
}
