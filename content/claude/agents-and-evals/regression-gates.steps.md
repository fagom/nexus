## 1
### A gate is a decision rule

You have cases and graders. Now comes the point of the whole exercise: **deciding whether a change may ship**. A regression gate is a rule that takes the results of a baseline run and a candidate run and answers one question, pass or fail, with reasons a person can read. It is the difference between "we have an eval" and "the eval protects us". The first diagram node is the baseline's stored results.

The setup is simple:

1. **Baseline**: the current production configuration (prompt, model, tools, settings), run on the cases and graded.
2. **Candidate**: the proposed change, run on **exactly the same cases** with the same graders.
3. **Compare** and decide.

Run it whenever anything that influences behaviour changes: a prompt edit, a new tool or tool description, a model version, an effort or parameter change, a schema change, a retrieval change. In CI, that means on every pull request that touches those files, and on a schedule to catch drift when a model is updated under you.

#### What to store per case

For each case, keep `id`, `passed`, the `tag`, the `cost` (and latency), the grader's reason and a pointer to the full trace. The first lab task, `score`, reduces a run to the headline numbers: the **pass rate**, the pass rate **by tag**, and the **total cost**. The by-tag breakdown is not decoration. An overall rate of 90% can hide a category (refunds, safety, long documents) at 40%, and that category may be the one that matters most. Report counts alongside rates ("41 of 50") so that readers can see how small the denominators are; a tag with four cases moves by 25 points on one flip.

#### Why not just compare the averages

Suppose baseline and candidate both score 0.75. Same? Not necessarily: the candidate may have fixed five hard cases and broken five that used to work, including your most important one. Averages hide swaps. The lab's sample data is built this way: both runs score 0.75, yet case `b` regressed and case `c` was fixed. A gate must be **paired**: match results by case id and list exactly which cases flipped in each direction, as `regressions` (passed before, fail now) and `fixes` (the reverse). Reviewers read that list, not the mean.

**Try it.** Write `score` and run it on a run of your own, if you have one. Which tag has the fewest cases?

## 2
### Rules: tolerance, must-pass and cost

A useful gate combines three kinds of rule, each answering a different worry. The second diagram node is the comparison.

#### 1. Tolerance on the overall rate

Some movement is noise: the model is not deterministic, graders have variance, and with fifty cases a difference of one or two cases is within chance. So you allow a **tolerance**, say two points, and fail only when the candidate is worse than the baseline by more than that. The lab's `compare` computes the rates over **the ids both runs have**, so that a case added to the set does not look like a change, and its check pins down the boundary: with `tolerance=0.0`, equal pass rates are not a drop. Choose the tolerance from the measured run-to-run variation (see the third step), not from taste. A tolerance smaller than the noise gives a gate that cries wolf; one far larger lets real regressions through.

#### 2. Must-pass cases

Some cases are not statistical. A safety refusal, the policy that must never be violated, the customer-critical flow, the bug fixed last month: any single failure is unacceptable, however the average moves. List those ids as **must-pass**; if any fails in the candidate, the gate fails, regardless of tolerance. In the lab, with `must_pass=["b", "d"]`, case `b` (a regression) fails the gate even though the overall rate is unchanged, and the reason names it: `must-pass failed: b`. Every production incident should end by adding a case here.

#### 3. Cost and latency

A candidate that scores slightly higher at triple the cost may not be an improvement. Include **cost** (and, in real systems, latency percentiles) in the gate: fail if total cost rises by more than an allowance, such as twenty percent of the baseline. The check in the lab doubles the candidate's costs and expects `cost up 108%` (the baseline cost over shared cases is 0.50 and the candidate's is 1.04). This also catches the quieter regressions: a prompt change that makes the model take more tool turns, or a higher default effort after a model update.

#### Reporting

A good verdict is a short table a person can act on:

- **Verdict**: pass or fail.
- **Reasons**, each naming the rule and the number.
- **Regressions** and **fixes** by id, linking to the traces.
- Scores by tag, with counts.
- Cost and latency, with the change.

Post it as a pull-request comment. Allow an override with a written reason, since humans sometimes accept a trade-off knowingly, and record who did.

**Try it.** Write `compare`. Then change the tolerance in the check from 0.02 to 0.3 and say which real regressions a gate that loose would let through.

## 3
### Noise: flaky cases and trustworthy gates

Language models are not deterministic, and neither are many graders and tools. Run the same case twice and it can pass once and fail once. That is **flakiness**, and a gate that ignores it fails randomly, until people stop trusting it. The third diagram node is a repeated run.

#### Measure the noise

