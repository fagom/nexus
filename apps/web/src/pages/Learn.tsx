import { CheckCircle2, Circle, CircleDot, Clock, FlaskConical, Route as RouteIcon } from "lucide-react";
import { useEffect } from "react";
import { Link, useLocation, useParams } from "react-router-dom";

import { useLabs, usePath, usePaths, useTracks, type LessonRow, type ModuleRow } from "@/api/client";
import { DiffBadge, LevelBadge } from "@/components/common/Badges";
import { ErrorBox, Loading, Page, SectionTitle } from "@/components/layout/Layout";
import { cn, minutes } from "@/lib/utils";

const SWATCH: Record<string, string> = {
  sand: "var(--scene-orange)", green: "var(--scene-green)", violet: "var(--scene-violet)", orange: "var(--scene-orange)",
  blue: "var(--scene-blue)", teal: "var(--scene-teal)", rose: "var(--scene-rose)", slate: "var(--scene-slate)", olive: "var(--scene-yellow)",
};

export function ProgressDot({ status }: { status: string | null }) {
  if (status === "completed") return <CheckCircle2 className="size-4 shrink-0 text-ok" />;
  if (status === "started") return <CircleDot className="size-4 shrink-0 text-medium" />;
  return <Circle className="size-4 shrink-0 text-muted-foreground/40" />;
}

function LessonLine({ l }: { l: LessonRow }) {
  return (
    <Link to={`/learn/${l.id}`} className="group flex items-center gap-3 rounded-md px-2 py-1.5 hover:bg-muted">
      <ProgressDot status={l.progress} />
      <span className="min-w-0 flex-1 truncate text-sm group-hover:underline">{l.title}</span>
      {l.status === "ready" && <span className="hidden rounded bg-nexus-accent/15 px-1.5 py-0.5 text-[10px] text-nexus-accent sm:inline">interactive</span>}
      <span className="w-14 text-right font-mono text-[11px] text-muted-foreground">{l.minutes}m</span>
    </Link>
  );
}

function ModuleCard({ m }: { m: ModuleRow }) {
  const project = useLabs().data?.find((x) => x.module_id === m.id && !x.lesson_id);
  const done = m.lessons.filter((l) => l.progress === "completed").length;
  const total = m.lessons.reduce((s, l) => s + l.minutes, 0);
  return (
    <section id={m.slug} className="scroll-mt-20 overflow-hidden rounded-xl border border-border">
      <div className="flex items-start gap-3 border-b border-border p-4" style={{ background: `color-mix(in oklab, ${SWATCH[m.color] ?? SWATCH.blue} 22%, transparent)` }}>
        <span className="font-mono text-2xl font-semibold opacity-60">{m.num}</span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-base font-semibold">{m.title}</h2>
            <LevelBadge level={m.level} />
          </div>
          <p className="mt-0.5 text-sm text-muted-foreground">{m.summary}</p>
        </div>
        <div className="text-right font-mono text-[11px] text-muted-foreground">
          <div>{done}/{m.lessons.length} done</div>
          <div className="flex items-center justify-end gap-1"><Clock className="size-3" />{minutes(total)}</div>
        </div>
      </div>
      <div className="h-1 bg-muted"><div className="h-1 bg-nexus-accent transition-all" style={{ width: `${(done / Math.max(1, m.lessons.length)) * 100}%` }} /></div>
      <div className="flex flex-col p-2">{m.lessons.map((l) => <LessonLine key={l.id} l={l} />)}</div>
      {project && (
        <Link to={`/labs/${project.id}`} className="flex items-center gap-3 border-t border-border px-4 py-2 text-sm hover:bg-muted">
          <FlaskConical className="size-4 text-nexus-accent" />
          <span className="min-w-0 flex-1 truncate">{project.title}</span>
          <span className="font-mono text-[11px] text-muted-foreground">{project.passed}/{project.tasks} · {project.minutes}m</span>
        </Link>
      )}
    </section>
  );
}

export function TrackPage() {
  const { track } = useParams();
  const tracks = useTracks();
  const { hash } = useLocation();
  const t = tracks.data?.find((x) => x.id === track);
  useEffect(() => {
    if (hash && t) document.getElementById(hash.slice(1))?.scrollIntoView({ behavior: "smooth" });
  }, [hash, t]);
  if (tracks.isLoading) return <Loading />;
  if (!t) return <ErrorBox error={tracks.error ?? "No such track"} />;
  const all = t.modules.flatMap((m) => m.lessons);
  const done = all.filter((l) => l.progress === "completed").length;
  const next = all.find((l) => l.progress !== "completed");
  return (
    <Page title={t.title}>
      <div className="mb-6 flex flex-wrap items-end gap-4">
        <div className="min-w-0 flex-1">
          <p className="max-w-2xl text-sm text-muted-foreground">{t.summary}</p>
          <p className="mt-2 font-mono text-xs text-muted-foreground">{done} of {all.length} lessons · {all.filter((l) => l.status === "ready").length} interactive · {minutes(all.reduce((s, l) => s + l.minutes, 0))} total</p>
        </div>
        {next && <Link to={`/learn/${next.id}`} className="rounded-md bg-foreground px-3 py-2 text-sm font-medium text-background hover:bg-foreground/90">{done ? "Continue" : "Start"}: {next.title} →</Link>}
      </div>
      <div className="mb-6 flex flex-wrap gap-1.5">
        {t.modules.map((m) => <a key={m.id} href={`#${m.slug}`} className="rounded-full border border-border px-2.5 py-1 text-xs text-muted-foreground hover:text-foreground"><span className="font-mono">{m.num}</span> {m.title}</a>)}
      </div>
      <div className="grid gap-5 xl:grid-cols-2">{t.modules.map((m) => <ModuleCard key={m.id} m={m} />)}</div>
    </Page>
  );
}

