import { ArrowRight, BookOpen, CheckCircle2, ChevronDown, Clock, RefreshCw, Route as RouteIcon, Signal } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";

import { usePath, usePaths, useTracks, type LessonRow, type ModuleRow, type Track } from "@/api/client";
import { DiffBadge, LevelBadge, ProgressDot } from "@/components/common/Badges";
import { ErrorBox, Loading, Page, SectionTitle } from "@/components/layout/Layout";
import { Button } from "@/components/ui/button";
import { cn, LEVEL_LABEL, minutes } from "@/lib/utils";

const SWATCH: Record<string, string> = {
  sand: "var(--scene-orange)", green: "var(--scene-green)", violet: "var(--scene-violet)", orange: "var(--scene-orange)",
  blue: "var(--scene-blue)", teal: "var(--scene-teal)", rose: "var(--scene-rose)", slate: "var(--scene-slate)", olive: "var(--scene-yellow)",
};

const lessonsOf = (t: Track) => t.modules.flatMap((m) => m.lessons);
const total = (ls: LessonRow[]) => minutes(ls.reduce((s, l) => s + l.minutes, 0));
/** "Beginner to Advanced", from the first and last module. */
const levels = (t: Track) => {
  const [a, b] = [t.modules[0]?.level, t.modules.at(-1)?.level].map((l) => LEVEL_LABEL[l ?? ""] ?? "");
  return a === b ? a : `${a} to ${b}`;
};

export function CourseCard({ t }: { t: Track }) {
  const ls = lessonsOf(t), done = ls.filter((l) => l.progress === "completed").length;
  return (
    <Link to={`/learn/${t.id}`} className="group flex flex-col rounded-2xl border border-border bg-card p-6 transition-colors hover:border-nexus-ink">
      <span className="mb-4 flex h-2 gap-1" aria-hidden>{t.modules.map((m) => <span key={m.id} className="h-2 flex-1 rounded-full" style={{ background: SWATCH[m.color] ?? SWATCH.blue }} />)}</span>
      <span className="text-lg leading-snug font-semibold group-hover:underline">{t.title}</span>
      <span className="mt-1.5 text-sm leading-relaxed text-muted-foreground">{t.course?.tagline ?? t.summary}</span>
      <span className="mt-auto flex flex-wrap gap-x-3 pt-5 text-xs text-muted-foreground"><span>{levels(t)}</span><span>{ls.length} lessons</span><span>{total(ls)}</span></span>
      {done > 0 && <span className="mt-3 h-1.5 rounded-full bg-muted"><span className="block h-1.5 rounded-full bg-nexus-accent" style={{ width: `${(done / ls.length) * 100}%` }} /></span>}
    </Link>
  );
}

/** Every course: the redesigned reading courses first, then the older step-through ones. */
export function Catalogue() {
  const tracks = useTracks();
  if (tracks.isLoading) return <Loading />;
  if (!tracks.data) return <ErrorBox error={tracks.error ?? "No courses"} />;
  const groups: [string, string, Track[]][] = [
    ["Reading courses", "Written lessons with walkthroughs, quizzes, videos and articles.", tracks.data.filter((t) => t.course)],
    ["Step-through courses", "The earlier format: a diagram you step through, then a write-up. These are being redesigned.", tracks.data.filter((t) => !t.course)],
  ];
  return (
    <div className="flex flex-col gap-12">
      {groups.filter(([, , ts]) => ts.length).map(([title, note, ts]) => (
        <section key={title}>
          <h2 className="text-xl font-semibold tracking-tight">{title}</h2>
          <p className="mt-1 mb-5 text-sm text-muted-foreground">{note}</p>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{ts.map((t) => <CourseCard key={t.id} t={t} />)}</div>
        </section>
      ))}
    </div>
  );
}

export function CoursesPage() {
  return <Page title="Courses"><Catalogue /></Page>;
}

