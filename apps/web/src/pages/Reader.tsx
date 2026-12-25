/** A reading lesson: one column of prose and interactive blocks, references, then on to the next one. */
import { ArrowLeft, ArrowRight, Bookmark, BookmarkCheck, BookOpen, CheckCircle2, Clock, Code2, FileText, GraduationCap, Library, NotebookPen, Video, type LucideIcon } from "lucide-react";
import { useEffect, useMemo, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";

import { type Block, type Lesson, type Reference, useBookmark, useSaveProgress } from "@/api/client";
import { BlockView } from "@/components/article/Blocks";
import { GoDeeper } from "@/components/article/Deeper";
import { Prose, slug } from "@/components/article/Prose";
import { LevelBadge } from "@/components/common/Badges";
import { Notes, QACard } from "@/components/lesson/Extras";
import { Practice } from "@/components/lesson/Practice";
import { Button } from "@/components/ui/button";

const KIND: Record<Reference["kind"], { icon: LucideIcon; label: string; unit: string }> = {
  docs: { icon: Library, label: "Docs", unit: "min read" }, article: { icon: FileText, label: "Article", unit: "min read" },
  video: { icon: Video, label: "Video", unit: "min" }, paper: { icon: BookOpen, label: "Paper", unit: "min read" },
  course: { icon: GraduationCap, label: "Course", unit: "min" }, code: { icon: Code2, label: "Code", unit: "min" },
};

/** Section headings of the lesson, for the contents list. Lines inside code blocks don't count. */
export function sectionsOf(blocks: Block[]): string[] {
  return blocks.flatMap((b) => b.type === "prose"
    ? b.text.replace(/```[\s\S]*?```/g, "").split("\n").filter((l) => l.startsWith("## ")).map((l) => l.slice(3).trim())
    : []);
}

function References({ items }: { items: Reference[] }) {
  return (
    <ul className="flex flex-col divide-y divide-border rounded-2xl border border-border">
      {items.map((r) => {
        const k = KIND[r.kind];
        return (
          <li key={r.url}>
            <a href={r.url} target="_blank" rel="noreferrer" className="group flex gap-4 px-5 py-4 hover:bg-muted/50">
              <k.icon className="mt-0.5 size-5 shrink-0 text-nexus-ink" />
              <span className="min-w-0">
                <span className="block font-medium group-hover:underline">{r.title}</span>
                <span className="block text-xs text-muted-foreground">{k.label} · {r.source}{r.minutes ? ` · ${r.minutes} ${k.unit}` : ""}</span>
                <span className="mt-1 block text-sm text-muted-foreground">{r.why}</span>
              </span>
            </a>
          </li>
        );
      })}
    </ul>
  );
}

export function Reader({ lesson: l }: { lesson: Lesson }) {
  const navigate = useNavigate();
  const save = useSaveProgress(l.id);
  const bookmark = useBookmark(l.id);
  const opened = useRef(false);
  const done = l.progress?.status === "completed";
  const sections = useMemo(() => sectionsOf(l.body.article), [l]);

  useEffect(() => {
    document.title = `${l.title} · Nexus`;
    if (opened.current) return;
    opened.current = true;
    document.getElementById("main-content")?.scrollTo({ top: 0 });
    if (!l.progress) save.mutate({ step: 0 });
  }, [l, save]);

  const finish = () => {
    if (!done) save.mutate({ status: "completed" });
    navigate(l.next ? `/learn/${l.next.id}` : `/learn/${l.track_id}`);
  };

  return (
    <article className="mx-auto w-full max-w-[760px] px-5 pt-8 pb-16 md:px-8 md:pt-12">
      <p className="text-sm text-muted-foreground">
        <Link to={`/learn/${l.track_id}#${l.module_id.split("/")[1]}`} className="hover:text-foreground hover:underline">{l.module_num} · {l.module_title}</Link>
      </p>
      <div className="mt-2 flex items-start gap-3">
        <h1 className="min-w-0 flex-1 text-3xl leading-tight font-semibold tracking-tight md:text-[2.5rem]">{l.title}</h1>
        <Button size="icon-sm" variant="ghost" className="mt-1.5" onClick={() => bookmark.mutate(!l.bookmarked)} aria-label={l.bookmarked ? "Remove bookmark" : "Bookmark this lesson"}>
          {l.bookmarked ? <BookmarkCheck className="size-5 text-nexus-ink" /> : <Bookmark className="size-5" />}
        </Button>
      </div>
      <p className="mt-3 text-lg leading-relaxed text-muted-foreground">{l.summary}</p>
      <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-muted-foreground">
        <LevelBadge level={l.level} />
        <span className="flex items-center gap-1.5"><Clock className="size-4" /> {l.minutes} min</span>
        <span>Lesson {l.position} of {l.of}</span>
        {done && <span className="flex items-center gap-1.5 text-ok"><CheckCircle2 className="size-4" /> Completed</span>}
      </div>

      <div className="mt-8 grid gap-6 rounded-2xl border border-border bg-muted/30 p-6 sm:grid-cols-2">
        <nav aria-label="In this lesson">
          <p className="mb-2 text-sm font-semibold">We’ll cover the following</p>
          <ul className="flex flex-col gap-1.5 text-sm">{sections.map((s) => <li key={s}><a href={`#${slug(s)}`} className="text-nexus-ink hover:underline">{s.replace(/`/g, "")}</a></li>)}</ul>
        </nav>
        <div>
          <p className="mb-2 text-sm font-semibold">Afterwards you can</p>
          <ul className="flex flex-col gap-1.5 text-sm">
            {l.body.goals.map((g) => <li key={g.text} className="flex gap-2"><CheckCircle2 className="mt-0.5 size-4 shrink-0 text-muted-foreground" />{g.text}</li>)}
          </ul>
        </div>
      </div>

      <div className="mt-8">{l.body.article.map((b, i) => <BlockView key={i} b={b} />)}</div>

      <section className="mt-12 rounded-2xl bg-muted/50 p-6" aria-labelledby="key-points">
        <h2 id="key-points" className="mb-3 text-lg font-semibold">Key points</h2>
        <ul className="flex flex-col gap-2.5">{l.body.key_points.map((k) => <li key={k} className="flex gap-3"><CheckCircle2 className="mt-1 size-4 shrink-0 text-nexus-ink" /><Prose small className="[&_p]:my-0">{k}</Prose></li>)}</ul>
      </section>

      {l.body.practice.length > 0 && (
        <Practice slugs={l.body.practice} className="mt-12" title={<>
          <h2 className="mb-1 text-2xl font-semibold tracking-tight">Practise it</h2>
          <p className="mb-4 text-sm text-muted-foreground">Problems that use this idea. Write the solution yourself, here or in your own editor.</p>
        </>} />
      )}

      <GoDeeper items={l.body.deeper ?? []} />

      <section className="mt-12" aria-labelledby="sources">
        <h2 id="sources" className="mb-1 text-2xl font-semibold tracking-tight">Sources and further reading</h2>
        <p className="mb-4 text-sm text-muted-foreground">The sources behind this lesson, and the best things to read or watch next.</p>
        <References items={l.body.references} />
      </section>

      <section className="mt-12 flex flex-col gap-3" aria-labelledby="interview-questions">
        <h2 id="interview-questions" className="text-2xl font-semibold tracking-tight">Explain it yourself</h2>
        <p className="mb-1 text-sm text-muted-foreground">Questions an interviewer or a colleague might ask. Answer in your own words, then compare.</p>
        {l.body.interview.map((qa, i) => <QACard key={qa.q} qa={qa} index={i} lessonId={l.id} />)}
      </section>

      <details className="mt-10 rounded-2xl border border-border p-5" open={l.notes.length > 0}>
        <summary className="flex cursor-pointer items-center gap-2 text-sm font-semibold"><NotebookPen className="size-4" /> Your notes{l.notes.length ? ` (${l.notes.length})` : ""}</summary>
        <div className="mt-4"><Notes lesson={l} /></div>
      </details>

      <footer className="mt-12 flex flex-wrap items-center gap-3 border-t border-border pt-6">
        {l.prev && <Button variant="outline" onClick={() => navigate(`/learn/${l.prev!.id}`)}><ArrowLeft className="size-4" /> Back</Button>}
        {done && <Button variant="ghost" onClick={() => save.mutate({ status: "started" })}>Mark as not done</Button>}
        <span className="ml-auto text-right">
          <Button onClick={finish} disabled={save.isPending}>{done ? "Next lesson" : l.next ? "Complete and continue" : "Complete the course"} <ArrowRight className="size-4" /></Button>
          {l.next && <span className="mt-1.5 block text-xs text-muted-foreground">Next: {l.next.title}</span>}
        </span>
      </footer>
    </article>
  );
}