export function PathsPage() {
  const paths = usePaths();
  if (paths.isLoading) return <Loading />;
  return (
    <Page title="Learning paths">
      <p className="mb-5 max-w-2xl text-sm text-muted-foreground">
        One ordered route per engineering level, across both tracks and coding practice. Each path says what interviewers expect at that level.
        Pick the level you are interviewing for — or the one below it if you are rusty.
      </p>
      <div className="grid gap-4 md:grid-cols-2">
        {paths.data?.map((p) => (
          <Link key={p.id} to={`/paths/${p.id}`} className="flex flex-col gap-2 rounded-xl border border-border p-4 hover:border-foreground/30">
            <div className="flex items-center gap-2">
              <RouteIcon className="size-4 text-nexus-accent" />
              <span className="font-semibold">{p.title}</span>
              <span className="ml-auto rounded-full bg-muted px-2 py-0.5 font-mono text-[10px]">{p.level}</span>
            </div>
            <p className="text-sm text-muted-foreground">{p.summary}</p>
            <div className="mt-auto flex items-center gap-2 pt-2">
              <div className="h-1.5 flex-1 rounded-full bg-muted"><div className="h-1.5 rounded-full bg-nexus-accent" style={{ width: `${(p.done / Math.max(1, p.total)) * 100}%` }} /></div>
              <span className="font-mono text-[11px] text-muted-foreground">{p.done}/{p.total}</span>
            </div>
          </Link>
        ))}
      </div>
    </Page>
  );
}

export function PathPage() {
  const { id = "" } = useParams();
  const path = usePath(id);
  if (path.isLoading) return <Loading />;
  if (!path.data) return <ErrorBox error={path.error ?? "No such path"} />;
  const p = path.data;
  const weeks = new Map<number, typeof p.items>();
  for (const it of p.items) {
    const w = it.week ?? 0;
    weeks.set(w, [...(weeks.get(w) ?? []), it]);
  }
  const next = p.items.find((i) => i.kind !== "milestone" && i.progress !== "completed");
  return (
    <Page title={p.title}>
      <div className="mb-6 grid gap-5 lg:grid-cols-[1fr_360px]">
        <div>
          <p className="text-sm text-muted-foreground">{p.summary}</p>
          {next && (
            <Link to={next.kind === "lesson" ? `/learn/${next.ref_id}` : `/problems/${next.ref_id}`} className="mt-4 inline-block rounded-md bg-foreground px-3 py-2 text-sm font-medium text-background">
              Next: {next.title} →
            </Link>
          )}
        </div>
        <div className="rounded-xl border border-border p-4">
          <SectionTitle>What interviewers expect</SectionTitle>
          <ul className="flex list-disc flex-col gap-1.5 pl-4 text-sm">{p.expectations.map((e, i) => <li key={i}>{e}</li>)}</ul>
        </div>
      </div>
      <div className="flex flex-col gap-5">
        {[...weeks.entries()].map(([w, items]) => (
          <section key={w}>
            <SectionTitle>{w ? `Week ${w}` : "Anytime"}</SectionTitle>
            <div className="flex flex-col rounded-xl border border-border p-2">
              {items.map((it) => it.kind === "milestone" ? (
                <div key={it.position} className="m-1 rounded-md bg-muted/50 px-3 py-2 text-sm"><span className="font-medium">Milestone:</span> {it.title}{it.note ? ` — ${it.note}` : ""}</div>
              ) : (
                <Link key={it.position} to={it.kind === "lesson" ? `/learn/${it.ref_id}` : `/problems/${it.ref_id}`} className="flex items-center gap-3 rounded-md px-2 py-1.5 hover:bg-muted">
                  <ProgressDot status={it.progress} />
                  <span className={cn("rounded px-1.5 py-0.5 font-mono text-[10px]", it.kind === "lesson" ? "bg-sky-500/10 text-sky-600 dark:text-sky-400" : "bg-amber-500/10 text-amber-600 dark:text-amber-400")}>{it.kind}</span>
                  <span className="min-w-0 flex-1 truncate text-sm">{it.title}</span>
                  {it.note && <span className="hidden truncate text-xs text-muted-foreground md:inline">{it.note}</span>}
                  {it.difficulty && <DiffBadge d={it.difficulty} />}
                  {it.module_title && <span className="hidden text-[11px] text-muted-foreground lg:inline">{it.module_title}</span>}
                </Link>
              ))}
            </div>
          </section>
        ))}
      </div>
    </Page>
  );
}
