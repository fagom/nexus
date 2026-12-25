/** The interactive blocks of a reading lesson. Each one is self-contained and works with the keyboard. */
import {
  ArrowDown, ArrowUp, BookOpen, Check, CheckCircle2, ChevronLeft, ChevronRight, Clock, ExternalLink, Eye, Lightbulb, ListOrdered,
  Quote, RotateCcw, Shapes, Sparkles, SquareStack, TriangleAlert, X, type LucideIcon,
} from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";

import type { Block, Question, Scene } from "@/api/client";
import { YouTube } from "@/components/common/YouTube";
import { frameOf, SceneView } from "@/components/scene/Scene";
import { Button } from "@/components/ui/button";
import { Viz } from "@/components/viz/Viz";
import { cn } from "@/lib/utils";

import { Prose } from "./Prose";

type Of<T extends Block["type"]> = Extract<Block, { type: T }>;

function Frame({ icon: Icon, label, title, children, aside }: { icon: LucideIcon; label: string; title?: string | null; children: ReactNode; aside?: ReactNode }) {
  return (
    <section className="my-8 overflow-hidden rounded-2xl border border-border bg-card" aria-label={title ?? label}>
      <header className="flex items-center gap-2 border-b border-border bg-muted/40 px-5 py-3">
        <Icon className="size-4 shrink-0 text-nexus-ink" />
        <span className="text-sm font-semibold">{title ?? label}</span>
        <span className="ml-auto text-xs text-muted-foreground">{aside}</span>
      </header>
      {children}
    </section>
  );
}

// ------------------------------------------------------------------ quiz ---

function QuestionView({ q, onDone }: { q: Question; onDone: (right: boolean) => void }) {
  const many = Array.isArray(q.answer);
  const right = useMemo(() => new Set(Array.isArray(q.answer) ? q.answer : [q.answer]), [q]);
  const [picked, setPicked] = useState<Set<number>>(new Set());
  const [checked, setChecked] = useState(false);
  const correct = picked.size === right.size && [...picked].every((p) => right.has(p));
  const pick = (n: number) => {
    if (checked) return;
    setPicked((old) => {
      if (!many) return new Set([n]);
      const next = new Set(old);
      if (!next.delete(n)) next.add(n);
      return next;
    });
  };
  return (
    <div className="p-5">
      <Prose small className="mb-1 font-medium">{q.q}</Prose>
      <p className="mb-3 text-xs text-muted-foreground">{many ? "Select all that apply." : "Select one."}</p>
      <div role={many ? "group" : "radiogroup"} className="flex flex-col gap-2">
        {q.options.map((o, i) => {
          const n = i + 1, on = picked.has(n), good = right.has(n);
          return (
            <button key={n} type="button" role={many ? "checkbox" : "radio"} aria-checked={on} aria-disabled={checked} onClick={() => pick(n)}
                    className={cn("flex items-start gap-3 rounded-xl border px-4 py-3 text-left transition-colors",
                      !checked && (on ? "border-nexus-ink bg-nexus-accent/10" : "border-border hover:bg-muted/60"),
                      checked && (good ? "border-ok/60 bg-ok/10" : on ? "border-bad/60 bg-bad/10" : "border-border opacity-60"))}>
              <span className={cn("mt-0.5 grid size-5 shrink-0 place-items-center border text-[11px] font-semibold", many ? "rounded" : "rounded-full",
                on && !checked ? "border-nexus-ink bg-nexus-ink text-background" : "border-muted-foreground/40")}>
                {checked && good ? <Check className="size-3.5 text-ok" /> : checked && on ? <X className="size-3.5 text-bad" /> : String.fromCharCode(64 + n)}
              </span>
              <Prose small className="min-w-0 flex-1 [&_p]:my-0">{o}</Prose>
            </button>
          );
        })}
      </div>
      {!checked ? (
        <Button className="mt-4" size="sm" disabled={!picked.size} onClick={() => { setChecked(true); onDone(correct); }}>Check answer</Button>
      ) : (
        <div role="status" className={cn("mt-4 rounded-xl border-l-4 bg-muted/50 px-4 py-3", correct ? "border-ok" : "border-bad")}>
          <p className={cn("mb-1 text-sm font-semibold", correct ? "text-ok" : "text-bad")}>{correct ? "Correct" : "Not quite"}</p>
          <Prose small>{q.why}</Prose>
        </div>
      )}
    </div>
  );
}

