import {
  ArrowLeft, ArrowRight, Bookmark, BookmarkCheck, CheckCircle2, ChevronLeft, ChevronRight, Clock, ExternalLink, Lightbulb, Loader2,
  Play, Workflow,
  Maximize2, MessagesSquare, Minimize2, Sparkles, Target, TriangleAlert, GraduationCap, Crown,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { type Chapter, type Lesson as LessonT, type QA, type Step, useBookmark, useAnimations, useCheckAnswer, useLabs, useLesson, useNoteMutations, useProblems, useSaveProgress, useStartInterview } from "@/api/client";
import { CodeRunner } from "@/components/code/CodeRunner";
import { Lab } from "@/components/lab/Lab";
import { LevelBadge } from "@/components/common/Badges";
import { Markdown } from "@/components/common/Markdown";
import { YouTube } from "@/components/common/YouTube";
import { ErrorBox, Loading, PageHeader, SectionTitle } from "@/components/layout/Layout";
import { Animation } from "@/components/scene/Animation";
import { frameOf, SceneView } from "@/components/scene/Scene";
import { Viz } from "@/components/viz/Viz";
import { Button } from "@/components/ui/button";
import { cn, timeAgo } from "@/lib/utils";

const CHAPTER: Record<Chapter, string> = {
  setup: "Setup", problem: "Problem", technique: "Technique", solution: "Solution", tradeoff: "Trade-off", insight: "Insight", recap: "Recap",
};

function ChapterTag({ c }: { c: Chapter }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 font-mono text-[10px] font-semibold tracking-wider uppercase"
          style={{ color: `var(--chapter-${c})`, borderColor: `color-mix(in oklab, var(--chapter-${c}) 45%, transparent)` }}>
      <span className="size-1.5 rounded-full" style={{ background: `var(--chapter-${c})` }} /> {CHAPTER[c]}
    </span>
  );
}

const CALLOUT = {
  tip: { icon: Lightbulb, cls: "border-emerald-500/30 bg-emerald-500/5", label: "Tip" },
  insight: { icon: Sparkles, cls: "border-violet-500/30 bg-violet-500/5", label: "Insight" },
  warning: { icon: TriangleAlert, cls: "border-amber-500/40 bg-amber-500/5", label: "Watch out" },
  interview: { icon: GraduationCap, cls: "border-sky-500/30 bg-sky-500/5", label: "In the interview" },
  staff: { icon: Crown, cls: "border-amber-500/40 bg-amber-500/5", label: "Staff+ depth" },
};

function Metrics({ lesson, step }: { lesson: LessonT; step: Step }) {
  if (!lesson.body.metrics.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5">
      {lesson.body.metrics.map((m) => {
        const v = step.metrics[m.id];
        return (
          <div key={m.id} className="min-w-16 rounded-md border border-border bg-background/80 px-2 py-1 backdrop-blur">
            <div className="font-mono text-[9px] tracking-wider text-muted-foreground uppercase">{m.label}</div>
            <div className={cn("font-mono text-sm tabular-nums transition-colors", v == null ? "text-muted-foreground/50" : "text-foreground")}>
              {v == null ? "—" : `${typeof v === "number" ? v.toLocaleString() : v}${m.unit && typeof v === "number" ? ` ${m.unit}` : ""}`}
            </div>
          </div>
        );
      })}
    </div>
  );
}

