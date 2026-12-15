import { CheckCircle2, FlaskConical, Lightbulb, Loader2, Play, RotateCcw, Sparkles, XCircle } from "lucide-react";
import { useState } from "react";

import { labSolution, useLab, useLabCheck, useLabRun, type LabDetail, type LabItem, type LabResult } from "@/api/client";
import { CodeEditor } from "@/components/code/CodeEditor";
import { RunOutput } from "@/components/code/Output";
import { Markdown } from "@/components/common/Markdown";
import { ErrorBox, Loading } from "@/components/layout/Layout";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const draftKey = (id: string, i: number) => `nexus.draft.lab.${id}.${i}`;

/** A hands-on lab: notes, runnable cells and checked tasks. Every run replays the earlier cells. */
export function Lab({ id }: { id: string }) {
  const lab = useLab(id);
  if (lab.isLoading) return <Loading />;
  if (!lab.data) return <ErrorBox error={lab.error ?? "No such lab"} />;
  return <LabBody key={id} lab={lab.data} />;
}

const original = (item: LabItem) => (item.type === "code" ? item.code : item.type === "task" ? item.starter : "");

function LabBody({ lab }: { lab: LabDetail }) {
  const [code, setCode] = useState<Record<number, string>>(() =>
    Object.fromEntries(lab.items.map((item, i) => [i, localStorage.getItem(draftKey(lab.id, i)) ?? (item.type === "task" && item.saved) ?? ""])
      .map(([i, saved]) => [i, saved || original(lab.items[Number(i)]!)])));
  const change = (i: number, v: string) => {
    setCode((c) => ({ ...c, [i]: v }));
    if (v === original(lab.items[i]!)) localStorage.removeItem(draftKey(lab.id, i));
    else localStorage.setItem(draftKey(lab.id, i), v);
  };

  /** What a run of item `i` sends: edited cells, this task, and earlier tasks only once passed. */
  const payload = (i: number) => {
    const out: Record<number, string> = {};
    lab.items.slice(0, i + 1).forEach((item, k) => {
      if (item.type === "code" || (item.type === "task" && (k === i || item.passed))) out[k] = code[k]!;
    });
    return out;
  };

  let step = 0;
  return (
    <div className="flex flex-col gap-4">
      {lab.tracing && (
        <p className="text-xs text-muted-foreground">
          Runs that use LangChain or LangGraph are traced to <a href={lab.tracing} target="_blank" rel="noreferrer" className="underline">Langfuse</a>.
        </p>
      )}
      {lab.brief && (
        <section aria-label="About this lab" className="rounded-lg border border-border bg-muted/30 p-4">
          <Markdown className="max-w-3xl text-[15px] leading-relaxed">{lab.brief}</Markdown>
        </section>
      )}
      {lab.items.map((item, i) => item.type === "md" ? (
        <Markdown key={i} className="max-w-3xl text-[15px] leading-relaxed">{item.text}</Markdown>
      ) : (
        <Cell key={i} lab={lab} index={i} item={item} step={item.type === "task" ? ++step : 0} value={code[i]!}
              onChange={(v) => change(i, v)} payload={() => payload(i)} />
      ))}
    </div>
  );
}

