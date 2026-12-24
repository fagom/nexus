import { ArrowRight, BookOpen, CalendarDays, CheckCircle2, Circle, Code2, Flame, FlaskConical, MessagesSquare, RotateCcw, Trophy } from "lucide-react";
import { useEffect } from "react";
import { Link } from "react-router-dom";

import { usePatchItem, usePlan, useSummary, useToday, useTracks, type PlanItem } from "@/api/client";
import { Button } from "@/components/ui/button";
import { cn, minutes } from "@/lib/utils";

import { Catalogue } from "./Learn";

export const ITEM_ICON = { lesson: BookOpen, lab: FlaskConical, problem: Code2, review: RotateCcw, mock: MessagesSquare, milestone: Trophy } as const;

export function itemHref(i: Pick<PlanItem, "kind" | "ref_id" | "meta">): string {
  if (i.kind === "lesson") return `/learn/${i.ref_id}`;
  if (i.kind === "lab") return `/labs/${i.ref_id}`;
  if (i.kind === "problem") return `/problems/${i.ref_id}`;
  if (i.kind === "mock") return `/interviews?start=${encodeURIComponent(i.ref_id)}`;
  if (i.kind === "review") return i.ref_id.includes("/") ? `/learn/${i.ref_id}` : `/problems/${i.ref_id}`;
  return "/calendar";
}

export function PlanItemRow({ i, compact }: { i: PlanItem; compact?: boolean }) {
  const patch = usePatchItem();
  const Icon = ITEM_ICON[i.kind];
  const done = i.status === "done";
  return (
    <div className={cn("group flex items-center gap-2.5 rounded-md px-2 py-1.5 hover:bg-muted", done && "opacity-60")}>
      <button type="button" aria-label={done ? "Mark as not done" : "Mark as done"} disabled={i.kind === "milestone"}
              onClick={() => patch.mutate({ id: i.id, status: done ? "todo" : "done" })}>
        {done ? <CheckCircle2 className="size-4 text-ok" /> : <Circle className="size-4 text-muted-foreground/50 hover:text-foreground" />}
      </button>
      <Icon className="size-3.5 shrink-0 text-muted-foreground" />
      <Link to={itemHref(i)} className={cn("min-w-0 flex-1 truncate text-sm hover:underline", done && "line-through")}>{i.title}</Link>
      {!compact && <span className="font-mono text-[11px] text-muted-foreground">{i.minutes ? `${i.minutes}m` : ""}</span>}
    </div>
  );
}

/** Where to pick up: the last lesson opened, or the first course. */
function Continue() {
  const s = useSummary().data;
  const tracks = useTracks().data;
  if (!s || !tracks) return null;
  const last = s.recent[0];
  const track = tracks.find((t) => t.id === last?.id.split("/")[0]) ?? tracks[0];
  if (!track) return null;
  const all = track.modules.flatMap((m) => m.lessons);
  const at = all.findIndex((l) => l.id === last?.id);
  const target = last?.status === "completed" ? all[at + 1] ?? all.find((l) => l.progress !== "completed") : all[Math.max(0, at)];
  const done = all.filter((l) => l.progress === "completed").length;
  if (!target) return null;
  return (
    <section className="flex flex-col rounded-2xl border border-border bg-muted/40 p-6 md:p-8">
      <p className="text-sm text-muted-foreground">{last ? "Continue" : "Start here"}: {track.title}</p>
      <h2 className="mt-1 text-2xl font-semibold tracking-tight">{target.title}</h2>
      <p className="mt-2 max-w-xl leading-relaxed text-muted-foreground">{target.summary}</p>
      <div className="mt-6 flex flex-wrap items-center gap-4">
        <Button asChild size="lg"><Link to={`/learn/${target.id}`}>{last ? "Continue reading" : "Start reading"} <ArrowRight className="size-4" /></Link></Button>
        <span className="text-sm text-muted-foreground">{target.minutes} min · {done} of {all.length} lessons done</span>
      </div>
    </section>
  );
}

function Today() {
  const today = useToday().data;
  const plan = usePlan().data;
  const streak = useSummary().data?.streak ?? 0;
  const todo = today?.today.filter((i) => i.kind !== "milestone") ?? [];
  const left = todo.filter((i) => i.status === "todo").reduce((a, i) => a + i.minutes, 0);
  return (
    <section className="flex flex-col rounded-2xl border border-border p-6">
      <div className="mb-3 flex items-center gap-2">
        <CalendarDays className="size-4 text-nexus-ink" /><h2 className="text-sm font-semibold">Today{plan ? `, week ${plan.week}` : ""}</h2>
        <span className="ml-auto text-xs text-muted-foreground">{left ? `${minutes(left)} left` : ""}</span>
      </div>
      {!today?.plan ? (
        <p className="text-sm leading-relaxed text-muted-foreground">No study plan yet. <Link to="/plan/new" className="text-nexus-ink underline">Create one</Link> and Nexus lays your lessons out on a calendar.</p>
      ) : todo.length ? <div className="-mx-2 flex flex-col">{todo.map((i) => <PlanItemRow key={i.id} i={i} />)}</div>
        : <p className="text-sm text-muted-foreground">Nothing scheduled today.</p>}
      {!!today?.overdue.length && <p className="mt-3 text-xs text-muted-foreground">{today.overdue.length} overdue. <Link to="/calendar" className="underline">Rebalance the plan</Link></p>}
      <p className="mt-auto flex items-center gap-2 pt-4 text-sm text-muted-foreground"><Flame className={cn("size-4", streak && "text-orange-500")} /> {streak}-day streak</p>
    </section>
  );
}

export function Dashboard() {
  useEffect(() => { document.title = "Nexus"; }, []);
  return (
    <div className="mx-auto max-w-6xl px-5 py-8 md:px-8 md:py-10">
      <h1 className="sr-only">Home</h1>
      <div className="mb-12 grid gap-5 lg:grid-cols-[minmax(0,1.9fr)_minmax(0,1fr)]"><Continue /><Today /></div>
      <Catalogue />
    </div>
  );
}
