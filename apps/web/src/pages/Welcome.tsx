import { ArrowLeft, ArrowRight, Check, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useCreatePlan, usePlanPreview, usePlanTemplates, useProfile, useSaveProfile, useTracks, type PlanSettings } from "@/api/client";
import { Page } from "@/components/layout/Layout";
import { spread, studyDays, StudyDaysPicker, type Mins } from "@/components/plan/StudyDays";
import { Trimmed } from "@/components/plan/Trimmed";
import { Button } from "@/components/ui/button";
import { templateFor } from "@/lib/onboarding";
import { addDays, cn, isoDay, parseDay } from "@/lib/utils";

const LEVELS: [string, string, string][] = [
  ["L3", "Junior", "Coding first, system design basics"], ["L4", "Mid-level", "Solid coding, first full designs"],
  ["L5", "Senior", "Own a design end to end"], ["L6", "Staff", "Ambiguous, large-scope designs"],
  ["L7", "Senior Staff / Principal", "Org-level judgment and depth"],
];
const TRACKS: [string, string][] = [["system-design", "System design"], ["ai-system-design", "AI system design"], ["machine-learning", "Machine learning"], ["low-level-design", "Low-level design"], ["coding", "Coding (DSA + problems)"], ["python", "Python"], ["java", "Java"], ["git", "Git"], ["claude", "Claude"], ["plugins", "Plugins"], ["neovim", "Neovim"], ["behavioral", "Behavioural interviews"], ["sql", "SQL & databases"], ["cloud-native", "Cloud & Kubernetes"], ["computer-systems", "Networks & OS"], ["go", "Go"], ["frontend", "Frontend"]];
const STEPS = ["Level", "Interview date", "Your week", "Focus", "Your plan"];

const weeksUntil = (start: string, end: string) => Math.max(2, Math.min(104, Math.round((parseDay(end).getTime() - parseDay(start).getTime()) / 6048e5)));

