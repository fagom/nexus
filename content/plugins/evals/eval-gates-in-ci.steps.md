## 1
### Run it headless, read the exit code

The plugin eval runner is built to run in CI. It takes flags for exactly the concerns a pipeline has, and it communicates its outcome through an **exit code** that a CI job can act on without parsing anything. The first diagram node is that code. From the documentation and the command's own help:

- **0**: every case met the threshold.
- **1**: the suite failed: a case scored below the threshold, a case file did not load, no cases were found, the run could not start, or an option was invalid. (I saw exit 1 behaviour with the unloadable cases earlier: the output said it could not load them and scored nothing.)
- **2**: the results are **partial**: the cost ceiling was reached or a credential was rejected.
- **130** and **143**: the run was interrupted or terminated.

The first lab task, `exit_code`, encodes that order, and the order matters. An interruption wins over everything, because the results are incomplete by definition. Then partial: a partial run returns 2 **even if every case it did finish passed**, because green-looking partial results are how regressions get shipped. Only then the failure conditions, with a tolerance for floating-point rounding. The check includes a result with no cases, which must be a failure and not a pass: a suite that quietly found nothing to run is the most dangerous kind of green.

#### A CI invocation

```text
claude plugin eval . --trust-plugin --no-publish --runs 3 --threshold 0.8 --max-cost-usd 5 --json results.json
```

Each flag earns its place: `--trust-plugin` answers the first-run trust prompt that nobody is present to answer (use it only for plugins you would run yourself, since the suite runs as you on your machine); `--no-publish` keeps the report out of any hosted viewer; `--runs` sets repeats; `--threshold` sets the gate; `--max-cost-usd` caps spend; `--json` writes the full result. Add `--model` to **pin** the model, so a floating alias does not change your results underneath you, and `--concurrency` to run several sessions at once, remembering they share one rate limit. Authentication is the same as a normal session, so the pipeline needs credentials, which belong in the CI secret store and nowhere else.

**Try it.** Write the CI command for your plugin. What is your cost ceiling, and why that number?

## 2
### Reading the results file

Each run writes its results under the eval directory's `results/` folder, in a timestamped subdirectory, as an `aggregate-result.json` and a self-contained HTML report. The `--json` option prints the same document, and `--output-dir` and `--report` move the outputs. The second diagram node is the JSON. Its key fields, in camelCase:

- `partial` and `partialReason` (such as `cost_ceiling`).
- `aggregates`: `overallScore`, `casesPassed`, `casesTotal` and `meanDelta`.
- `cases`: a list, each with a `name` and `aggregates` holding `score` and `delta`, and per-arm run details.
- `costUsd`, `durationSeconds` and the Claude Code version.

The second lab task, `summarize`, turns that into a short, human-readable report: an overall line with passed over total and the cost to the cent, a line for the plugin's mean delta, one line per failing case with its score and signed delta (`FAIL c 0.6 (+0.30)`), and a final `PARTIAL` line when the results are incomplete. The point is that **a CI log should lead with what a person must act on**. A hundred-line table of passing cases buries the one failure. The check pins the format, including a partial result with no delta field, which must still print cleanly.

#### What not to commit

Results contain prompts, traces and model outputs, and can be large. Keep `results/` in `.gitignore`, upload it as a build artefact with a retention period instead, and be careful that traces may contain content you would not want in a public repository.

#### The HTML report

The report is a single file with scores, prompts and grader verdicts. By default the runner may publish it to a hosted viewer if your account supports it; pass `--no-publish` in CI unless that is what you want, since a published report makes your prompts and outputs visible wherever that viewer's sharing allows. For reviews, attach the file to the pull request as an artefact.

**Try it.** Run `summarize` on a result file you have. Does the first line tell you whether to look further?

## 3
### Gate on regression, not just on a number

A threshold gate asks "is every case good enough?". A **regression gate** asks "is this change worse than before?". Teams need both, because an absolute bar can be passed by a change that makes things worse, and a relative bar can pass a suite that was never good. The third diagram node is the comparison. This is the paired comparison from the Claude track's regression-gate lesson, applied to plugin eval results.

The harder lab task, `compare_runs`, takes a baseline result (from the main branch) and a new one (from the pull request) and compares them **by case name**, over the cases both have. A **regression** is a case whose score fell by more than a tolerance; a **fix** is one that rose by more. The reasons are explicit and ordered: each regression by name, then any **must-pass** case that is below its baseline even by a small amount (these are the behaviours you will not trade), then a cost increase over an allowance. The verdict is fail when there are any reasons.

Study the sample data, because it is the reason to compare per case. Both runs have the same overall score of 0.9, and the same count of passing cases. A summary view calls them identical. But case `b` fell from 1.0 to 0.6 and case `c` rose from 0.6 to 1.0: the change swapped a regression for a fix. The gate names `b` and lists `c` as a fix. Loosen the tolerance to 0.5 and both disappear, which shows what tolerance means: how much movement you are willing to call noise. Choose it from the run-to-run variation of the baseline, measured by running the baseline several times.

#### Putting it in a pipeline

1. **On pull requests**: run a smoke subset (select with tags or a case glob) at a modest run count, compare to the stored baseline from the main branch, and block on regressions and must-pass failures.
2. **On the main branch**: run the same subset and store the result as the new baseline.
3. **Nightly or before a release**: run the full suite with more runs, with the ablation arm, and publish the report.
4. **On model changes**: treat a new model as the candidate in the same comparison.

#### Overrides and trust

Gates get overridden. Allow it, with a written reason in the pull request and a named approver, and record it. A gate nobody can override gets bypassed; a gate anyone can override silently is decoration.

#### Common mistakes

- **No cost ceiling.**
- **Treating partial results as passes.**
- **A floating model alias**, so results drift with no change of yours.
- **Gating on the overall score only.**
- **Tolerance chosen without measuring noise.**
- **Committing results.**
- **Publishing reports containing private prompts.**
- **Running the full suite on every push.**

#### A worked scenario

Tomasz's team maintains six plugins in one repository. CI detects which plugin a pull request touches, runs its smoke cases at three runs with the model pinned and a two-dollar ceiling, and compares them to the stored main-branch result. A change to the `review` description makes two near-miss cases fire more often; `compare_runs` reports `regression: near-miss-summary`, lists a fix on a different case, and the check fails with the names. The author reads the two traces, tightens the boundary sentence and reruns; the comparison passes. The nightly job runs everything with the ablation arm and posts the mean delta per plugin to a dashboard; when a provider updates a model, the delta for one plugin drops to zero over a weekend, which prompts the team to ask whether that plugin is still earning its place. The eval did not make the plugins better by itself; it made every change visible to the person making it.
