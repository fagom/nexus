## 1
### From graders to a score

Each run produces a set of grader verdicts. The runner turns them into a number, and the arithmetic is simple enough to write down exactly. The first diagram node is the run. Each grader has a **weight** (default 1). A run's score is the **weighted fraction of graders that passed**: the sum of the passed weights divided by the sum of all weights.

The first lab task, `run_score`, does that, with three graders in the sample: a skill-fired check (weight 1, excluded in a two-arm run, so it is carried along here), a tests check (weight 2) and a quality judge (weight 1). If all three pass the score is 1.0. If only the tests check fails it is 0.5, because that grader carries two of four weight units. A grader missing from the verdicts counts as failed, which is the safe default: a grader that errored or never ran must not be a silent pass. The check also pins an edge: no graders means a score of 0.0 and not a division error.

#### What weights are for

They say which checks matter more. The tests passing might count double the tone being right. Use weights sparingly, and keep them explainable. A score of 0.667 should mean something a teammate can reconstruct. The failure mode is five graders with five weights chosen to make a number come out right.

There is a further reason to be careful: a weighted average **can hide a critical failure**. If the one property you cannot compromise on (the guard blocked the dangerous command) is one grader among five, a run that fails it still scores 0.8. Make that property its own case, run with the strict default threshold, so the failure is a failed case and not a slightly lower number.

#### Per-run and per-case

A run is a single session. The score for one run is a fraction. A **case** has several runs, and the next step averages them. Keep the two levels apart in your head and in reports: "case X scored 0.833" means a mean over runs, and the interesting detail is the spread, such as passing two of three runs fully and the third at 0.5.

**Try it.** Take a case of yours with four graders. Write the weights you would assign and say what a score of 0.75 would mean.

## 2
### Means, thresholds and what passes

A case with several runs gets a **case score**, the mean of its run scores. The case **passes** when that score reaches the **threshold**, which you set with `--threshold` and which defaults to **1.0**. The second diagram node is the threshold. The second lab task has two functions: `case_score` returns the mean rounded to three decimals, and `case_passes` compares the **unrounded** mean with the threshold, allowing a tiny tolerance for floating-point error.

The reason for comparing the unrounded value is in the check. Three runs scoring 1.0, 0.75 and 1.0 have a mean of 0.9167, which clears a threshold of 0.9. Rounding to three decimals first would not change that here, but a mean of 0.8333... against a threshold of 0.833 shows the principle: the display value is rounded, the decision is not. A decision made on a rounded number can flip because of how a figure is printed.

#### The threshold is policy

A default of 1.0 means every run of every case must fully pass. That is right for deterministic properties and strict for routing. Think of three levels:

- **1.0** for rules that must always hold: the guard blocks, the secret is never printed.
- **0.8 or so** for behaviours that are reliable but not certain, such as a skill firing on a casual phrasing.
- **Report only** for exploratory cases you watch but do not gate on.

A suite-wide threshold is a blunt tool. The runner's flag sets one number, so the practical way to get different strictness is to **separate suites** (run the strict cases with one threshold and the tolerant ones with another, using tags or directories) or to post-process the results file, which the last lesson covers.

#### Partial results

If the cost ceiling is hit, the run stops and the report is marked **partial**. A partial result is not a pass: the exit code is 2, and a gate must treat it as incomplete rather than as green. Do not compute a threshold on a partial result as if it were complete.

#### Variation

Report the individual run scores alongside the mean. A case that scores 0.8 because it passes four runs and fails one is different from a case that scores 0.8 on every run. The first has an intermittent failure worth investigating; the second has a consistent partial failure. The mean alone hides the difference.

**Try it.** Give three cases the thresholds you would assign, and justify each.

## 3
### With and without: what the plugin adds

A passing score does not show that your **plugin** is the reason. Maybe the task is easy and Claude would pass without it. The runner can answer by running each case twice: once with the plugin and once without it. This is an **ablation**, and the runner does it by default whenever the plugin can be resolved from the target. The third diagram node is the pair of arms. The report shows the score **with** the plugin, the score **without**, and the **difference**, which the documentation calls delta (with minus without).

Two rules from the documentation shape the arithmetic:

1. **The delta is informational.** It never changes the exit code. A plugin that adds nothing on a case does not fail the case, though you should look hard at why it exists.
2. **Graders that only make sense with the plugin are excluded from the score** in a two-arm run. A `tool_used` check on the `Skill` tool is the standard example: without the plugin there is no skill to fire, so it would always fail the without arm and inflate the delta for a trivial reason. Such graders are marked `arm: with-only` (the runner applies this automatically to the Skill check) and shown as indicators. A grader marked `arm: both` is forced to count.

The harder lab task, `ablation`, computes the three numbers. It filters out the `with-only` graders from **both** arms, scores each arm with `case_score`, and returns `delta` as with minus without, rounded; with no without-runs, the last two are `None`. In the check, the plugin arm passes everything (1.0) and the no-plugin arm passes its tests check twice in three runs and its quality check once: with the Skill check excluded, the without score is 0.556 and the delta is 0.444. Force the Skill check in with `arm: both` and the without arm falls to 0.417, a larger and less honest gap, because the baseline arm could never have fired the skill.

#### Reading a delta

- **Large positive**: the plugin matters for this case. This is the evidence that the plugin earns its context cost.
- **About zero**: the model handles it unaided. Either the case is too easy, or the plugin does not help here. Both are findings.
- **Negative**: the plugin made things worse on this case. Investigate first; this is the most valuable thing an ablation can show.

Do not over-read small deltas: with few runs, differences of a few points are noise.

#### Common mistakes

- **Treating the delta as pass or fail.**
- **Counting the skill-fired check in the baseline.**
- **Comparing means without looking at variation.**
- **A single threshold for rules and for probabilistic behaviours.**
- **Treating a partial run as complete.**
- **Rounding before comparing to the threshold.**

#### A worked scenario

Priya's plugin has a `migration-plan` skill. Her case scores 1.0 with the plugin and 0.9 without, a delta of 0.1: the model already writes decent plans. A second case, requiring the plan to follow the team's template (a regex for the section headings), scores 1.0 with and 0.2 without, a delta of 0.8: here the plugin's value is concrete. A third case shows with 0.7 and without 0.8, a negative delta. Reading traces, she finds the skill makes the model ask a clarifying question the baseline skipped, which the grader penalised; she fixes the skill to ask only when needed. The first case goes to a non-gating tag, the second becomes a must-pass, and the report she shares has all three deltas, which is far more persuasive than "it passes".
