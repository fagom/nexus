import { cn, minutes } from "@/lib/utils";

export const DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"] as const;
/** Which days to use for a given count: weekends first, then spread across the week. */
const PICK_ORDER = ["sat", "sun", "tue", "thu", "mon", "wed", "fri"] as const;

export type Mins = Record<string, number>;

export function studyDays(m: Mins): string[] {
  return DAYS.filter((d) => (m[d] ?? 0) > 0);
}

/** `count` study days at `per` minutes each; the rest are rest days. */
export function spread(count: number, per: number): Mins {
  const chosen = new Set<string>(PICK_ORDER.slice(0, count));
  return Object.fromEntries(DAYS.map((d) => [d, chosen.has(d) ? per : 0]));
}

export function StudyDaysPicker({ value, onChange }: { value: Mins; onChange: (m: Mins) => void }) {
  const chosen = studyDays(value);
  const total = chosen.reduce((a, d) => a + (value[d] ?? 0), 0);
  const per = chosen.length ? Math.round(total / chosen.length / 15) * 15 : 90;
  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-col gap-1.5">
        <span className="text-xs text-muted-foreground">How many days a week can you prepare?</span>
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Days per week">
          {[1, 2, 3, 4, 5, 6, 7].map((n) => (
            <button key={n} type="button" aria-pressed={chosen.length === n} onClick={() => onChange(spread(n, per))}
                    className={cn("size-9 rounded-md border text-sm", chosen.length === n ? "border-foreground bg-foreground text-background" : "border-border hover:border-foreground/40")}>{n}</button>
          ))}
        </div>
      </div>
      <label className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        Time on each study day
        <select value={per} onChange={(e) => onChange(Object.fromEntries(DAYS.map((d) => [d, (value[d] ?? 0) > 0 ? Number(e.target.value) : 0])))}
                className="rounded-md border border-border bg-background px-2 py-1 text-sm text-foreground">
          {[30, 45, 60, 90, 120, 150, 180, 240, 300].includes(per) ? null : <option value={per}>{minutes(per)}</option>}
          {[30, 45, 60, 90, 120, 150, 180, 240, 300].map((v) => <option key={v} value={v}>{minutes(v)}</option>)}
        </select>
      </label>
      <div className="grid grid-cols-7 gap-1.5">
        {DAYS.map((d) => (
          <label key={d} className="flex flex-col items-center gap-1 text-[11px] text-muted-foreground uppercase">
            {d}
            <input type="number" min={0} max={600} step={15} value={value[d] ?? 0} aria-label={`Minutes on ${d}`}
                   onChange={(e) => onChange({ ...value, [d]: Number(e.target.value) || 0 })}
                   className={cn("w-full rounded-md border bg-background px-1 py-1 text-center font-mono text-sm text-foreground", (value[d] ?? 0) > 0 ? "border-foreground/50" : "border-border opacity-60")} />
          </label>
        ))}
      </div>
      <p className="text-xs text-muted-foreground">{chosen.length} days · {minutes(total)} a week. Edit any day; 0 means a rest day.</p>
    </div>
  );
}
