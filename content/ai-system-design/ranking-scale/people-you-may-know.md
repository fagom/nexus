## Questions to ask first

Is the graph mutual or follow-based, which signals has the member consented to, and what counts as success: invitations sent, accepted, or later interaction? Are there regions or age groups where certain signals are off limits?

## Requirements

"Suggest people to connect with or accounts to follow." A graph recommendation problem, with privacy as a first-class constraint.

**Functional:** ranked suggestions with a reason ("12 mutual connections"); hide and block; refresh.

**Non-functional:** read in milliseconds; freshness within hours (seconds after a new connection is nice); never suggest what would reveal private information.

## Numbers

1B users with 500 connections each. Friends-of-friends is 500 × 500 = **250,000 candidates** per user, with duplicates. Computing that per request is too slow; computing it for everyone daily is a large but ordinary batch job. Precompute, and compute fresh only for active users and recent changes.

## Candidate generation

- **Friends of friends**, counted by number of mutuals (weighted down for very popular mutuals: sharing a celebrity says little).
- Shared school, workplace, group or location.
- **Graph embeddings:** nearest neighbours of the user's vector. PinSage and TwHIN are examples of learning embeddings on very large graphs.
- Interactions: profile views in the other direction require care.

A classic weighting is Adamic–Adar: sum over mutuals of 1 / log(their degree).

## Ranking

A model predicts P(request sent) **and** P(accepted), since unwanted requests are harm. Features: mutual count and strength, shared attributes, recency, activity of the candidate, earlier dismissals. Also value the recipient: showing only the most popular people floods them.

## API and data model

```
GET /suggestions?limit=20          POST /suggestions/{id}/dismiss
edges(user, friend, since)         candidates(user, candidate, score, reasons, computed_at)
dismissed(user, candidate)
```

## Architecture

Offline: graph jobs compute candidates and embeddings → ranker scores → store per user. Online: read the list, filter (already connected, blocked, dismissed, deactivated), lightly re-rank with fresh signals. A streaming path adds candidates right after a new connection.

## Deep dive 1: the expensive join

Friends-of-friends is a self-join of the edge table. Skew is the problem: a node with a million edges produces 10¹² pairs. **Sample** neighbours of high-degree nodes, cap contributions, and treat celebrities separately. Say this unprompted.

## Deep dive 2: privacy

Suggestions can leak: that two people are connected to the same therapist, or that someone searched for you. Exclude sensitive sources, require multiple signals before surfacing a link from contacts, respect visibility settings, and never explain with information the viewer cannot already see.

## Deep dive 3: evaluation

Accept rate, connections that lead to later interaction, and guardrails: ignored requests, blocks and reports. Because users affect each other, ordinary A/B tests are contaminated: randomise by graph **cluster**.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Stale candidates | suggests existing friends | filter at read |
| Blocked user suggested | serious trust failure | check blocks on every read |
| Hub skew | job fails or runs for days | sampling, caps |
| Popularity bias | same accounts everywhere | diversity, fairness |
| Privacy leak | harm | source allow-list, review |

## Rollout, operations and cost

Test new sources in shadow and review reasons shown. Watch job runtime, coverage (users with enough suggestions) and complaint rates. Cost is the batch graph computation; compute more often only for active users.

## Going deeper: new users

No edges yet. Use signup information, optional contact upload with clear consent, and popular or local accounts, then switch to graph signals after the first few connections, which happen in the first session and predict retention.

## Interview pacing

Numbers for friends-of-friends, then candidates, ranking with acceptance, serving, privacy.

## Worked capacity

For 1B users, suppose sampling caps each user at 200 neighbours for the join: at most 40,000 two-hop paths per user, 4×10¹³ in total. Spread over a large batch cluster this is hours of work, which is why it runs daily for active users only (perhaps 300M) and incrementally for new edges.

Store the top 200 candidates per user with reasons: 300M × 200 × 20 bytes is about 1.2 TB in a key-value store, read by user id.

## Why the recipient matters

A request has two sides. Score P(send) × P(accept | send), and penalise recipients already receiving many requests. Otherwise a few popular people are suggested to everyone, their inboxes fill, and acceptance falls across the product.

## Directed graphs