export function WelcomePage() {
  const navigate = useNavigate();
  const profile = useProfile();
  const save = useSaveProfile();
  const tracks = useTracks();
  const templates = usePlanTemplates();
  const preview = usePlanPreview();
  const create = useCreatePlan();
  const today = isoDay(new Date());
  const [step, setStep] = useState(0);
  const [level, setLevel] = useState("L6");
  const [target, setTarget] = useState(isoDay(addDays(new Date(), 26 * 7)));
  const [mins, setMins] = useState<Mins>(spread(5, 90));
  const [trackSel, setTrackSel] = useState(TRACKS.map(([k]) => k).filter((k) => k !== "python" && k !== "java" && k !== "git" && k !== "claude" && k !== "plugins" && k !== "neovim" && k !== "behavioral" && k !== "sql" && k !== "cloud-native" && k !== "computer-systems" && k !== "go" && k !== "frontend"));
  const [labs, setLabs] = useState(false);
  const [strong, setStrong] = useState<string[]>([]);

  useEffect(() => {  // re-running the setup starts from the previous answers
    const p = profile.data?.profile;
    if (!p) return;
    setLevel(p.level);
    if (p.target_date && p.target_date > today) setTarget(p.target_date);
    if (p.days.length) setMins(Object.fromEntries(["mon", "tue", "wed", "thu", "fri", "sat", "sun"].map((d) => [d, p.days.includes(d) ? p.minutes : 0])));
    if (p.tracks.length) setTrackSel(p.tracks);
    setStrong(p.strong);
  }, [profile.data]); // eslint-disable-line react-hooks/exhaustive-deps

  const weeks = weeksUntil(today, target);
  const tid = templateFor(weeks, templates.data?.map((t) => t.id) ?? []);
  const days = studyDays(mins);
  const settings: PlanSettings = { start: today, weeks, minutes: mins, tracks: trackSel, skip_modules: [], skim_modules: strong, reviews: true, fit: true, labs };
  const key = JSON.stringify([tid, settings]);
  useEffect(() => {
    if (step === 4 && tid) preview.mutate({ template_id: tid, settings });
  }, [step, key]); // eslint-disable-line react-hooks/exhaustive-deps

  const answers = () => ({
    level, target_date: target, days, tracks: trackSel, strong,
    minutes: Math.max(15, Math.min(600, Math.round(days.reduce((a, d) => a + mins[d]!, 0) / (days.length || 1)))),
  });
  const finish = (withPlan: boolean) => save.mutate(answers(), {
    onSuccess: () => {
      if (withPlan && tid) create.mutate({ template_id: tid, settings }, { onSuccess: () => navigate("/calendar") });
      else navigate("/");
    },
  });
  const ready = step !== 2 || days.length > 0;
  const card = (on: boolean) => cn("rounded-xl border p-3 text-left", on ? "border-foreground bg-muted/40" : "border-border hover:border-foreground/40");

  return (
    <Page title="Welcome to Nexus" actions={<Button size="sm" variant="ghost" onClick={() => finish(false)}>Skip for now</Button>}>
      <div className="mx-auto flex max-w-2xl flex-col gap-5">
        <ol className="flex flex-wrap gap-1.5 text-xs">
          {STEPS.map((s, i) => <li key={s} className={cn("rounded-full border px-2.5 py-1", i === step ? "border-foreground" : "border-border text-muted-foreground")}>{i + 1}. {s}</li>)}
        </ol>

        {step === 0 && (
          <section className="flex flex-col gap-2">
            <h2 className="font-semibold">What level are you interviewing for?</h2>
            {LEVELS.map(([id, name, note]) => (
              <button key={id} type="button" aria-pressed={level === id} onClick={() => setLevel(id)} className={card(level === id)}>
                <span className="text-sm font-medium">{id} · {name}</span><span className="block text-xs text-muted-foreground">{note}</span>
              </button>
            ))}
          </section>
        )}

        {step === 1 && (
          <section className="flex flex-col gap-3">
            <h2 className="font-semibold">When do you want to be ready?</h2>
            <input type="date" value={target} min={isoDay(addDays(new Date(), 14))} onChange={(e) => e.target.value && setTarget(e.target.value)}
                   className="w-48 rounded-md border border-border bg-background px-2 py-1.5 text-sm" aria-label="Interview date" />
            <div className="flex flex-wrap gap-1.5">
              {[4, 8, 12, 26].map((w) => <button key={w} type="button" onClick={() => setTarget(isoDay(addDays(new Date(), w * 7)))} className="rounded-full border border-border px-2.5 py-1 text-xs hover:border-foreground/40">{w === 26 ? "6 months" : `${w} weeks`}</button>)}
            </div>
            <p className="text-sm text-muted-foreground">{weeks} weeks from today. No date yet? Pick your best guess; you can re-plan any time.</p>
          </section>
        )}

        {step === 2 && (
          <section className="flex flex-col gap-3">
            <h2 className="font-semibold">What does a realistic week look like?</h2>
            <StudyDaysPicker value={mins} onChange={setMins} />
          </section>
        )}

        {step === 3 && (
          <section className="flex flex-col gap-3">
            <h2 className="font-semibold">What should the plan cover?</h2>
            <div className="flex flex-wrap gap-3">
              {TRACKS.map(([k, label]) => (
                <label key={k} className="flex items-center gap-1.5 text-sm">
                  <input type="checkbox" checked={trackSel.includes(k)} onChange={() => setTrackSel((s) => s.includes(k) ? s.filter((x) => x !== k) : [...s, k])} /> {label}
                </label>
              ))}
            </div>
            <label className="flex items-center gap-1.5 text-sm">
              <input type="checkbox" checked={labs} onChange={(e) => setLabs(e.target.checked)} /> Schedule hands-on labs after their lessons
            </label>
            <p className="text-xs text-muted-foreground">Tap anything you already know well. It gets half the time.</p>
            <div className="flex max-h-80 flex-wrap gap-1.5 overflow-y-auto">
              {tracks.data?.filter((t) => trackSel.includes(t.id) || (t.id === "dsa" && trackSel.includes("coding"))).flatMap((t) => t.modules.map((m) => (
                <button key={m.id} type="button" aria-pressed={strong.includes(m.id)} onClick={() => setStrong((s) => s.includes(m.id) ? s.filter((x) => x !== m.id) : [...s, m.id])}
                        className={cn("flex items-center gap-1 rounded-full border px-2.5 py-1 text-xs", strong.includes(m.id) ? "border-foreground bg-foreground text-background" : "border-border")}>
                  {strong.includes(m.id) && <Check className="size-3" />}{m.title}
                </button>
              )))}
            </div>
          </section>
        )}

        {step === 4 && (
          <section className="flex flex-col gap-3">
            <h2 className="font-semibold">Your plan</h2>
            {!preview.data ? <Loader2 className="size-5 animate-spin text-muted-foreground" /> : (
              <div className="rounded-xl border border-border p-4">
                <p className="mb-2 text-sm">{templates.data?.find((t) => t.id === tid)?.title} · {weeks} weeks · {days.length} days a week</p>
                <p className="mb-3 text-xs text-muted-foreground">{Math.round(preview.data.summary.planned_minutes / 60)} hours planned of {Math.round(preview.data.summary.budget_minutes / 60)} available, ending {preview.data.end}.</p>
                <Trimmed summary={preview.data.summary} tracks={tracks.data} />
              </div>
            )}
          </section>
        )}

        {(save.error || create.error) && <p className="text-sm text-destructive">{(save.error ?? create.error)!.message}</p>}
        <div className="flex gap-2">
          {step > 0 && <Button variant="outline" onClick={() => setStep(step - 1)}><ArrowLeft className="size-4" /> Back</Button>}
          {step < 4 ? (
            <Button className="ml-auto" disabled={!ready || (step === 3 && !trackSel.length)} onClick={() => setStep(step + 1)}>Next <ArrowRight className="size-4" /></Button>
          ) : (
            <Button className="ml-auto" disabled={!tid || save.isPending || create.isPending} onClick={() => finish(true)}>
              {(save.isPending || create.isPending) && <Loader2 className="size-4 animate-spin" />} Create my plan
            </Button>
          )}
        </div>
      </div>
    </Page>
  );
}
