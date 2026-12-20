import Image from "next/image";
import { cn, initials } from "@/lib/utils";

export function Avatar({
  name,
  src,
  size = "md",
  color = "#e2ebe2",
  className,
}: {
  name: string;
  src?: string;
  size?: "xs" | "sm" | "md" | "lg" | "xl";
  color?: string;
  className?: string;
}) {
  return (
    <span className={cn("avatar", `avatar-${size}`, className)} style={{ backgroundColor: color }} aria-label={name}>
      {src ? <Image src={src} alt="" fill sizes="72px" className="avatar-image" /> : <span aria-hidden="true">{initials(name)}</span>}
    </span>
  );
}

export function AvatarStack({ names, max = 3 }: { names: string[]; max?: number }) {
  const visible = names.slice(0, max);
  return (
    <span className="avatar-stack" aria-label={`${names.length} participants`}>
      {visible.map((name, index) => <Avatar key={name} name={name} size="xs" color={["#e5eadf", "#e2eaf2", "#f1e3d9"][index % 3]} />)}
      {names.length > max && <span className="avatar avatar-xs avatar-more">+{names.length - max}</span>}
    </span>
  );
}
