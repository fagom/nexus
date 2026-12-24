/** The parts every kind of lesson has: interview questions with AI feedback, and notes. */
import { Loader2, Sparkles } from "lucide-react";
import { useState } from "react";

import { type Lesson as LessonT, type QA, useCheckAnswer, useNoteMutations } from "@/api/client";
import { LevelBadge } from "@/components/common/Badges";
import { Markdown } from "@/components/common/Markdown";
import { Button } from "@/components/ui/button";
import { cn, timeAgo } from "@/lib/utils";

export function QACard({ qa, index, lessonId }: { qa: QA; index: number; lessonId: string }) {
  const [show, setShow] = useState(false);
  const [mine, setMine] = useState("");
  const check = useCheckAnswer();
  const r = check.data;
  return (
    <div className="rounded-lg border border-border p-4">
      <div className="mb-2 flex items-start gap-2">
        <div className="flex-1 font-medium"><Markdown>{qa.q}</Markdown></div>
        <LevelBadge level={qa.level} />
      </div>
      <textarea value={mine} onChange={(e) => setMine(e.target.value)} rows={4} placeholder="Answer as you would out loud in the interview…"
                className="w-full resize-y rounded-md border border-input bg-transparent p-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring/30" />
      <div className="mt-2 flex flex-wrap gap-2">
        <Button size="sm" onClick={() => check.mutate({ lesson_id: lessonId, index, answer: mine })} disabled={mine.trim().length < 3 || check.isPending}>
          {check.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <Sparkles className="size-3.5" />} Check my answer with AI
        </Button>
        <Button size="sm" variant="outline" onClick={() => setShow((s) => !s)}>{show ? "Hide" : "Show"} reference answer</Button>
      </div>
      {check.error && <p className="mt-2 text-sm text-destructive">{check.error.message}</p>}
      {r && (
        <div className="mt-3 rounded-md border border-border bg-muted/30 p-3 text-sm">
          <p className="mb-1 font-medium">
            <span className={cn(r.verdict === "correct" ? "text-ok" : r.verdict === "incorrect" ? "text-bad" : "text-medium")}>{r.verdict.replace("_", " ")}</span>
            <span className="ml-2 font-mono text-xs text-muted-foreground">{r.score}/4</span>
          </p>
          <Markdown>{r.feedback}</Markdown>
          {r.missing.length > 0 && <ul className="mt-2 list-disc pl-5 text-xs text-muted-foreground">{r.missing.map((m, i) => <li key={i}>{m}</li>)}</ul>}
        </div>
      )}
      {show && <div className="mt-3 border-t border-border pt-3"><Markdown>{qa.a}</Markdown></div>}
    </div>
  );
}

export function Notes({ lesson }: { lesson: LessonT }) {
  const { add, remove } = useNoteMutations();
  const [text, setText] = useState("");
  return (
    <div className="flex flex-col gap-2">
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={3} placeholder="Your notes on this lesson (markdown)…"
                className="w-full resize-y rounded-md border border-input bg-transparent p-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring/30" />
      <div><Button size="sm" variant="outline" disabled={!text.trim() || add.isPending}
                   onClick={() => add.mutate({ body: text, lesson_id: lesson.id }, { onSuccess: () => setText("") })}>Save note</Button></div>
      {lesson.notes.map((n) => (
        <div key={n.id} className="group rounded-md border border-border p-3">
          <Markdown>{n.body}</Markdown>
          <div className="mt-1 flex gap-3 text-[11px] text-muted-foreground">
            <span>{timeAgo(n.updated_at)}</span>
            <button type="button" className="opacity-0 group-hover:opacity-100 hover:text-destructive" onClick={() => remove.mutate(n.id)}>delete</button>
          </div>
        </div>
      ))}
    </div>
  );
}
