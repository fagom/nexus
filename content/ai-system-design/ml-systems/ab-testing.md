## Why offline metrics aren't enough

A new ranking model improves offline nDCG by 3%. Will users watch more, buy more, come back more? Often not in the way you expect: offline metrics are computed on logged data shaped by the old model, ignore how users react to changes, and can't capture long-term effects. The only reliable way to know whether a model change helps is a **controlled experiment**: randomly assign users to the old (control) or new (treatment) experience and compare outcomes.

## Designing the experiment

**Randomisation unit.** Usually the **user** (consistent experience, and their behaviour over time is measured). Alternatives: session, request, device, or — when users interact — clusters such as cities or social communities. Assignment must be deterministic (hash of user id + experiment id) and stable.

**Metrics.**

- **Primary (decision) metric**: one or two agreed in advance — e.g. watch time per user, purchases per user, retention at day 7.
- **Guardrail metrics**: must not degrade — latency, crash rate, unsubscribes, complaints, revenue for marketplaces' other side.
- **Diagnostic metrics**: help explain *why* (click-through rate, diversity of items shown).

Define them **before** the test starts to avoid cherry-picking.

**Sample size and duration.** Determine how many users you need to detect the smallest effect worth caring about (the **minimum detectable effect**, MDE) with acceptable error rates — commonly 5% false-positive rate (α) and 80% power. Roughly, the required sample per group scales with variance ÷ MDE²: halving the detectable effect needs **4×** the users. Run for at least one or two full weekly cycles to cover day-of-week patterns.

**Variance reduction.** Techniques like **CUPED** use each user's pre-experiment behaviour as a covariate, often reducing variance by 30–50% — equivalent to running with many more users.

## Pitfalls

- **Peeking**: checking results daily and stopping when significant inflates false positives dramatically. Fix the duration in advance, or use sequential testing methods designed for continuous monitoring.
- **Multiple comparisons**: testing 20 metrics will produce about one "significant" result by chance at α = 0.05. Focus on pre-registered primary metrics; correct for multiplicity when exploring.
- **Sample ratio mismatch (SRM)**: if a 50/50 split yields 50.8/49.2 with millions of users, something is broken (logging, bots, assignment bugs). Check SRM before trusting any result.
- **Novelty and primacy effects**: users click on new things because they're new, or resist change initially. Look at effects over time; run long enough, or analyse only new users.
- **Interference (network effects)**: in marketplaces and social products, treatment users affect control users — a better ranking for treatment riders takes drivers away from control riders; a viral post created in treatment is seen in control. Use cluster randomisation (by city or region), switchback experiments (alternate treatment by time window), or two-sided designs.
- **Heterogeneous effects**: an average +0.5% may hide +3% for new users and −2% for power users. Check pre-defined segments.
- **Long-term effects**: short tests miss long-term harm (e.g. more clickbait → lower retention months later). Keep long-running **holdout groups** that never receive certain changes.

## Beyond A/B

- **Interleaving** (for ranking): merge results from two rankers into one list and see which ranker's items users choose. Much more sensitive than A/B for comparing rankers — useful as a fast pre-filter before a full A/B test.
- **Multi-armed bandits**: shift traffic toward better-performing variants during the test; good for short-lived choices (headlines, creatives), less suitable for careful causal measurement.
- **Off-policy evaluation**: estimate a new policy's performance from logged data with propensity weighting — useful when experiments are expensive, with strong assumptions.

## Worked example: testing a new feed ranker

- Hypothesis: the new multi-task ranker increases daily watch time per user.
- Unit: user; split 50/50 among 10% of traffic (5% each arm); duration 14 days.
- Baseline: mean watch time 42 min/day, standard deviation 50 min. MDE of 0.5% (0.21 min). Without CUPED: n ≈ 16 × σ² / Δ² ≈ 16 × 2,500 / 0.044 ≈ **900k users per arm**. With CUPED reducing variance by 40%, ~540k per arm — comfortably available.
- Guardrails: p99 feed latency, hide/report rate, creator-side upload rate.
- Result: watch time +0.9% (95% CI +0.6% to +1.2%); SRM check passed; hide rate +4% (guardrail breach). Investigation: the model over-promoted a category of sensational content. Adjusted the value-model weight on P(hide); re-test: +0.7% watch time, hide rate flat. Launched with a 1% long-term holdout.

## What interviewers probe

- **Senior:** randomisation unit, primary vs guardrail metrics, sample size intuition, peeking and SRM.
- **Staff:** interference and cluster/switchback designs, variance reduction, novelty effects and long-term holdouts, interleaving for rankers, decision-making when metrics conflict, and building an experimentation culture and platform.
