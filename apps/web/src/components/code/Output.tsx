import { AlertTriangle, CheckCircle2, Clock, XCircle } from "lucide-react";

import type { RunResult } from "@/api/client";
import { cn } from "@/lib/utils";

export function RunOutput({ result, error }: { result?: RunResult | null; error?: Error | null }) {
  if (error) return <pre className="p-3 font-mono text-xs whitespace-pre-wrap text-destructive">{error.message}</pre>;
  if (!result) return <p className="p-3 text-xs text-muted-foreground">Run your code with ⌘/Ctrl + Enter. Output appears here.</p>;
  if (result.error) {
    return (
      <div className="flex gap-2 p-3 text-xs text-destructive">
        <AlertTriangle className="mt-0.5 size-4 shrink-0" /> <span>{result.error}</span>
      </div>
    );
  }
  const ok = result.exit_code === 0 && !result.timed_out;
  return (
    <div className="flex flex-col">
      <div className="flex items-center gap-3 border-b border-border px-3 py-1.5 font-mono text-[11px] text-muted-foreground">
        {result.timed_out ? <span className="flex items-center gap-1 text-medium"><Clock className="size-3.5" /> timed out</span>
          : ok ? <span className="flex items-center gap-1 text-ok"><CheckCircle2 className="size-3.5" /> exit 0</span>
          : <span className="flex items-center gap-1 text-bad"><XCircle className="size-3.5" /> exit {result.exit_code}</span>}
        <span>{result.ms} ms</span>
        {result.truncated && <span className="text-medium">output truncated</span>}
      </div>
      {result.stdout && <pre className="max-h-80 overflow-auto p-3 font-mono text-xs whitespace-pre-wrap">{result.stdout}</pre>}
      {result.stderr && <pre className={cn("max-h-80 overflow-auto p-3 font-mono text-xs whitespace-pre-wrap", ok ? "text-muted-foreground" : "text-destructive")}>{result.stderr}</pre>}
      {!result.stdout && !result.stderr && <p className="p-3 text-xs text-muted-foreground">(no output)</p>}
    </div>
  );
}
