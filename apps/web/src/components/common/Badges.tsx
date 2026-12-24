import { CheckCircle2, Circle, CircleDot } from "lucide-react";

import type { Difficulty, Level, Verdict } from "@/api/client";
import { cn, LEVEL_LABEL } from "@/lib/utils";

export function LevelBadge({ level, className }: { level: Level | string; className?: string }) {
  const tone: Record<string, string> = {
    beginner: "border-emerald-500/40 text-emerald-600 dark:text-emerald-400",
    intermediate: "border-sky-500/40 text-sky-600 dark:text-sky-400",
    advanced: "border-violet-500/40 text-violet-600 dark:text-violet-400",
    staff: "border-amber-500/50 text-amber-600 dark:text-amber-400",
  };
  return <span className={cn("rounded-full border px-2 py-0.5 text-[10px] font-medium", tone[level] ?? "border-border", className)}>{LEVEL_LABEL[level] ?? level}</span>;
}

export function DiffBadge({ d }: { d: Difficulty }) {
  return <span className={cn("text-xs font-medium capitalize", d === "easy" ? "text-easy" : d === "medium" ? "text-medium" : "text-hard")}>{d}</span>;
}

const V: Record<Verdict, [string, string]> = {
  accepted: ["Accepted", "text-ok"], wrong_answer: ["Wrong answer", "text-bad"], runtime_error: ["Runtime error", "text-bad"],
  time_limit: ["Time limit exceeded", "text-medium"], compile_error: ["Compile error", "text-bad"], internal_error: ["Sandbox error", "text-muted-foreground"],
};
export function VerdictText({ v, className }: { v: Verdict; className?: string }) {
  const [label, tone] = V[v];
  return <span className={cn("font-medium", tone, className)}>{label}</span>;
}

export function ProgressDot({ status, className }: { status: string | null; className?: string }) {
  if (status === "completed") return <CheckCircle2 className={cn("size-4 shrink-0 text-ok", className)} aria-label="Completed" />;
  if (status === "started") return <CircleDot className={cn("size-4 shrink-0 text-medium", className)} aria-label="Started" />;
  return <Circle className={cn("size-4 shrink-0 text-muted-foreground/40", className)} aria-label="Not started" />;
}
