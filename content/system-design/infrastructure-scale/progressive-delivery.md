## Questions to ask first

What is being released, which signals show harm, how quickly must rollback happen and what cannot be reverted?

## Requirements

"How would you deploy to a global fleet safely?" or "Tell me how you'd prevent the next outage." At staff level this is asked as often as any product design.

**Functional:** ship binaries, configuration and schema changes; detect harm; stop and roll back automatically; audit who changed what.

**Non-functional:** frequent releases; small blast radius; rollback in minutes; works while parts of the company are broken.

## Numbers

Say a release raises errors to 20% of requests. To everyone, the error rate is 20%. To a 5% canary, overall errors are about 1%. **The exposed fraction is the lever**: blast radius ≈ fraction exposed × time to detect and revert. Google's SRE workbook uses this arithmetic, and notes that binary and configuration pushes trigger most incidents.

## The pipeline

1. Build once; promote the same artefact everywhere.
2. Pre-production tests and replayed traffic.
3. **Canary:** a few hosts in one zone.
4. One zone, one region, then waves, growing each time.
5. Bake time between waves.
6. Automated analysis at each gate; rollback on failure.

Never deploy to all regions at once, and avoid weekends and peaks for risky changes.

## Deep dive 1: judging a canary

Compare canary with a **control group running the old version at the same time**, not with yesterday: traffic differs by hour and day.

- Choose a handful of user-facing signals: error rate, latency percentiles, crash rate, a business metric. About a dozen at most.
- Check against absolute SLOs too, since both groups can degrade together.
- Small canaries are statistically noisy; make it large enough to see the failure you fear.
- Metric windows longer than the canary dilute the signal.
- Run one canary per service at a time or signals mix.

Shared dependencies can hide damage: a canary that hammers a database hurts the control group too.

## Deep dive 2: rollback must always work

- Keep the previous version deployable and fast.
- **Expand, migrate, contract** for schemas: add the new column, write both, backfill, switch reads, only later remove the old one. Every step is reversible and old code still runs.
- Data formats need forward compatibility: old code must tolerate what new code wrote.
- Separate **deploy** from **release**: ship dark behind a flag, then turn it on by percentage. Turning a flag off beats redeploying.

A change you cannot roll back deserves a design review of its own.

## Deep dive 3: other strategies

| Strategy | Good for | Cost |
|---|---|---|
| Rolling | stateless services | mixed versions for a while |
| Blue/green | instant switch back | roughly double capacity |
| Shadow traffic | testing rewrites | must neuter side effects |
| Ring deployment | clients and OS | slow |

Mobile apps cannot be rolled back. Gate features on the server and keep a minimum supported version.

## Deep dive 4: incidents

When it breaks anyway:

1. **Mitigate first**: roll back, drain a region, shed load. Diagnosis comes later.
2. One incident commander; separate roles for fixing and communicating.
3. Keep a timeline.
4. Blameless review: ask what made the mistake possible and easy, not who made it.
5. Actions that change the system (a guardrail, a test, a smaller blast radius), with owners.

The recovery tools must not depend on the thing that is down.

## Failure modes

| Failure | Effect | Defence |
|---|---|---|
| Canary misses it | wide outage | representative traffic, longer bake |
| Slow leak | fails days later | long-running canary, resource trends |
| Rollback fails | extended outage | rehearse rollbacks |
| Config skips the pipeline | instant global harm | same stages for config |
| Automation misfires | mass restarts | rate limits and a stop button |
| Metrics pipeline lags | blind promotion | fail closed on missing data |

"No data" must never count as healthy.

## Rollout, operations and cost

Measure deployment frequency, lead time, change failure rate and time to restore. Error budgets set the pace: budget left means ship; budget gone means slow down and fix.

Safety costs time and spare capacity. Offer tiers by risk rather than one slow path everyone works around.

## In production

Google's *SRE Workbook*, chapter on canarying releases, covers canary versus control, metric selection, the pitfalls of before/after comparison and blue/green or traffic teeing.

