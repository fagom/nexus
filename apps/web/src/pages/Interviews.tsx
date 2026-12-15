import { Bot, CheckCircle2, Loader2, MessagesSquare, Send, Sparkles, User } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";

import {
  saveAnswer, streamMessage, useAISettings, useGrade, usePrompts, useSession, useSessions, useStartInterview, useTrends,
} from "@/api/client";
import { LevelBadge } from "@/components/common/Badges";
import { Markdown } from "@/components/common/Markdown";
import { EmptyState, ErrorBox, Loading, Page, PageHeader, SectionTitle } from "@/components/layout/Layout";
import { Button } from "@/components/ui/button";
import { cn, timeAgo } from "@/lib/utils";

function AIStatus() {
  const ai = useAISettings();
  if (!ai.data) return null;
  return (
    <Link to="/settings" className="text-xs text-muted-foreground hover:text-foreground">
      {ai.data.ready ? <><span className="text-ok">●</span> {ai.data.provider} · {ai.data.model}</> : <span className="text-medium">● AI not configured — add an API key</span>}
    </Link>
  );
}

export function InterviewsPage() {
  const prompts = usePrompts();
  const sessions = useSessions();
  const trends = useTrends();
  const start = useStartInterview();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [kind, setKind] = useState<"all" | "system-design" | "ai-system-design">("all");
  const auto = params.get("start");
  const started = useRef(false);
  useEffect(() => {
    if (auto && !started.current) {
      started.current = true;
      start.mutate(auto, { onSuccess: (r) => navigate(`/interviews/${r.id}`, { replace: true }) });
    }
  }, [auto, start, navigate]);
  const dims = useMemo(() => {
    const m = new Map<string, number[]>();
    for (const t of trends.data ?? []) m.set(t.dim, [...(m.get(t.dim) ?? []), t.score]);
    return [...m.entries()].map(([dim, xs]) => ({ dim, avg: xs.reduce((a, b) => a + b, 0) / xs.length, last: xs.slice(-5) }));
  }, [trends.data]);
  const list = prompts.data?.filter((p) => kind === "all" || p.kind === kind) ?? [];
  return (
    <Page title="Mock interviews" actions={<AIStatus />}>
      <p className="mb-5 max-w-3xl text-sm text-muted-foreground">
        A realistic 45-minute round with an AI interviewer. Ask clarifying questions, walk through your design (type it, or sketch it in the notes panel),
        handle the follow-ups, then get graded against a hidden rubric with evidence, a level verdict and a model answer.
      </p>
      {start.error && <ErrorBox error={start.error} />}
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <section>
          <div className="mb-3 flex gap-1.5">
            {([["all", "All"], ["system-design", "System design"], ["ai-system-design", "AI system design"]] as const).map(([k, l]) => (
              <button key={k} type="button" onClick={() => setKind(k)} className={cn("rounded-full border px-3 py-1 text-xs", kind === k ? "border-foreground bg-foreground text-background" : "border-border")}>{l}</button>
            ))}
          </div>
          {prompts.isLoading ? <Loading /> : !list.length ? <EmptyState title="No prompts yet" body="Interview prompts are being written." /> : (
            <div className="flex flex-col gap-2">
              {list.map((p) => (
                <div key={p.id} className="flex items-start gap-3 rounded-xl border border-border p-3">
                  <MessagesSquare className="mt-0.5 size-4 text-muted-foreground" />
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2"><span className="font-medium">{p.title}</span><span className="rounded bg-muted px-1.5 font-mono text-[10px]">{p.level}</span></div>
                    <p className="mt-0.5 line-clamp-2 text-xs text-muted-foreground">{p.prompt}</p>
                    {p.attempts > 0 && <p className="mt-1 font-mono text-[11px] text-muted-foreground">{p.attempts} attempt{p.attempts > 1 ? "s" : ""}{p.best != null ? ` · best ${Number(p.best).toFixed(1)}/4` : ""}</p>}
                  </div>
                  <Button size="sm" disabled={start.isPending} onClick={() => start.mutate(p.id, { onSuccess: (r) => navigate(`/interviews/${r.id}`) })}>Start</Button>
                </div>
              ))}
            </div>
          )}
        </section>
        <section className="flex flex-col gap-5">
          {dims.length > 0 && (
            <div className="rounded-xl border border-border p-4">
              <SectionTitle>Your rubric averages</SectionTitle>
              {dims.map((d) => (
                <div key={d.dim} className="mb-2">
                  <div className="flex text-xs"><span>{d.dim.replace(/_/g, " ")}</span><span className="ml-auto font-mono">{d.avg.toFixed(1)}/4</span></div>
                  <div className="mt-1 h-1.5 rounded-full bg-muted"><div className={cn("h-1.5 rounded-full", d.avg < 2.5 ? "bg-bad" : d.avg < 3.2 ? "bg-medium" : "bg-ok")} style={{ width: `${(d.avg / 4) * 100}%` }} /></div>
                </div>
              ))}
            </div>
          )}
          <div className="rounded-xl border border-border p-4">
            <SectionTitle>History</SectionTitle>
            {!sessions.data?.length ? <p className="text-sm text-muted-foreground">No interviews yet.</p> : sessions.data.map((s) => (
              <Link key={s.id} to={`/interviews/${s.id}`} className="flex items-center gap-2 rounded-md px-2 py-1.5 hover:bg-muted">
                <span className="min-w-0 flex-1 truncate text-sm">{s.title}</span>
                <span className="font-mono text-xs">{s.status === "graded" ? `${Number(s.score).toFixed(1)}/4 · ${s.level}` : s.status}</span>
                <span className="text-[11px] text-muted-foreground">{timeAgo(s.created_at)}</span>
              </Link>
            ))}
          </div>
        </section>
      </div>
    </Page>
  );
}

