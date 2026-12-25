/** "Go deeper": the step-by-step lessons under a reading lesson, one part per step, opened on demand. */
import { ChevronRight } from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";

import { type Deeper as DeeperT, type Step, useAnimations } from "@/api/client";
import { CodeRunner } from "@/components/code/CodeRunner";
import { Markdown } from "@/components/common/Markdown";
import { Animation } from "@/components/scene/Animation";
import { frameOf, SceneView } from "@/components/scene/Scene";
import { Viz } from "@/components/viz/Viz";

const LONG = "text-base leading-[1.75] prose-h2:mt-8 prose-h2:text-xl prose-h3:mt-7 prose-h3:text-lg prose-table:text-sm";

/** Its content is only drawn once it has been opened: a lesson can have a dozen diagrams down here. */
function Part({ title, note, children }: { title: string; note?: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const [seen, setSeen] = useState(false);
  return (
    <div className="border-b border-border last:border-b-0">
      <button type="button" aria-expanded={open} onClick={() => { setOpen((o) => !o); setSeen(true); }}
              className="flex w-full items-center gap-3 px-5 py-4 text-left hover:bg-muted/50">
        <ChevronRight className={`size-4 shrink-0 text-muted-foreground transition-transform ${open ? "rotate-90" : ""}`} />
        <span className="min-w-0 flex-1 font-medium">{title}</span>
        {note && <span className="shrink-0 text-xs text-muted-foreground">{note}</span>}
      </button>
      {seen && <div hidden={!open} className="px-5 pb-6">{children}</div>}
    </div>
  );
}

const minutes = (words: number) => `${Math.max(1, Math.round(words / 220))} min`;
const count = (text: string) => text.split(/\s+/).length;

function StepText({ s, frame, metrics }: { s: Step; frame: ReturnType<typeof frameOf>; metrics: DeeperT["metrics"] }) {
  const shown = metrics.filter((m) => s.metrics[m.id] != null);
  const drawn = s.viz.length > 0 || Object.keys(s.scene.entities).length > 0;
  return (
    <>
      {drawn && (
        <div className="mb-4 h-[300px] overflow-hidden rounded-xl border border-border px-2 md:h-[360px]" style={{ background: "var(--scene-bg)" }}>
          {s.viz.length ? <Viz panels={s.viz} /> : <SceneView scene={s.scene} frame={frame} className="size-full" label={s.title} />}
        </div>
      )}
      {shown.length > 0 && (
        <p className="mb-3 flex flex-wrap gap-x-5 gap-y-1 text-sm text-muted-foreground">
          {shown.map((m) => <span key={m.id}>{m.label}: <b className="font-medium text-foreground">{s.metrics[m.id]?.toLocaleString()}{m.unit && ` ${m.unit}`}</b></span>)}
        </p>
      )}
      {s.body.map((p, i) => <Markdown key={i} className={LONG}>{p}</Markdown>)}
      {s.callout && <div className="mt-4 rounded-xl bg-muted/60 px-4 py-3"><Markdown className="text-[15px]">{s.callout.text}</Markdown></div>}
    </>
  );
}

function InDepth({ d, named }: { d: DeeperT; named: boolean }) {
  const animated = useAnimations().data?.includes(d.id) ?? false;
  const frame = useMemo(() => frameOf(d.steps.map((s) => s.scene)), [d]);
  return (
    <div>
      {named && <h3 className="mb-2 text-base font-semibold">{d.title}</h3>}
      <div className="rounded-2xl border border-border">
        {animated && <Part title="Watch it as an animation"><Animation id={d.id} title={d.title} className="block aspect-video w-full overflow-hidden rounded-xl" /></Part>}
        {d.steps.map((s, i) => (
          <Part key={i} title={`${i + 1}. ${s.title}`} note={minutes(count(s.body.join(" ")))}><StepText s={s} frame={frame} metrics={d.metrics} /></Part>
        ))}
        {d.explanation && <Part title="Reference notes" note={minutes(count(d.explanation))}><Markdown className={LONG}>{d.explanation}</Markdown></Part>}
        {d.code.length > 0 && <Part title="The code, ready to run"><div className="flex flex-col gap-4">{d.code.map((c) => <CodeRunner key={c.title} sample={c} />)}</div></Part>}
      </div>
    </div>
  );
}

export function GoDeeper({ items }: { items: DeeperT[] }) {
  if (!items.length) return null;
  return (
    <section className="mt-12" aria-labelledby="go-deeper">
      <h2 id="go-deeper" className="mb-1 text-2xl font-semibold tracking-tight">Go deeper</h2>
      <p className="mb-4 text-sm text-muted-foreground">Optional. The same subject worked through step by step, with diagrams, calculations and questions. Open the parts you need.</p>
      <div className="flex flex-col gap-7">{items.map((d) => <InDepth key={d.id} d={d} named={items.length > 1} />)}</div>
    </section>
  );
}