export function Quiz({ b }: { b: Of<"quiz"> }) {
  const [at, setAt] = useState(0);
  const [results, setResults] = useState<Record<number, boolean>>({});
  const [round, setRound] = useState(0);
  const total = b.questions.length;
  const finished = Object.keys(results).length === total;
  return (
    <Frame icon={Sparkles} label="Quiz" title={b.title} aside={total > 1 ? `${at + 1} of ${total}` : null}>
      {b.questions.map((q, i) => (
        <div key={`${round}-${i}`} hidden={i !== at}><QuestionView q={q} onDone={(ok) => setResults((r) => ({ ...r, [i]: ok }))} /></div>
      ))}
      {(total > 1 || finished) && (
        <footer className="flex items-center gap-2 border-t border-border px-5 py-3">
          {total > 1 && <Button size="sm" variant="outline" disabled={at === 0} onClick={() => setAt(at - 1)}><ChevronLeft className="size-4" /> Previous</Button>}
          <span className="mx-auto text-xs text-muted-foreground">{finished ? `${Object.values(results).filter(Boolean).length} of ${total} right` : ""}</span>
          {finished && <Button size="sm" variant="ghost" onClick={() => { setResults({}); setAt(0); setRound(round + 1); }}><RotateCcw className="size-3.5" /> Try again</Button>}
          {total > 1 && <Button size="sm" disabled={at === total - 1} onClick={() => setAt(at + 1)}>Next <ChevronRight className="size-4" /></Button>}
        </footer>
      )}
    </Frame>
  );
}

// -------------------------------------------------------------- diagrams ---

export function Slides({ b }: { b: Of<"slides"> }) {
  const [at, setAt] = useState(0);
  const frame = useMemo<Scene>(() => frameOf(b.frames.flatMap((f) => f.scene ? [f.scene] : [])), [b]);
  const f = b.frames[at]!;
  const last = b.frames.length - 1;
  const go = (n: number) => setAt(Math.min(last, Math.max(0, n)));
  return (
    <Frame icon={Shapes} label="Walkthrough" title={b.title} aside={`${at + 1} of ${b.frames.length}`}>
      <div tabIndex={0} aria-label="Walkthrough. Use the left and right arrow keys." className="outline-none focus-visible:ring-2 focus-visible:ring-ring/40"
           onKeyDown={(e) => { if (e.key === "ArrowRight") go(at + 1); if (e.key === "ArrowLeft") go(at - 1); }}>
        <div style={{ background: "var(--scene-bg)" }}>
          {f.scene ? <SceneView scene={f.scene} frame={frame} compact className="h-auto max-h-[420px] w-full" label={`${b.title}: ${f.title}`} />
            : <Viz panels={f.viz ?? []} className="min-h-56 p-5" />}
        </div>
        <div className="min-h-32 border-t border-border px-5 py-4" aria-live="polite">
          <p className="mb-1 font-semibold">{at + 1}. {f.title}</p>
          <Prose small>{f.text}</Prose>
        </div>
        <footer className="flex items-center gap-2 border-t border-border px-5 py-3">
          <Button size="sm" variant="outline" disabled={at === 0} onClick={() => go(at - 1)}><ChevronLeft className="size-4" /> Back</Button>
          <div className="mx-auto flex items-center">
            {b.frames.map((x, i) => (
              <button key={i} type="button" onClick={() => go(i)} aria-label={`Step ${i + 1}: ${x.title}`} aria-current={i === at} className="grid size-6 place-items-center">
                <span className={cn("h-1.5 rounded-full transition-all", i === at ? "w-5 bg-nexus-ink" : "w-1.5 bg-muted-foreground/30")} />
              </button>
            ))}
          </div>
          <Button size="sm" disabled={at === last} onClick={() => go(at + 1)}>Next <ChevronRight className="size-4" /></Button>
        </footer>
      </div>
    </Frame>
  );
}

