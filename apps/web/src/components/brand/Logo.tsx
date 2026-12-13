import { cn } from "@/lib/utils";

/** Nexus mark: three nodes joined into an "A"-shaped graph — concepts connected into a path. */
export function NexusMark({ className, title = "Nexus" }: { className?: string; title?: string }) {
  return (
    <svg viewBox="0 0 64 64" role="img" aria-label={title} className={cn("size-7 shrink-0", className)}>
      <rect width="64" height="64" rx="15" fill="#0b1020" />
      <rect x="1" y="1" width="62" height="62" rx="14" fill="none" stroke="var(--nexus-accent, #7c9cff)" strokeOpacity=".45" strokeWidth="2" />
      <g stroke="var(--nexus-accent, #7c9cff)" strokeWidth="3" strokeLinecap="round" fill="none">
        <path d="M18 46 L32 18 L46 46" />
        <path d="M24 34 H40" />
      </g>
      <circle cx="32" cy="18" r="5" fill="#fcd4ad" />
      <circle cx="18" cy="46" r="5" fill="#a9c5e8" />
      <circle cx="46" cy="46" r="5" fill="#cbbae6" />
    </svg>
  );
}

export function NexusLogo({ name = "Nexus", className, size = "md" }: { name?: string; className?: string; size?: "md" | "lg" }) {
  return (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <NexusMark className={size === "lg" ? "size-11" : "size-7"} />
      <span className={cn("font-semibold tracking-tight", size === "lg" ? "text-xl" : "text-sm")}>{name}</span>
    </span>
  );
}
