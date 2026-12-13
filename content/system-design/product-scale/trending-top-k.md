## Questions to ask first

Trending over what window and for which region, how exact must counts be, how fresh the list, and what may never appear on it?

## Requirements

"Show the top 10 hashtags in the last hour, per country." A classic that tests streaming, approximation and windows.

**Functional:** top-K items over sliding windows (1 minute, 1 hour, 1 day), per region or globally.

**Non-functional:** results refreshed within seconds to a minute; approximate counts acceptable if the ranking is right; very high event rate; resistant to manipulation.

## Numbers

1M events/s with 100M distinct keys per day. An exact hash map of counters is 100M × ~50 bytes = 5 GB **per window per region**, and sliding windows multiply it. Approximation buys orders of magnitude.

## Exact first

State the exact design before approximating: partition events by key, count per partition, take each partition's top K, merge. It is correct because every occurrence of a key lands on one partition, so the global top K is among the local top Ks. If you partition randomly instead, that property is lost.

## Count-Min sketch and a heap

A Count-Min sketch is *d* rows of *w* counters. Each event increments one counter per row, chosen by *d* hash functions; an estimate is the **minimum** across rows.

- It only ever **overestimates**, because collisions add.
- Error is at most about εN with probability 1−δ when w ≈ e/ε and d ≈ ln(1/δ). With w = 2,000 and d = 5, that is 10,000 counters for ε ≈ 0.14% of total volume.
- Sketches with the same shape **merge** by adding counters, so partitions and time buckets combine cheaply.

The sketch cannot list keys, so keep a min-heap of the K largest candidates seen, updated as estimates change. **Space-Saving** is an alternative that tracks only a fixed set of counters and is often more accurate for top-K.

## Windows

- **Tumbling:** reset every hour. Simple, jumpy results.
- **Sliding by buckets:** keep one sketch per minute; the last hour is the sum of 60. Expiry is dropping the oldest, which counter subtraction handles cleanly.
- **Decayed counts:** multiply old counts down continuously; "trending" then favours recent activity.

## Trending is not popular

The most frequent terms are always the same everyday words. Trending means **unusual**: compare the current rate with a baseline for that term.

```
score = (current − expected) / sqrt(expected + c)
```

The constant stops tiny terms with two mentions from winning. Keeping baselines only for candidates keeps state small.

## Architecture

Events → log partitioned by key → stream processors (sketch and heap per partition and window) → aggregator merges per region → result cache → API. Raw events also go to the warehouse, where a batch job recomputes exact numbers to check the approximation.

## Deep dive: hot keys and skew

One viral tag can be a large share of all events and overload one partition. Pre-aggregate at the producers (send "tag, 500" once a second), or split a hot key across sub-partitions and add them in the aggregator. Both rely on counts being mergeable.

## Manipulation

Count **distinct users**, not events, so one account posting a thousand times counts once. HyperLogLog estimates distinct counts in a few kilobytes and also merges. Add rate limits, account quality weighting and a review queue for sensitive topics.

## API, data model and an example

```
GET /trends?region=IN&window=1h        → [{term, score, count, delta}]
sketch(region, partition, minute) → counters[d][w]
candidates(region, window)        → [(term, estimate, baseline)]
```

An event "used #monsoon from IN" goes to the partition for that term. The processor increments the current minute's sketch, reads the estimate and updates the heap. Every ten seconds it emits its top 100; the aggregator merges partitions, subtracts expired minutes, scores against the baseline, removes blocked terms and writes the list to a cache that the API reads. A term with a steady 10,000 an hour scores near zero; one going from 50 to 2,000 ranks first.

## Failure modes, rollout and cost

| Failure | Effect | Response |
|---|---|---|
| Processor restart | window partly lost | checkpoint state, replay from the log |
| Lagging stream | old trends | alert on event-time lag |
| Late events | slight undercount | allow lateness, then drop |
| Skewed partition | backlog | pre-aggregate, split |

