## Questions to ask first

What ships most often, prompts, models or tools? Who reads the results, what would make them block a release, and how much labelled data exists today? Which failures have already hurt users?

## Requirements

"Design a platform so 30 teams can tell whether a change to their AI feature is better." Evaluation is where senior candidates separate themselves.

**Functional:** store datasets; run a system version against them; grade with code, models and people; compare versions; gate releases; monitor production.

**Non-functional:** reproducible; fast enough for a pull request; cost-bounded; datasets protected from leaking into training.

## Numbers

500 cases × 3 samples × a judge call each is 3,000 model calls per run. At 20 changes a day that is 60,000 calls: cheap enough if parallel, expensive if every case is long. Tier it: a 50-case smoke set on every commit, the full set nightly and before release.

**Statistics matter.** With 200 cases and a pass rate near 80%, the 95% interval is roughly ±5.5 points. A "2 point improvement" is noise. Compare **paired** results case by case, which is far more sensitive, and report the flips in each direction.

## Data model

```
dataset(id, version, cases[{input, context, expected?, tags}])
run(id, dataset_version, system_version, config, started_at)
result(run_id, case_id, output, trace, scores{grader: value}, latency, cost)
grader(id, version, type)
```

Version everything, including graders. A score is meaningless without knowing which grader produced it.

## Graders, cheapest first

1. **Code:** exact match, schema validity, tests pass, citation exists.
2. **Model judge:** a rubric per criterion; validate it against human labels; swap answer order to detect position bias.
3. **Humans:** a sampled audit and the source of truth for calibrating judges.

## Where cases come from

Production traffic (with consent and redaction), support tickets, incidents, expert-written edge cases, adversarial and safety probes. Every bug becomes a case. Keep a **frozen** set for trend lines and a **living** set that grows.

## Evaluating agents and RAG

Grade the parts: retrieval recall separately from answer faithfulness; for agents, the final state (did the ticket close, do tests pass) and the trajectory (unnecessary or unsafe actions, steps, cost). Run agent evals in sandboxes with fake external systems that reset between cases, or results are not reproducible.

## Online

Offline cannot capture everything. Sample live traffic for judging, watch explicit feedback and behaviour (retries, abandonment, edits to suggestions), and A/B test meaningful changes. Feed failures back into datasets.

## Architecture

Registry (datasets, graders) → run orchestrator → workers calling the system under test and judges, with caching keyed on inputs and versions → results store → comparison UI and a CI gate. Production tracing writes to the same result schema, so a bad trace can be turned into a test case in one click.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Judge drifts after model update | fake changes | pin versions, recalibrate |
| Overfitting to the set | good scores, unhappy users | refresh, hold out |
| Nondeterminism | flaky gates | several samples, thresholds with margin |
| Contamination | inflated scores | restrict access, canary strings |
| Cost growth | evals skipped | tiers, caching |

## Rollout and adoption

The platform fails if teams do not use it. Make the first eval take an hour: import traces, pick a judge template, see a comparison. Block merges only once the signal is trusted; until then report. Track how often production issues were caught beforehand.

## Cost

Judge calls dominate. Use smaller judges where they agree with humans, cache unchanged outputs, and sample production rather than grading everything.

## Interview pacing

Start with what "better" means for this product, then datasets, graders, statistics, gates, online loop. Naming the noise floor early is a strong signal.

## Going deeper: designing a rubric that judges well

Vague criteria ("is it helpful?") give unstable scores. Write one criterion per question, make each answerable yes or no where possible, give a positive and a negative example, and have the judge quote the evidence before deciding. Test the rubric itself: two humans should agree on it before a model is asked to.

## Slicing and reporting

An average hides failures. Tag cases by language, task type, difficulty and customer segment, and report each, with the number of cases so nobody over-reads a slice of five. Show the worst regressions first with side-by-side outputs; people act on examples, not on numbers.

## Keeping it honest

