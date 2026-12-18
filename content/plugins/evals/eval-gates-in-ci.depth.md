## The gate as an engineering control

A release gate is a control with error rates. A strict one blocks good changes and trains people to retry until green; a loose one lets regressions through. Tune it with data: the measured noise of the baseline sets the tolerance, the incident history sets the must-pass list, and the budget sets the cost limit. Review the gate's decisions periodically: every escape is a missing case or rule, and every needless block is noise, a bad case or a bad grader. A gate nobody tunes decays into either an obstacle or a ritual.

## Determinism and pinning

The biggest threat to a CI eval is drift you did not cause. Pin the model, the Claude Code version, the plugin dependencies and the case files; isolate each case's working directory and state; freeze or fake time and external services (the runner supports mocks for MCP servers for this reason). Separate infrastructure failures (rate limits, timeouts, credentials) from behaviour failures, and report them differently: an authentication failure is not a regression. Where the system is irreducibly stochastic, handle it statistically: repeated runs, per-case rates and tolerances derived from measurement.

## Spend control

Evals run real sessions and paid judges, so they need a budget like any cloud workload. Use a hard ceiling per run, cache baselines instead of recomputing them, run subsets on pull requests and full suites on a schedule, limit concurrency to what your rate limit supports, and turn paid graders off for smoke runs. Track cost per case over time: growth in turns or tokens per case is an early warning of a prompt regression that scores have not yet shown.

## Security of the pipeline

The runner executes the plugin and its eval suite as the invoking user, on that machine. In CI that is a build agent with whatever credentials it holds. Run it in an isolated, least-privilege environment, do not pass secrets the cases do not need, do not use the trust flag on code you have not reviewed (especially plugins from pull requests by outsiders), and treat scaffold scripts and real servers as code execution. Review changes to the eval suite as carefully as changes to the plugin, since a suite can run commands.

## Making failures actionable

A failing gate should tell the author what to do next. Print the failing case names with their reasons, link to the trace for each, show the nearest passing run for comparison, and include the exact command to reproduce the case locally. A failure that requires an hour of archaeology gets overridden; one that is diagnosed in two minutes gets fixed. Treat the gate's output as a user interface and review it as one.

## Evolving the suite

The suite is a living artefact. After each incident, add the case first, watch it fail, then fix. Retire cases whose behaviour you no longer promise, with a note. Split a case that fails for two reasons. Periodically look for cases that have never failed and ask whether they test anything. The aim is a suite that reflects what the plugin must do today.

## Decisions and trade-offs

Smoke on every change versus full on a schedule: fast feedback versus coverage. Tight tolerance versus loose: catching small regressions versus flaky builds. Blocking on judge-graded cases versus informing only: automation versus trust in the judge. Storing baselines versus recomputing: cost versus freshness. Publishing reports versus keeping them private: convenience versus confidentiality.

## How it fails

Pipelines fail through missing cost ceilings, floating model aliases, partial results treated as green, comparisons on totals that hide swaps, noisy tolerances, untested graders, committed results, leaked prompts in published reports, and gates that are bypassed because they cried wolf. The quietest failure is a suite that stops loading cases and passes because nothing ran, which is why zero cases must be an error.

## In production

Teams wire the runner into CI with pinned versions and a ceiling, keep baseline results from the main branch, compare per case with must-pass rules, publish a short summary with failures first, run ablations on a schedule, keep an override process with accountability, and review the gate's decisions regularly.

## Interview angles

- "What exit codes does the plugin eval runner use?" 0 pass, 1 suite failure, 2 partial, 130 interrupted, 143 terminated.
- "How do you stop an eval run costing too much?" A hard cost ceiling, fewer runs on pull requests, and cached baselines.
- "Why compare per case rather than overall scores?" Totals hide swaps; a change can fix some cases and break others with the same mean.
- "What is risky about running plugin evals in CI?" The suite and plugin run as the user, so isolate the environment and only trust code you have reviewed.
- "How do you choose the tolerance?" From the run-to-run variation of the baseline, measured by repeated runs.
