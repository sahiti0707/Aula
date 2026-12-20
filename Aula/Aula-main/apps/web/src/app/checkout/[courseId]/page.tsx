"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, CreditCard, Loader2, LockKeyhole, ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/ui/page-header";
import { demoPay, getCatalogCourse, startCheckout } from "@/lib/api/commerce";
import { newIdempotencyKey } from "@/lib/api/client";
import type { CatalogCourse, OrderPublic } from "@/lib/types";
import { formatMoney } from "@/lib/utils";

export default function CheckoutPage() {
  const params = useParams<{ courseId: string }>();
  const router = useRouter();
  const courseId = params.courseId;
  const idempotencyKey = useRef(newIdempotencyKey());
  const [course, setCourse] = useState<CatalogCourse | null>(null);
  const [order, setOrder] = useState<OrderPublic | null>(null);
  const [paying, setPaying] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([getCatalogCourse(courseId), startCheckout(courseId, idempotencyKey.current)])
      .then(([catalogItem, draftOrder]) => {
        if (!active) return;
        setCourse(catalogItem);
        setOrder(draftOrder);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Checkout could not be started.");
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [courseId]);

  async function handlePay() {
    if (!order) return;
    setPaying(true);
    setError(null);
    try {
      const result = await demoPay(order.id);
      router.push(`/checkout/success?order=${result.order.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Payment could not be completed.");
      setPaying(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Checkout"
        title="Complete your purchase"
        description="Review your order and confirm with the local demo payment gateway."
        actions={<Link href={`/catalog/${courseId}`} className="button button-secondary"><ArrowLeft size={16} />Back to course</Link>}
      />

      {loading ? (
        <div className="commerce-loading"><Loader2 size={16} className="animate-spin" />Preparing checkout…</div>
      ) : error && !order ? (
        <div className="commerce-error">{error}</div>
      ) : (
        <div className="checkout-grid">
          <section className="checkout-panel">
            <span className="eyebrow">Order summary</span>
            <h2>{course?.title ?? "Course purchase"}</h2>
            <p>Your purchase creates an enrollment and a purchase-based access grant for this workspace.</p>
            <div className="checkout-line"><span>Course price</span><strong>{formatMoney(order?.amountMinor ?? 0, order?.currency)}</strong></div>
            <div className="checkout-line"><span>GST (18%, demo)</span><strong>{formatMoney(order?.taxMinor ?? 0, order?.currency)}</strong></div>
            <div className="checkout-line total"><span>Total</span><strong>{formatMoney(order?.totalMinor ?? 0, order?.currency)}</strong></div>
            <div className="demo-gateway-note">
              <ShieldCheck size={16} />
              <span>
                This is a mock gateway. The browser callback is only a UI hint — the server webhook,
                verified by HMAC signature, is what grants access.
              </span>
            </div>
            {error && <div className="commerce-error" style={{ marginTop: 14 }}>{error}</div>}
            <div className="checkout-actions">
              <button type="button" className="button button-primary" onClick={handlePay} disabled={paying || !order}>
                {paying ? <Loader2 size={16} className="animate-spin" /> : <CreditCard size={16} />}
                {paying ? "Processing…" : "Pay with demo gateway"}
              </button>
            </div>
          </section>

          <aside className="checkout-panel">
            <span className="eyebrow">Secure checkout</span>
            <h2>What happens next</h2>
            <div className="checkout-line"><span>1. Order created</span><strong>{order?.status ?? "pending"}</strong></div>
            <div className="checkout-line"><span>2. Webhook verified</span><strong>HMAC-SHA256</strong></div>
            <div className="checkout-line"><span>3. Access granted</span><strong>via AccessService</strong></div>
            <div className="demo-gateway-note">
              <LockKeyhole size={16} />
              <span>Order creation is idempotent, so refreshing or double-clicking never creates a second charge.</span>
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}
