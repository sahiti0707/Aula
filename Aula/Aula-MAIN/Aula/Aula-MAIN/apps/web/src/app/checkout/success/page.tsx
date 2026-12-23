"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ArrowRight, CheckCircle2, Loader2 } from "lucide-react";
import { PageHeader } from "@/components/ui/page-header";
import { getOrder } from "@/lib/api/commerce";
import type { OrderPublic } from "@/lib/types";
import { formatMoney } from "@/lib/utils";

function SuccessContent() {
  const searchParams = useSearchParams();
  const orderId = searchParams.get("order");
  const [order, setOrder] = useState<OrderPublic | null>(null);
  const [loading, setLoading] = useState(Boolean(orderId));
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!orderId) return;
    let active = true;
    getOrder(orderId)
      .then((data) => { if (active) setOrder(data); })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load this order.");
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [orderId]);

  if (!orderId) {
    return <div className="commerce-error">No order was supplied. Start from the public catalog.</div>;
  }
  if (loading) {
    return <div className="commerce-loading"><Loader2 size={16} className="animate-spin" />Confirming your order…</div>;
  }
  if (error || !order) {
    return <div className="commerce-error">{error ?? "Order not found."}</div>;
  }

  return (
    <div className="checkout-success">
      <span className="checkout-success-icon"><CheckCircle2 size={30} /></span>
      <h2>Payment confirmed</h2>
      <p>
        Your purchase is complete and course access has been granted through the same access
        service used for assigned courses.
      </p>
      <div className="checkout-line" style={{ marginTop: 22, textAlign: "left" }}>
        <span>Order</span><strong>{order.id}</strong>
      </div>
      <div className="checkout-line" style={{ textAlign: "left" }}>
        <span>Amount paid</span><strong>{formatMoney(order.totalMinor, order.currency)}</strong>
      </div>
      <div className="checkout-line" style={{ textAlign: "left" }}>
        <span>Access</span><strong>{order.accessGranted ? "Granted" : order.status}</strong>
      </div>
      <div className="checkout-success-actions">
        <Link href="/courses" className="button button-primary">Go to my courses <ArrowRight size={16} /></Link>
        <Link href="/catalog" className="button button-secondary">Browse more</Link>
      </div>
    </div>
  );
}

export default function CheckoutSuccessPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Checkout"
        title="Order confirmation"
        description="Your demo purchase receipt and access status."
      />
      <Suspense fallback={<div className="commerce-loading"><Loader2 size={16} className="animate-spin" />Loading order…</div>}>
        <SuccessContent />
      </Suspense>
    </div>
  );
}
