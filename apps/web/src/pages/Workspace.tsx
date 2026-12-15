import { CheckCircle2, Copy, Loader2, Play, Save, Trash2, XCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import {
  useAISettings, useLanguages, useNoteMutations, useNotes, useRun, useRuntimes, useSaveAISettings, useSnippetMutations, useSnippets,
  useToday, useTracks,
} from "@/api/client";
import { CodeEditor } from "@/components/code/CodeEditor";
import { RunOutput } from "@/components/code/Output";
import { LevelBadge } from "@/components/common/Badges";
import { Markdown } from "@/components/common/Markdown";
import { EmptyState, Loading, Page, PageHeader, SectionTitle } from "@/components/layout/Layout";
import { Button } from "@/components/ui/button";
import { useTheme } from "@/lib/theme";
import { AccountSections } from "@/pages/Account";
import { cn, timeAgo } from "@/lib/utils";

// ------------------------------------------------------------ playground ---

export function PlaygroundPage() {
  const langs = useLanguages();
  const runtimes = useRuntimes();
  const run = useRun();
  const { add, edit } = useSnippetMutations();
  const snippets = useSnippets();
  const [params, setParams] = useSearchParams();
  const snippetId = params.get("snippet");
  const [lang, setLang] = useState(() => localStorage.getItem("nexus.lang") ?? "python");
  const [code, setCode] = useState<string | null>(null);
  const [stdin, setStdin] = useState("");
  const [title, setTitle] = useState("Untitled");

  useEffect(() => {
    const s = snippets.data?.find((x) => x.id === snippetId);
    if (s) { setLang(s.language); setCode(s.code); setStdin(s.stdin); setTitle(s.title); }
  }, [snippetId, snippets.data]);
  useEffect(() => {
    if (code === null && langs.data && !snippetId) {
      setCode(localStorage.getItem(`nexus.playground.${lang}`) ?? langs.data.find((l) => l.id === lang)?.starter ?? "");
    }
  }, [langs.data, lang, code, snippetId]);
  useEffect(() => { if (code !== null && !snippetId) localStorage.setItem(`nexus.playground.${lang}`, code); }, [code, lang, snippetId]);

  const switchLang = (l: string) => {
    setLang(l); localStorage.setItem("nexus.lang", l); run.reset();
    if (!snippetId) setCode(localStorage.getItem(`nexus.playground.${l}`) ?? langs.data?.find((x) => x.id === l)?.starter ?? "");
  };
  const go = () => code !== null && run.mutate({ language: lang, code, stdin, source: "playground" });
  const save = () => {
    if (code === null) return;
    const b = { title, language: lang, code, stdin };
    if (snippetId) edit.mutate({ ...b, id: snippetId });
    else add.mutate(b, { onSuccess: (r) => setParams({ snippet: r.id }) });
  };
  const missing = runtimes.data && (!runtimes.data.docker || !runtimes.data.images[lang]);

  return (
    <div className="@container flex h-full flex-col">
      <PageHeader title="Playground" actions={
        <div className="flex items-center gap-2">
          <input value={title} onChange={(e) => setTitle(e.target.value)} className="w-40 rounded-md border border-border bg-background px-2 py-1 text-sm" aria-label="Snippet title" />
          <Button size="sm" variant="outline" onClick={save} disabled={add.isPending || edit.isPending}><Save className="size-3.5" /> {snippetId ? "Save" : "Save as snippet"}</Button>
          {snippetId && <Button size="sm" variant="ghost" onClick={() => { setParams({}); setTitle("Untitled"); setCode(null); }}>New</Button>}
        </div>
      } />
      <div className="flex items-center gap-2 border-b border-border px-4 py-2">
        <div className="flex rounded-md border border-border p-0.5">
          {langs.data?.filter((l) => l.playground).map((l) => (
            <button key={l.id} type="button" onClick={() => switchLang(l.id)}
                    className={cn("flex items-center gap-1.5 rounded px-2.5 py-1 text-xs", l.id === lang ? "bg-foreground text-background" : "text-muted-foreground hover:text-foreground")}>
              {runtimes.data && (runtimes.data.images[l.id] ? <span className="size-1.5 rounded-full bg-ok" /> : <span className="size-1.5 rounded-full bg-bad" title="Runtime image not downloaded" />)}
              {l.label}
            </button>
          ))}
        </div>
        <span className="hidden text-xs text-muted-foreground md:inline">Runs in an isolated container: no network, 1 CPU, {lang === "python" ? "256" : "512"} MB.</span>
        <div className="flex-1" />
        <Button size="sm" onClick={go} disabled={run.isPending || code === null}>{run.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <Play className="size-3.5" />} Run <span className="hidden font-mono text-[10px] opacity-70 md:inline">⌘↵</span></Button>
      </div>
      {missing && <div className="border-b border-amber-500/30 bg-amber-500/10 px-4 py-2 text-xs">{runtimes.data?.docker ? <>The {lang} runtime isn't downloaded yet. Run <code className="font-mono">./nexus runtimes</code> once.</> : "Docker isn't running. Start Docker Desktop to run code."}</div>}
      <div className="grid min-h-0 flex-1 @3xl:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <div className="min-h-[360px] border-r border-border">{code !== null && <CodeEditor value={code} onChange={setCode} language={langs.data?.find((l) => l.id === lang)?.monaco ?? lang} onRun={go} />}</div>
        <div className="flex min-h-0 flex-col">
          <div className="border-b border-border">
            <div className="px-3 pt-2 font-mono text-[10px] tracking-widest text-muted-foreground uppercase">stdin</div>
            <textarea value={stdin} onChange={(e) => setStdin(e.target.value)} rows={5} placeholder="Input passed to your program"
                      className="w-full resize-y bg-transparent px-3 py-1 font-mono text-xs outline-none" />
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto"><RunOutput result={run.data} error={run.error} /></div>
        </div>
      </div>
    </div>
  );
}

export function SnippetsPage() {
  const snippets = useSnippets();
  const { remove } = useSnippetMutations();
  return (
    <Page title="Snippets" actions={<Link to="/playground"><Button size="sm">New in playground</Button></Link>}>
      {snippets.isLoading ? <Loading /> : !snippets.data?.length ? <EmptyState title="No snippets yet" body="Save code from the playground to keep it here." /> : (
        <div className="grid gap-3 md:grid-cols-2">
          {snippets.data.map((s) => (
            <div key={s.id} className="flex flex-col rounded-xl border border-border">
              <div className="flex items-center gap-2 border-b border-border px-3 py-2">
                <Link to={`/playground?snippet=${s.id}`} className="font-medium hover:underline">{s.title}</Link>
                <span className="rounded bg-muted px-1.5 font-mono text-[10px]">{s.language}</span>
                <span className="ml-auto text-xs text-muted-foreground">{timeAgo(s.updated_at)}</span>
                <Button size="icon-xs" variant="ghost" onClick={() => void navigator.clipboard.writeText(s.code)} aria-label="Copy code"><Copy /></Button>
                <Button size="icon-xs" variant="ghost" onClick={() => remove.mutate(s.id)} aria-label="Delete snippet"><Trash2 /></Button>
              </div>
              <pre className="max-h-48 overflow-hidden p-3 font-mono text-xs text-muted-foreground">{s.code}</pre>
            </div>
          ))}
        </div>
      )}
    </Page>
  );
}

// ----------------------------------------------------------------- notes ---

export function NotesPage() {
  const notes = useNotes();
  const { add, edit, remove } = useNoteMutations();
  const [text, setText] = useState("");
  const [editing, setEditing] = useState<{ id: string; body: string } | null>(null);
  return (
    <Page title="Notes">
      <div className="mb-5 flex flex-col gap-2">
        <textarea value={text} onChange={(e) => setText(e.target.value)} rows={3} placeholder="A free-standing note (markdown). Lesson notes are added from each lesson."
                  className="w-full resize-y rounded-md border border-input bg-transparent p-2 text-sm outline-none" />
        <div><Button size="sm" disabled={!text.trim()} onClick={() => add.mutate({ body: text }, { onSuccess: () => setText("") })}>Add note</Button></div>
      </div>
      {notes.isLoading ? <Loading /> : !notes.data?.length ? <EmptyState title="No notes yet" body="Notes you take in lessons show up here too." /> : (
        <div className="columns-1 gap-4 md:columns-2">
          {notes.data.map((n) => (
            <div key={n.id} className="mb-4 break-inside-avoid rounded-xl border border-border p-3">
              {n.lesson_id && <Link to={`/learn/${n.lesson_id}`} className="mb-1 block text-xs text-nexus-accent hover:underline">{n.lesson_title}</Link>}
              {editing?.id === n.id ? (
                <>
                  <textarea value={editing.body} onChange={(e) => setEditing({ id: n.id, body: e.target.value })} rows={6} className="w-full rounded-md border border-input bg-transparent p-2 text-sm" />
                  <div className="mt-1 flex gap-2"><Button size="xs" onClick={() => edit.mutate(editing, { onSuccess: () => setEditing(null) })}>Save</Button><Button size="xs" variant="ghost" onClick={() => setEditing(null)}>Cancel</Button></div>
                </>
              ) : <Markdown>{n.body}</Markdown>}
              <div className="mt-2 flex gap-3 text-[11px] text-muted-foreground">
                <span>{timeAgo(n.updated_at)}</span>
                <button type="button" className="hover:text-foreground" onClick={() => setEditing({ id: n.id, body: n.body })}>edit</button>
                <button type="button" className="hover:text-destructive" onClick={() => remove.mutate(n.id)}>delete</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </Page>
  );
}

export function BookmarksPage() {
  const tracks = useTracks();
  const marked = tracks.data?.flatMap((t) => t.modules.flatMap((m) => m.lessons.filter((l) => l.bookmarked).map((l) => ({ ...l, module: m.title, track: t.title })))) ?? [];
  return (
    <Page title="Bookmarks">
      {tracks.isLoading ? <Loading /> : !marked.length ? <EmptyState title="Nothing bookmarked" body="Use the bookmark icon at the top of any lesson to keep it here for revision." /> : (
        <div className="flex flex-col rounded-xl border border-border p-2">
          {marked.map((l) => (
            <Link key={l.id} to={`/learn/${l.id}`} className="flex items-center gap-3 rounded-md px-2 py-2 hover:bg-muted">
              <span className="min-w-0 flex-1 truncate text-sm">{l.title}</span>
              <LevelBadge level={l.level} />
              <span className="hidden text-xs text-muted-foreground md:inline">{l.track} · {l.module}</span>
            </Link>
          ))}
        </div>
      )}
    </Page>
  );
}

// -------------------------------------------------------------- settings ---

export function SettingsPage() {
  const ai = useAISettings();
  const save = useSaveAISettings();
  const runtimes = useRuntimes();
  const langs = useLanguages();
  const today = useToday();
  const [theme, setTheme] = useTheme();
  const [provider, setProvider] = useState("anthropic");
  const [model, setModel] = useState("");
  useEffect(() => { if (ai.data) { setProvider(ai.data.provider); setModel(ai.data.model); } }, [ai.data]);
  const p = ai.data?.providers[provider];
  const ics = today.data?.ics_token ? `${location.origin}/api/plan.ics?token=${today.data.ics_token}` : null;
  return (
    <Page title="Settings">
      <div className="flex max-w-3xl flex-col gap-6">
        <section className="rounded-xl border border-border p-4">
          <SectionTitle>AI provider</SectionTitle>
          <p className="mb-3 text-sm text-muted-foreground">Mock interviews, answer checks and code reviews run through LangChain, so you can switch vendors any time. Keys live in <code className="font-mono text-xs">services/api/.env</code>, never in the database.</p>
          <div className="mb-3 flex flex-wrap gap-2">
            {ai.data && Object.entries(ai.data.providers).map(([id, v]) => (
              <button key={id} type="button" onClick={() => { setProvider(id); setModel(v.models[0] ?? ""); }}
                      className={cn("flex items-center gap-2 rounded-lg border px-3 py-2 text-sm", provider === id ? "border-foreground" : "border-border")}>
                {v.has_key ? <CheckCircle2 className="size-4 text-ok" /> : <XCircle className="size-4 text-muted-foreground" />} {v.label}
              </button>
            ))}
          </div>
          {p && !p.has_key && <p className="mb-3 text-xs text-medium">No key found. Add <code className="font-mono">{p.env}=…</code> to services/api/.env and restart Nexus.</p>}
          <div className="flex flex-wrap items-center gap-2">
            <input list="models" value={model} onChange={(e) => setModel(e.target.value)} className="w-64 rounded-md border border-border bg-background px-2 py-1.5 font-mono text-sm" aria-label="Model" />
            <datalist id="models">{p?.models.map((m) => <option key={m} value={m} />)}</datalist>
            <Button size="sm" disabled={save.isPending || !model} onClick={() => save.mutate({ provider, model })}>Save</Button>
            {save.isSuccess && <span className="text-xs text-ok">Saved — new sessions use {save.data.provider} · {save.data.model}</span>}
          </div>
        </section>

        <section className="rounded-xl border border-border p-4">
          <SectionTitle>Code runtimes</SectionTitle>
          <p className="mb-2 text-sm">Docker: {runtimes.data?.docker ? <span className="text-ok">running</span> : <span className="text-bad">not reachable</span>}</p>
          <ul className="flex flex-col gap-1 text-sm">
            {langs.data?.filter((l) => l.playground).map((l) => (
              <li key={l.id} className="flex items-center gap-2">{runtimes.data?.images[l.id] ? <CheckCircle2 className="size-4 text-ok" /> : <XCircle className="size-4 text-bad" />} {l.label}</li>
            ))}
          </ul>
          <p className="mt-2 text-xs text-muted-foreground">Missing one? Run <code className="font-mono">./nexus runtimes</code>.</p>
        </section>

        <section className="rounded-xl border border-border p-4">
          <SectionTitle>Appearance</SectionTitle>
          <div className="flex gap-2">{(["dark", "light"] as const).map((t) => <Button key={t} size="sm" variant={theme === t ? "default" : "outline"} onClick={() => setTheme(t)} className="capitalize">{t}</Button>)}</div>
        </section>

        <AccountSections />

        {ics && (
          <section className="rounded-xl border border-border p-4">
            <SectionTitle>Calendar feed</SectionTitle>
            <p className="mb-2 text-sm text-muted-foreground">Subscribe to your study plan in Google Calendar or Apple Calendar (works when Nexus is reachable from that app). Keep this link private.</p>
            <div className="flex gap-2"><input readOnly value={ics} className="min-w-0 flex-1 rounded-md border border-border bg-muted px-2 py-1.5 font-mono text-xs" /><Button size="sm" variant="outline" onClick={() => void navigator.clipboard.writeText(ics)}><Copy className="size-3.5" /> Copy</Button></div>
          </section>
        )}
      </div>
    </Page>
  );
}