const SIGNAL: Record<string, string> = { strong_no: "Strong no", no: "No", lean_no: "Lean no", lean_yes: "Lean yes", yes: "Yes", strong_yes: "Strong yes" };

export function InterviewSessionPage() {
  const { id = "" } = useParams();
  const session = useSession(id);
  const grade = useGrade(id);
  const [msgs, setMsgs] = useState<{ role: "candidate" | "interviewer"; text: string }[]>([]);
  const [input, setInput] = useState("");
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [tab, setTab] = useState<"notes" | "rubric">("notes");
  const bottom = useRef<HTMLDivElement>(null);
  const s = session.data;
  useEffect(() => { if (s) { setMsgs(s.transcript); setAnswer(s.answer); } }, [s?.id, s?.status]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs]);
  useEffect(() => {
    if (!s || s.status !== "active") return;
    const t = setTimeout(() => void saveAnswer(id, answer), 1200);
    return () => clearTimeout(t);
  }, [answer, id, s]);

  if (session.isLoading) return <Loading />;
  if (!s) return <ErrorBox error={session.error ?? "Not found"} />;
  const active = s.status === "active";
  const send = async () => {
    const text = input.trim();
    if (!text || busy) return;
    setInput(""); setErr(null); setBusy(true);
    setMsgs((m) => [...m, { role: "candidate", text }, { role: "interviewer", text: "" }]);
    try {
      const final = await streamMessage(id, text, (d) => setMsgs((m) => { const c = [...m]; c[c.length - 1] = { role: "interviewer", text: c[c.length - 1]!.text + d }; return c; }));
      if (final) setMsgs((m) => { const c = [...m]; c[c.length - 1] = { role: "interviewer", text: final }; return c; });
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
      setMsgs((m) => m.slice(0, -1));
    } finally { setBusy(false); }
  };
  const g = s.grade ?? grade.data?.grade ?? null;
  const score = s.score ?? grade.data?.score ?? null;

  return (
    <div className="@container flex h-full flex-col">
      <PageHeader title={s.title} crumbs={<Link to="/interviews" className="text-xs text-muted-foreground hover:text-foreground">Mock interviews /</Link>}
        actions={<div className="flex items-center gap-3"><AIStatus />{active && <Button size="sm" disabled={grade.isPending || busy || msgs.length < 3} onClick={() => grade.mutate(answer)}>{grade.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <CheckCircle2 className="size-3.5" />} Finish & grade</Button>}</div>} />
      <div className="grid min-h-0 flex-1 @3xl:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]">
        <div className="flex min-h-0 flex-col border-r border-border">
          <div className="min-h-0 flex-1 overflow-y-auto p-4">
            <div className="mx-auto flex max-w-2xl flex-col gap-4">
              {msgs.map((m, i) => (
                <div key={i} className={cn("flex gap-3", m.role === "candidate" && "flex-row-reverse")}>
                  <span className={cn("grid size-7 shrink-0 place-items-center rounded-full", m.role === "interviewer" ? "bg-nexus-accent/20" : "bg-muted")}>
                    {m.role === "interviewer" ? <Bot className="size-4" /> : <User className="size-4" />}
                  </span>
                  <div className={cn("max-w-[85%] rounded-xl px-3 py-2 text-sm", m.role === "interviewer" ? "bg-muted/60" : "bg-nexus-accent/10")}>
                    {m.text ? <Markdown>{m.text}</Markdown> : <span className="live-thinking text-muted-foreground"><span>●</span><span>●</span><span>●</span></span>}
                  </div>
                </div>
              ))}
              {err && <p className="rounded-md border border-destructive/40 bg-destructive/10 p-2 text-sm text-destructive">{err}</p>}
              {grade.error && <p className="rounded-md border border-destructive/40 bg-destructive/10 p-2 text-sm text-destructive">{grade.error.message}</p>}
              {grade.isPending && <p className="text-center text-sm text-muted-foreground"><Loader2 className="mr-1 inline size-4 animate-spin" /> Grading against the rubric…</p>}
              <div ref={bottom} />
            </div>
          </div>
          {active && (
            <div className="border-t border-border p-3">
              <div className="mx-auto flex max-w-2xl gap-2">
                <textarea value={input} onChange={(e) => setInput(e.target.value)} rows={3} placeholder="Ask a clarifying question or explain your design… (⌘↵ to send)"
                          onKeyDown={(e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) void send(); }}
                          className="min-w-0 flex-1 resize-y rounded-md border border-input bg-transparent p-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring/30" />
                <Button onClick={() => void send()} disabled={busy || !input.trim()} aria-label="Send">{busy ? <Loader2 className="size-4 animate-spin" /> : <Send className="size-4" />}</Button>
              </div>
            </div>
          )}
        </div>

        <div className="min-h-0 overflow-y-auto">
          {g ? (
            <div className="flex flex-col gap-4 p-4">
              <div className="flex items-end gap-4 rounded-xl border border-border p-4">
                <div><p className="text-3xl font-semibold tabular-nums">{score != null ? Number(score).toFixed(1) : "–"}<span className="text-base text-muted-foreground">/4</span></p><p className="text-xs text-muted-foreground">weighted score</p></div>
                <div><p className="text-lg font-semibold">{g.level}</p><p className="text-xs text-muted-foreground">level verdict</p></div>
                <div><p className={cn("text-lg font-semibold", g.hire_signal.includes("yes") ? "text-ok" : "text-bad")}>{SIGNAL[g.hire_signal] ?? g.hire_signal}</p><p className="text-xs text-muted-foreground">hire signal</p></div>
              </div>
              <Markdown>{g.summary}</Markdown>
              <div className="flex flex-col gap-2">
                {g.dimensions.map((d) => {
                  const title = s.prompt.rubric.find((r) => r.id === d.id)?.title ?? d.id;
                  return (
                    <details key={d.id} className="rounded-lg border border-border p-3">
                      <summary className="flex cursor-pointer items-center gap-2 text-sm">
                        <span className="flex-1 font-medium">{title}</span>
                        <span className="flex gap-0.5">{[1, 2, 3, 4].map((k) => <span key={k} className={cn("h-2 w-4 rounded-sm", k <= d.score ? (d.score <= 2 ? "bg-bad" : d.score === 3 ? "bg-medium" : "bg-ok") : "bg-muted")} />)}</span>
                      </summary>
                      {d.evidence.length > 0 && <ul className="mt-2 flex flex-col gap-1 text-xs italic text-muted-foreground">{d.evidence.map((e, i) => <li key={i}>“{e}”</li>)}</ul>}
                      {d.missing.length > 0 && <><p className="mt-2 text-xs font-semibold">Missing</p><ul className="list-disc pl-5 text-xs">{d.missing.map((m, i) => <li key={i}>{m}</li>)}</ul></>}
                    </details>
                  );
                })}
              </div>
              {g.strengths.length > 0 && <div><SectionTitle>Strengths</SectionTitle><ul className="list-disc pl-5 text-sm">{g.strengths.map((x, i) => <li key={i}>{x}</li>)}</ul></div>}
              {g.improvements.length > 0 && <div><SectionTitle>Practise next</SectionTitle><ol className="list-decimal pl-5 text-sm">{g.improvements.map((x, i) => <li key={i}>{x}</li>)}</ol></div>}
              <details className="rounded-lg border border-border p-3"><summary className="cursor-pointer text-sm font-medium"><Sparkles className="mr-1 inline size-4" /> Model answer</summary><div className="mt-2"><Markdown>{g.model_answer}</Markdown></div></details>
              {s.model && <p className="text-[10px] text-muted-foreground">Graded by {s.provider} · {s.model}</p>}
            </div>
          ) : (
            <div className="flex h-full flex-col">
              <div className="flex gap-1 border-b border-border px-3 py-2">
                {(["notes", "rubric"] as const).map((t) => <button key={t} type="button" onClick={() => setTab(t)} className={cn("rounded px-2 py-1 text-xs capitalize", tab === t ? "bg-muted font-medium" : "text-muted-foreground")}>{t === "notes" ? "Design notes" : "What's assessed"}</button>)}
              </div>
              {tab === "notes" ? (
                <textarea value={answer} onChange={(e) => setAnswer(e.target.value)} disabled={!active}
                          placeholder={"Write your design as you go — the grader reads it.\n\n## Requirements\n- …\n\n## Estimates\n- …\n\n## API\n…\n\n## Data model\n…\n\n## High-level design\nclient → LB → …\n\n## Deep dives & trade-offs\n…"}
                          className="min-h-0 flex-1 resize-none bg-transparent p-4 font-mono text-[13px] leading-relaxed outline-none" />
              ) : (
                <div className="p-4 text-sm">
                  <p className="mb-2 text-muted-foreground">You'll be scored 1–4 on each dimension:</p>
                  <ul className="list-disc pl-5">{s.prompt.rubric.map((r) => <li key={r.id}>{r.title}</li>)}</ul>
                  <p className="mt-3"><LevelBadge level="staff" /> <span className="text-xs text-muted-foreground">Staff+ signals: quantify, name failure modes, discuss cost and operability, and how the design evolves.</span></p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
