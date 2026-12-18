import { CheckCircle2, ChevronLeft, ChevronRight, Circle, CircleDot, Lightbulb, Loader2, Play, RotateCcw, Send, Sparkles } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";

import {
  useLanguages, useProblem, useProblemLists, useProblems, useReview, useRunTests, useSubmission, useSubmissions, useSubmit,
  type Judgement, type Problem, type SubmissionRow,
} from "@/api/client";
import { CodeEditor } from "@/components/code/CodeEditor";
import { DiffBadge, VerdictText } from "@/components/common/Badges";
import { Markdown } from "@/components/common/Markdown";
import { EmptyState, ErrorBox, Loading, Page, PageHeader } from "@/components/layout/Layout";
import { Button } from "@/components/ui/button";
import { cn, timeAgo } from "@/lib/utils";

const fmt = (v: unknown) => JSON.stringify(v);

// --------------------------------------------------------------- list ---

export function ProblemsPage() {
  const problems = useProblems();
  const lists = useProblemLists();
  const [params, setParams] = useSearchParams();
  const diff = params.get("difficulty") ?? "";
  const topic = params.get("topic") ?? "";
  const status = params.get("status") ?? "";
  const list = params.get("list") ?? "";
  const q = params.get("q") ?? "";
  const set = (k: string, v: string) => { const p = new URLSearchParams(params); if (v) p.set(k, v); else p.delete(k); setParams(p, { replace: true }); };
  const topics = useMemo(() => [...new Set(problems.data?.flatMap((p) => p.topics))].sort(), [problems.data]);
  const inList = lists.data?.find((l) => l.id === list);
  const rows = (problems.data ?? []).filter((p) =>
    (!diff || p.difficulty === diff) && (!topic || p.topics.includes(topic)) && (!status || p.status === status) &&
    (!inList || inList.slugs.includes(p.slug)) && (!q || p.title.toLowerCase().includes(q.toLowerCase())));
  if (inList) rows.sort((a, b) => inList.slugs.indexOf(a.slug) - inList.slugs.indexOf(b.slug));
  const solved = problems.data?.filter((p) => p.status === "solved").length ?? 0;
  const sel = "rounded-md border border-border bg-background px-2 py-1.5 text-sm";
  return (
    <Page title="Problems" actions={<span className="font-mono text-xs text-muted-foreground">{solved}/{problems.data?.length ?? 0} solved</span>}>
      {lists.data && lists.data.length > 0 && (
        <div className="mb-4 flex flex-wrap gap-2">
          <button type="button" onClick={() => set("list", "")} className={cn("rounded-full border px-3 py-1 text-xs", !list ? "border-foreground bg-foreground text-background" : "border-border")}>All problems</button>
          {lists.data.map((l) => (
            <button key={l.id} type="button" title={l.summary} onClick={() => set("list", l.id)}
                    className={cn("rounded-full border px-3 py-1 text-xs", list === l.id ? "border-foreground bg-foreground text-background" : "border-border hover:border-foreground/40")}>
              {l.title} <span className="opacity-60">{l.slugs.length}</span>
            </button>
          ))}
        </div>
      )}
      <div className="mb-4 flex flex-wrap gap-2">
        <input value={q} onChange={(e) => set("q", e.target.value)} placeholder="Search…" className={cn(sel, "w-48")} />
        <select value={diff} onChange={(e) => set("difficulty", e.target.value)} className={sel}><option value="">Any difficulty</option><option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option></select>
        <select value={topic} onChange={(e) => set("topic", e.target.value)} className={sel}><option value="">Any topic</option>{topics.map((t) => <option key={t}>{t}</option>)}</select>
        <select value={status} onChange={(e) => set("status", e.target.value)} className={sel}><option value="">Any status</option><option value="todo">To do</option><option value="attempted">Attempted</option><option value="solved">Solved</option></select>
      </div>
      {problems.isLoading ? <Loading /> : rows.length === 0 ? <EmptyState title="No problems match" body="Clear a filter or two." /> : (
        <div className="table-scroll rounded-xl border border-border">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-xs text-muted-foreground">
              <tr><th className="w-10 p-2" /><th className="p-2">Title</th><th className="p-2">Difficulty</th><th className="hidden p-2 md:table-cell">Topics</th><th className="p-2 text-right">Attempts</th></tr>
            </thead>
            <tbody>
              {rows.map((p, i) => (
                <tr key={p.slug} className="border-b border-border/60 last:border-0 hover:bg-muted/50">
                  <td className="p-2 text-center">{p.status === "solved" ? <CheckCircle2 className="mx-auto size-4 text-ok" /> : p.status === "attempted" ? <CircleDot className="mx-auto size-4 text-medium" /> : <Circle className="mx-auto size-4 text-muted-foreground/30" />}</td>
                  <td className="p-2"><Link to={`/problems/${p.slug}`} className="hover:underline"><span className="mr-2 font-mono text-xs text-muted-foreground">{i + 1}.</span>{p.title}</Link></td>
                  <td className="p-2"><DiffBadge d={p.difficulty} /></td>
                  <td className="hidden p-2 md:table-cell"><div className="flex flex-wrap gap-1">{p.topics.map((t) => <span key={t} className="rounded bg-muted px-1.5 py-0.5 text-[11px] text-muted-foreground">{t}</span>)}</div></td>
                  <td className="p-2 text-right font-mono text-xs text-muted-foreground">{p.attempts || ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Page>
  );
}

// ------------------------------------------------------------ results ---

function Results({ r, error }: { r?: Judgement; error?: Error | null }) {
  if (error) return <p className="p-3 text-sm text-destructive">{error.message}</p>;
  if (!r) return <p className="p-3 text-xs text-muted-foreground">Run tests with ⌘/Ctrl + Enter, or Submit to judge against hidden tests too.</p>;
  return (
    <div className="flex flex-col gap-2 p-3">
      <div className="flex items-baseline gap-3">
        <VerdictText v={r.verdict} className="text-base" />
        <span className="text-xs text-muted-foreground">{r.message}</span>
        {r.ms != null && <span className="ml-auto font-mono text-xs text-muted-foreground">{r.ms} ms</span>}
      </div>
      {r.verdict === "compile_error" || r.verdict === "internal_error" ? (
        <pre className="max-h-64 overflow-auto rounded bg-muted p-2 font-mono text-xs whitespace-pre-wrap text-destructive">{r.stderr || r.message}</pre>
      ) : (
        <div className="flex flex-col gap-1.5">
          <div className="flex flex-wrap gap-1">
            {r.tests.map((t) => (
              <span key={t.index} title={t.hidden ? "hidden test" : `test ${t.index + 1}`}
                    className={cn("rounded px-1.5 py-0.5 font-mono text-[10px]", t.passed ? "bg-ok/15 text-ok" : "bg-bad/15 text-bad")}>
                {t.hidden ? "h" : ""}{t.index + 1}
              </span>
            ))}
          </div>
          {r.tests.filter((t) => !t.passed && !t.hidden).slice(0, 2).map((t) => (
            <div key={t.index} className="rounded-md border border-border p-2 font-mono text-xs">
              <div><span className="text-muted-foreground">input    </span>{fmt(t.input)}</div>
              <div><span className="text-muted-foreground">expected </span>{fmt(t.expected)}</div>
              <div><span className="text-muted-foreground">got      </span><span className="text-bad">{t.error ? "error" : fmt(t.got)}</span></div>
              {t.error && <pre className="mt-1 whitespace-pre-wrap text-destructive">{t.error}</pre>}
            </div>
          ))}
          {r.tests.some((t) => !t.passed && t.hidden) && r.tests.filter((t) => !t.passed && !t.hidden).length === 0 &&
            <p className="text-xs text-muted-foreground">A hidden test failed. Think about edge cases: empty input, duplicates, negatives, very large values.</p>}
        </div>
      )}
      {r.stdout && <details><summary className="cursor-pointer text-xs text-muted-foreground">Your output (stdout)</summary><pre className="mt-1 max-h-48 overflow-auto rounded bg-muted p-2 font-mono text-xs">{r.stdout}</pre></details>}
    </div>
  );
}

function SubmissionView({ id, onRestore }: { id: string; onRestore: (lang: string, code: string) => void }) {
  const s = useSubmission(id);
  const review = useReview(id);
  if (!s.data) return <Loading />;
  const d = s.data;
  const rv = d.review ?? review.data;
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-3">
        <VerdictText v={d.verdict} />
        <span className="font-mono text-xs text-muted-foreground">{d.passed}/{d.total} · {d.language} · {timeAgo(d.created_at)}</span>
        <Button size="xs" variant="outline" className="ml-auto" onClick={() => onRestore(d.language, d.code)}><RotateCcw /> Restore code</Button>
      </div>
      <pre className="max-h-72 overflow-auto rounded-md bg-muted p-3 font-mono text-xs">{d.code}</pre>
      {d.verdict === "accepted" && !rv && (
        <Button size="sm" variant="outline" disabled={review.isPending} onClick={() => review.mutate()}>
          {review.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <Sparkles className="size-3.5" />} AI code review
        </Button>
      )}
      {review.error && <p className="text-sm text-destructive">{review.error.message}</p>}
      {rv && (
        <div className="flex flex-col gap-2 rounded-md border border-border p-3 text-sm">
          <p>{rv.summary}</p>
          <p className="font-mono text-xs">time {rv.time_complexity} · space {rv.space_complexity} · {rv.is_optimal ? <span className="text-ok">optimal</span> : <span className="text-medium">not optimal</span>}</p>
          {([["Issues", rv.issues], ["Suggestions", rv.suggestions], ["Saying it in the interview", rv.interview_tips]] as const).map(([h, xs]) => xs.length > 0 && (
            <div key={h}><p className="text-xs font-semibold">{h}</p><ul className="list-disc pl-5 text-xs text-muted-foreground">{xs.map((x, i) => <li key={i}>{x}</li>)}</ul></div>
          ))}
          {rv.model && <p className="text-[10px] text-muted-foreground">{rv.provider} · {rv.model}</p>}
        </div>
      )}
    </div>
  );
}

function SubmissionList({ rows, onOpen }: { rows: SubmissionRow[]; onOpen: (id: string) => void }) {
  if (!rows.length) return <p className="text-sm text-muted-foreground">No submissions yet.</p>;
  return (
    <div className="flex flex-col">
      {rows.map((s) => (
        <button key={s.id} type="button" onClick={() => onOpen(s.id)} className="flex items-center gap-3 rounded-md px-2 py-1.5 text-left hover:bg-muted">
          <VerdictText v={s.verdict} className="w-40 text-sm" />
          <span className="font-mono text-xs text-muted-foreground">{s.language}</span>
          <span className="font-mono text-xs text-muted-foreground">{s.passed}/{s.total}</span>
          <span className="ml-auto text-xs text-muted-foreground">{timeAgo(s.created_at)}</span>
        </button>
      ))}
    </div>
  );
}

// ---------------------------------------------------------- workspace ---

function draftKey(slug: string, lang: string) { return `nexus.draft.${slug}.${lang}`; }

function Statement({ p }: { p: Problem }) {
  const [hints, setHints] = useState(0);
  const [editorial, setEditorial] = useState(false);
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-2">
        <DiffBadge d={p.difficulty} />
        {p.topics.map((t) => <Link key={t} to={`/problems?topic=${encodeURIComponent(t)}`} className="rounded bg-muted px-1.5 py-0.5 text-[11px] text-muted-foreground hover:text-foreground">{t}</Link>)}
      </div>
      <Markdown>{p.statement}</Markdown>
      {p.body.examples.map((e, i) => (
        <div key={i} className="rounded-md border border-border bg-muted/30 p-3 font-mono text-xs">
          <p className="mb-1 font-sans text-xs font-semibold">Example {i + 1}</p>
          <div><span className="text-muted-foreground">Input: </span>{e.input}</div>
          <div><span className="text-muted-foreground">Output: </span>{e.output}</div>
          {e.explanation && <div className="mt-1 font-sans text-muted-foreground">{e.explanation}</div>}
        </div>
      ))}
      {p.body.constraints.length > 0 && (
        <div><p className="mb-1 text-xs font-semibold">Constraints</p><ul className="list-disc pl-5 font-mono text-xs text-muted-foreground">{p.body.constraints.map((c, i) => <li key={i}>{c}</li>)}</ul></div>
      )}
      {p.body.hints.length > 0 && (
        <div className="flex flex-col gap-1.5">
          {p.body.hints.slice(0, hints).map((h, i) => <div key={i} className="flex gap-2 rounded-md bg-amber-500/10 p-2 text-sm"><Lightbulb className="mt-0.5 size-4 shrink-0 text-amber-500" />{h}</div>)}
          {hints < p.body.hints.length && <Button size="xs" variant="outline" className="self-start" onClick={() => setHints((h) => h + 1)}><Lightbulb /> Hint {hints + 1} of {p.body.hints.length}</Button>}
        </div>
      )}
      {p.body.editorial && (
        <div>
          <Button size="xs" variant="ghost" onClick={() => setEditorial((e) => !e)}>{editorial ? "Hide" : "Show"} editorial</Button>
          {editorial && <div className="mt-2 rounded-md border border-border p-3"><Markdown>{p.body.editorial}</Markdown>{p.body.complexity && <p className="mt-2 font-mono text-xs text-muted-foreground">{p.body.complexity}</p>}</div>}
        </div>
      )}
    </div>
  );
}

export function ProblemPage() {
  const { slug = "" } = useParams();
  const navigate = useNavigate();
  const problem = useProblem(slug);
  const langs = useLanguages();
  const subs = useSubmissions(slug);
  const runTests = useRunTests(slug);
  const submit = useSubmit(slug);
  const [lang, setLang] = useState(() => localStorage.getItem("nexus.lang") ?? "python");
  const [code, setCode] = useState("");
  const [tab, setTab] = useState<"statement" | "submissions">("statement");
  const [openSub, setOpenSub] = useState<string | null>(null);
  const p = problem.data;

  // The playground may have left a language that problems cannot be judged in (e.g. Python + data).
  useEffect(() => {
    if (langs.data && !langs.data.some((l) => l.judge && l.id === lang)) setLang("python");
  }, [langs.data, lang]);

  useEffect(() => {
    if (!p) return;
    const saved = localStorage.getItem(draftKey(slug, lang));
    setCode(saved ?? (p.last?.language === lang ? p.last.code : p.body.starters[lang] ?? ""));
    runTests.reset(); submit.reset();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [p?.slug, lang]);
  useEffect(() => { if (p && code) localStorage.setItem(draftKey(slug, lang), code); }, [code, slug, lang, p]);

  if (problem.isLoading) return <Loading />;
  if (!p) return <ErrorBox error={problem.error ?? "No such problem"} />;
  const busy = runTests.isPending || submit.isPending;
  const result = submit.data ?? runTests.data;
  const doRun = () => { submit.reset(); runTests.mutate({ language: lang, code }); };
  const doSubmit = () => { runTests.reset(); submit.mutate({ language: lang, code }, { onSuccess: () => setOpenSub(null) }); };

  return (
    <div className="@container flex h-full flex-col">
      <PageHeader title={p.title} actions={
        <div className="flex items-center gap-1">
          <Button size="icon-sm" variant="ghost" disabled={!p.prev} onClick={() => navigate(`/problems/${p.prev!.slug}`)} aria-label="Previous problem"><ChevronLeft className="size-4" /></Button>
          <Button size="icon-sm" variant="ghost" disabled={!p.next} onClick={() => navigate(`/problems/${p.next!.slug}`)} aria-label="Next problem"><ChevronRight className="size-4" /></Button>
        </div>
      } crumbs={<Link to="/problems" className="text-xs text-muted-foreground hover:text-foreground">Problems /</Link>} />
      {/* Stacked, the whole area scrolls; side by side, each column does. */}
      <div className="grid min-h-0 flex-1 grid-cols-[minmax(0,1fr)] overflow-y-auto @3xl:grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)] @3xl:overflow-hidden">
        <div className="border-r border-border @3xl:min-h-0 @3xl:overflow-y-auto">
          <div className="sticky top-0 z-[1] flex gap-1 border-b border-border bg-background px-3 py-2">
            {(["statement", "submissions"] as const).map((t) => (
              <button key={t} type="button" onClick={() => setTab(t)} className={cn("rounded px-2 py-1 text-xs capitalize", tab === t ? "bg-muted font-medium" : "text-muted-foreground")}>
                {t}{t === "submissions" && subs.data?.length ? ` (${subs.data.length})` : ""}
              </button>
            ))}
          </div>
          <div className="p-4">
            {tab === "statement" ? <Statement p={p} /> : openSub ? (
              <div><Button size="xs" variant="ghost" className="mb-2" onClick={() => setOpenSub(null)}><ChevronLeft /> All submissions</Button>
                <SubmissionView id={openSub} onRestore={(l, c) => { setLang(l); setTimeout(() => setCode(c), 0); }} /></div>
            ) : <SubmissionList rows={subs.data ?? []} onOpen={setOpenSub} />}
          </div>
        </div>
        <div className="flex min-h-[520px] flex-col">
          <div className="flex items-center gap-2 border-b border-border px-3 py-2">
            <select value={lang} onChange={(e) => { setLang(e.target.value); localStorage.setItem("nexus.lang", e.target.value); }}
                    className="rounded-md border border-border bg-background px-2 py-1 text-sm">
              {langs.data?.filter((l) => l.judge).map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
            </select>
            <Button size="xs" variant="ghost" title="Reset to the starter code" onClick={() => { localStorage.removeItem(draftKey(slug, lang)); setCode(p.body.starters[lang] ?? ""); }}><RotateCcw /> Reset</Button>
            <div className="flex-1" />
            <Button size="sm" variant="outline" onClick={doRun} disabled={busy}>{runTests.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <Play className="size-3.5" />} Run tests</Button>
            <Button size="sm" onClick={doSubmit} disabled={busy}>{submit.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <Send className="size-3.5" />} Submit</Button>
          </div>
          <div className="min-h-0 flex-1"><CodeEditor value={code} onChange={setCode} language={lang} onRun={doRun} /></div>
          <div className="max-h-[45%] min-h-28 overflow-y-auto border-t border-border bg-muted/20">
            <Results r={result} error={runTests.error ?? submit.error} />
          </div>
        </div>
      </div>
    </div>
  );
}

export function SubmissionsPage() {
  const subs = useSubmissions();
  const [open, setOpen] = useState<string | null>(null);
  const navigate = useNavigate();
  return (
    <Page title="Submissions">
      {subs.isLoading ? <Loading /> : !subs.data?.length ? <EmptyState title="No submissions yet" body="Solve a problem and press Submit — every attempt is kept here with its code, verdict and an optional AI review." action={<Link to="/problems"><Button size="sm">Browse problems</Button></Link>} /> : (
        <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
          <div className="table-scroll rounded-xl border border-border">
            <table className="w-full text-sm">
              <thead className="border-b border-border text-left text-xs text-muted-foreground"><tr><th className="p-2">When</th><th className="p-2">Problem</th><th className="p-2">Verdict</th><th className="p-2">Lang</th><th className="p-2 text-right">Tests</th></tr></thead>
              <tbody>
                {subs.data.map((s) => (
                  <tr key={s.id} onClick={() => setOpen(s.id)} className={cn("cursor-pointer border-b border-border/60 last:border-0 hover:bg-muted/50", open === s.id && "bg-muted")}>
                    <td className="p-2 text-xs text-muted-foreground">{timeAgo(s.created_at)}</td>
                    <td className="p-2"><button type="button" className="hover:underline" onClick={(e) => { e.stopPropagation(); navigate(`/problems/${s.problem}`); }}>{s.title}</button> <DiffBadge d={s.difficulty} /></td>
                    <td className="p-2"><VerdictText v={s.verdict} className="text-xs" /></td>
                    <td className="p-2 font-mono text-xs">{s.language}</td>
                    <td className="p-2 text-right font-mono text-xs">{s.passed}/{s.total}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div>{open ? <SubmissionView id={open} onRestore={(l, c) => { localStorage.setItem(draftKey(subs.data!.find((s) => s.id === open)!.problem, l), c); navigate(`/problems/${subs.data!.find((s) => s.id === open)!.problem}`); }} /> : <p className="text-sm text-muted-foreground">Pick a submission to see its code and review.</p>}</div>
        </div>
      )}
    </Page>
  );
}
