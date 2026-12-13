## Questions to ask first

What is the randomisation unit, how much traffic exists, which metrics does the company already trust, and are there shared resources that let groups affect each other?

## Requirements

"Design the platform that runs thousands of concurrent A/B tests." Every ranking answer ends here, and it is a system design question of its own.

**Functional:** define experiments and metrics; assign users; expose; analyse; ramp and stop.

**Non-functional:** assignment in microseconds with no network call; thousands of experiments without interfering; trustworthy statistics.

## Assignment

```
bucket = hash(experiment_salt, unit_id) mod 10,000
```

Deterministic, stateless and stable. A per-experiment salt makes assignments independent across experiments.

**Layers:** experiments that could conflict share a layer and split its traffic; different layers overlap freely. This lets thousands run at once. Config is distributed like any configuration, evaluated locally.

## Numbers and power

Detecting a change needs roughly `n ≈ 16·σ² / δ²` users per group for 80% power at 5% significance. For a 5% conversion rate (σ² ≈ 0.0475) and a 1% relative lift (δ = 0.0005), that is about **3 million per group**. Small effects need huge samples, which is why variance reduction matters.

**CUPED** uses each user's pre-experiment behaviour to remove predictable variation; the authors report roughly halving variance on Bing metrics, as good as doubling traffic.

## Data model

```
experiment(id, layer, salt, variants, allocation, metrics, owner, start, end)
exposure(experiment, unit, variant, ts)        metric_events(unit, name, value, ts)
```

## Architecture

SDK evaluates assignment and **logs exposure when the user actually sees the difference** → stream and batch pipelines join exposures with metric events → statistics engine → scorecard with guardrails.

## Deep dive 1: trust checks

- **Sample ratio mismatch:** a 50/50 test showing 50.8/49.2 on millions is broken (crashes, redirects, bot filtering). Block the result.
- **A/A tests** to validate the pipeline's false-positive rate.
- **Peeking:** checking daily and stopping when significant inflates false positives. Use fixed durations or sequential tests.
- **Many metrics:** some will look significant by chance; predeclare the primary.

## Deep dive 2: the unit and interference

Randomise by user for most things. In social products or marketplaces one user's treatment affects others, so randomise by **cluster**, region or time slice, and accept less power.

## Deep dive 3: long-term effects

Novelty makes changes look good briefly. Run longer, track cohorts, and keep a **holdout** that receives no launches for a quarter to measure the combined effect.

## Guardrails and ramping

Ramp 1% → 5% → 50%, watching latency, crashes and core metrics automatically, stopping on harm. Early stages detect disasters, not small gains.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Exposure logged early | diluted effect | log at point of difference |
| Assignment changes mid-run | contaminated | freeze allocation rules |
| Interfering experiments | confused results | layers |
| Pipeline delay | decisions on partial data | show completeness |
| Metric definition drift | incomparable | central, versioned metrics |

## Rollout, operations and cost

The platform is adopted when results are fast, consistent and hard to misread: show intervals not just p-values, flag invalid experiments loudly, and archive decisions. Cost is the metric computation; precompute per user per day.

## Going deeper: when you cannot randomise

Geographic or time-based switchback designs, or causal methods on observational data, with far weaker guarantees. Say what you lose.

## Interview pacing

Assignment and layers, exposure logging, metrics and power, trust checks, then ramping.

## Worked scorecard

A ranking change runs for two weeks on 5% per arm. The primary metric, sessions per user, moves +0.4% with a 95% interval of +0.1% to +0.7%. Guardrails: latency +6 ms (within budget), hide rate +1.2% (interval excludes zero). The honest reading is "more sessions and more dismissals": show both, segment by new and returning users, and decide with the owner of the guardrail.

## Variance reduction in one line

CUPED subtracts `θ·(X − mean X)` from each user's metric, where X is the same metric before the experiment and θ is its regression coefficient; variance falls by the square of the correlation.

## Organisational rules

Require a written hypothesis, primary metric and duration before launch. Store every result, including failures; it stops teams re-testing the same ideas and shows how often confident predictions are wrong.

## Running the platform day to day

