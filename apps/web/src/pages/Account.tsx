import { Loader2 } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Link } from "react-router-dom";

import { useAuthStatus, useChangePassword, useReset } from "@/api/client";
import { SectionTitle } from "@/components/layout/Layout";
import { Button } from "@/components/ui/button";
import { clearDrafts } from "@/lib/onboarding";

const input = "rounded-md border border-border bg-background px-2 py-1.5 text-sm";

const SCOPES: [string, string, string][] = [
  ["progress", "Lesson progress", "Completed lessons, steps and confidence"],
  ["submissions", "Coding work", "Submissions, run history and code drafts"],
  ["interviews", "Mock interviews", "Transcripts and grades"],
  ["plan", "Study plan", "All plans and their calendar items"],
  ["library", "Notes, board, snippets, bookmarks", "Things you made or saved yourself"],
];

function Password() {
  const change = useChangePassword();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    change.mutate({ current, new: next }, { onSuccess: () => { setCurrent(""); setNext(""); } });
  };
  return (
    <form onSubmit={submit} className="flex flex-wrap items-center gap-2">
      <input type="password" required value={current} onChange={(e) => setCurrent(e.target.value)} placeholder="Current password" autoComplete="current-password" className={input} />
      <input type="password" required minLength={8} value={next} onChange={(e) => setNext(e.target.value)} placeholder="New password" autoComplete="new-password" className={input} />
      <Button size="sm" type="submit" disabled={change.isPending}>Change password</Button>
      {change.isSuccess && <span className="text-xs text-ok">Changed. Other sessions are signed out.</span>}
      {change.error && <span className="text-xs text-destructive">{change.error.message}</span>}
      <p className="w-full text-xs text-muted-foreground">8+ characters with upper and lower case, a number and a symbol. Forgotten it? Run <code className="font-mono">./nexus reset-password</code>.</p>
    </form>
  );
}

export function AccountSections() {
  const auth = useAuthStatus();
  const reset = useReset();
  const [scopes, setScopes] = useState<string[]>([]);
  const [confirm, setConfirm] = useState("");
  const run = () => reset.mutate({ scopes, confirm }, {
    onSuccess: () => {
      if (scopes.includes("submissions")) clearDrafts();
      setScopes([]);
      setConfirm("");
    },
  });
  return (
    <>
      {auth.data?.enabled && (
        <section className="rounded-xl border border-border p-4">
          <SectionTitle>Account</SectionTitle>
          <p className="mb-3 text-sm text-muted-foreground">Signed in as {auth.data.user?.username} ({auth.data.user?.email}).</p>
          <Password />
        </section>
      )}
      <section className="rounded-xl border border-border p-4">
        <SectionTitle>Setup</SectionTitle>
        <p className="mb-2 text-sm text-muted-foreground">Change your target level, date and study days.</p>
        <Link to="/welcome"><Button size="sm" variant="outline">Run setup again</Button></Link>
      </section>
      <section className="rounded-xl border border-destructive/40 p-4">
        <SectionTitle>Reset progress</SectionTitle>
        <p className="mb-3 text-sm text-muted-foreground">Permanently deletes what you tick. Your account and the lessons stay. This cannot be undone.</p>
        <div className="mb-3 flex flex-col gap-1.5">
          {SCOPES.map(([id, label, note]) => (
            <label key={id} className="flex items-start gap-2 text-sm">
              <input type="checkbox" className="mt-1" checked={scopes.includes(id)} onChange={() => setScopes((s) => s.includes(id) ? s.filter((x) => x !== id) : [...s, id])} />
              <span>{label} <span className="text-xs text-muted-foreground">— {note}</span></span>
            </label>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input value={confirm} onChange={(e) => setConfirm(e.target.value)} placeholder="Type RESET" aria-label="Type RESET to confirm" className={input} />
          <Button size="sm" variant="destructive" disabled={!scopes.length || confirm !== "RESET" || reset.isPending} onClick={run}>
            {reset.isPending && <Loader2 className="size-4 animate-spin" />} Reset selected
          </Button>
          {reset.isSuccess && <span className="text-xs text-ok">Done.</span>}
          {reset.error && <span className="text-xs text-destructive">{reset.error.message}</span>}
        </div>
      </section>
    </>
  );
}
