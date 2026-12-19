import { Binary, Braces, BookMarked, Boxes, Bot, BrainCircuit, CalendarDays, Code2, Coffee, FileCode2, GitBranch, History, LayoutDashboard, ListChecks, LogOut, MessagesSquare, Moon, Network, NotebookPen, PanelLeftClose, PanelLeftOpen, Route, Search, Settings2, Puzzle, Keyboard, Sparkles, Sun, FlaskConical } from "lucide-react";
import { createContext, useContext, useEffect, useState, type ComponentType } from "react";
import { NavLink } from "react-router-dom";

import { useAuthAction, useAuthStatus, useToday } from "@/api/client";
import { NexusMark } from "@/components/brand/Logo";
import { useTheme } from "@/lib/theme";
import { cn, initials } from "@/lib/utils";

const STORAGE_KEY = "nexus.sidebar.collapsed";

/** Desktop sidebar collapses to an icon rail; remembered per browser, toggled with ⌘B / Ctrl+B. */
export function useSidebarCollapsed() {
  const [collapsed, setCollapsed] = useState(() => {
    try {
      return localStorage.getItem(STORAGE_KEY) === "1";
    } catch {
      return false;
    }
  });
  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, collapsed ? "1" : "0");
    } catch {
      /* private mode */
    }
  }, [collapsed]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "b" && !(e.target as HTMLElement)?.closest?.(".monaco-editor")) {
        e.preventDefault();
        setCollapsed((c) => !c);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  return [collapsed, () => setCollapsed((c) => !c)] as const;
}

const Collapsed = createContext(false);

function ThemeToggle({ className }: { className: string }) {
  const [theme, setTheme] = useTheme();
  const dark = theme === "dark";
  const label = dark ? "Switch to light theme" : "Switch to dark theme";
  return (
    <button type="button" onClick={() => setTheme(dark ? "light" : "dark")} className={className} aria-label={label} title={label}>
      {dark ? <Sun className="size-4" /> : <Moon className="size-4" />}
    </button>
  );
}

type Item = { to: string; label: string; icon: ComponentType<{ className?: string }>; end?: boolean; badge?: number };

const LEARN: Item[] = [
  { to: "/learn/system-design", label: "System Design", icon: Network },
  { to: "/learn/ai-system-design", label: "AI System Design", icon: BrainCircuit },
  { to: "/learn/low-level-design", label: "Low-Level Design", icon: Boxes },
  { to: "/learn/dsa", label: "Data Structures & Algos", icon: Binary },
  { to: "/learn/python", label: "Python", icon: Braces },
  { to: "/learn/java", label: "Java", icon: Coffee },
  { to: "/learn/git", label: "Git", icon: GitBranch },
  { to: "/learn/claude", label: "Claude", icon: Sparkles },
  { to: "/learn/plugins", label: "Plugins", icon: Puzzle },
  { to: "/learn/neovim", label: "Neovim", icon: Keyboard },
  { to: "/paths", label: "Learning paths", icon: Route },
];

const PRACTICE: Item[] = [
  { to: "/labs", label: "Hands-on labs", icon: FlaskConical },
  { to: "/problems", label: "Problems", icon: ListChecks },
  { to: "/submissions", label: "Submissions", icon: History },
  { to: "/interviews", label: "Mock interviews", icon: MessagesSquare },
  { to: "/playground", label: "Playground", icon: Code2 },
];

const MINE: Item[] = [
  { to: "/notes", label: "Notes", icon: NotebookPen },
  { to: "/snippets", label: "Snippets", icon: FileCode2 },
  { to: "/bookmarks", label: "Bookmarks", icon: BookMarked },
  { to: "/settings", label: "Settings", icon: Settings2 },
];

const navClass = ({ isActive }: { isActive: boolean }, collapsed = false) =>
  cn(
    collapsed && "justify-center",
    "mx-2 flex items-center gap-2.5 rounded-lg px-2 py-1.5 text-left text-(length:--text-compact) font-medium transition-colors",
    isActive ? "bg-sidebar-accent text-sidebar-accent-foreground" : "text-foreground/80 hover:bg-sidebar-accent hover:text-sidebar-accent-foreground",
  );

function NavItem({ item }: { item: Item }) {
  const Icon = item.icon;
  const collapsed = useContext(Collapsed);
  return (
    <NavLink to={item.to} end={item.end} className={(a) => cn(navClass(a, collapsed), "relative")}
             title={collapsed ? item.label : undefined} aria-label={collapsed ? item.label : undefined}>
      <Icon className="size-4 shrink-0" />
      {!collapsed && <span className="min-w-0 flex-1 truncate">{item.label}</span>}
      {item.badge ? (
        collapsed ? <span className="absolute top-0.5 right-1 size-2 rounded-full bg-nexus-accent" aria-hidden />
          : <span className="rounded-full bg-nexus-accent px-1.5 font-mono text-[10px] text-black">{item.badge}</span>
      ) : null}
    </NavLink>
  );
}

