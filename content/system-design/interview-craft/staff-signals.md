## The bar moves at staff level

At senior level, a strong design interview means producing a correct, scalable design with sound trade-offs. At **staff and principal** level, that's the baseline. Interviewers are now asking: *would I trust this person to set technical direction for several teams on an ambiguous, high-stakes problem?* The signals shift from "knows the components" to **judgment, scope and leadership**.

## Signal 1: shaping an ambiguous problem

Staff candidates don't just collect requirements; they **frame** the problem.

- Ask what the business is trying to achieve: "Is the goal engagement, revenue per user, or reducing support load? That changes what we optimise."
- Identify the **few requirements that drive the architecture** (e.g. "the 50 ms budget and EU residency are the hard constraints; everything else is flexible").
- Propose a **phased scope**: an MVP that proves the riskiest assumption, and a path to the full system.
- Make explicit assumptions and move on, rather than waiting for the interviewer to fill gaps.

## Signal 2: driving the discussion

You lead; the interviewer follows and probes. Set the agenda ("I'll sketch the end-to-end flow, then I'd like to go deep on the fan-out and the consistency of counts, since those are the riskiest parts. Does that match what you'd like to see?"). Manage the time. Bring up the hard parts yourself before being asked.

## Signal 3: depth where it matters

Go deep on the **riskiest** parts, with numbers and failure cases, and stay light on solved problems. Saying "the load balancer layer is standard; I'll skip it" is a positive signal. Show you've *operated* such systems: hot partitions, thundering herds, retry storms, backfills, schema migrations, GC pauses, noisy neighbours.

## Signal 4: operability, from day one

Staff engineers design for **running** the system, not just building it:

- SLOs and what's measured; alerting on burn rate.
- Failure modes and blast radius: what happens when each dependency fails; cells and graceful degradation.
- Deploy and migration strategy: how do we roll this out without downtime, and how do we roll back?
- Data lifecycle: retention, deletion, backups, restores that are actually tested.

## Signal 5: cost and efficiency

Estimate the dominant cost and the levers that move it. Express **unit economics** ($ per user, per request, per GB). Know when a cheaper, simpler design is the better business decision, and when to spend more for reliability.

## Signal 6: evolution over time

Real systems change. Strong candidates explain:

- What the design looks like at **today's scale vs 10× and 100×**, and which parts would have to change first.
- Which decisions are **one-way doors** (data model, partition key, APIs, IDs) and deserve the most care.
- How to **migrate** from the current state (strangler fig, dual writes, backfills, shadow traffic), not just the green-field end state.

## Signal 7: organisational awareness

Architecture and organisation shape each other.

- Service and data ownership: which team owns what, and where the interfaces are.
- Platform vs product: what should be a shared capability (identity, feature store, deployment) and what should stay in a team.
- Build vs buy, considering team skills and hiring.
- Rollout across teams: standards, paved roads, communication of breaking changes.

Mention these briefly and concretely. You're showing that you think about the people who build and run the system, not giving a management lecture.

## Signal 8: communicating like a technical leader

- Clear structure and crisp summaries ("Three decisions matter here…").
- Trade-offs with explicit criteria and conditions to revisit.
- Comfort saying "I don't know the exact number; here's how I'd find out, and here's how the design changes either way."
- Making the interviewer's job easy: written assumptions, labelled diagrams, explicit decisions.

## Senior vs staff answers, side by side

| Topic | Strong senior | Staff |
|---|---|---|
| Requirements | lists functional and non-functional requirements | identifies the 2–3 that drive the architecture and proposes phases |
| Scaling | shards the database by user id | explains the hot-shard risk, resharding plan, and when sharding becomes necessary |
| Reliability | adds replicas and retries | defines SLOs, blast-radius limits, degradation modes, retry budgets |
| Cost | mentions caching to save money | estimates the dominant cost and unit economics; trades cost for reliability explicitly |
| Delivery | describes the target architecture | describes the migration path, rollout, and team ownership |

## Common ways staff candidates underperform

- Spending 25 minutes on boxes and arrows anyone could draw, leaving no time for the hard parts.
- Waiting to be asked about failures, cost or migration.
- Over-engineering (multi-region active-active for an internal tool) without connecting it to requirements.
- Never committing to a decision ("it depends") without saying what it depends on and choosing.

## What to practise

Run mock interviews in this app and grade yourself on these signals specifically: did I frame the problem, set the agenda, go deep on the riskiest part, cover operations and cost unprompted, and describe evolution and migration?