function Stage({ lesson, step, setStep }: { lesson: LessonT; step: number; setStep: (n: number) => void }) {
  const steps = lesson.body.steps;
  const s = steps[step]!;
  const [full, setFull] = useState(false);
  const animated = useAnimations().data?.includes(lesson.id) ?? false;
  // Animated lessons open on Watch; whichever view you last chose is remembered.
  const preferred = () => (localStorage.getItem("nexus.lessonView") === "diagram" ? "diagram" : "watch");
  const [view, setView] = useState<"diagram" | "watch">(preferred);
  const chooseView = (v: "diagram" | "watch") => { setView(v); localStorage.setItem("nexus.lessonView", v); };
  const watching = animated && view === "watch";
  useEffect(() => setView(preferred()), [lesson.id]);
  const frame = useMemo(() => frameOf(steps.map((x) => x.scene)), [steps]);
  const Callout = s.callout ? CALLOUT[s.callout.kind] : null;
  return (
    <div className={full ? "contents" : "@container"}>
    <div className={cn("grid gap-4", full ? "fixed inset-0 z-40 bg-background p-4 lg:grid-rows-[minmax(0,1fr)] lg:grid-cols-[minmax(0,2.2fr)_minmax(320px,1fr)]" : "@3xl:grid-cols-[minmax(0,1.55fr)_minmax(320px,1fr)]")}>
      {/* Beside the text, the diagram stays in view while a long explanation scrolls. */}
      <div className={cn("flex min-w-0 flex-col overflow-hidden rounded-xl border border-border", !full && "@3xl:sticky @3xl:top-[4.25rem] @3xl:self-start")} style={{ background: "var(--scene-bg)" }}>
        <div className="flex items-start gap-2 p-3">
          {animated && (
            <div className="flex shrink-0 rounded-md border border-border bg-background/80 p-0.5 text-xs" role="group" aria-label="Diagram or animation">
              {(["diagram", "watch"] as const).map((v) => (
                <button key={v} type="button" aria-pressed={view === v} onClick={() => chooseView(v)}
                        className={cn("flex items-center gap-1 rounded px-2 py-1", view === v ? "bg-foreground text-background" : "text-muted-foreground hover:text-foreground")}>
                  {v === "watch" ? <Play className="size-3" /> : <Workflow className="size-3" />} {v === "watch" ? "Watch" : "Diagram"}
                </button>
              ))}
            </div>
          )}
          {!watching && <Metrics lesson={lesson} step={s} />}
          <div className="flex-1" />
          <Button size="icon-sm" variant="ghost" onClick={() => setFull((f) => !f)} aria-label={full ? "Exit full screen" : "Show the diagram full screen"}>
            {full ? <Minimize2 className="size-4" /> : <Maximize2 className="size-4" />}
          </Button>
        </div>
        <div className={cn("relative min-h-0 flex-1 px-2", full ? "h-full" : "h-[340px] md:h-[420px]")}>
          {watching ? <Animation id={lesson.id} title={lesson.title} className="block size-full" />
            : s.viz?.length ? <Viz panels={s.viz} /> : <SceneView scene={s.scene} frame={frame} className="size-full" label={s.title} />}
        </div>
        <div className="flex items-center gap-1 overflow-x-auto border-t border-border/60 px-2 py-2 scrollbar-auto-hide">
          {steps.map((st, i) => (
            <button key={i} type="button" onClick={() => { setView("diagram"); setStep(i); }}
                    className={cn("flex shrink-0 items-center gap-1.5 rounded-md px-2 py-1 text-xs transition-colors",
                      i === step ? "bg-foreground text-background" : i < step ? "text-foreground/80 hover:bg-muted" : "text-muted-foreground hover:bg-muted")}>
              <span className="font-mono text-[10px] opacity-70">{i + 1}</span> {st.short}
            </button>
          ))}
        </div>
      </div>

      <div className={cn("flex min-w-0 flex-col gap-3", full && "min-h-0 overflow-y-auto")}>
        <div className="flex items-center gap-2">
          <ChapterTag c={s.chapter} />
          <span className="font-mono text-[11px] text-muted-foreground">step {step + 1} / {steps.length}</span>
        </div>
        <h2 className="text-xl leading-tight font-semibold">{s.title}</h2>
        <div className="flex flex-col gap-1">{s.body.map((p, i) => <Markdown key={i}>{p}</Markdown>)}</div>
        {s.callout && Callout && (
          <div className={cn("flex gap-2.5 rounded-lg border p-3 text-sm", Callout.cls)}>
            <Callout.icon className="mt-0.5 size-4 shrink-0" />
            <div><span className="font-semibold">{Callout.label}. </span><Markdown className="inline [&_p]:inline">{s.callout.text}</Markdown></div>
          </div>
        )}
        {s.changes.length > 0 && (
          <ul className="flex flex-col gap-0.5 rounded-md bg-muted/50 p-2.5 font-mono text-xs">
            {s.changes.map((c, i) => (
              <li key={i} className={cn(c.startsWith("+") ? "text-ok" : c.startsWith("-") ? "text-bad" : "text-medium")}>{c}</li>
            ))}
          </ul>
        )}
        <div className="mt-auto flex items-center gap-2 pt-2">
          <Button variant="outline" size="sm" onClick={() => setStep(step - 1)} disabled={step === 0}><ChevronLeft className="size-4" /> Back</Button>
          <Button size="sm" onClick={() => setStep(step + 1)} disabled={step === steps.length - 1}>Next <ChevronRight className="size-4" /></Button>
          <span className="ml-auto hidden text-[11px] text-muted-foreground md:inline">← → to step</span>
        </div>
      </div>
    </div>
    </div>
  );
}

