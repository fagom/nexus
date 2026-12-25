/** The coding problems that go with a lesson, with how far you got. */
import { CheckCircle2 } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { useProblems } from "@/api/client";
import { cn } from "@/lib/utils";

export function Practice({ slugs, title, className }: { slugs: string[]; title: ReactNode; className?: string }) {
  const problems = useProblems();
  const rows = slugs.map((s) => problems.data?.find((p) => p.slug === s)).filter(Boolean);
  return (
    <section id="practice" className={className}>
      {title}
      <ul className="grid gap-2 sm:grid-cols-2">
        {rows.map((p) => (
          <li key={p!.slug}>
            <Link to={`/problems/${p!.slug}`} className="flex items-center gap-3 rounded-lg border border-border px-3 py-2 text-sm hover:bg-muted">
              <CheckCircle2 className={cn("size-4 shrink-0", p!.status === "solved" ? "text-ok" : p!.status === "attempted" ? "text-amber-500" : "text-muted-foreground/40")} />
              <span className="flex-1">{p!.title}</span>
              <span className={cn("text-xs", p!.difficulty === "easy" ? "text-ok" : p!.difficulty === "medium" ? "text-amber-500" : "text-red-500")}>{p!.difficulty}</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
