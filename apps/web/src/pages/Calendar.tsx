import { CalendarPlus, ChevronLeft, ChevronRight, Download, Loader2, RefreshCw, Scale } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import {
  useCreatePlan, useEndPlan, usePatchItem, usePlan, usePlanItems, usePlanPreview, usePlanTemplates, useProfile, useRebalance, useToday, useTracks,
  type PlanItem, type PlanSettings,
} from "@/api/client";
import { EmptyState, Loading, Page, SectionTitle } from "@/components/layout/Layout";
import { DAYS, spread, StudyDaysPicker, type Mins } from "@/components/plan/StudyDays";
import { Trimmed } from "@/components/plan/Trimmed";
import { Button } from "@/components/ui/button";
import { addDays, cn, isoDay, minutes, parseDay } from "@/lib/utils";

import { ITEM_ICON, PlanItemRow, itemHref } from "./Dashboard";

const KIND_CLS: Record<PlanItem["kind"], string> = {
  lesson: "bg-sky-500/15 text-sky-700 dark:text-sky-300", problem: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  lab: "bg-teal-500/15 text-teal-700 dark:text-teal-300",
  review: "bg-violet-500/15 text-violet-700 dark:text-violet-300", mock: "bg-rose-500/15 text-rose-700 dark:text-rose-300",
  milestone: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
};

function monday(d: Date) { return addDays(d, -((d.getDay() + 6) % 7)); }

// ----------------------------------------------------------- plan wizard ---

