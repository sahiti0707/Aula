"use client";

import { useEffect, useState } from "react";
import { Check, CreditCard, FileText, Loader2, Sparkles } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { PageHeader } from "@/components/ui/page-header";
import { getPlans, getSubscription, subscribe } from "@/lib/api/billing";
import { newIdempotencyKey } from "@/lib/api/client";
import type { PlanPublic, SubscriptionPublic } from "@/lib/types";
import { formatDate, formatMoney } from "@/lib/utils";

export default function BillingPage() {
  const { role, notify } = useDemo();
  const [plans, setPlans] = useState<PlanPublic[]>([]);
  const [subscription, setSubscription] = useState<SubscriptionPublic | null>(null);
  const [interval, setInterval] = useState<"monthly" | "annual">("monthly");
  const [busyPlan, setBusyPlan] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([getPlans(), getSubscription()])
      .then(([planItems, current]) => {
        if (!active) return;
        setPlans(planItems);
        setSubscription(current);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load billing data.");
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  async function handleSubscribe(planCode: string) {
    setBusyPlan(planCode);
    setError(null);
    try {
      const updated = await subscribe(planCode, interval, newIdempotencyKey());
      setSubscription(updated);
      notify("Subscription updated", `${updated.planName} is now ${updated.status}.`);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Subscription change failed.";
      setError(message);
      notify("Subscription update failed", message, "error");
    } finally {
      setBusyPlan(null);
    }
  }

  const canManage = role === "admin";

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Commercial workspace"
        title="Plans & billing"
        description="Compare plans, manage the workspace subscription, and review invoices."
        actions={
          <div className="view-toggle" role="group" aria-label="Billing interval">
            <button type="button" className={interval === "monthly" ? "active" : ""} onClick={() => setInterval("monthly")}>Monthly</button>
            <button type="button" className={interval === "annual" ? "active" : ""} onClick={() => setInterval("annual")}>Annual</button>
          </div>
        }
      />

      {loading ? (
        <div className="commerce-loading"><Loader2 size={16} className="animate-spin" />Loading plans…</div>
      ) : error && !subscription ? (
        <div className="commerce-error">{error}</div>
      ) : (
        <>
          {subscription && (
            <section className="billing-current">
              <div className="billing-stat"><span>Current plan</span><strong>{subscription.planName}</strong></div>
              <div className="billing-stat"><span>Status</span><strong>{subscription.status}</strong></div>
              <div className="billing-stat"><span>Renews</span><strong>{formatDate(subscription.currentPeriodEnd)}</strong></div>
              <div className="billing-stat"><span>Pending change</span><strong>{subscription.pendingPlanCode ?? "None"}</strong></div>
            </section>
          )}

          <section className="plans-grid">
            {plans.map((plan) => {
              const isCurrent = plan.code === subscription?.planCode;
              const isPending = plan.code === subscription?.pendingPlanCode;
              const price = interval === "annual" ? plan.annualMinor : plan.monthlyMinor;
              return (
                <article key={plan.code} className={`plan-card${isCurrent ? " featured" : ""}`}>
                  <div className="plan-heading">
                    <div><h3>{plan.name}</h3><small>{plan.audience}</small></div>
                    {(isCurrent || isPending) && <span className="badge badge-green">{isCurrent ? "Current" : "At renewal"}</span>}
                  </div>
                  <div className="plan-price">
                    {formatMoney(price, plan.currency)}
                    <span> / {interval === "annual" ? "year" : "month"}</span>
                  </div>
                  <p className="catalog-card-body p" style={{ margin: 0, minHeight: 0, color: "var(--muted)", fontSize: 9, lineHeight: 1.6 }}>
                    {plan.description}
                  </p>
                  <ul className="plan-features">
                    {plan.features.map((feature) => (
                      <li key={feature}><Check size={13} />{feature}</li>
                    ))}
                    {Object.entries(plan.limits).map(([key, value]) => (
                      <li key={key}><Check size={13} />{key.replace(".", " ")}: {value}</li>
                    ))}
                  </ul>
                  <button
                    type="button"
                    className={`button ${isCurrent ? "button-secondary" : "button-primary"}`}
                    onClick={() => handleSubscribe(plan.code)}
                    disabled={!canManage || isCurrent || busyPlan !== null}
                  >
                    {busyPlan === plan.code ? <Loader2 size={15} className="animate-spin" /> : <CreditCard size={15} />}
                    {isCurrent ? "Current plan" : busyPlan === plan.code ? "Updating…" : `Choose ${plan.name}`}
                  </button>
                </article>
              );
            })}
          </section>

          {!canManage && (
            <div className="demo-gateway-note">
              <Sparkles size={16} />
              <span>Switch to the Administrator role to change the workspace plan.</span>
            </div>
          )}

          <section className="panel" style={{ marginTop: 20 }}>
            <div className="panel-heading">
              <h2>Invoices</h2>
              <span className="badge">{subscription?.invoices.length ?? 0} records</span>
            </div>
            {error && <div className="commerce-error">{error}</div>}
            {(subscription?.invoices.length ?? 0) === 0 ? (
              <p style={{ color: "var(--muted)", fontSize: 10 }}>No invoices yet.</p>
            ) : (
              <table className="invoice-table">
                <thead><tr><th>Invoice</th><th>Plan</th><th>Period</th><th>Issued</th><th>Status</th><th>Amount</th></tr></thead>
                <tbody>
                  {subscription?.invoices.map((invoice) => (
                    <tr key={invoice.id}>
                      <td><strong>{invoice.number}</strong></td>
                      <td>{invoice.planCode}</td>
                      <td>{invoice.period}</td>
                      <td>{formatDate(invoice.issuedAt)}</td>
                      <td><span className="badge badge-green">{invoice.status}</span></td>
                      <td>{formatMoney(invoice.amountMinor, invoice.currency)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            <div className="demo-gateway-note">
              <FileText size={16} />
              <span>Invoices are generated from plan prices stored in the billing catalog. GST-style tax is shown for the demo; no real tax filing occurs.</span>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