function Cell({ lab, index, item, step, value, onChange, payload }: {
  lab: LabDetail; index: number; item: Exclude<LabItem, { type: "md" }>; step: number; value: string;
  onChange: (v: string) => void; payload: () => Record<number, string>;
}) {
  const run = useLabRun(lab.id);
  const check = useLabCheck(lab.id);
  const [last, setLast] = useState<"run" | "check">("run");
  const [hints, setHints] = useState(0);
  const [solution, setSolution] = useState<string | null>(null);
  const task = item.type === "task" ? item : null;
  const usesModel = lab.language === "python" && value.includes("nexus_lab.model");
  const active = last === "run" ? run : check;
  const busy = run.isPending || check.isPending;
  const go = (live = false) => { setLast("run"); run.mutate({ item: index, code: payload(), live }); };
  const grade = () => { setLast("check"); check.mutate({ item: index, code: payload() }); };
  const lines = Math.min(30, Math.max(4, value.split("\n").length + 1));

  return (
    <div className={cn("overflow-hidden rounded-lg border", task ? "border-nexus-accent/40" : "border-border")}>
      {task && (
        <div className="border-b border-border bg-nexus-accent/5 px-4 py-3">
          <div className="flex items-center gap-2 text-sm font-semibold">
            {task.passed ? <CheckCircle2 className="size-4 text-ok" /> : <FlaskConical className="size-4 text-nexus-accent" />}
            Task {step}: {task.title}
          </div>
          <Markdown className="mt-1 max-w-3xl">{task.text}</Markdown>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-2 border-b border-border bg-muted/40 px-3 py-1.5">
        <span className="font-mono text-[11px] text-muted-foreground">{task ? "your code" : lab.language}</span>
        <div className="flex-1" />
        <Button size="sm" variant="ghost" title="Reset code" onClick={() => { onChange(original(item)); run.reset(); check.reset(); }}><RotateCcw className="size-3.5" /></Button>
        {usesModel && (
          <Button size="sm" variant="outline" disabled={busy || !lab.live.ready} onClick={() => go(true)}
                  title={lab.live.ready ? `Uses your ${lab.live.model} key, up to ${lab.live.max_calls} calls` : "Add an API key to services/api/.env to use a real model"}>
            <Sparkles className="size-3.5" /> Run with real model
          </Button>
        )}
        <Button size="sm" variant={task ? "outline" : "default"} disabled={busy} onClick={() => go(false)}>
          {run.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <Play className="size-3.5" />} Run
        </Button>
        {task && (
          <Button size="sm" disabled={busy} onClick={grade}>
            {check.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <CheckCircle2 className="size-3.5" />} Check
          </Button>
        )}
      </div>
      <div style={{ height: lines * 19 + 20 }}>
        <CodeEditor value={value} onChange={onChange} language={lab.language} onRun={() => go(false)} />
      </div>
      {(active.data || active.error || active.isPending) && <Result data={active.data} error={active.error} pending={active.isPending} />}
      {task && (
        <div className="flex flex-col gap-2 border-t border-border px-4 py-2">
          <div className="flex flex-wrap gap-2">
            {task.hints.length > hints && <Button size="sm" variant="ghost" onClick={() => setHints((h) => h + 1)}><Lightbulb className="size-3.5" /> Hint</Button>}
            <Button size="sm" variant="ghost" onClick={() => solution === null ? void labSolution(lab.id, index).then((r) => setSolution(r.solution)) : setSolution(null)}>
              {solution === null ? "Show solution" : "Hide solution"}
            </Button>
          </div>
          {task.hints.slice(0, hints).map((h, k) => <Markdown key={k} className="text-muted-foreground">{h}</Markdown>)}
          {solution !== null && <pre className="overflow-auto rounded-md bg-muted p-3 font-mono text-xs">{solution}</pre>}
        </div>
      )}
    </div>
  );
}

function Result({ data, error, pending }: { data?: LabResult; error: Error | null; pending: boolean }) {
  if (pending) return <p className="border-t border-border p-3 text-xs text-muted-foreground">Running in a fresh sandbox…</p>;
  return (
    <div className="border-t border-border bg-muted/20">
      {data?.result && (
        <p className={cn("flex items-start gap-2 px-3 py-2 text-sm", data.result.passed ? "text-ok" : "text-bad")}>
          {data.result.passed ? <CheckCircle2 className="mt-0.5 size-4 shrink-0" /> : <XCircle className="mt-0.5 size-4 shrink-0" />} {data.result.message}
        </p>
      )}
      <RunOutput result={data} error={error} />
      {data?.images.map((src, i) => <img key={i} src={`data:image/png;base64,${src}`} alt={`Plot ${i + 1}`} className="m-3 max-w-[calc(100%-1.5rem)] rounded-md bg-white" />)}
      {data?.usage && (
        <p className="px-3 py-1.5 font-mono text-[11px] text-muted-foreground">
          {data.usage.model} · {data.usage.calls} calls · {data.usage.input_tokens} tokens in · {data.usage.output_tokens} out
        </p>
      )}
    </div>
  );
}
