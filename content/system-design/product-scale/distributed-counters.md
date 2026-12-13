## Questions to ask first

How exact and how fresh must each count be, can it decrease, and does money depend on it?

## Requirements

"Count views and likes on every video." Tiny feature, hard at scale: heavy writes, hot keys and arguments about accuracy.

**Functional:** increment on view or like; read the count; a user can like once and undo it; analytics by time.

**Non-functional:** millions of increments a second; reads far more frequent; count visible within seconds; never lose likes; views may be approximate until audited.

## Numbers

2M view events/s at peak. A single database row manages perhaps a few thousand updates a second because they serialise on a lock. A viral video can receive 100k views a second by itself: **one row can never take it**.

## Options, from simple to scaled

1. `UPDATE counts SET n = n + 1`: correct, collapses on hot rows.
2. **Sharded counter:** N rows per item, increment a random one, sum on read. Spreads contention; reads cost N.
3. **In-memory increment** with periodic flush: fast; loses the unflushed part on crash unless the events are also logged.
4. **Event log plus aggregation:** write each event to a partitioned log; consumers aggregate in small windows and add the batch to the store.

Option 4 is the usual answer for views: 100k increments collapse into one write per second.

## Architecture

Client → collector → log (partitioned by item) → aggregators → counter store; counter reads served from cache. Raw events also land in cheap storage for audit and recomputation.

## Deep dive 1: exactly-once counting

The aggregator may crash after writing a batch and before committing its offset, then write it again. Make the write idempotent: store with each counter the **last offset applied** per partition, and apply a batch only if its offsets are newer, in one atomic operation.

```
UPDATE counts SET n = n + :delta, applied = :end
 WHERE item = :id AND applied < :end
```

Client retries are deduplicated by an event id within a time window.

## Deep dive 2: likes are not views

A like is **state**: (user, item) with a unique key. That table is the truth; the count is derived.

- Insert or delete the row; only if it changed, emit +1 or −1.
- "Did I like this?" is a point lookup sharded by user.
- "Who liked this?" needs a second index sharded by item.

Periodically recount from the truth table to correct drift.

## Deep dive 3: validity and fraud

A view usually needs a minimum watch time and passes bot filters. So publish two numbers internally: a fast provisional count and a validated count from a slower pipeline that removes abuse. The displayed number can be the provisional one, adjusted as validation catches up. Say which number pays creators: the validated one.

## Deep dive 4: reading hot counts

Cache the count with a one-second lifetime, or push increments into the cache from the aggregator. Display rounding ("1.2M") hides small inconsistencies and reduces churn. The one person who must see their own change is the liker: update their view optimistically.

## Unique viewers

Exact distinct counting needs the set of users. HyperLogLog gives about 1–2% error in kilobytes and merges across hours and regions. Use exact sets only where money depends on it.

## Multi-region

Count in each region and add them up: each region owns its own slot and replicates it, and the total is the sum. This is a grow-only CRDT counter and needs no coordination. Unlikes need a second set of slots for decrements.

## API and data model

```
POST /videos/{id}/view   {event_id, watched_ms}
PUT  /videos/{id}/like    DELETE /videos/{id}/like
GET  /videos/{id}/stats                → {views, likes, liked_by_me}
likes(user_id, video_id, at)   PK(user_id, video_id)
counts(video_id, views, likes, applied_offset[partition])
views_by_minute(video_id, minute, n)
```

A view event is checked at the collector, appended to the log, deduplicated by event id, summed with others for a second and written once. Interview pacing: start with the single-row design, name the exact rate at which it breaks, and add one technique at a time; that shows judgement better than opening with the final architecture.

## Failure modes, rollout and cost

| Failure | Effect | Response |
|---|---|---|
| Aggregator crash | delayed counts | resume from offset, idempotent apply |
| Hot partition | lag for one item | pre-aggregate at collectors, split key |
| Store down | counts freeze | serve cache; log retains events |
| Bad deploy miscounts | wrong totals | recompute from raw events |