## Debugging a rollout that looked healthy

A release passes every stage and causes an incident at full scale. Typical reasons: the canary received unrepresentative traffic, the problem needed load or time to appear (a slow memory leak, an exhausted connection pool), the metric compared was a global average that hid one endpoint or customer, or the change altered data that old code later read. Compare canary with a control group started at the same moment, hold each stage long enough to cover slow failures, include saturation signals, and treat database and message format changes as separate, backward compatible steps: expand, migrate, then contract. Flags should have owners and removal dates.

## Harder follow-ups, answered

**The change cannot be canaried, such as a schema change.** Make it backward compatible in steps, dual write, verify, switch reads and remove the old path last.

## The two-minute answer

"Ship the artefact once, expose it in stages by cohort and flag, compare canary with control on user and saturation signals, and roll back automatically."

## Follow-up questions

**A change is safe per server but harmful fleet-wide (a new query pattern).** Canary cannot show it; load-test, ramp by percentage and watch the dependency's headroom.

**Urgent security patch?** A faster lane with fewer waves, not zero; pre-agreed, logged.

**How do you canary a database?** Upgrade a replica first, shadow reads, then fail over; keep a way back before any format change.

**How do you know your automation works?** Inject a deliberately bad release into a test cell and confirm it is caught.


## A release, end to end

A new version of a payments service ships.

1. The pipeline builds one artefact and runs tests, including a replay of recorded traffic with side effects stubbed.
2. It deploys to two hosts in one zone and waits for them to serve real load.
3. Analysis compares them with two hosts restarted on the old version at the same moment, so cold caches affect both.
4. Waves follow: one zone, one region, then the rest in groups, each with a bake period long enough to include a traffic peak for risky changes.
5. The new feature is still off. Product turns it on for 1% of users with a flag and watches business metrics.

If anything trips, promotion stops and the previous artefact is restored automatically. A person decides whether to retry, not whether to roll back.

## A schema change, safely

Renaming a column `name` to `full_name`:

| Step | Code | Data |
|---|---|---|
| 1 | unchanged | add `full_name` |
| 2 | write both, read old | |
| 3 | | backfill in small batches |
| 4 | write both, read new | verify equality |
| 5 | write new only | |
| 6 | | drop `name`, days later |

Each step can be reverted without losing data. Skipping steps saves a day and risks an outage that cannot be rolled back.

## Error budgets

An objective of 99.9% allows about 43 minutes of failure a month. A bad release that burns 20 minutes spends half of it. Publish the burn, and agree in advance that an exhausted budget pauses feature releases for that service. The agreement matters more than the number.

## Reducing blast radius structurally

Stages limit the damage of one change; **cells and regional isolation** limit it even when stages fail. Ask of any shared component: if it is wrong everywhere at once, what happens? Global configuration, certificates, authentication and DNS are the usual answers, and each deserves slower rollouts and a tested way back.

## What a staff engineer is asked

"Your team ships 30 times a day and had three outages last quarter. What do you do?" Look at the data first: what triggered them, how long detection and rollback took. Then pick the largest lever, often automated canary analysis or making rollback one action, and set a measurable target, rather than adding approvals that slow every change.


## Testing before production

No test environment matches production traffic, data size and dependency behaviour. So layer them: unit and contract tests for interfaces, load tests for capacity, replay or shadow traffic for behaviour differences, then canary for reality. Compare responses from old and new code on shadow traffic and investigate every difference; this is how large rewrites are de-risked.

## Freezes and emergencies

Change freezes around big events reduce risk and also pile changes up into a larger, riskier release afterwards. Keep them short. For emergencies, have a documented fast path that skips bake time but never skips the canary, requires a second person and is reviewed the next day.

## Signs of an immature pipeline

Manual approvals that nobody reads, rollbacks that require rebuilding, dashboards a human must watch to promote, and alerts that fire during every deploy. Each is a concrete, fixable item to name when asked how you would improve reliability.
