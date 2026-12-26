"use client";

import { Check, Info, TriangleAlert, X } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { cn } from "@/lib/utils";

export function ToastStack() {
  const { toasts, dismissToast } = useDemo();
  return (
    <div className="toast-stack" aria-live="polite" aria-atomic="false">
      {toasts.map((toast, index) => (
        <div
          key={`${toast.id}-${index}`}
          className={`toast toast-${toast.tone ?? "success"}`}
          role="status"
        >
          <span className="toast-icon">
            {toast.tone === "error" ? <TriangleAlert size={18} /> : toast.tone === "info" ? <Info size={18} /> : <Check size={18} />}
          </span>
          <div><strong>{toast.title}</strong>{toast.description && <p>{toast.description}</p>}</div>
          <button
            type="button"
            onClick={() => dismissToast(toast.id)}
            aria-label="Dismiss notification"
            className="button button-sm button-outline"
          >
            <X size={16} />
          </button>
        </div>
      ))}
    </div>
  );
}
