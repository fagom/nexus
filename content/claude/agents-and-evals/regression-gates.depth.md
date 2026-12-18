## Gates as risk management

A release gate is a risk control with a false-positive rate and a false-negative rate. Too strict and it blocks good work, teaching people to bypass it; too loose and it ships regressions. Set its parameters from data: measured noise sets tolerance, incident history sets the must-pass list, budget and user expectations set the cost and latency limits. Review its decisions: when a regression slips through, add the case and rule that would have caught it; when the gate blocks a change that was fine, find out whether noise, a bad case or a bad grader was responsible. A gate that is never tuned decays.

## Statistical decision-making

A comparison on a small, paired set is a hypothesis test in disguise. Treat the per-case flips as the data: how many cases improved, how many worsened, and how many stayed the same. A sign test or McNemar's test on the discordant pairs gives a principled answer to whether the difference exceeds chance, and works with small samples. Report effect sizes with intervals rather than a single number. When runs are stochastic, use repeated trials and per-case pass rates, and quantify the run-to-run standard deviation. For multiple tags, remember that checking many segments produces false alarms; separate the few segments that block from the many that inform.

## Cost and latency as first-class metrics

Model changes frequently trade quality, cost and speed. Make the trade explicit: define a utility or a set of constraints (quality at least X, p95 latency at most Y, cost at most Z) and let the gate evaluate them. Track cost per successful task, not per call, since retries and extra turns hide in the per-call number. For agents, track turns, tool calls and tokens per case; these often move before the pass rate does and give early warning of a prompt regression.

## Operating the pipeline

Treat the eval pipeline as production infrastructure. Version cases, graders, harness and baselines together. Keep baselines reproducible and refresh them deliberately after a shipped change. Store full traces for every case so any verdict can be audited. Budget the spend and parallelise runs. Separate fast checks (a smoke subset on every change) from thorough ones (the full set nightly and before release). Maintain a held-out set. Provide a clear, written override process with accountability. Alert when the eval itself changes, because a quietly altered case set invalidates comparisons.

## Drift and external change

Providers update models, tools change, data shifts and user behaviour evolves. Schedule the full eval against production configuration regularly, alert on movement beyond noise, and compare with online metrics. When you adopt a new model, run it as a candidate against the current baseline and keep the evidence. When production incidents occur, add cases first, then fix, so the fix is verified by the new case and protected afterwards.

## Decisions and trade-offs

Strict versus lenient tolerance: fewer escapes versus more blocked changes. One blocking number versus segmented gates: simplicity versus protection of important categories. Repeated runs versus single runs: reliable decisions versus cost. Blocking on judge scores versus informing only: automation versus trust in the judge. Running on every commit versus on release: speed of feedback versus spend.

## How it fails

Gates fail by comparing different case sets, ignoring flakiness, using averages that hide swaps, lacking must-pass rules, omitting cost, miscounting infrastructure errors as failures, drifting baselines, and being bypassed because they were too noisy. Process failures include untracked overrides and an eval set that nobody updates after incidents.

## In production

Teams run a quick eval on every relevant change and a full one nightly, publish a comparison table with regressions and fixes, keep must-pass lists tied to incidents and policies, set tolerances from measured noise, track cost and latency, store traces, and use the same gate to adopt new models and detect provider drift.

## Interview angles

- "How do you gate a prompt change?" Run baseline and candidate on the same cases, compare per case, apply a tolerance from measured noise, a must-pass list and a cost limit, and report regressions and fixes.
- "Why not compare average scores?" Averages hide swaps; a change can fix some cases and break others with the same mean.
- "How do you handle flaky eval cases?" Measure with repeated runs, fix ambiguous cases or graders, separate infrastructure errors, and move truly unstable cases to a non-blocking tag; never retry until green.
- "How do you pick a tolerance?" From the run-to-run variation of the baseline.
- "How would you use this to adopt a new model?" Treat it as the candidate, run the gate, review regressions by tag, and ship only with evidence on quality, cost and latency.