For follows, two-hop signals weaken and interest embeddings dominate: suggest accounts whose audiences resemble yours, with a cap per topic so suggestions stay varied.

## Debugging and monitoring

The headline metric, invitations accepted, can rise while the product gets worse, so watch several things together: acceptance rate, the share of invitations ignored or reported as "I don't know this person", invitations per sender, and whether new connections go on to interact. A change that pushes more sends and lowers acceptance trains users to ignore the module and makes recipients distrust the network.

When the module goes empty or stale for some users, trace the pipeline: did the offline candidate job finish, is its output loaded for this partition, were candidates removed by filters (already connected, dismissed, blocked), and did the ranker time out? Serve the last good candidate list when a job fails and alert on its age, since day-old suggestions are far better than none.

## Scaling the graph work

Candidate generation by two hops explodes around well-connected members: a person with a few hundred connections, each with a few hundred, reaches tens of thousands of names, and a public figure makes it millions. Cap the fan-out per intermediate node, sample from very large neighbourhoods, and discount shared connections through hubs, because sharing a connection with someone who knows everybody says little. The Adamic–Adar weighting, one over the logarithm of the intermediary's degree, expresses this in a line and is a good thing to name.

Running the whole computation daily for every member wastes work, since most neighbourhoods did not change. Recompute incrementally for members whose graph changed or who are active, and on demand for someone who has not visited in months.

Partitioning matters as much as the algorithm. A join across randomly placed edges ships most of the data over the network. Partitioning by community, so that connected members sit together, keeps much of the traversal local at the price of uneven partitions.

## Trust and safety cases to raise

This feature can cause real harm, and naming the cases is what distinguishes a senior answer. Suggesting a therapist's other patients to each other, revealing that two people share a phone contact, resurfacing a blocked or estranged person, or exposing that someone visited a profile are all leaks. Decide which signals may generate candidates and which may only rank candidates found another way. Honour blocks in both directions at generation and again at serving, delete uploaded contacts when the user withdraws consent, and be able to answer "why am I seeing this person?" with a reason that does not reveal another member's private data.

Abuse runs the other way too: fake accounts want to be suggested, because an accepted connection gives them access and credibility. Exclude accounts with poor trust scores from candidacy and rate-limit invitations.

## Alternatives to argue

A pure heuristic (mutual count, same employer, same school) is cheap, explainable and a strong baseline. A graph neural network or learned node embeddings capture structure the counts miss and cost more to train, refresh and debug. A sensible path ships the heuristic with logging, adds a learned ranker on top of it, and adds embedding-based retrieval only when it finds people the existing sources cannot. State what measurement would justify each step.

## Harder follow-ups, answered

**A new member has no connections. What do you show?** Use what was given at sign-up: employer, school, location and, with clear consent, contacts. Ask them to add one or two connections, since a single edge unlocks two-hop candidates, and recompute immediately rather than waiting for the nightly job. Track time to the first few connections, because it predicts whether people stay.

**How do you handle a member with millions of followers?** Do not expand two hops through them. Down-weight or cap their edges as evidence, and treat following them as an interest signal instead of an acquaintance signal.

**Acceptance rises but complaints rise too. What is happening?** Probably a segment is receiving suggestions that are accurate and unwelcome, or recipients are flooded with invitations. Break both metrics down by signal source and by recipient, cap invitations received per day, and remove or demote the source that drives complaints even if it helps the headline number.

**How would you test a new candidate source?** Measure how many suggestions it contributes that no other source found, and their acceptance and report rates, then ramp it. Network effects mean treatment spills into control, so consider randomising by cluster.

## The two-minute answer

"Candidates come from two-hop neighbours, shared employers, schools and communities, computed incrementally offline with fan-out caps and hub discounting. A ranker predicts both that the invitation is sent and accepted, and the list respects dismissals, blocks and invitation limits. Privacy decides which signals may generate a suggestion at all. I serve precomputed lists with real-time filtering, watch acceptance and complaint rates together, and keep fake accounts out of candidacy."

## Follow-up questions

**Real-time after accepting a request?** A stream job adds the new friend's friends as candidates within seconds.

**Follow versus friend graphs?** Directed graphs favour interest signals over mutuals.

**Why not one model over all users?** Retrieval narrows first; scoring every pair is 10¹⁸.