export function Diagram({ b }: { b: Of<"diagram"> }) {
  return (
    <figure className="my-8">
      <div className="overflow-hidden rounded-2xl border border-border" style={{ background: "var(--scene-bg)" }}>
        <SceneView scene={b.scene} compact className="h-auto max-h-[460px] w-full" label={b.title} />
      </div>
      <figcaption className="mt-2 text-center text-sm text-muted-foreground"><span className="font-medium text-foreground">{b.title}.</span> {b.caption}</figcaption>
    </figure>
  );
}

export const amount = (v: number, unit: string) =>
  unit === "$" ? `$${v.toFixed(2)}` : unit === "×" || unit === "%" ? `${v}${unit}` : `${v.toLocaleString()} ${unit}`.trim();

/** One series, so one colour; every bar carries its value, which makes the chart its own table. */
export function Bars({ b }: { b: Of<"bars"> }) {
  const max = Math.max(...b.items.map((i) => i.value));
  return (
    <figure className="my-8 rounded-2xl border border-border bg-card p-5">
      <figcaption className="mb-4 text-sm font-semibold">{b.title}</figcaption>
      <dl className="flex flex-col gap-3">
        {b.items.map((i) => (
          <div key={i.label} className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-1 sm:grid-cols-[170px_minmax(0,1fr)_104px] sm:items-center">
            <dt className="text-sm">{i.label}</dt>
            <dd className="whitespace-nowrap text-right font-mono text-xs tabular-nums sm:order-3">{amount(i.value, b.unit)}</dd>
            <dd aria-hidden className="col-span-2 h-3 sm:order-2 sm:col-span-1"><div className="h-3 rounded-r bg-nexus-accent" style={{ width: `${Math.max(0.6, (i.value / max) * 100)}%` }} /></dd>
            {i.note && <dd className="col-span-2 text-xs text-muted-foreground sm:order-4 sm:col-span-2 sm:col-start-2">{i.note}</dd>}
          </div>
        ))}
      </dl>
      {b.caption && <p className="mt-4 text-sm text-muted-foreground">{b.caption}</p>}
    </figure>
  );
}

// ------------------------------------------------------------- the others ---

const NOTE = {
  tip: { icon: Lightbulb, tone: "border-ok", label: "Tip" }, insight: { icon: Sparkles, tone: "border-nexus-ink", label: "Key idea" },
  warning: { icon: TriangleAlert, tone: "border-medium", label: "Watch out" }, example: { icon: Quote, tone: "border-muted-foreground/50", label: "Example" },
  definition: { icon: BookOpen, tone: "border-nexus-ink", label: "Definition" },
} as const;

export function Note({ b }: { b: Of<"note"> }) {
  const n = NOTE[b.kind];
  return (
    <aside className={cn("my-6 rounded-r-xl border-l-4 bg-muted/50 px-5 py-4", n.tone)}>
      <p className="mb-1.5 flex items-center gap-2 text-sm font-semibold"><n.icon className="size-4" /> {b.title ?? n.label}</p>
      <Prose small>{b.text}</Prose>
    </aside>
  );
}

export function VideoCard({ b }: { b: Of<"video"> }) {
  return (
    <div className="my-8">
      <YouTube v={{ ...b, why: "" }} />
      <div className="mt-2 flex gap-3 text-sm text-muted-foreground"><span className="flex shrink-0 items-center gap-1"><Clock className="size-3.5" /> {b.minutes} min</span><Prose small className="min-w-0 text-sm text-muted-foreground [&_p]:m-0">{b.why}</Prose></div>
    </div>
  );
}