export function PlanNewPage() {
  const templates = usePlanTemplates();
  const tracks = useTracks();
  const preview = usePlanPreview();
  const create = useCreatePlan();
  const navigate = useNavigate();
  const [tid, setTid] = useState("");
  const [start, setStart] = useState(isoDay(new Date()));
  const [weeks, setWeeks] = useState(26);
  const [mins, setMins] = useState<Mins>(spread(5, 90));
  const [fit, setFit] = useState(true);
  const [labs, setLabs] = useState(false);
  const profile = useProfile();
  const [trackSel, setTrackSel] = useState(["system-design", "ai-system-design", "machine-learning", "low-level-design", "coding"]);
  const [open, setOpen] = useState(false);
  const [perWeek, setPerWeek] = useState(3);
  const [mods, setMods] = useState<Record<string, "study" | "skim" | "skip">>({});
  useEffect(() => {
    if (!tid && templates.data?.length) { setTid(templates.data[0]!.id); setWeeks(templates.data[0]!.weeks); }
  }, [templates.data, tid]);
  useEffect(() => {  // start from what was said during onboarding
    const p = profile.data?.profile;
    if (!p) return;
    if (p.days.length) setMins(Object.fromEntries(DAYS.map((d) => [d, p.days.includes(d) ? p.minutes : 0])));
    if (p.tracks.length) setTrackSel(p.tracks);
    if (p.strong.length) setMods(Object.fromEntries(p.strong.map((m) => [m, "skim" as const])));
  }, [profile.data]);
  const tmpl = open ? undefined : templates.data?.find((t) => t.id === tid);
  const template_id = open ? null : tid;
  const settings: PlanSettings = {
    start, weeks, minutes: mins, tracks: trackSel, reviews: true, fit, labs, problems_per_week: perWeek,
    skip_modules: Object.entries(mods).filter(([, v]) => v === "skip").map(([k]) => k),
    skim_modules: Object.entries(mods).filter(([, v]) => v === "skim").map(([k]) => k),
  };
  const key = JSON.stringify([template_id, settings]);
  useEffect(() => {
    if (template_id === "") return;
    const t = setTimeout(() => preview.mutate({ template_id, settings }), 350);
    return () => clearTimeout(t);
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps
  const pv = preview.data;
  const maxWeek = Math.max(1, ...(pv?.weeks.map((w) => w.minutes) ?? [1]));
  const toggleTrack = (t: string) => setTrackSel((s) => s.includes(t) ? s.filter((x) => x !== t) : [...s, t]);

  return (
    <Page title="New study plan">
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
        <div className="flex flex-col gap-6">
          <section>
            <SectionTitle>1 · Pick a plan</SectionTitle>
            <div className="grid gap-2 sm:grid-cols-2">
              {templates.data?.map((t) => (
                <button key={t.id} type="button" onClick={() => { setOpen(false); setTid(t.id); setWeeks(t.weeks); }}
                        className={cn("rounded-xl border p-3 text-left", !open && tid === t.id ? "border-foreground bg-muted/40" : "border-border hover:border-foreground/40")}>
                  <div className="flex items-center gap-2"><span className="text-sm font-semibold">{t.title}</span><span className="ml-auto font-mono text-[11px] text-muted-foreground">{t.weeks} wk</span></div>
                  <p className="mt-1 text-xs text-muted-foreground">{t.summary}</p>
                </button>
              ))}
              <button type="button" aria-pressed={open} onClick={() => setOpen(true)}
                      className={cn("rounded-xl border p-3 text-left", open ? "border-foreground bg-muted/40" : "border-border hover:border-foreground/40")}>
                <div className="flex items-center gap-2"><span className="text-sm font-semibold">Custom, at my own pace</span><span className="ml-auto font-mono text-[11px] text-muted-foreground">no end date</span></div>
                <p className="mt-1 text-xs text-muted-foreground">Cover everything you choose, mixed every week, at the number of days you can give. Nothing is trimmed.</p>
              </button>
            </div>
            {tmpl && (
              <ol className="mt-3 flex flex-col gap-1 text-xs">
                {tmpl.body.phases.map((p, i) => <li key={i}><span className="font-medium">{p.title}</span> <span className="text-muted-foreground">({p.weeks} wk) — {p.focus}</span></li>)}
              </ol>
            )}
          </section>

          <section>
            <SectionTitle>2 · When and how much</SectionTitle>
            <div className="flex flex-wrap items-end gap-4">
              <label className="flex flex-col gap-1 text-xs text-muted-foreground">Start<input type="date" value={start} onChange={(e) => setStart(e.target.value)} className="rounded-md border border-border bg-background px-2 py-1.5 text-sm text-foreground" /></label>
              {open ? (
                <>
                  <label className="flex flex-col gap-1 text-xs text-muted-foreground">Coding problems a week<input type="number" min={0} max={14} value={perWeek} onChange={(e) => setPerWeek(Math.min(14, Math.max(0, Number(e.target.value) || 0)))} className="w-24 rounded-md border border-border bg-background px-2 py-1.5 text-sm text-foreground" /></label>
                  <span className="pb-2 text-xs text-muted-foreground">{preview.data ? `projected finish ${preview.data.end}` : "working out the finish date…"}</span>
                </>
              ) : (
                <>
                  <label className="flex flex-col gap-1 text-xs text-muted-foreground">Weeks<input type="number" min={2} max={104} value={weeks} onChange={(e) => setWeeks(Number(e.target.value) || 1)} className="w-20 rounded-md border border-border bg-background px-2 py-1.5 text-sm text-foreground" /></label>
                  <span className="pb-2 text-xs text-muted-foreground">ends {isoDay(addDays(parseDay(start), weeks * 7))} · interview-ready around then</span>
                </>
              )}
            </div>
            <div className="mt-3"><StudyDaysPicker value={mins} onChange={setMins} /></div>
            {!open && <label className="mt-3 flex items-start gap-2 text-sm">
              <input type="checkbox" className="mt-1" checked={fit} onChange={(e) => setFit(e.target.checked)} />
              <span>Fit the plan to my time <span className="block text-xs text-muted-foreground">Trims extra reviews and coding volume first, then skims or drops the least important modules.</span></span>
            </label>}
          </section>

          <section>
            <SectionTitle>3 · What to cover</SectionTitle>
            <div className="mb-3 flex flex-wrap gap-2">
              {([["system-design", "System design"], ["ai-system-design", "AI system design"], ["machine-learning", "Machine learning"], ["low-level-design", "Low-level design"], ["coding", "Coding (DSA + problems)"], ["python", "Python"], ["java", "Java"], ["git", "Git"], ["claude", "Claude"], ["plugins", "Plugins"], ["neovim", "Neovim"], ["behavioral", "Behavioural interviews"], ["sql", "SQL & databases"], ["cloud-native", "Cloud & Kubernetes"], ["computer-systems", "Networks & OS"], ["go", "Go"], ["frontend", "Frontend"]] as const).map(([k, l]) => (
                <label key={k} className="flex items-center gap-1.5 text-sm"><input type="checkbox" checked={trackSel.includes(k)} onChange={() => toggleTrack(k)} /> {l}</label>
              ))}
            </div>
            <label className="mb-3 flex items-start gap-2 text-sm">
              <input type="checkbox" className="mt-1" checked={labs} onChange={(e) => setLabs(e.target.checked)} />
              <span>Schedule hands-on labs <span className="block text-xs text-muted-foreground">Each lab follows its lesson.{open ? "" : " They are the first thing trimmed if time is short."}</span></span>
            </label>
            <p className="mb-2 text-xs text-muted-foreground">Already strong in a module? Skim it (half time) or skip it. Shaky? Leave it on “study”.</p>
            <div className="flex max-h-80 flex-col overflow-y-auto rounded-lg border border-border p-1">
              {tracks.data?.filter((t) => trackSel.includes(t.id)).flatMap((t) => t.modules.map((m) => (
                <div key={m.id} className="flex items-center gap-2 rounded px-2 py-1 hover:bg-muted/50">
                  <span className="font-mono text-[10px] text-muted-foreground">{t.id === "system-design" ? "SD" : t.id === "low-level-design" ? "LLD" : t.id === "dsa" ? "DSA" : t.id === "python" ? "PY" : t.id === "java" ? "JV" : t.id === "git" ? "GIT" : t.id === "claude" ? "CC" : t.id === "plugins" ? "PL" : t.id === "neovim" ? "NV" : t.id === "behavioral" ? "BI" : t.id === "sql" ? "SQL" : t.id === "cloud-native" ? "K8S" : t.id === "computer-systems" ? "OS" : t.id === "go" ? "GO" : t.id === "frontend" ? "FE" : t.id === "machine-learning" ? "ML" : "AI"} {m.num}</span>
                  <span className="min-w-0 flex-1 truncate text-sm">{m.title}</span>
                  <div className="flex rounded-md border border-border p-0.5">
                    {(["study", "skim", "skip"] as const).map((v) => (
                      <button key={v} type="button" onClick={() => setMods((s) => ({ ...s, [m.id]: v }))}
                              className={cn("rounded px-1.5 py-0.5 text-[11px]", (mods[m.id] ?? "study") === v ? "bg-foreground text-background" : "text-muted-foreground")}>{v}</button>
                    ))}
                  </div>
                </div>
              )))}
            </div>
          </section>
        </div>

        <aside className="flex flex-col gap-4 lg:sticky lg:top-20 lg:self-start">
          <div className="rounded-xl border border-border p-4">
            <SectionTitle>Preview</SectionTitle>
            {!pv ? <p className="text-sm text-muted-foreground">{preview.isPending ? "Planning…" : "Pick a plan."}</p> : (
              <>
                <div className="mb-3 grid grid-cols-3 gap-2 text-center">
                  <div><p className="text-xl font-semibold tabular-nums">{pv.summary.items}</p><p className="text-[11px] text-muted-foreground">items</p></div>
                  <div><p className="text-xl font-semibold tabular-nums">{Math.round(pv.summary.planned_minutes / 60)} h</p><p className="text-[11px] text-muted-foreground">planned</p></div>
                  <div><p className="text-xl font-semibold tabular-nums">{Math.round(pv.summary.budget_minutes / 60)} h</p><p className="text-[11px] text-muted-foreground">available</p></div>
                </div>
                <div className="flex h-28 items-end gap-[2px]">
                  {pv.weeks.map((w) => (
                    <div key={w.week} title={`${w.week}: ${minutes(w.minutes)} · ${w.lesson} lessons, ${w.problem} problems, ${w.review} reviews, ${w.mock} mocks`}
                         className="flex-1 rounded-t-sm bg-nexus-accent/70" style={{ height: `${(w.minutes / maxWeek) * 100}%` }} />
                  ))}
                </div>
                <p className="mt-1 text-[11px] text-muted-foreground">minutes per week</p>
                <div className="mt-3"><Trimmed summary={pv.summary} tracks={tracks.data} /></div>
              </>
            )}
          </div>
          {create.error && <p className="text-sm text-destructive">{create.error.message}</p>}
          <Button disabled={template_id === "" || create.isPending || !trackSel.length} onClick={() => create.mutate({ template_id, settings }, { onSuccess: () => navigate("/calendar") })}>
            {create.isPending ? <Loader2 className="size-4 animate-spin" /> : <CalendarPlus className="size-4" />} Create plan
          </Button>
          <p className="text-xs text-muted-foreground">Creating a plan replaces your current one. Finished lessons and solved problems are never rescheduled.</p>
        </aside>
      </div>
    </Page>
  );
}

// -------------------------------------------------------------- calendar ---

/** Cumulative minutes by day, from the start of the plan to a week ahead. */
function Burn({ burn, start }: { burn: { day: string; planned: number; done: number }[]; start: string }) {
  if (!burn.length) return null;
  const today = isoDay(new Date());
  const ahead = [isoDay(addDays(parseDay(today), 7)), isoDay(addDays(parseDay(start), 13))].sort()[1]!;
  const byDay = new Map(burn.map((b) => [b.day, b]));
  // Work finished before a plan that starts later counts on its first day.
  const early = burn.filter((b) => b.day < start).reduce((a, b) => a + b.done, 0);
  const planned = [0], done = [0];  // both lines start from nothing, so the first day already shows
  let p = 0, d = early, soFar = 0;
  for (let day = start; day <= ahead; day = isoDay(addDays(parseDay(day), 1))) {
    p += byDay.get(day)?.planned ?? 0;
    d += byDay.get(day)?.done ?? 0;
    planned.push(p);
    if (day <= today) { done.push(d); soFar = p; }
  }
  if (today < start && early) done.push(early);
  const doneNow = done[done.length - 1]!;
  const W = 300, H = 90;
  const max = Math.max(p, doneNow) || 1;
  const at = (v: number, i: number) => `${(i / Math.max(1, planned.length - 1)) * W},${H - (v / max) * (H - 4) - 2}`;
  return (
    <>
      <svg viewBox={`0 0 ${W} ${H}`} className="h-24 w-full" preserveAspectRatio="none" role="img" aria-label="Planned versus done">
        <polyline points={planned.map(at).join(" ")} fill="none" stroke="currentColor" strokeOpacity={0.35} strokeWidth={2} strokeDasharray="4 3" vectorEffect="non-scaling-stroke" />
        <polyline points={done.map(at).join(" ")} fill="none" stroke="var(--nexus-accent)" strokeWidth={2.5} vectorEffect="non-scaling-stroke" />
        {/* a zero-length line with round caps stays a circle when the chart is stretched */}
        <path d={`M${at(doneNow, done.length - 1)}h0`} stroke="var(--nexus-accent)" strokeWidth={7} strokeLinecap="round" vectorEffect="non-scaling-stroke" />
      </svg>
      <p className="text-[11px] text-muted-foreground">{minutes(doneNow)} done · {minutes(soFar)} planned by today</p>
    </>
  );
}

export function CalendarPage() {
  const plan = usePlan();
  const today = useToday();
  const rebalance = useRebalance();
  const end = useEndPlan();
  const patch = usePatchItem();
  const [view, setView] = useState<"month" | "week">("month");
  const [cursor, setCursor] = useState(() => new Date());
  const [sel, setSel] = useState(isoDay(new Date()));
  const [drag, setDrag] = useState<string | null>(null);

  const range = useMemo(() => {
    if (view === "week") { const s = monday(cursor); return [s, addDays(s, 7)] as const; }
    const first = new Date(cursor.getFullYear(), cursor.getMonth(), 1);
    const s = monday(first);
    return [s, addDays(s, 42)] as const;
  }, [view, cursor]);
  const items = usePlanItems(isoDay(range[0]), isoDay(range[1]));
  const byDay = useMemo(() => {
    const m = new Map<string, PlanItem[]>();
    for (const i of items.data ?? []) m.set(i.day, [...(m.get(i.day) ?? []), i]);
    return m;
  }, [items.data]);

  if (plan.isLoading) return <Loading />;
  const p = plan.data;
  if (!p) {
    return (
      <Page title="Study plan">
        <EmptyState title="No study plan yet" body="Give Nexus a date, or none at all, and the time you can spare; it lays out lessons, coding problems, spaced reviews and mock interviews across a calendar, and rebalances when life happens."
                    action={<Link to="/plan/new"><Button size="sm"><CalendarPlus className="size-4" /> Create a study plan</Button></Link>} />
      </Page>
    );
  }
  const days = Array.from({ length: (range[1].getTime() - range[0].getTime()) / 86400000 }, (_, k) => addDays(range[0], k));
  const todayIso = isoDay(new Date());
  const pct = Math.round((p.stats.done / Math.max(1, p.stats.total)) * 100);
  const selItems = byDay.get(sel) ?? [];
  const step = (n: number) => setCursor((c) => view === "week" ? addDays(c, 7 * n) : new Date(c.getFullYear(), c.getMonth() + n, 1));
  const ics = today.data?.ics_token ? `/api/plan.ics?token=${today.data.ics_token}` : null;

  return (
    <Page title="Study plan" wide actions={
      <div className="flex items-center gap-2">
        {ics && <a href={ics} download="nexus-plan.ics"><Button size="sm" variant="ghost"><Download className="size-3.5" /> .ics</Button></a>}
        <Button size="sm" variant="outline" disabled={rebalance.isPending} onClick={() => rebalance.mutate()} title={p.open ? "Move missed items forward and add new content" : "Repack everything not done from today to the end date"}>
          {rebalance.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <Scale className="size-3.5" />} Rebalance
        </Button>
        <Link to="/plan/new"><Button size="sm" variant="ghost"><RefreshCw className="size-3.5" /> New plan</Button></Link>
      </div>
    }>
      <div className="mb-5 grid gap-4 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <div className="rounded-xl border border-border p-4">
          <div className="flex flex-wrap items-baseline gap-x-3">
            <h2 className="font-semibold">{p.title}</h2>
            <span className="text-xs text-muted-foreground">{p.open ? `started ${p.start_date} · week ${p.week} · projected finish ${p.projected_end}` : `${p.start_date} → ${p.end_date} · week ${p.week}`}</span>
          </div>
          {p.phase && <p className="mt-1 text-sm"><span className="font-medium">Phase {p.phase.index}: {p.phase.title}</span> <span className="text-muted-foreground">(weeks {p.phase.week_from}–{p.phase.week_to}) — {p.phase.focus}</span></p>}
          <div className="mt-3 flex items-center gap-3">
            <div className="h-2 flex-1 rounded-full bg-muted"><div className="h-2 rounded-full bg-nexus-accent" style={{ width: `${pct}%` }} /></div>
            <span className="font-mono text-xs">{p.stats.done}/{p.stats.total} · {pct}%</span>
          </div>
          {p.stats.overdue > 0 && <p className="mt-2 text-xs text-medium">{p.stats.overdue} items overdue — press Rebalance to {p.open ? "move them forward" : "spread them over the remaining weeks"}.</p>}
          {rebalance.data && <p className="mt-2 text-xs">{rebalance.data.fits ? <span className="text-ok">{p.open ? "Rebalanced." : "Rebalanced: everything fits."}</span> : <span className="text-medium">{rebalance.data.advice}</span>}</p>}
          <div className="mt-3 flex flex-wrap gap-1">
            {p.phases.map((ph, i) => <span key={i} className={cn("rounded-full border px-2 py-0.5 text-[11px]", p.phase?.index === i + 1 ? "border-foreground" : "border-border text-muted-foreground")}>{i + 1}. {ph.title} · {ph.weeks}w</span>)}
          </div>
        </div>
        <div className="rounded-xl border border-border p-4">
          <div className="flex text-xs text-muted-foreground"><span>Progress vs plan</span><span className="ml-auto"><span className="text-nexus-accent">━</span> done <span className="ml-2 opacity-50">┅</span> planned</span></div>
          <Burn burn={p.burn} start={p.start_date} />
          <button type="button" className="mt-1 text-[11px] text-muted-foreground hover:text-destructive" onClick={() => end.mutate()}>end this plan</button>
        </div>
      </div>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_340px]">
        <div>
          <div className="mb-3 flex items-center gap-2">
            <Button size="icon-sm" variant="ghost" onClick={() => step(-1)} aria-label="Previous"><ChevronLeft className="size-4" /></Button>
            <Button size="sm" variant="outline" onClick={() => { setCursor(new Date()); setSel(todayIso); }}>Today</Button>
            <Button size="icon-sm" variant="ghost" onClick={() => step(1)} aria-label="Next"><ChevronRight className="size-4" /></Button>
            <h3 className="ml-2 text-sm font-semibold">{view === "month" ? cursor.toLocaleDateString(undefined, { month: "long", year: "numeric" }) : `Week of ${monday(cursor).toLocaleDateString(undefined, { day: "numeric", month: "short" })}`}</h3>
            <div className="ml-auto flex rounded-md border border-border p-0.5">
              {(["month", "week"] as const).map((v) => <button key={v} type="button" onClick={() => setView(v)} className={cn("rounded px-2 py-0.5 text-xs capitalize", view === v ? "bg-foreground text-background" : "text-muted-foreground")}>{v}</button>)}
            </div>
          </div>
          <div className="grid grid-cols-7 gap-px overflow-hidden rounded-xl border border-border bg-border">
            {DAYS.map((d) => <div key={d} className="bg-background px-2 py-1 text-[10px] font-medium tracking-wider text-muted-foreground uppercase">{d}</div>)}
            {days.map((d) => {
              const k = isoDay(d);
              const its = byDay.get(k) ?? [];
              const out = view === "month" && d.getMonth() !== cursor.getMonth();
              const mins = its.reduce((a, i) => a + i.minutes, 0);
              return (
                <div key={k} onClick={() => setSel(k)} onDragOver={(e) => e.preventDefault()}
                     onDrop={() => { if (drag) patch.mutate({ id: drag, day: k }); setDrag(null); }}
                     className={cn("flex cursor-pointer flex-col gap-0.5 bg-background p-1.5", view === "month" ? "min-h-24" : "min-h-72", out && "opacity-45", sel === k && "ring-2 ring-nexus-accent ring-inset")}>
                  <div className="flex items-center">
                    <span className={cn("grid size-5 place-items-center rounded-full font-mono text-[11px]", k === todayIso && "bg-nexus-accent text-black")}>{d.getDate()}</span>
                    {mins > 0 && <span className="ml-auto font-mono text-[9px] text-muted-foreground">{mins}m</span>}
                  </div>
                  {its.slice(0, view === "month" ? 4 : 30).map((i) => {
                    const Icon = ITEM_ICON[i.kind];
                    return (
                      <div key={i.id} draggable={i.kind !== "milestone"} onDragStart={() => setDrag(i.id)} title={i.title}
                           className={cn("flex items-center gap-1 truncate rounded px-1 py-0.5 text-[10.5px]", KIND_CLS[i.kind], i.status === "done" && "line-through opacity-50", i.status === "skipped" && "opacity-30")}>
                        <Icon className="size-3 shrink-0" /><span className="truncate">{i.title.replace(/^(Review|Retry|Remedial|Mock interview): /, "")}</span>
                      </div>
                    );
                  })}
                  {view === "month" && its.length > 4 && <span className="text-[10px] text-muted-foreground">+{its.length - 4} more</span>}
                </div>
              );
            })}
          </div>
          <div className="mt-2 flex flex-wrap gap-3 text-[11px] text-muted-foreground">
            {(Object.keys(KIND_CLS) as PlanItem["kind"][]).map((k) => <span key={k} className="flex items-center gap-1"><span className={cn("size-2.5 rounded-sm", KIND_CLS[k])} /> {k}</span>)}
            <span>· drag an item to move it</span>
          </div>
        </div>
        <aside className="rounded-xl border border-border p-3 xl:sticky xl:top-20 xl:self-start">
          <h3 className="mb-2 text-sm font-semibold">{parseDay(sel).toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}</h3>
          {selItems.length === 0 ? <p className="text-sm text-muted-foreground">Nothing planned.</p> : (
            <div className="flex flex-col">
              {selItems.map((i) => (
                <div key={i.id} className="group flex items-center">
                  <div className="min-w-0 flex-1"><PlanItemRow i={i} /></div>
                  {i.status === "todo" && i.kind !== "milestone" && (
                    <button type="button" className="px-1 text-[10px] text-muted-foreground opacity-0 group-hover:opacity-100 hover:text-foreground" onClick={() => patch.mutate({ id: i.id, status: "skipped" })}>skip</button>
                  )}
                </div>
              ))}
              <p className="mt-2 px-2 font-mono text-[11px] text-muted-foreground">{minutes(selItems.reduce((a, i) => a + i.minutes, 0))} planned</p>
              {selItems.some((i) => i.status === "todo" && i.kind !== "milestone") && (
                <Link to={itemHref(selItems.find((i) => i.status === "todo" && i.kind !== "milestone")!)} className="mt-2"><Button size="sm" className="w-full">Start the next item</Button></Link>
              )}
            </div>
          )}
        </aside>
      </div>
    </Page>
  );
}