An experiment has a lifecycle the platform should enforce, because teams under deadline will skip steps. A sensible sequence is: written hypothesis with a single primary metric and a minimum effect worth shipping; power calculation that yields a duration; a short A/A or dry run to confirm logging; ramp through small percentages watching only guardrails; the fixed-length run; a decision recorded with the numbers; and clean-up of the flag. Storing the hypothesis before launch is what stops a team from choosing the winning metric afterwards.

Clean-up deserves attention. Every abandoned flag is a branch in the code that nobody tests, and overlapping stale flags eventually interact. Give each experiment an owner and an expiry date, and open a task automatically when it passes.

## Peeking and sequential testing

A fixed-horizon test is valid only if you look once, at the end. People look daily, and stopping the first time the p-value dips below 0.05 can raise the false positive rate several times over. There are two honest options. Hide significance until the planned end, showing only guardrails. Or use a sequential method (group sequential boundaries, or always-valid confidence intervals) that stays correct under continuous monitoring, at the cost of somewhat wider intervals. Say which one the platform does and why.

The second multiplicity problem is many metrics and many segments. With twenty metrics, one will look significant by chance. Declare one primary metric, treat the rest as diagnostic, and apply a correction such as Benjamini–Hochberg when you do scan many. A surprising win in one country on one platform is a hypothesis for the next experiment, not a result.

## Debugging a suspicious result

The most useful single check is **sample ratio mismatch**: if a 50/50 split arrives as 50.4/49.6 on a million users, something is wrong, and every metric is suspect. Common causes are a treatment that crashes before logging, a redirect that loses slow users, bots that only reach one arm, assignment logged at a different point in the two arms, and a cache serving control pages to treatment users. Test the ratio with a chi-square test automatically and block the scorecard when it fails.

Other traps: comparing users who were *triggered* (actually saw the change) with everyone in control, which needs counterfactual logging in control to be fair; novelty effects that fade after a week; and carry-over, where users remember a previous experiment. Re-randomising with a new salt for each experiment spreads carry-over evenly.

## What to say about trade-offs

A central platform buys consistent metrics and trustworthy statistics, and becomes a bottleneck if adding a metric needs its team. The usual answer is a self-serve metric definition layer with review, so that "daily active user" means one thing everywhere while teams add their own measures. Exposure logging is the part to keep strictly central: if exposure is wrong, nothing downstream can repair it. Finally, not every change should be tested. Bug fixes and legal requirements ship anyway, and a measured holdback is enough to learn what they cost.

## Harder follow-ups, answered

**The primary metric is up 2% but retention is slightly down and not significant. Ship?** Not on that alone. Check whether the experiment had the power to detect a retention change worth caring about; "not significant" may mean "not measurable here". Run longer or on more users, look at a leading indicator of retention, and if you ship, keep a holdback. Say what size of harm would have changed the decision.

**Two experiments interact. How would you know?** Overlapping experiments are usually independent by random assignment, and interactions are rare but real when they touch the same surface. Put such experiments in one layer so they are mutually exclusive, and run an automatic check comparing each effect within the arms of the other for suspicious pairs.

**How do you experiment in a marketplace?** Treating some riders changes the drivers available to the control group, so user-level randomisation is biased. Randomise by city or time window, accept much lower statistical power, and use switchback designs with carry-over allowances.

**Traffic is too small for the effect you want to detect. Options?** Choose a more sensitive metric closer to the change, use pre-experiment data to reduce variance, test a bolder change, or decide with qualitative evidence and say that you did.

## The two-minute answer

"Services ask an assignment library, which hashes unit id with an experiment salt, so it is consistent and needs no network call; layers keep conflicting experiments apart. Exposure is logged when the user actually meets the change. A pipeline joins exposures with metrics and produces effects with confidence intervals, using pre-experiment data to reduce variance. It checks sample ratio first, fixes the primary metric and duration in advance, handles peeking with sequential methods or hidden significance, and ramps with automatic guardrails. For shared resources I randomise clusters or time windows. The value is trust: one definition of each metric and results people cannot quietly cherry-pick."

## Follow-up questions

**Metric up but users complain.** Check guardrails, segments and long-term holdout; averages hide harmed groups.

**Two experiments interact.** Detect by analysing the cross, or place them in one layer.

**Why cluster randomisation loses power?** Fewer independent units.
