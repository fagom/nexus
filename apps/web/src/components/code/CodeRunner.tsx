import { Loader2, Play, RotateCcw } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { useLanguages, useRun, type CodeSample } from "@/api/client";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

import { CodeEditor } from "./CodeEditor";
import { RunOutput } from "./Output";

const LANGS = ["python", "go", "java"] as const;
type Lang = (typeof LANGS)[number];

/** A runnable code sample embedded in a lesson, in every language it was written in. */
export function CodeRunner({ sample, source = "lesson" }: { sample: CodeSample; source?: string }) {
  const langs = useLanguages();
  const available = useMemo(() => LANGS.filter((l) => sample[l]), [sample]);
  const [lang, setLang] = useState<Lang>(() => {
    const saved = localStorage.getItem("nexus.lang") as Lang | null;
    return saved && sample[saved] ? saved : available[0] ?? "python";
  });
  const [code, setCode] = useState(sample[lang] ?? "");
  const [stdin, setStdin] = useState(sample.stdin);
  const run = useRun();
  useEffect(() => setCode(sample[lang] ?? ""), [lang, sample]);
  const go = () => run.mutate({ language: lang, code, stdin, source });
  const label = (id: string) => langs.data?.find((l) => l.id === id)?.label ?? id;
  const lines = Math.min(28, Math.max(8, code.split("\n").length + 1));
  return (
    <div className="overflow-hidden rounded-lg border border-border">
      <div className="flex flex-wrap items-center gap-2 border-b border-border bg-muted/40 px-3 py-2">
        <span className="text-sm font-medium">{sample.title}</span>
        <div className="flex-1" />
        <div className="flex rounded-md border border-border p-0.5">
          {available.map((l) => (
            <button key={l} type="button" onClick={() => { setLang(l); localStorage.setItem("nexus.lang", l); run.reset(); }}
                    className={cn("rounded px-2 py-0.5 text-xs", l === lang ? "bg-background font-medium shadow-sm" : "text-muted-foreground hover:text-foreground")}>
              {label(l)}
            </button>
          ))}
        </div>
        <Button size="sm" variant="ghost" onClick={() => setCode(sample[lang] ?? "")} title="Reset code"><RotateCcw className="size-3.5" /></Button>
        <Button size="sm" onClick={go} disabled={run.isPending}>
          {run.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <Play className="size-3.5" />} Run
        </Button>
      </div>
      {sample.note && <p className="border-b border-border px-3 py-2 text-xs text-muted-foreground">{sample.note}</p>}
      <div style={{ height: lines * 19 + 20 }}>
        <CodeEditor value={code} onChange={setCode} language={lang} onRun={go} />
      </div>
      {sample.stdin !== "" && (
        <div className="border-t border-border">
          <div className="px-3 pt-2 font-mono text-[10px] tracking-widest text-muted-foreground uppercase">stdin</div>
          <textarea value={stdin} onChange={(e) => setStdin(e.target.value)} rows={2}
                    className="w-full resize-y bg-transparent px-3 py-1 font-mono text-xs outline-none" />
        </div>
      )}
      {(run.data || run.error) && <div className="border-t border-border bg-muted/20"><RunOutput result={run.data} error={run.error} /></div>}
    </div>
  );
}
