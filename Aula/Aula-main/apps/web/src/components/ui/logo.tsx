import Link from "next/link";
import { cn } from "@/lib/utils";

export function Logo({ compact = false, light = false }: { compact?: boolean; light?: boolean }) {
  return (
    <Link href="/" className={cn("brand", compact && "brand-compact", light && "brand-light")} aria-label="Aula home">
      <svg className="brand-mark" viewBox="0 0 38 38" fill="none" aria-hidden="true">
        <rect width="38" height="38" rx="12" fill="currentColor" />
        <path d="M10.5 12.25C14.2 11.55 17.05 12.4 19 14.4V27C17.05 25.1 14.2 24.25 10.5 24.95V12.25Z" fill="white" fillOpacity=".96" />
        <path d="M27.5 12.25C23.8 11.55 20.95 12.4 19 14.4V27C20.95 25.1 23.8 24.25 27.5 24.95V12.25Z" fill="white" fillOpacity=".72" />
        <path d="M25.8 6.8L26.55 8.45L28.2 9.2L26.55 9.95L25.8 11.6L25.05 9.95L23.4 9.2L25.05 8.45L25.8 6.8Z" fill="#D9ED9C" />
      </svg>
      {!compact && <span>aula<span className="brand-dot">.</span></span>}
    </Link>
  );
}