function QACard({ qa, index, lessonId }: { qa: QA; index: number; lessonId: string }) {
  const [show, setShow] = useState(false);
  const [mine, setMine] = useState("");
  const check = useCheckAnswer();
  const r = check.data;
  return (
    <div className="rounded-lg border border-border p-4">
      <div className="mb-2 flex items-start gap-2">
        <p className="flex-1 text-sm font-medium">{qa.q}</p>
        <LevelBadge level={qa.level} />
      </div>
      <textarea value={mine} onChange={(e) => setMine(e.target.value)} rows={4} placeholder="Answer as you would out loud in the interview…"
                className="w-full resize-y rounded-md border border-input bg-transparent p-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring/30" />
      <div className="mt-2 flex flex-wrap gap-2">
        <Button size="sm" onClick={() => check.mutate({ lesson_id: lessonId, index, answer: mine })} disabled={mine.trim().length < 3 || check.isPending}>
          {check.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <Sparkles className="size-3.5" />} Check my answer with AI
        </Button>
        <Button size="sm" variant="outline" onClick={() => setShow((s) => !s)}>{show ? "Hide" : "Show"} reference answer</Button>
      </div>
      {check.error && <p className="mt-2 text-sm text-destructive">{check.error.message}</p>}
      {r && (
        <div className="mt-3 rounded-md border border-border bg-muted/30 p-3 text-sm">
          <p className="mb-1 font-medium">
            <span className={cn(r.verdict === "correct" ? "text-ok" : r.verdict === "incorrect" ? "text-bad" : "text-medium")}>{r.verdict.replace("_", " ")}</span>
            <span className="ml-2 font-mono text-xs text-muted-foreground">{r.score}/4</span>
          </p>
          <Markdown>{r.feedback}</Markdown>
          {r.missing.length > 0 && <ul className="mt-2 list-disc pl-5 text-xs text-muted-foreground">{r.missing.map((m, i) => <li key={i}>{m}</li>)}</ul>}
        </div>
      )}
      {show && <div className="mt-3 border-t border-border pt-3"><Markdown>{qa.a}</Markdown></div>}
    </div>
  );
}

function Notes({ lesson }: { lesson: LessonT }) {
  const { add, remove } = useNoteMutations();
  const [text, setText] = useState("");
  return (
    <div className="flex flex-col gap-2">
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={3} placeholder="Your notes on this lesson (markdown)…"
                className="w-full resize-y rounded-md border border-input bg-transparent p-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring/30" />
      <div><Button size="sm" variant="outline" disabled={!text.trim() || add.isPending}
                   onClick={() => add.mutate({ body: text, lesson_id: lesson.id }, { onSuccess: () => setText("") })}>Save note</Button></div>
      {lesson.notes.map((n) => (
        <div key={n.id} className="group rounded-md border border-border p-3">
          <Markdown>{n.body}</Markdown>
          <div className="mt-1 flex gap-3 text-[11px] text-muted-foreground">
            <span>{timeAgo(n.updated_at)}</span>
            <button type="button" className="opacity-0 group-hover:opacity-100 hover:text-destructive" onClick={() => remove.mutate(n.id)}>delete</button>
          </div>
        </div>
      ))}
    </div>
  );
}

