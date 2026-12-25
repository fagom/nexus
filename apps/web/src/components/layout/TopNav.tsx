import { BookMarked, FileCode2, History, LogOut, Menu, Moon, NotebookPen, Search, Settings2, Sun } from "lucide-react";
import { Link, NavLink } from "react-router-dom";

import { useAuthAction, useAuthStatus, useToday } from "@/api/client";
import { NexusMark } from "@/components/brand/Logo";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { useTheme } from "@/lib/theme";
import { cn, initials } from "@/lib/utils";

export const NAV: [string, string][] = [["Courses", "/courses"], ["Learning paths", "/paths"], ["Problems", "/problems"], ["Playground", "/playground"], ["Study plan", "/calendar"], ["Mock interviews", "/interviews"]];
export const MINE = [["Notes", "/notes", NotebookPen], ["Bookmarks", "/bookmarks", BookMarked], ["Submissions", "/submissions", History], ["Snippets", "/snippets", FileCode2], ["Settings", "/settings", Settings2]] as const;

const icon = "grid size-9 place-items-center rounded-lg text-muted-foreground hover:bg-muted hover:text-foreground";

export function TopNav({ onSearch, onMenu }: { onSearch: () => void; onMenu: () => void }) {
  const [theme, setTheme] = useTheme();
  const auth = useAuthStatus();
  const logout = useAuthAction<undefined>("/auth/logout");
  const due = (useToday().data?.today ?? []).filter((i) => i.status === "todo" && i.kind !== "milestone").length;
  const who = auth.data?.user?.username ?? "Local learner";
  const dark = theme === "dark";
  return (
    <header className="flex h-14 shrink-0 items-center gap-2 border-b border-border bg-background px-3 pt-[env(safe-area-inset-top)] md:px-5">
      <button type="button" onClick={onMenu} className={cn(icon, "lg:hidden")} aria-label="Open menu"><Menu className="size-5" /></button>
      <Link to="/" className="flex items-center gap-2.5" aria-label="Nexus home"><NexusMark className="size-7" /><span className="font-semibold tracking-tight">Nexus</span></Link>
      <nav className="ml-5 hidden items-center gap-1 lg:flex" aria-label="Main">
        {NAV.map(([label, to]) => (
          <NavLink key={to} to={to} className={({ isActive }) => cn("flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium whitespace-nowrap", isActive ? "bg-muted" : "text-muted-foreground hover:text-foreground")}>
            {label}{to === "/calendar" && due > 0 && <span className="rounded-full bg-nexus-accent px-1.5 font-mono text-[10px] text-black" aria-label={`${due} due today`}>{due}</span>}
          </NavLink>
        ))}
      </nav>
      <div className="flex-1" />
      <button type="button" onClick={onSearch} className="hidden h-9 w-56 items-center gap-2 rounded-lg border border-border px-3 text-sm text-muted-foreground hover:border-foreground/30 xl:flex">
        <Search className="size-4" /> Search lessons <kbd className="ml-auto font-mono text-[11px]">⌘K</kbd>
      </button>
      <button type="button" onClick={onSearch} className={cn(icon, "xl:hidden")} aria-label="Search"><Search className="size-4" /></button>
      <button type="button" onClick={() => setTheme(dark ? "light" : "dark")} className={icon} aria-label={dark ? "Switch to light theme" : "Switch to dark theme"}>{dark ? <Sun className="size-4" /> : <Moon className="size-4" />}</button>
      <DropdownMenu>
        <DropdownMenuTrigger className="grid size-8 place-items-center rounded-full bg-nexus-accent/20 font-mono text-[11px] font-semibold uppercase" aria-label="Your account">{initials(who).slice(0, 2)}</DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="w-52">
          <DropdownMenuLabel>{who}</DropdownMenuLabel>
          <DropdownMenuSeparator />
          {MINE.map(([label, to, Icon]) => <DropdownMenuItem key={to} asChild><Link to={to}><Icon className="size-4" /> {label}</Link></DropdownMenuItem>)}
          {auth.data?.enabled && <><DropdownMenuSeparator /><DropdownMenuItem onSelect={() => logout.mutate(undefined)}><LogOut className="size-4" /> Sign out</DropdownMenuItem></>}
        </DropdownMenuContent>
      </DropdownMenu>
    </header>
  );
}