export function ReadCard({ b }: { b: Of<"read"> }) {
  return (
    <a href={b.url} target="_blank" rel="noreferrer" className="group my-6 flex gap-4 rounded-2xl border border-border bg-card p-5 transition-colors hover:border-nexus-ink">
      <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-nexus-accent/15"><BookOpen className="size-5 text-nexus-ink" /></span>
      <span className="min-w-0">
        <span className="block font-semibold group-hover:underline">{b.title} <ExternalLink className="inline size-3.5 text-muted-foreground" /></span>
        <span className="block text-xs text-muted-foreground">{b.source}{b.minutes ? ` · ${b.minutes} min read` : ""}</span>
        <span className="mt-1.5 block text-sm leading-relaxed">{b.why}</span>
      </span>
    </a>
  );
}

export function Compare({ b }: { b: Of<"compare"> }) {
  const [at, setAt] = useState(0);
  return (
    <section className="my-8 overflow-hidden rounded-2xl border border-border bg-card" aria-label={b.title ?? "Comparison"}>
      {b.title && <p className="px-5 pt-4 text-sm font-semibold">{b.title}</p>}
      <div role="tablist" className="flex gap-1 overflow-x-auto border-b border-border px-3 pt-2"
           onKeyDown={(e) => {
             const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
             if (!d) return;
             const n = (at + d + b.tabs.length) % b.tabs.length;
             setAt(n);
             (e.currentTarget.children[n] as HTMLElement).focus();
           }}>
        {b.tabs.map((t, i) => (
          <button key={t.label} type="button" role="tab" aria-selected={i === at} tabIndex={i === at ? 0 : -1} onClick={() => setAt(i)}
                  className={cn("-mb-px shrink-0 border-b-2 px-3 py-2 text-sm font-medium", i === at ? "border-nexus-ink" : "border-transparent text-muted-foreground hover:text-foreground")}>{t.label}</button>
        ))}
      </div>
      <div role="tabpanel" className="p-5"><Prose small>{b.tabs[at]!.text}</Prose></div>
    </section>
  );
}

function FlipCard({ front, back }: { front: string; back: string }) {
  const [on, setOn] = useState(false);
  return (
    <button type="button" aria-expanded={on} onClick={() => setOn(!on)}
            className={cn("flex min-h-32 flex-col rounded-xl border p-4 text-left transition-colors", on ? "border-nexus-ink bg-nexus-accent/10" : "border-border hover:bg-muted/60")}>
      <span className="text-sm font-semibold">{front}</span>
      {on ? <Prose small className="mt-2 text-sm">{back}</Prose> : <span className="mt-auto pt-3 text-xs text-muted-foreground">Recall it, then flip</span>}
    </button>
  );
}

export function Cards({ b }: { b: Of<"cards"> }) {
  return <Frame icon={SquareStack} label="Flash cards" title={b.title}><div className="grid gap-3 p-5 sm:grid-cols-2">{b.items.map((c) => <FlipCard key={c.front} {...c} />)}</div></Frame>;
}

export function Think({ b }: { b: Of<"think"> }) {
  const [on, setOn] = useState(false);
  return (
    <Frame icon={Lightbulb} label="Stop and think">
      <div className="p-5">
        <Prose small>{b.prompt}</Prose>
        {on ? <div className="mt-4 border-t border-border pt-4"><Prose small>{b.answer}</Prose></div>
          : <Button className="mt-4" size="sm" variant="outline" onClick={() => setOn(true)}><Eye className="size-3.5" /> Show one good answer</Button>}
      </div>
    </Frame>
  );
}

/** A fixed shuffle: the same for every visit, and never the right order. */
export function shuffled(n: number): number[] {
  const out = Array.from({ length: n }, (_, i) => i);
  for (let i = n - 1, seed = n * 7 + 3; i > 0; i--) {
    seed = (seed * 1103515245 + 12345) % 2147483648;
    const j = seed % (i + 1);
    [out[i], out[j]] = [out[j]!, out[i]!];
  }
  return out.every((v, i) => v === i) ? out.reverse() : out;
}