function Finish({ lesson }: { lesson: LessonT }) {
  const save = useSaveProgress(lesson.id);
  const done = lesson.progress?.status === "completed";
  const conf = lesson.progress?.confidence;
  return (
    <div className="flex flex-wrap items-center gap-3 rounded-xl border border-border bg-muted/30 p-4">
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium">{done ? "Completed" : "Finished this lesson?"}</p>
        <p className="text-xs text-muted-foreground">How solid does it feel? Weak topics come back sooner in your study plan.</p>
      </div>
      {([[1, "Shaky"], [2, "Okay"], [3, "Solid"]] as const).map(([v, label]) => (
        <Button key={v} size="sm" variant={done && conf === v ? "default" : "outline"} disabled={save.isPending}
                onClick={() => save.mutate({ status: "completed", confidence: v })}>
          {done && conf === v && <CheckCircle2 className="size-3.5" />} {label}
        </Button>
      ))}
    </div>
  );
}

function Explanation({ text }: { text: string }) {
  const [open, setOpen] = useState(true);
  return (
    <section id="explanation" className="rounded-xl border border-border p-5">
      <div className="flex items-center justify-between gap-2">
        <SectionTitle className="mb-0">Explanation</SectionTitle>
        <Button size="sm" variant="ghost" onClick={() => setOpen((o) => !o)}>{open ? "Hide" : "Show"}</Button>
      </div>
      {open && <Markdown className="mt-3 max-w-3xl text-[15px] leading-relaxed prose-h2:mt-6 prose-h2:text-lg prose-h3:text-base prose-table:text-sm">{text}</Markdown>}
    </section>
  );
}

