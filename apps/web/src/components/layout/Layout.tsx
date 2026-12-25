import { useEffect, useState } from "react";
import { X } from "lucide-react";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";

import { useTracks } from "@/api/client";
import { BoardPanel } from "@/components/board/BoardPanel";
import { CommandDialog, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from "@/components/ui/command";
import { TooltipProvider } from "@/components/ui/tooltip";

import { CourseOutline, useOutlineClosed } from "./CourseOutline";
import { MINE, NAV, TopNav } from "./TopNav";

const PAGES: [string, string][] = [["Home", "/"], ...NAV, ["New study plan", "/plan/new"], ...MINE.map(([label, to]): [string, string] => [label, to])];

function CommandPalette({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const navigate = useNavigate();
  const tracks = useTracks();
  const go = (to: string) => {
    onOpenChange(false);
    navigate(to);
  };
  return (
    <CommandDialog open={open} onOpenChange={onOpenChange}>
      <CommandInput placeholder="Jump to a lesson or page…" />
      <CommandList>
        <CommandEmpty>No matches.</CommandEmpty>
        <CommandGroup heading="Pages">
          {PAGES.map(([label, to]) => <CommandItem key={to} onSelect={() => go(to)}>{label}</CommandItem>)}
        </CommandGroup>
        {tracks.data?.map((t) => (
          <CommandGroup key={t.id} heading={t.title}>
            {t.modules.flatMap((m) => m.lessons.map((l) => (
              <CommandItem key={l.id} value={`${t.title} ${m.title} ${l.title}`} onSelect={() => go(`/learn/${l.id}`)}>
                <span className="font-mono text-[10px] text-muted-foreground">{m.num}</span> {l.title}
                <span className="ml-auto text-[10px] text-muted-foreground">{m.title}</span>
              </CommandItem>
            )))}
          </CommandGroup>
        ))}
      </CommandList>
    </CommandDialog>
  );
}

export function Layout() {
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [outlineClosed, toggleOutline] = useOutlineClosed();
  const location = useLocation();
  const lessonId = /^\/learn\/([^/]+\/.+)$/.exec(location.pathname)?.[1];
  useEffect(() => setMenuOpen(false), [location.pathname]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest?.(".excalidraw")) return;  // keys typed on the whiteboard stay there
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((o) => !o);
      }
      if (e.key === "Escape") setMenuOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <TooltipProvider delayDuration={200}>
      <div className="flex h-dvh flex-col overflow-hidden bg-background text-foreground">
        <TopNav onSearch={() => setPaletteOpen(true)} onMenu={() => setMenuOpen(true)} />
        {menuOpen && (
          <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Menu">
            <div className="absolute inset-0 bg-black/50" onClick={() => setMenuOpen(false)} />
            <div className="absolute inset-y-0 left-0 flex w-80 max-w-[85vw] flex-col bg-sidebar shadow-xl">
              <nav className="flex shrink-0 flex-wrap gap-1 border-b border-border p-3" aria-label="Main">
                {NAV.map(([label, to]) => <Link key={to} to={to} className="rounded-lg px-3 py-2 text-sm font-medium hover:bg-sidebar-accent">{label}</Link>)}
              </nav>
              {lessonId && <div className="min-h-0 flex-1 md:hidden"><CourseOutline lessonId={lessonId} /></div>}
              <button type="button" onClick={() => setMenuOpen(false)} className="absolute top-3 -right-11 grid size-9 place-items-center rounded-full bg-sidebar text-foreground" aria-label="Close menu">
                <X className="size-4" />
              </button>
            </div>
          </div>
        )}
        <div className="flex min-h-0 flex-1">
          {lessonId && <div className="hidden md:flex"><CourseOutline lessonId={lessonId} closed={outlineClosed} onToggle={toggleOutline} /></div>}
          <main id="main-content" className="min-h-0 min-w-0 flex-1 overflow-y-auto pb-[env(safe-area-inset-bottom)] scrollbar-auto-hide">
            <Outlet />
          </main>
          <BoardPanel />
        </div>
      </div>
      <CommandPalette open={paletteOpen} onOpenChange={setPaletteOpen} />
    </TooltipProvider>
  );
}

export function PageHeader({ title, actions, crumbs }: { title: string; actions?: React.ReactNode; crumbs?: React.ReactNode }) {
  useEffect(() => {
    document.title = title === "Home" ? "Nexus" : `${title} · Nexus`;
  }, [title]);
  return (
    <header className="sticky top-0 z-10 flex min-h-14 flex-wrap items-center gap-x-3 gap-y-2 border-b border-border bg-background/95 px-4 py-2 backdrop-blur md:px-6">
      {crumbs}
      <h1 className="min-w-0 truncate text-sm font-semibold tracking-[var(--tracking-label)] uppercase">{title}</h1>
      <div className="flex-1" />
      {actions}
    </header>
  );
}

export function Page({ title, actions, crumbs, children, wide }: { title: string; actions?: React.ReactNode; crumbs?: React.ReactNode; children: React.ReactNode; wide?: boolean }) {
  return (
    <>
      <PageHeader title={title} actions={actions} crumbs={crumbs} />
      <div className={wide ? "px-4 py-4 md:px-6 md:py-6" : "mx-auto max-w-6xl px-4 py-4 md:px-6 md:py-6"}>{children}</div>
    </>
  );
}

export function SectionTitle({ children, className }: { children: React.ReactNode; className?: string }) {
  return <h2 className={"mb-3 font-mono text-xs font-medium tracking-[var(--tracking-eyebrow)] text-muted-foreground uppercase " + (className ?? "")}>{children}</h2>;
}

export function EmptyState({ title, body, action }: { title: string; body: string; action?: React.ReactNode }) {
  return (
    <div className="flex flex-col items-start gap-2 rounded-md border border-dashed border-border px-6 py-10">
      <p className="text-sm font-medium">{title}</p>
      <p className="max-w-xl text-sm text-muted-foreground">{body}</p>
      {action}
    </div>
  );
}

export function Loading() {
  return <div className="p-6 text-sm text-muted-foreground">Loading…</div>;
}

export function ErrorBox({ error }: { error: unknown }) {
  return <div className="m-6 rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm text-destructive">{error instanceof Error ? error.message : String(error)}</div>;
}
