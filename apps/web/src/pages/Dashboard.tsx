import { ArrowRight, BookOpen, CalendarDays, CheckCircle2, Circle, Code2, Flame, FlaskConical, MessagesSquare, RotateCcw, Trophy } from "lucide-react";
import { Link, Navigate } from "react-router-dom";

import { usePatchItem, usePlan, useProfile, useSummary, useToday, type PlanItem } from "@/api/client";
import { EmptyState, Page, SectionTitle } from "@/components/layout/Layout";
import { Button } from "@/components/ui/button";
import { addDays, cn, isoDay, minutes, timeAgo } from "@/lib/utils";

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

function Heatmap({ days }: { days: string[] }) {
  const set = new Set(days);
  const today = new Date();
  const start = addDays(today, -7 * 17 - today.getDay());
  const cells = Array.from({ length: 18 * 7 }, (_, k) => addDays(start, k));
  return (
    <div className="grid grid-flow-col grid-rows-7 gap-[3px]">
      {cells.map((d) => {
        const k = isoDay(d);
        return <div key={k} title={k} className={cn("size-2.5 rounded-[2px]", d > today ? "bg-transparent" : set.has(k) ? "bg-nexus-accent" : "bg-muted")} />;
      })}
    </div>
  );
}

function FirstRun() {
  const profile = useProfile();
  return profile.data?.needs_onboarding ? <Navigate to="/welcome" replace /> : null;
}