export function Order({ b }: { b: Of<"order"> }) {
  const [list, setList] = useState(() => shuffled(b.items.length));
  const [checked, setChecked] = useState(false);
  const right = list.every((v, i) => v === i);
  const move = (i: number, d: number) => {
    setChecked(false);
    setList((l) => { const n = [...l]; [n[i], n[i + d]] = [n[i + d]!, n[i]!]; return n; });
  };
  return (
    <Frame icon={ListOrdered} label="Put it in order">
      <div className="p-5">
        <Prose small className="mb-3">{b.prompt}</Prose>
        <ol className="flex flex-col gap-2">
          {list.map((v, i) => (
            <li key={v} className={cn("flex items-center gap-3 rounded-xl border px-3 py-2", checked ? (v === i ? "border-ok/60 bg-ok/10" : "border-bad/60 bg-bad/10") : "border-border")}>
              <span className="w-4 text-center font-mono text-xs text-muted-foreground">{i + 1}</span>
              <Prose small className="min-w-0 flex-1 [&_p]:my-0">{b.items[v]!}</Prose>
              <button type="button" aria-label="Move up" disabled={i === 0} onClick={() => move(i, -1)} className="grid size-8 place-items-center rounded-lg hover:bg-muted disabled:opacity-25"><ArrowUp className="size-4" /></button>
              <button type="button" aria-label="Move down" disabled={i === list.length - 1} onClick={() => move(i, 1)} className="grid size-8 place-items-center rounded-lg hover:bg-muted disabled:opacity-25"><ArrowDown className="size-4" /></button>
            </li>
          ))}
        </ol>
        <div className="mt-4 flex gap-2">
          <Button size="sm" onClick={() => setChecked(true)}>Check order</Button>
          {!right && <Button size="sm" variant="ghost" onClick={() => { setList(b.items.map((_, i) => i)); setChecked(true); }}>Show the order</Button>}
        </div>
        {checked && <div role="status" className="mt-4 border-t border-border pt-4 text-sm">{right ? <Prose small>{b.why}</Prose> : "Some steps are out of place. The green ones are right."}</div>}
      </div>
    </Frame>
  );
}

export function Sort({ b }: { b: Of<"sort"> }) {
  const [picks, setPicks] = useState<Record<number, string>>({});
  const right = b.items.filter((it, i) => picks[i] === it.into).length;
  return (
    <Frame icon={Shapes} label="Sort them" aside={Object.keys(picks).length === b.items.length ? `${right} of ${b.items.length} right` : null}>
      <div className="p-5">
        <Prose small className="mb-4">{b.prompt}</Prose>
        <ul className="flex flex-col gap-4">
          {b.items.map((it, i) => {
            const pick = picks[i], ok = pick === it.into;
            return (
              <li key={it.text}>
                <Prose small className="mb-2 [&_p]:my-0">{it.text}</Prose>
                <div className="flex flex-wrap gap-1.5">
                  {b.buckets.map((k) => (
                    <button key={k} type="button" aria-pressed={pick === k} onClick={() => setPicks((p) => ({ ...p, [i]: k }))}
                            className={cn("rounded-full border px-3 py-1 text-xs font-medium",
                              pick === k ? (ok ? "border-ok bg-ok/15" : "border-bad bg-bad/15") : "border-border text-muted-foreground hover:bg-muted hover:text-foreground")}>{k}</button>
                  ))}
                </div>
                {pick && <p role="status" className="mt-1.5 flex gap-1.5 text-sm text-muted-foreground">{ok ? <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-ok" /> : <X className="mt-0.5 size-4 shrink-0 text-bad" />}{ok ? it.why : "Not that one. Try another."}</p>}
              </li>
            );
          })}
        </ul>
      </div>
    </Frame>
  );
}

export function BlockView({ b }: { b: Block }) {
  switch (b.type) {
    case "prose": return <Prose>{b.text}</Prose>;
    case "quiz": return <Quiz b={b} />;
    case "video": return <VideoCard b={b} />;
    case "read": return <ReadCard b={b} />;
    case "note": return <Note b={b} />;
    case "slides": return <Slides b={b} />;
    case "diagram": return <Diagram b={b} />;
    case "compare": return <Compare b={b} />;
    case "cards": return <Cards b={b} />;
    case "think": return <Think b={b} />;
    case "order": return <Order b={b} />;
    case "sort": return <Sort b={b} />;
    case "bars": return <Bars b={b} />;
  }
}
