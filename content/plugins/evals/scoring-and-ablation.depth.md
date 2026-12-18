## Metrics should answer decisions

Every number the runner prints supports a decision. The case score answers "did this behaviour work?"; the threshold turns it into a gate; the delta answers "is the plugin worth keeping or changing?". Resist adding metrics that no decision uses. When a number moves, you should be able to say what you would do about it. This also shapes reporting: lead with failures and regressions, show deltas for the plugin's headline cases, and relegate the rest to a table.

## The statistics of few runs

With three runs and a binary grader, a case's score is one of four values. The standard error of a pass rate estimated from n runs is large: a true 70% behaviour will pass three of three about a third of the time. So a green case is weak evidence of reliability, and a single red run is weak evidence of a regression. For decisions that matter, increase runs on the cases involved, compare per case across versions rather than overall means, and prefer evidence that repeats across several related cases to evidence from one. When you must choose a threshold, choose it from the measured run-to-run variation of the baseline version, not from taste.

## Ablation as a causal tool

A with-and-without comparison is a small controlled experiment: the only intended difference is the plugin. Its validity depends on keeping everything else equal: same model, same tools, same prompt, same working directory state. Graders that depend on the plugin's presence must be excluded, or the comparison measures the grader. Interpret with care: a model update can raise the without arm and shrink your delta without anything wrong with the plugin, which is itself useful news, since it may mean a skill can be retired.

## Cost-awareness

Two arms double the session cost of every case. For routine pull requests run with the plugin only; run the ablation on release candidates and on a schedule. Track cost per case alongside score, because a plugin change that raises scores while doubling turns is a trade-off, not an improvement, and the cost belongs in the gate.

## Reporting scores honestly

Show counts beside rates ("4 of 5 runs"), show spreads beside means, and say how many cases each tag contains. A mean over two cases is not evidence about a category. State the model, the Claude Code version and the number of runs next to every published score, so that a reader can tell whether two numbers are comparable at all.

## When the delta is the product

For a plugin whose purpose is to improve results, the ablation delta is the headline metric, and it deserves the same care as any experiment: enough runs for stable estimates, cases representative of real use, graders that do not favour the plugin's phrasing, and a record of the model version, because the same plugin can show a large delta on one model and none on the next.

## Decisions and trade-offs

A strict default threshold avoids lenient drift and forces explicit exceptions. Averaging runs smooths noise and can hide intermittent failures that deserve attention. Weights express priority and can mask critical failures. Ablation shows value and costs double. Partial results save money and must never be mistaken for complete ones.

## How it fails

Scoring fails by treating missing graders as passes, comparing rounded values, counting with-only graders in the baseline arm, reading the delta as pass or fail, gating on partial results, and hiding critical failures inside a weighted mean. Interpretation fails when small deltas are over-read.

## In production

Teams publish a report with scores, per-run spreads, deltas and cost, keep strict cases separate from tolerant ones, run ablations on a schedule, and archive results so trends over versions are visible.

## Interview angles

- "How is a run scored?" As the weighted fraction of graders that passed; a case averages its runs and passes at the threshold.
- "What does the ablation arm tell you?" Whether the plugin, not the model alone, is responsible for the result.
- "Why exclude the Skill-fired grader from the baseline?" Without the plugin there is no skill to fire, so it would inflate the difference for a trivial reason.
- "Should a negative delta fail the build?" The runner does not; investigate it, because it means the plugin hurt that case.
- "Why not compare the rounded score?" The decision should use the unrounded value; rounding is for display.