function Practice({ slugs }: { slugs: string[] }) {
  const problems = useProblems();
  const rows = slugs.map((s) => problems.data?.find((p) => p.slug === s)).filter(Boolean);
  return (
    <section id="practice">
      <SectionTitle>Practice this pattern</SectionTitle>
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

export function LessonPage() {
  const params = useParams();
  const id = params["*"] ? `${params.track}/${params["*"]}` : "";
  const lesson = useLesson(id);
  const navigate = useNavigate();
  const save = useSaveProgress(id);
  const bookmark = useBookmark(id);
  const start = useStartInterview();
  const [step, setStepRaw] = useState(0);
  const loadedFor = useRef<string | null>(null);
  const l = lesson.data;
  const labs = useLabs();
  const lab = labs.data?.find((x) => x.lesson_id === id);
  const steps = l?.body.steps ?? [];

  useEffect(() => {
    if (l && loadedFor.current !== l.id) {
      loadedFor.current = l.id;
      setStepRaw(Math.min(l.progress?.step ?? 0, Math.max(0, l.body.steps.length - 1)));
      if (!l.progress) save.mutate({ step: 0 });
      document.getElementById("main-content")?.scrollTo({ top: 0 });
    }
  }, [l, save]);

  const timer = useRef<number | null>(null);
  const setStep = useCallback((n: number) => {
    if (n < 0 || n >= steps.length) return;
    setStepRaw(n);
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => save.mutate({ step: n }), 600);
  }, [steps.length, save]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (t.closest("textarea, input, .monaco-editor, [contenteditable], .board, .excalidraw")) return;
      if (e.key === "ArrowRight") setStep(step + 1);
      if (e.key === "ArrowLeft") setStep(step - 1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [step, setStep]);

  const sections = useMemo(() => l ? [
    l.body.explanation && "Explanation", l.body.key_points.length > 0 && "Key points", lab && "Practical", l.body.practice.length > 0 && "Practice", l.body.code.length > 0 && "Code", l.body.videos.length > 0 && "Videos",
    l.body.interview.length > 0 && "Interview questions", l.body.further_reading.length > 0 && "Further reading", "Notes",
  ].filter(Boolean) as string[] : [], [l, lab]);

  if (lesson.isLoading) return <Loading />;
  if (lesson.error || !l) return <ErrorBox error={lesson.error ?? "Not found"} />;
  const b = l.body;

  return (
    <>
      <PageHeader
        title={l.title}
        crumbs={<Link to={`/learn/${l.track_id}#${l.module_id.split("/")[1]}`} className="hidden text-xs text-muted-foreground hover:text-foreground sm:inline">{l.track_title} / {l.module_num} {l.module_title} /</Link>}
        actions={
          <div className="flex items-center gap-1">
            <span className="mr-2 hidden font-mono text-[11px] text-muted-foreground md:inline">{l.position} of {l.of}</span>
            <Button size="icon-sm" variant="ghost" onClick={() => bookmark.mutate(!l.bookmarked)} aria-label={l.bookmarked ? "Remove bookmark" : "Bookmark"}>
              {l.bookmarked ? <BookmarkCheck className="size-4 text-nexus-accent" /> : <Bookmark className="size-4" />}
            </Button>
            <Button size="icon-sm" variant="ghost" disabled={!l.prev} onClick={() => l.prev && navigate(`/learn/${l.prev.id}`)} aria-label="Previous lesson"><ArrowLeft className="size-4" /></Button>
            <Button size="icon-sm" variant="ghost" disabled={!l.next} onClick={() => l.next && navigate(`/learn/${l.next.id}`)} aria-label="Next lesson"><ArrowRight className="size-4" /></Button>
          </div>
        }
      />
      <div className="mx-auto flex max-w-7xl flex-col gap-6 px-4 py-5 md:px-6">
        <div className="flex flex-wrap items-center gap-3">
          <LevelBadge level={l.level} />
          <span className="flex items-center gap-1 text-xs text-muted-foreground"><Clock className="size-3.5" /> {l.minutes} min</span>
          {l.progress?.status === "completed" && <span className="flex items-center gap-1 text-xs text-ok"><CheckCircle2 className="size-3.5" /> completed</span>}
          {l.status === "stub" && <span className="rounded-full bg-muted px-2 py-0.5 text-[10px] text-muted-foreground">written lesson · animated version coming</span>}
          <p className="w-full text-[15px] text-muted-foreground">{l.summary}</p>
        </div>

        {steps.length > 0 && <Stage lesson={l} step={step} setStep={setStep} />}
        {steps.length === 0 && b.diagram && Object.keys(b.diagram.entities).length > 0 && (
          <div className="h-[340px] rounded-xl border border-border px-2 md:h-[420px]" style={{ background: "var(--scene-bg)" }}>
            <SceneView scene={b.diagram} className="size-full" label={`${l.title} diagram`} />
          </div>
        )}

        {b.goals.length > 0 && (
          <div className="rounded-xl border border-border p-4">
            <SectionTitle className="flex items-center gap-1.5"><Target className="size-3.5" /> What you'll learn</SectionTitle>
            <ul className="grid gap-1.5 md:grid-cols-2">
              {b.goals.map((g, i) => (
                <li key={i}>
                  <button type="button" disabled={!steps.length} onClick={() => { setStep(g.step); document.getElementById("main-content")?.scrollTo({ top: 0, behavior: "smooth" }); }}
                          className="flex w-full items-start gap-2 rounded-md px-2 py-1 text-left text-sm hover:bg-muted disabled:hover:bg-transparent">
                    <CheckCircle2 className={cn("mt-0.5 size-4 shrink-0", steps.length && step >= g.step ? "text-ok" : "text-muted-foreground/40")} /> {g.text}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}

        <nav className="flex flex-wrap gap-2 text-xs">
          {sections.map((s) => <a key={s} href={`#${s.replace(/\s+/g, "-").toLowerCase()}`} className="rounded-full border border-border px-2.5 py-1 text-muted-foreground hover:text-foreground">{s}</a>)}
        </nav>

        {b.explanation && <Explanation text={b.explanation} />}

        {b.key_points.length > 0 && (
          <section id="key-points">
            <SectionTitle>Key points</SectionTitle>
            <ul className="flex flex-col gap-2">
              {b.key_points.map((k, i) => (
                <li key={i} className="flex gap-3 text-sm"><span className="font-mono text-xs text-muted-foreground">{String(i + 1).padStart(2, "0")}</span><Markdown className="flex-1 [&_p]:my-0">{k}</Markdown></li>
              ))}
            </ul>
          </section>
        )}

        {lab && (
          <section id="practical" className="flex flex-col gap-3">
            <SectionTitle>Practical — {lab.title} · {lab.minutes} min</SectionTitle>
            <Lab id={lab.id} />
          </section>
        )}

        {b.practice.length > 0 && <Practice slugs={b.practice} />}


        {b.code.length > 0 && (
          <section id="code" className="flex flex-col gap-3">
            <SectionTitle>Code — run it</SectionTitle>
            {b.code.map((c, i) => <CodeRunner key={i} sample={c} />)}
          </section>
        )}

        {b.videos.length > 0 && (
          <section id="videos">
            <SectionTitle>Videos</SectionTitle>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{b.videos.map((v) => <YouTube key={v.youtube_id} v={v} />)}</div>
          </section>
        )}

        {(b.interview.length > 0 || l.interview_prompts.length > 0) && (
          <section id="interview-questions" className="flex flex-col gap-3">
            <SectionTitle>Interview questions</SectionTitle>
            {l.interview_prompts.map((p) => (
              <div key={p.id} className="flex flex-wrap items-center gap-3 rounded-lg border border-nexus-accent/40 bg-nexus-accent/5 p-4">
                <MessagesSquare className="size-5 text-nexus-accent" />
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium">Mock interview: {p.title}</p>
                  <p className="text-xs text-muted-foreground">A full {p.level} system-design round with an AI interviewer, graded against a rubric.</p>
                </div>
                <Button size="sm" disabled={start.isPending} onClick={() => start.mutate(p.id, { onSuccess: (r) => navigate(`/interviews/${r.id}`) })}>Start</Button>
              </div>
            ))}
            {b.interview.map((qa, i) => <QACard key={i} qa={qa} index={i} lessonId={l.id} />)}
          </section>
        )}

        {b.further_reading.length > 0 && (
          <section id="further-reading">
            <SectionTitle>Further reading</SectionTitle>
            <ul className="flex flex-col gap-1.5">
              {b.further_reading.map((r) => (
                <li key={r.url}>
                  <a href={r.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 text-sm hover:underline">
                    {r.title} <ExternalLink className="size-3 text-muted-foreground" />
                  </a>
                  {r.source && <span className="ml-2 text-xs text-muted-foreground">{r.source}</span>}
                </li>
              ))}
            </ul>
          </section>
        )}

        <section id="notes">
          <SectionTitle>Notes</SectionTitle>
          <Notes lesson={l} />
        </section>

        <Finish lesson={l} />

        <div className="flex justify-between gap-2 pb-8">
          {l.prev ? <Button variant="outline" onClick={() => navigate(`/learn/${l.prev!.id}`)}><ArrowLeft className="size-4" /> {l.prev.title}</Button> : <span />}
          {l.next && <Button onClick={() => navigate(`/learn/${l.next!.id}`)}>{l.next.title} <ArrowRight className="size-4" /></Button>}
        </div>
      </div>
    </>
  );
}