function Module({ m, open, onToggle }: { m: ModuleRow; open: boolean; onToggle: () => void }) {
  const done = m.lessons.filter((l) => l.progress === "completed").length;
  return (
    <section id={m.slug} className="scroll-mt-6 overflow-hidden rounded-2xl border border-border">
      <button type="button" aria-expanded={open} onClick={onToggle} className="flex w-full items-start gap-4 p-5 text-left hover:bg-muted/40">
        <span className="grid size-10 shrink-0 place-items-center rounded-xl font-mono text-sm font-semibold" style={{ background: SWATCH[m.color] ?? SWATCH.blue }}>{m.num}</span>
        <span className="min-w-0 flex-1">
          <span className="flex flex-wrap items-center gap-2"><span className="font-semibold">{m.title}</span><LevelBadge level={m.level} /></span>
          <span className="mt-1 block text-sm text-muted-foreground">{m.summary}</span>
          <span className="mt-2 block text-xs text-muted-foreground">{m.lessons.length} lessons · {total(m.lessons)}{done ? ` · ${done} done` : ""}</span>
        </span>
        <ChevronDown className={cn("mt-2 size-5 text-muted-foreground transition-transform", open && "rotate-180")} />
      </button>
      {open && (
        <ul className="border-t border-border p-2">
          {m.lessons.map((l) => (
            <li key={l.id}>
              <Link to={`/learn/${l.id}`} className="group flex items-start gap-3 rounded-xl px-3 py-2.5 hover:bg-muted">
                <ProgressDot status={l.progress} className="mt-0.5" />
                <span className="min-w-0 flex-1"><span className="block text-sm font-medium group-hover:underline">{l.title}</span><span className="block text-sm text-muted-foreground">{l.summary}</span></span>
                <span className="shrink-0 pt-0.5 text-xs text-muted-foreground">{l.minutes} min</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function Points({ title, items }: { title: string; items: string[] }) {
  return items.length ? (
    <div>
      <h2 className="mb-2 text-sm font-semibold">{title}</h2>
      <ul className="flex list-disc flex-col gap-1.5 pl-4 text-sm text-muted-foreground">{items.map((i) => <li key={i}>{i}</li>)}</ul>
    </div>
  ) : null;
}

export function TrackPage() {
  const { track } = useParams();
  const tracks = useTracks();
  const { hash } = useLocation();
  const t = tracks.data?.find((x) => x.id === track);
  const [toggled, setToggled] = useState<Record<string, boolean>>({});
  useEffect(() => {
    if (t) document.title = `${t.title} · Nexus`;
    if (hash && t) document.getElementById(hash.slice(1))?.scrollIntoView({ behavior: "smooth" });
  }, [hash, t]);
  if (tracks.isLoading) return <Loading />;
  if (!t) return <ErrorBox error={tracks.error ?? "No such course"} />;
  const all = lessonsOf(t);
  const done = all.filter((l) => l.progress === "completed").length;
  const next = all.find((l) => l.progress !== "completed");
  const c = t.course;
  const current = hash.slice(1) || next?.module_id.split("/")[1] || t.modules[0]?.slug;
  return (
    <>
      <div className="border-b border-border bg-muted/40">
        <div className="mx-auto max-w-6xl px-5 py-10 md:px-8 md:py-14">
          <Link to="/courses" className="text-sm text-muted-foreground hover:underline">Courses</Link>
          <h1 className="mt-2 max-w-3xl text-3xl font-semibold tracking-tight md:text-5xl md:leading-[1.1]">{t.title}</h1>
          <p className="mt-4 max-w-2xl text-lg leading-relaxed text-muted-foreground">{c?.tagline ?? t.summary}</p>
          <div className="mt-5 flex flex-wrap gap-x-5 gap-y-2 text-sm text-muted-foreground">
            <span className="flex items-center gap-1.5"><Signal className="size-4" />{levels(t)}</span>
            <span className="flex items-center gap-1.5"><BookOpen className="size-4" />{all.length} lessons in {t.modules.length} modules</span>
            <span className="flex items-center gap-1.5"><Clock className="size-4" />{total(all)}</span>
            {c && <span className="flex items-center gap-1.5"><RefreshCw className="size-4" />Checked {c.updated}</span>}
          </div>
          <div className="mt-7 flex flex-wrap items-center gap-4">
            {next ? <Button asChild size="lg"><Link to={`/learn/${next.id}`}>{done ? "Continue" : "Start the course"} <ArrowRight className="size-4" /></Link></Button> : <span className="flex items-center gap-2 font-medium text-ok"><CheckCircle2 className="size-5" /> You finished this course</span>}
            {done > 0 && next && <span className="text-sm text-muted-foreground">{done} of {all.length} done. Next: {next.title}</span>}
          </div>
        </div>
      </div>
      <div className="mx-auto grid max-w-6xl gap-10 px-5 py-10 md:px-8 lg:grid-cols-[minmax(0,1fr)_300px]">
        <div className="min-w-0">
          {c && (
            <section className="mb-10">
              <h2 className="mb-4 text-xl font-semibold tracking-tight">What you’ll be able to do</h2>
              <ul className="grid gap-x-6 gap-y-3 sm:grid-cols-2">{c.outcomes.map((o) => <li key={o} className="flex gap-2.5 text-sm leading-relaxed"><CheckCircle2 className="mt-0.5 size-4 shrink-0 text-nexus-ink" />{o}</li>)}</ul>
            </section>
          )}
          <h2 className="mb-4 text-xl font-semibold tracking-tight">Contents</h2>
          <div className="flex flex-col gap-3">{t.modules.map((m) => <Module key={m.id} m={m} open={toggled[m.slug] ?? m.slug === current} onToggle={() => setToggled((o) => ({ ...o, [m.slug]: !(o[m.slug] ?? m.slug === current) }))} />)}</div>
        </div>
        {c && <aside className="flex flex-col gap-7 lg:sticky lg:top-8 lg:self-start"><Points title="Who it is for" items={c.audience} /><Points title="Before you start" items={c.before} /></aside>}
      </div>
    </>
  );
}

export function PathsPage() {
  const paths = usePaths();
  if (paths.isLoading) return <Loading />;
  return (
    <Page title="Learning paths">
      <p className="mb-5 max-w-2xl text-sm text-muted-foreground">
        One ordered route per engineering level, across the courses. Each path says what interviewers expect at that level.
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