export function Dashboard() {
  const summary = useSummary();
  const today = useToday();
  const plan = usePlan();
  const s = summary.data;
  const t = today.data;
  const todo = t?.today.filter((i) => i.kind !== "milestone") ?? [];
  const left = todo.filter((i) => i.status === "todo").reduce((a, i) => a + i.minutes, 0);
  return (
    <Page title="Dashboard">
      <FirstRun />
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <section className="rounded-xl border border-border p-4">
          <div className="mb-3 flex items-center gap-2">
            <CalendarDays className="size-4 text-nexus-accent" />
            <h2 className="text-sm font-semibold">Today</h2>
            {plan.data && <span className="text-xs text-muted-foreground">· week {plan.data.week}{plan.data.phase ? ` · ${plan.data.phase.title}` : ""}</span>}
            <span className="ml-auto font-mono text-[11px] text-muted-foreground">{left ? `${minutes(left)} left` : ""}</span>
          </div>
          {!t?.plan ? (
            <EmptyState title="No study plan yet" body="Tell Nexus how long you have and how many hours a week; it lays out lessons, problems, reviews and mock interviews on a calendar."
                        action={<Link to="/plan/new"><Button size="sm">Create a study plan</Button></Link>} />
          ) : todo.length === 0 ? (
            <p className="py-6 text-center text-sm text-muted-foreground">Nothing scheduled today. Rest, or get ahead from the <Link className="underline" to="/calendar">calendar</Link>.</p>
          ) : (
            <div className="flex flex-col">{todo.map((i) => <PlanItemRow key={i.id} i={i} />)}</div>
          )}
          {t && t.overdue.length > 0 && (
            <div className="mt-3 border-t border-border pt-3">
              <p className="mb-1 text-xs text-medium">{t.overdue.length} overdue item{t.overdue.length > 1 ? "s" : ""} — <Link to="/calendar" className="underline">rebalance the plan</Link> or catch up:</p>
              {t.overdue.slice(0, 4).map((i) => <PlanItemRow key={i.id} i={i} />)}
            </div>
          )}
        </section>

        <section className="flex flex-col gap-4 rounded-xl border border-border p-4">
          <div className="flex items-center gap-3">
            <Flame className={cn("size-5", s?.streak ? "text-orange-500" : "text-muted-foreground")} />
            <div><p className="text-2xl font-semibold tabular-nums">{s?.streak ?? 0}</p><p className="text-xs text-muted-foreground">day streak</p></div>
            <div className="ml-auto"><Heatmap days={s?.active_days ?? []} /></div>
          </div>
          {s?.tracks.map((tr) => (
            <Link key={tr.id} to={`/learn/${tr.id}`} className="group">
              <div className="mb-1 flex text-sm"><span className="group-hover:underline">{tr.title}</span><span className="ml-auto font-mono text-xs text-muted-foreground">{tr.completed}/{tr.lessons}</span></div>
              <div className="h-1.5 rounded-full bg-muted"><div className="h-1.5 rounded-full bg-nexus-accent" style={{ width: `${(tr.completed / Math.max(1, tr.lessons)) * 100}%` }} /></div>
            </Link>
          ))}
          <Link to="/problems" className="group">
            <div className="mb-1 flex text-sm"><span className="group-hover:underline">Coding problems</span><span className="ml-auto font-mono text-xs text-muted-foreground">{s?.problems.solved ?? 0}/{s?.problems.total ?? 0}</span></div>
            <div className="flex h-1.5 gap-0.5 overflow-hidden rounded-full bg-muted">
              {(["easy", "medium", "hard"] as const).map((d) => {
                const r = s?.by_difficulty.find((x) => x.difficulty === d);
                return <div key={d} className={cn("h-1.5", d === "easy" ? "bg-easy" : d === "medium" ? "bg-medium" : "bg-hard")} style={{ width: `${((r?.solved ?? 0) / Math.max(1, s?.problems.total ?? 1)) * 100}%` }} />;
              })}
            </div>
          </Link>
        </section>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-3">
        <section className="rounded-xl border border-border p-4">
          <SectionTitle>Continue</SectionTitle>
          {s?.recent.length ? s.recent.map((r) => (
            <Link key={r.id} to={`/learn/${r.id}`} className="flex items-center gap-2 rounded-md px-2 py-1.5 hover:bg-muted">
              {r.status === "completed" ? <CheckCircle2 className="size-4 text-ok" /> : <BookOpen className="size-4 text-medium" />}
              <span className="min-w-0 flex-1 truncate text-sm">{r.title}</span>
              <span className="text-[11px] text-muted-foreground">{timeAgo(r.updated_at)}</span>
            </Link>
          )) : (
            <Link to="/learn/system-design/foundations/request-lifecycle" className="flex items-center gap-2 rounded-md px-2 py-2 text-sm hover:bg-muted">
              Start with “How a Request Travels” <ArrowRight className="size-4" />
            </Link>
          )}
        </section>
        <section className="rounded-xl border border-border p-4">
          <SectionTitle>Problem topics</SectionTitle>
          <div className="flex flex-wrap gap-1.5">
            {s?.topics.map((tp) => (
              <Link key={tp.topic} to={`/problems?topic=${encodeURIComponent(tp.topic)}`} title={`${tp.solved}/${tp.total} solved`}
                    className="rounded-md border border-border px-2 py-1 text-xs hover:border-foreground/40"
                    style={{ background: `color-mix(in oklab, var(--nexus-accent) ${Math.round((tp.solved / Math.max(1, tp.total)) * 60)}%, transparent)` }}>
                {tp.topic} <span className="font-mono text-[10px] text-muted-foreground">{tp.solved}/{tp.total}</span>
              </Link>
            ))}
          </div>
        </section>
        <section className="rounded-xl border border-border p-4">
          <SectionTitle>Mock interviews</SectionTitle>
          {s?.interviews.length ? s.interviews.map((i) => (
            <Link key={i.id} to={`/interviews/${i.id}`} className="flex items-center gap-2 rounded-md px-2 py-1.5 hover:bg-muted">
              <MessagesSquare className="size-4 text-muted-foreground" />
              <span className="min-w-0 flex-1 truncate text-sm">{i.title}</span>
              <span className="font-mono text-xs">{i.score != null ? `${Number(i.score).toFixed(1)}/4` : i.status}</span>
            </Link>
          )) : <Link to="/interviews" className="flex items-center gap-2 px-2 py-2 text-sm hover:underline">Try an AI-graded mock interview <ArrowRight className="size-4" /></Link>}
        </section>
      </div>
    </Page>
  );
}
