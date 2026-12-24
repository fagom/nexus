/** The course contents beside a lesson: every module and lesson, with what is done. */
import { ArrowLeft, ChevronDown, PanelLeftClose, PanelLeftOpen } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { useTracks } from "@/api/client";
import { ProgressDot } from "@/components/common/Badges";
import { cn } from "@/lib/utils";

const KEY = "nexus.outline.closed";

/** Open or closed is remembered per browser; ⌘B / Ctrl+B toggles it. */
export function useOutlineClosed() {
  const [closed, setClosed] = useState(() => { try { return localStorage.getItem(KEY) === "1"; } catch { return false; } });
  useEffect(() => { try { localStorage.setItem(KEY, closed ? "1" : "0"); } catch { /* private mode */ } }, [closed]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "b" && !(e.target as HTMLElement)?.closest?.(".monaco-editor")) {
        e.preventDefault();
        setClosed((c) => !c);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  return [closed, () => setClosed((c) => !c)] as const;
}

export function CourseOutline({ lessonId, closed = false, onToggle }: { lessonId: string; closed?: boolean; onToggle?: () => void }) {
  const [trackId, moduleSlug] = lessonId.split("/");
  const track = useTracks().data?.find((t) => t.id === trackId);
  const [folded, setFolded] = useState<Record<string, boolean>>({});
  const current = useRef<HTMLAnchorElement>(null);
  useEffect(() => { current.current?.scrollIntoView({ block: "nearest" }); }, [lessonId, track]);
  if (closed) {
    return (
      <div className="hidden border-r border-border bg-sidebar p-2 md:block">
        <button type="button" onClick={onToggle} className="grid size-9 place-items-center rounded-lg text-muted-foreground hover:bg-sidebar-accent hover:text-foreground" aria-label="Show the course contents" title="Show the course contents (⌘B)"><PanelLeftOpen className="size-4" /></button>
      </div>
    );
  }
  const lessons = track?.modules.flatMap((m) => m.lessons) ?? [];
  const done = lessons.filter((l) => l.progress === "completed").length;
  const pct = Math.round((done / Math.max(1, lessons.length)) * 100);
  return (
    <aside className="flex h-full w-full shrink-0 flex-col border-r border-border bg-sidebar md:w-80" aria-label="Course contents">
      <div className="border-b border-border p-4">
        <div className="flex items-center">
          <Link to={`/learn/${trackId}`} className="flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground"><ArrowLeft className="size-3.5" /> Course overview</Link>
          {onToggle && <button type="button" onClick={onToggle} className="ml-auto grid size-7 place-items-center rounded-lg text-muted-foreground hover:bg-sidebar-accent hover:text-foreground" aria-label="Hide the course contents" title="Hide the course contents (⌘B)"><PanelLeftClose className="size-4" /></button>}
        </div>
        <p className="mt-2 leading-snug font-semibold">{track?.title}</p>
        <div className="mt-3 flex items-center gap-3">
          <div className="h-1.5 flex-1 rounded-full bg-muted-foreground/15" role="progressbar" aria-label="Course progress" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}><div className="h-1.5 rounded-full bg-nexus-accent transition-all" style={{ width: `${pct}%` }} /></div>
          <span className="font-mono text-[11px] text-muted-foreground">{done}/{lessons.length}</span>
        </div>
      </div>
      <nav className="min-h-0 flex-1 overflow-y-auto py-2 scrollbar-auto-hide">
        {track?.modules.map((m) => {
          const open = !(folded[m.slug] ?? m.slug !== moduleSlug);
          return (
            <div key={m.id} className="px-2 py-0.5">
              <button type="button" aria-expanded={open} onClick={() => setFolded((f) => ({ ...f, [m.slug]: open }))} className="flex w-full items-start gap-2 rounded-lg px-2 py-2 text-left hover:bg-sidebar-accent">
                <span className="mt-0.5 font-mono text-[11px] text-muted-foreground">{m.num}</span>
                <span className="min-w-0 flex-1 text-sm leading-snug font-medium">{m.title}</span>
                <span className="mt-0.5 font-mono text-[11px] text-muted-foreground">{m.lessons.filter((l) => l.progress === "completed").length}/{m.lessons.length}</span>
                <ChevronDown className={cn("mt-0.5 size-4 text-muted-foreground transition-transform", !open && "-rotate-90")} />
              </button>
              {open && (
                <ul className="mb-2 flex flex-col">
                  {m.lessons.map((l) => {
                    const here = l.id === lessonId;
                    return (
                      <li key={l.id}>
                        <Link ref={here ? current : undefined} to={`/learn/${l.id}`} aria-current={here ? "page" : undefined}
                              className={cn("flex items-start gap-2.5 rounded-lg px-2 py-1.5 text-sm leading-snug", here ? "bg-nexus-accent/15 font-medium" : "text-foreground/80 hover:bg-sidebar-accent")}>
                          <ProgressDot status={l.progress} className="mt-0.5" /><span className="min-w-0 flex-1">{l.title}</span>
                        </Link>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          );
        })}
      </nav>
    </aside>
  );
}