Keeping raw events is what makes mistakes repairable. Migrate by dual-running the new pipeline and comparing totals per item before switching reads.

## Going deeper: the storage engine choice

A counter store takes many small updates to existing keys. A log-structured store absorbs writes well but offers weak read-modify-write; its native counter types are not idempotent, so a retried increment double counts. A relational store gives conditional updates and is fine once windowed aggregation has cut the write rate by orders of magnitude. An in-memory store is excellent as a cache and risky as the only copy.

So a sound stack is: log for durability, aggregator for compression, relational or key-value store with conditional writes as truth, memory cache for reads.

## Hot item walkthrough

A premiere draws 500,000 views a second on one video. Collectors pre-sum for 200 ms before appending, so the log sees a few hundred records a second per collector instead of one per view. The partition for that video has one aggregator, which writes once a second. The database sees one update per second for the hottest item on the site: the problem disappeared through two layers of batching, not through a bigger database.

The cost is freshness of about a second or two, which no user notices.

## Reconciliation

Nightly, recount likes from the truth table and views from raw events; compare with the live counters; fix differences above a threshold and alert if they are large, since that means a pipeline bug.

## Debugging a wrong count

"My video lost ten thousand views." First establish what the number is: an approximate, cached, filtered count. Then trace it. Were events received? Were some removed later as invalid, which makes a count go down? Is the displayed value a stale cache, or from a replica in another region? Did a shard of a split counter fail to be included in the sum? Each shard's value and the last aggregation time should be visible to an operator, and the raw event log should let you recompute any counter exactly.

Make monotonicity a deliberate choice. Users find a falling count confusing, yet removing fraud requires it. Some systems apply corrections in batches and avoid showing decreases between refreshes. State the rule.

## Choosing precision per use

Not every counter deserves the same design. A like shown to the person who clicked it must reflect their own action at once, which can be done in the client or by a read of their own state. A total view count can lag by a minute and be rounded. A count that affects payment needs deduplication, an audit trail and exact recomputation. Classifying counters before designing saves a great deal of cost, and interviewers look for it.

## Operating the pipeline

Watch consumer lag, since it is the age of the number on screen. Watch hot keys and split them automatically when a key's write rate crosses a threshold, merging again when it cools. Splitting is easy to do and easy to get wrong on read: the list of shards for a key must be versioned so that readers never miss one during a change. Keep a reconciliation job that periodically rewrites totals from the durable log, which repairs the drift that retries and partial failures introduce.

## Arguing the alternatives

A single database row with an atomic increment is correct and simple, and handles a surprising load. Sharded counter rows extend it. A stream aggregated in windows reduces writes by orders of magnitude for hot keys and adds lag. In-memory counters with periodic flush are fastest and lose the unflushed interval on a crash. Give the write rate at which you would move from one to the next, and keep the simplest for the long tail, which is almost every key.

## Harder follow-ups, answered

**Count unique viewers for a billion videos.** A HyperLogLog per video, a few kilobytes at most and far less when sparse, mergeable across time and regions, with about one percent error.

**Two regions both accept likes.** Keep a per-region counter and sum them, a grow-only counter CRDT; removal needs a second one for decrements and per-user state.

## The two-minute answer

"Events are logged, aggregated in small windows and added to stored totals, with hot keys split into shards, cached reads, deduplication where money depends on it and reconciliation from the log."

## Follow-up questions

**How fresh must the number be?** Ask. Seconds lets you batch; strict immediacy forces the expensive design for no user benefit.

**Counts for "views in the last hour"?** Keep per-minute buckets and sum them.

**A count went backwards on screen. Why?** Reads hit caches or replicas of different ages; pin a user to one, or never display a value lower than last shown.

**What would you do at 10× smaller scale?** A sharded counter in the database, and nothing else.
