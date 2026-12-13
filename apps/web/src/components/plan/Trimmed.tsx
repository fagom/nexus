import type { PlanSummary, Track } from "@/api/client";

/** What "fit to my time" gave up, in plain words. */
export function Trimmed({ summary, tracks }: { summary: PlanSummary; tracks?: Track[] }) {
  const t = summary.trimmed;
  if (!t) return summary.fits ? <p className="text-sm text-ok">Everything fits.</p> : <p className="text-sm text-medium">{summary.advice}</p>;
  const names = new Map(tracks?.flatMap((tr) => tr.modules.map((m) => [m.id, m.title] as const)));
  const list = (ids: string[]) => ids.map((id) => names.get(id) ?? id.split("/")[1]!.replace(/-/g, " ")).join(", ");
  return (
    <div className="flex flex-col gap-1 text-xs">
      <p className={summary.fits ? "text-sm text-ok" : "text-sm text-medium"}>
        {summary.fits ? "Trimmed to fit your days:" : "Still too much for your days, even trimmed."}
      </p>
      <ul className="list-disc pl-4 text-muted-foreground">
        {t.labs && t.labs[1] < t.labs[0] && <li>{t.labs[1]} hands-on labs scheduled instead of {t.labs[0]}; the rest stay open any time</li>}
        {t.review_rounds < 3 && <li>{t.review_rounds} review{t.review_rounds === 1 ? "" : "s"} per lesson instead of 3</li>}
        {t.problems[1] < t.problems[0] && <li>{t.problems[1]} coding problems instead of {t.problems[0]}</li>}
        {t.mocks[1] < t.mocks[0] && <li>{t.mocks[1]} mock interviews instead of {t.mocks[0]}</li>}
        {t.skimmed.length > 0 && <li>Skimmed: {list(t.skimmed)}</li>}
        {t.dropped.length > 0 && <li>Left out: {list(t.dropped)}</li>}
      </ul>
      {!summary.fits && t.weeks_needed && <p className="text-medium">About {t.weeks_needed} weeks would be needed at this pace.</p>}
    </div>
  );
}