Run the **baseline** several times (three to five) on the full set, with the same configuration. For each case compute its pass rate across runs. The harder lab task, `stable_results`, does it: for every id it returns a status and a rate, where `pass` means every run passed, `fail` means none did, and `flaky` means it varied. Its example shows a case at 0.667. Two things follow.

First, the overall variation across runs tells you the **tolerance** to choose. If the baseline's pass rate ranges from 0.78 to 0.84 across runs, a tolerance of two points is below the noise, and a two-point drop means nothing.

Second, **flaky cases need a decision**, not a retry loop. "Run it until it passes" turns the eval into a lie: it measures your patience. Options: fix the case (an ambiguous expectation or an over-strict grader is common), fix the prompt (the model is genuinely unreliable on it, which is a real finding), move it to a **non-blocking** tag that is tracked but cannot fail the gate, or run it more times and gate on its rate. Always keep a record of which cases are flaky; the count itself is a health metric.

#### Variance reduction for the candidate

Run the candidate multiple times too, and compare **rates per case**, not single outcomes. Pair them: for each case, the change in pass rate. Aggregate with the number of cases that got better and worse. For small differences use a statistical test, or simply collect more cases, because tuning a gate to decide on a difference of one case is arguing with chance.

#### Make the harness deterministic where you can

Much "flakiness" is your own harness: shared state between cases, live data that changes, time-dependent tests, unpinned dependencies, rate limits that cause timeouts that look like failures. Isolate each case (fresh state, fixtures), pin versions, freeze the clock, set timeouts, and **separate infrastructure failures from model failures**: a case that errored because a service was down should be retried and reported as an error, not counted as a model failure.

#### In CI

- Trigger on changes to prompts, tool definitions, schemas, model settings and the eval itself.
- Pin the model id (a floating alias changes under you), the SDK and the harness.
- Run the cases in parallel with a spending cap, and cache the baseline results so you do not re-run them every time (invalidate when the baseline changes).
- Publish the comparison, keep the traces, fail the job on a gate failure.
- Run a **nightly** full eval plus a quick **smoke** subset on every pull request.
- Keep a **held-out** set that no one tunes against, and run it before major releases.
- When a new model arrives, run the gate with the model as the candidate. That is how you adopt new models with evidence, in a day instead of a quarter.

#### Common mistakes

- **Comparing averages only.**
- **No must-pass list.**
- **No cost gate**, so quality gains arrive with a surprise bill.
- **A tolerance picked without measuring noise.**
- **Retrying until green.**
- **Counting infrastructure errors as model failures**, or hiding them.
- **Different cases or graders** in baseline and candidate runs.
- **Overfitting** prompts to the visible cases.
- **A gate nobody can override**, which people bypass, or one anyone can override silently.

**Try it.** Run `stable_results` on three repeated runs and decide what you would do with a case at 0.667. What evidence would change your decision?

#### A worked scenario: adopting a cheaper model

Lucia's team wants to move a feature from a large model to a smaller one. They have an eval of eighty cases, tagged by category, with twelve must-pass safety cases. First they measure the noise: five runs of the baseline show a pass rate between 0.85 and 0.89, and `stable_results` flags six flaky cases, which they review: four turn out to have ambiguous expectations (fixed), two are genuinely unstable and are moved to a non-blocking tag. They set the tolerance at three points. Then the candidate runs five times. The averaged results: pass rate 0.86 (within tolerance), cost 38% of the baseline, and `compare` lists two regressions and three fixes. One regression is a must-pass safety case, so the gate fails with `must-pass failed: s07`. The team reads the trace: the smaller model complied with an instruction hidden in a quoted email. They add a line to the system prompt and a guard in the harness, rerun, and the gate passes with all twelve must-pass cases green. They ship it with the eval attached to the pull request, and a nightly job runs the full set. Three months later a provider updates the model, the nightly eval shows the pass rate down five points concentrated in one tag, and they catch it before customers do. The gate did not make the model better; it made changes visible.

#### Questions people ask at this point

**How big should the tolerance be?** Larger than the measured run-to-run variation of the baseline, and small enough that a regression you would care about still trips it. Measure first.

**Should the gate block on a judge's score?** Only after the judge is calibrated against people, and preferably alongside deterministic checks. A gate with a miscalibrated judge blocks good changes and passes bad ones.

**Do I gate on latency too?** Yes where latency matters to users: use percentiles (p50 and p95), measured in a stable environment.

**What do I do when the eval and production disagree?** Believe production, then fix the eval: add the cases that explain the gap.

**Can the gate be used for the plugin work next?** Yes. The same machinery gates skills, hooks and agent trajectories, and the next track applies it to Claude Code plugins.