Once a set gates releases, teams optimise for it. Keep a hidden portion reviewed only at release time, rotate in fresh production cases monthly, and compare offline scores with online outcomes each quarter. If they stop agreeing, the eval set is stale.

## When the score and the users disagree

A release passes every evaluation and complaints rise anyway. Treat that as a bug in the evaluation. Collect the complained-about cases, check whether anything like them exists in the test set, and add them. Check whether the grader would have marked the bad answers as bad; if it passes them, fix the rubric before fixing the model. Check that the offline setup matches production: the same system prompt, the same retrieval, the same tool behaviour and sampling settings. Differences there explain a surprising share of disagreements.

## Statistics that stop false alarms

Model outputs vary between runs, and test sets are small. A change from 82% to 85% on 100 cases is well within noise. Report a confidence interval, compare the two versions on the same cases and look at the ones that flipped in each direction, and run several samples per case where temperature is high. Paired comparison is far more sensitive than comparing two averages. Block a release on a significant regression in an important slice, not on any movement in the overall number.

## Contamination and overfitting

A test set used for every iteration slowly becomes a training set: prompts get tuned to its particular cases. Keep a held-out set that is run rarely, refresh cases from production, and track the age of each case. For public benchmarks, assume models may have seen the data and give your own task-specific cases more weight.

## Safety and regression suites

Some properties must never regress: refusing clearly harmful requests, not revealing other users' data, resisting known injection attempts, keeping to required formats. These are pass-or-fail suites that run on every change and block on a single failure, separate from quality scores where trade-offs are acceptable. Keeping the two apart stops a gain in helpfulness from being allowed to pay for a safety loss.

## Making teams use it

A platform nobody runs protects nobody. Make the common path one command and a few minutes, run a fast smoke set on every change and the full set before release, show a diff of example outputs next to the numbers, and make adding a failing production case a one-click action from the logs. Track how many incidents had a corresponding test case added afterwards. That number says whether the organisation is learning.

## Arguing the alternatives

Human review is the most trustworthy and the slowest; automated graders are fast and need checking against humans; online metrics are real and arrive late and confounded. A design uses all three, with stated roles: graders for every change, humans to calibrate graders and judge close calls, online experiments for the final decision. If asked to choose only one for a small team, pick a hundred carefully chosen cases read by a person, and grow from there.

## Harder follow-ups, answered

**The judge model changes version. What happens to your history?** Scores before and after are not comparable. Pin the judge version, re-grade a frozen reference set with the new judge to measure the shift, re-run the current baseline, and only then switch. Store the judge version with every score so that a chart never silently mixes them.

**How do you check a judge is any good?** Have people label a few hundred outputs, measure the judge's agreement with them, and look at the disagreements by type. Known biases include preferring longer answers, preferring the first option in a comparison and favouring text like its own. Randomise order, ask for specific criteria instead of an overall grade, and re-check periodically.

**Evaluation takes six hours and blocks releases. Speed it up.** Run cases in parallel, cache model outputs for unchanged inputs, run a small high-signal subset on each change and the full set nightly or before release, and stop early when a result is already decisive. Remove cases that have never distinguished any two versions.

**What would you do with no labelled data at all?** Write fifty cases from real use with expected properties, grade them by hand once, automate the mechanical checks, and add every production failure. A small honest set beats a large synthetic one.

## The two-minute answer

"Datasets, runs, graders and results are all versioned. Cheap code checks run first, model judges calibrated against people next, humans for close calls. Results show intervals, slices and flipped cases, safety suites block on any failure, and production failures become new cases. A fast subset runs on every change and the full set before release, so teams actually use it."

## Follow-up questions

**How do you evaluate without expected answers?** Rubrics, pairwise preference, and checks on properties (grounded, format, safety).

**Two metrics disagree.** Decide the priority in advance: a safety regression blocks regardless of quality gains.

**How do you know the judge is right?** Agreement with human labels on a sample, re-measured when either changes.