function Section({ label, items }: { label: string; items: Item[] }) {
  const collapsed = useContext(Collapsed);
  return (
    <>
      {collapsed ? <div className="mx-4 mt-4 mb-2 border-t border-sidebar-border" aria-hidden /> : (
        <div className="px-5 pt-5 pb-1.5 font-mono text-(length:--text-nano) font-medium tracking-widest text-muted-foreground uppercase">{label}</div>
      )}
      <div className="flex flex-col gap-0.5">
        {items.map((i) => <NavItem key={i.to} item={i} />)}
      </div>
    </>
  );
}

export function Sidebar({ onSearch, collapsed = false, onToggle }: { onSearch: () => void; collapsed?: boolean; onToggle?: () => void }) {
  const auth = useAuthStatus();
  const user = auth.data?.user;
  const logout = useAuthAction<undefined>("/auth/logout");
  const today = useToday();
  const open = (today.data?.today ?? []).filter((i) => i.status === "todo" && i.kind !== "milestone").length;

  const iconBtn = "rounded-md p-1 text-muted-foreground hover:bg-sidebar-accent hover:text-foreground";
  const toggle = onToggle && (
    <button type="button" onClick={onToggle} className={iconBtn}
            aria-label={collapsed ? "Expand sidebar (⌘B)" : "Collapse sidebar (⌘B)"} title={collapsed ? "Expand sidebar (⌘B)" : "Collapse sidebar (⌘B)"}>
      {collapsed ? <PanelLeftOpen className="size-4" /> : <PanelLeftClose className="size-4" />}
    </button>
  );
  const who = user?.username ?? "Local learner";

  return (
    <Collapsed.Provider value={collapsed}>
      <aside className={cn("flex h-full w-full shrink-0 flex-col border-r border-sidebar-border bg-sidebar transition-[width] duration-200", collapsed ? "md:w-14" : "md:w-60")}>
        {collapsed ? (
          <div className="flex flex-col items-center gap-2 py-4">
            <NexusMark className="size-7" />
            {toggle}
            <button type="button" onClick={onSearch} className={iconBtn} aria-label="Search (⌘K)" title="Search (⌘K)"><Search className="size-4" /></button>
            <ThemeToggle className={iconBtn} />
          </div>
        ) : (
          <div className="flex items-center gap-1 px-4 py-4">
            <NexusMark className="mr-1 size-7" />
            <span className="min-w-0 flex-1 truncate text-sm font-semibold">Nexus</span>
            <button type="button" onClick={onSearch} className={iconBtn} aria-label="Search (⌘K)"><Search className="size-4" /></button>
            <ThemeToggle className={iconBtn} />
            {toggle}
          </div>
        )}

        <nav className="flex min-h-0 flex-1 flex-col overflow-y-auto pb-4 scrollbar-auto-hide">
          <div className="flex flex-col gap-0.5">
            <NavItem item={{ to: "/", label: "Dashboard", icon: LayoutDashboard, end: true }} />
            <NavItem item={{ to: "/calendar", label: "Study plan", icon: CalendarDays, badge: open || undefined }} />
          </div>
          <Section label="Learn" items={LEARN} />
          <Section label="Practice" items={PRACTICE} />
          <Section label="Yours" items={MINE} />
        </nav>

        <div className={cn("flex items-center gap-2 border-t border-sidebar-border py-3", collapsed ? "flex-col px-2" : "px-4")}>
          <span title={collapsed ? who : undefined} className="grid size-7 place-items-center rounded-full bg-muted font-mono text-[11px] uppercase">
            {initials(who).slice(0, 2)}
          </span>
          <span className={cn("min-w-0 flex-1", collapsed && "hidden")}>
            <span className="block truncate text-sm">{who}</span>
            {user && <span className="block truncate text-[11px] text-muted-foreground">{user.email}</span>}
          </span>
          {auth.data?.enabled ? (
            <button type="button" onClick={() => logout.mutate(undefined)} className={iconBtn} aria-label="Sign out" title="Sign out">
              <LogOut className="size-4" />
            </button>
          ) : (
            <Bot className="size-4 text-muted-foreground" aria-hidden />
          )}
        </div>
      </aside>
    </Collapsed.Provider>
  );
}
