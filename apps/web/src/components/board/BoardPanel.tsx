/** The whiteboard beside every page: a button and Alt+W open it, its left edge resizes it. */
import { Check, Loader2, Maximize2, Minimize2, PenLine, TriangleAlert, X } from "lucide-react";
import { lazy, Suspense, useCallback, useEffect, useState } from "react";

import { useAuthStatus } from "@/api/client";
import { Button } from "@/components/ui/button";
import type { SaveState } from "@/lib/boardSync";
import { cn } from "@/lib/utils";

declare global {
  interface Window { EXCALIDRAW_ASSET_PATH?: string }
}

const BoardCanvas = lazy(() => {
  window.EXCALIDRAW_ASSET_PATH = "/excalidraw/";  // our own copy of the fonts, not a CDN
  return import("./BoardCanvas");
});

const KEY = "nexus.board";
const MIN = 320;
const clamp = (w: number) => Math.round(Math.min(Math.max(w, MIN), Math.max(MIN, window.innerWidth * 0.7)));

function saved(): { open: boolean; width: number } {
  try {
    const v = JSON.parse(localStorage.getItem(KEY) ?? "{}") as { open?: boolean; width?: number };
    return { open: v.open === true, width: typeof v.width === "number" ? v.width : 480 };
  } catch {
    return { open: false, width: 480 };
  }
}

export function BoardPanel() {
  const [{ open, width }, setPanel] = useState(saved);
  const [full, setFull] = useState(false);
  const [status, setStatus] = useState<{ state: SaveState; message?: string }>({ state: "saved" });
  const user = useAuthStatus().data?.user?.username ?? "local";
  const toggle = useCallback(() => setPanel((p) => ({ ...p, open: !p.open })), []);
  const report = useCallback((state: SaveState, message?: string) => setStatus({ state, message }), []);

  useEffect(() => { localStorage.setItem(KEY, JSON.stringify({ open, width })); }, [open, width]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.altKey && !e.ctrlKey && !e.metaKey && e.code === "KeyW") {
        e.preventDefault();
        e.stopPropagation();
        toggle();
      }
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [toggle]);

  const resize = (e: React.PointerEvent<HTMLDivElement>) => {
    const handle = e.currentTarget;
    handle.setPointerCapture(e.pointerId);
    const move = (m: PointerEvent) => setPanel((p) => ({ ...p, width: clamp(window.innerWidth - m.clientX) }));
    const stop = () => { handle.removeEventListener("pointermove", move); handle.removeEventListener("pointerup", stop); };
    handle.addEventListener("pointermove", move);
    handle.addEventListener("pointerup", stop);
  };

  if (!open) {
    return (
      <button type="button" onClick={toggle} title="Whiteboard (Alt+W)" aria-label="Open the whiteboard"
              className="fixed right-4 bottom-4 z-30 flex items-center gap-1.5 rounded-full border border-border bg-background px-3 py-2 text-xs font-medium shadow-lg hover:bg-muted">
        <PenLine className="size-4" /> Board
      </button>
    );
  }
  return (
    <aside aria-label="Whiteboard" style={{ "--board-width": `${clamp(width)}px` } as React.CSSProperties}
           className={cn("board flex flex-col border-l border-border bg-background",
             full ? "fixed inset-0 z-[45]" : "fixed inset-0 z-[45] md:relative md:inset-auto md:z-auto md:w-(--board-width) md:shrink-0")}>
      {!full && (
        <div onPointerDown={resize} role="separator" aria-orientation="vertical" aria-label="Resize the whiteboard" tabIndex={0}
             onKeyDown={(e) => {
               const step = e.key === "ArrowLeft" ? 40 : e.key === "ArrowRight" ? -40 : 0;
               if (step) { e.preventDefault(); e.stopPropagation(); setPanel((p) => ({ ...p, width: clamp(p.width + step) })); }
             }}
             className="absolute inset-y-0 -left-1 z-10 hidden w-2 cursor-col-resize touch-none hover:bg-nexus-accent/40 focus-visible:bg-nexus-accent/60 md:block" />
      )}
      <div className="flex items-center gap-2 border-b border-border px-3 py-1.5 text-xs">
        <span className="font-mono font-semibold tracking-wider uppercase">Board</span>
        <span aria-live="polite" className={cn("flex min-w-0 items-center gap-1 truncate", status.state === "error" ? "text-destructive" : "text-muted-foreground")}>
          {status.state === "saving" ? <Loader2 className="size-3 animate-spin" /> : status.state === "error" ? <TriangleAlert className="size-3" /> : <Check className="size-3" />}
          {status.message ?? (status.state === "saving" ? "Saving" : "Saved")}
          {status.state === "error" && " · not saved, retrying"}
        </span>
        <span className="flex-1" />
        <Button size="icon-sm" variant="ghost" className="hidden md:inline-flex" onClick={() => setFull((f) => !f)} aria-label={full ? "Back to the side panel" : "Expand the whiteboard"}>
          {full ? <Minimize2 className="size-4" /> : <Maximize2 className="size-4" />}
        </Button>
        <Button size="icon-sm" variant="ghost" onClick={toggle} aria-label="Close the whiteboard" title="Close (Alt+W)"><X className="size-4" /></Button>
      </div>
      <div className="min-h-0 flex-1">
        <Suspense fallback={<p className="p-4 text-sm text-muted-foreground">Loading the board…</p>}>
          <BoardCanvas owner={user} onState={report} />
        </Suspense>
      </div>
    </aside>
  );
}
