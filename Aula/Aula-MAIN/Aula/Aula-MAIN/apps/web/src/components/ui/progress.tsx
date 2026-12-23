import { cn } from "@/lib/utils";

export function ProgressBar({ value, tone = "green", className, label }: { value: number; tone?: "green" | "lime" | "blue" | "orange"; className?: string; label?: string }) {
  const safeValue = Math.min(100, Math.max(0, value));
  return (
    <div className={cn("progress-track", `progress-${tone}`, className)} role="progressbar" aria-valuenow={safeValue} aria-valuemin={0} aria-valuemax={100} aria-label={label ?? "Progress"}>
      <span className="progress-fill" style={{ width: `${safeValue}%` }} />
    </div>
  );
}

export function ProgressRing({ value, size = 74, stroke = 7, children }: { value: number; size?: number; stroke?: number; children?: React.ReactNode }) {
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  return (
    <span className="progress-ring" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
        <circle className="progress-ring-track" cx={size / 2} cy={size / 2} r={radius} fill="none" strokeWidth={stroke} />
        <circle className="progress-ring-value" cx={size / 2} cy={size / 2} r={radius} fill="none" strokeWidth={stroke} strokeLinecap="round" strokeDasharray={circumference} strokeDashoffset={circumference * (1 - value / 100)} />
      </svg>
      <span className="progress-ring-content">{children ?? `${value}%`}</span>
    </span>
  );
}