Run a new scoring formula in shadow and compare lists before showing it; users and journalists notice odd trends. Cost is small compared with the event transport.

## Going deeper: error, memory and what to show

Work the sketch numbers. With 3.6B events an hour, an error bound of 0.01% of volume is 360,000 counts, needing width about 27,000 and depth 5: 135,000 counters, about 1 MB. A term trending at 5 million is measured well; a term at 100,000 is not, which is fine because it will not make the list. If small regions need precision, give them their own sketches, sized to their traffic.

Sixty one-minute buckets of 1 MB per region is 60 MB; 200 regions is 12 GB. That is the real memory cost, so roll quiet regions into coarser buckets.

**Processing order matters.** Use event time with a watermark so a delayed batch of events lands in the right minute, and make the emit step idempotent so a replay after a crash does not publish a different list.

## Product rules that change the design

Near-duplicates (#Monsoon, #monsoon2026, "monsoon") should be clustered before ranking, which needs a normalisation step and an offline clustering job. Some terms must never trend: keep a fast block list consulted at read time so removal is instant. Show why something is trending (a sample post), which requires storing a few representative ids per candidate.

## Debugging a strange trend

A nonsense phrase tops the list. Find out why it counted: total volume, the baseline it was compared with, how many distinct accounts contributed, their age and network spread, and whether one client or campaign produced most of it. Common causes are a brand-new term with a near-zero baseline (any volume looks like an explosion), a bot network, a bug that double-counted a partition after a restart, or a change in tokenisation that created a "new" term. Guard with a minimum count of distinct users, smoothing on the baseline, and deduplication per user per window.

Keep the inputs to each published list so that the question can be answered tomorrow.

## Windows and lateness

State the window precisely. A sliding hour updated every minute is built from sixty one-minute buckets: add the newest, drop the oldest. Events arrive late, especially from mobile devices, so decide whether they are counted in the window of their event time, with a grace period, or ignored. For trends a small loss is acceptable and simplicity wins; say so. After a restart, the job should rebuild its windows by replaying the log, and publish nothing until it has, instead of showing a list computed from two minutes of data.

## Merging across partitions

Each partition keeps its own sketch and candidate heap. Sketches of the same size and hash functions add together, which is what makes this scale. The top items of the whole stream may not be in the top of any single partition if traffic is split at random, so either keep more candidates per partition than you publish, or partition by term so that each term's count lives in one place. The first balances load; the second makes merging exact and creates hot partitions. Name the trade.

## Human and policy layer

A trending list is published by the company, and people treat it as endorsement. Filter prohibited content and personal names in sensitive contexts, allow reviewers to suppress an item quickly, label why something trends where possible, and keep a record of interventions. Personalised or regional lists reduce manipulation impact and multiply the computation, so choose the granularity and state the cost.

## Arguing exact against approximate

Exact counting with a hash map per window is feasible for millions of distinct terms and becomes expensive for billions of keys with many windows. A sketch bounds memory and overestimates, which matters for rare terms and not for leaders. If the interviewer's numbers fit in memory, say exact counting is fine and simpler. Choosing the sketch only when the arithmetic requires it is the better answer.

## Harder follow-ups, answered

**Top trends for any custom time range.** Store sketches and candidates per minute and merge them for the range, with coarser buckets for older data.

**How do you evaluate the list?** Reviewer judgement on samples, click-through, and how often items are removed for abuse.

## The two-minute answer

"Events flow to stream processors that keep bucketed sketches and candidate heaps, merge them each minute, compare with a baseline, filter abuse and publish a cached list."

## Follow-up questions

**Top K for any arbitrary time range?** Store per-minute sketches and merge; roll up into hours and days to bound the number merged.

**Exact counts for the displayed items?** Maintain exact counters for just the current candidates, or query the warehouse.

**Why not sort in the database?** A group-by over billions of rows per refresh is far too slow and expensive.

**Personalised trends?** Compute per community or region, then filter by interest; per-user windows would not scale.
