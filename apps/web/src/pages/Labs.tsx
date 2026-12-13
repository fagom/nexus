import { CheckCircle2, Circle, CircleDot } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { useLab, useLabs, useTracks } from "@/api/client";
import { Lab } from "@/components/lab/Lab";
import { ErrorBox, Loading, Page, SectionTitle } from "@/components/layout/Layout";

/** Every lab, grouped by module. */
export function LabsPage() {
  const labs = useLabs();
  const tracks = useTracks();
  if (labs.isLoading || tracks.isLoading) return <Loading />;
  if (!labs.data || !tracks.data) return <ErrorBox error={labs.error ?? tracks.error ?? "No labs"} />;
  const passed = labs.data.reduce((s, l) => s + l.passed, 0);
  const tasks = labs.data.reduce((s, l) => s + l.tasks, 0);
  return (
    <Page title="Hands-on labs">
      <p className="mb-1 max-w-2xl text-sm text-muted-foreground">
        Runnable practicals: edit the code, run it in a sandbox, and have each task checked. Models are simulated unless you choose a real run.
      </p>
      <p className="mb-6 font-mono text-xs text-muted-foreground">{passed} of {tasks} tasks passed</p>
      <div className="flex flex-col gap-6">
        {tracks.data.map((t) => t.modules.map((m) => {
          const mine = labs.data.filter((l) => l.module_id === m.id);
          if (!mine.length) return null;
          return (
            <section key={m.id}>
              <SectionTitle>{t.title} · {m.title}</SectionTitle>
              <div className="grid gap-2 md:grid-cols-2">
                {mine.map((l) => (
                  <Link key={l.id} to={`/labs/${l.id}`} className="flex items-center gap-3 rounded-lg border border-border px-3 py-2 text-sm hover:bg-muted">
                    {l.passed >= l.tasks ? <CheckCircle2 className="size-4 shrink-0 text-ok" />
                      : l.passed > 0 ? <CircleDot className="size-4 shrink-0 text-medium" /> : <Circle className="size-4 shrink-0 text-muted-foreground/40" />}
                    <span className="min-w-0 flex-1 truncate">{l.title}</span>
                    <span className="font-mono text-[11px] text-muted-foreground">{l.passed}/{l.tasks} · {l.minutes}m</span>
                  </Link>
                ))}
              </div>
            </section>
          );
        }))}
      </div>
    </Page>
  );
}

export function LabPage() {
  const id = useParams()["*"] ?? "";
  const lab = useLab(id);
  return (
    <Page title={lab.data?.title ?? "Lab"}>
      <div className="mx-auto flex max-w-5xl flex-col gap-4">
        <p className="flex gap-3 text-xs text-muted-foreground">
          <Link to="/labs" className="underline">All labs</Link>
          {lab.data?.lesson_id && <Link to={`/learn/${lab.data.lesson_id}`} className="underline">Read the lesson</Link>}
        </p>
        <Lab id={id} />
      </div>
    </Page>
  );
}
