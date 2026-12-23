import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export function Badge({ children, tone = "neutral", dot = false, className }: { children: ReactNode; tone?: "neutral" | "green" | "lime" | "orange" | "blue" | "red" | "purple"; dot?: boolean; className?: string }) {
  return <span className={cn("badge", `badge-${tone}`, className)}>{dot && <span className="badge-dot" aria-hidden="true" />}{children}</span>;
}
