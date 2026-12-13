## Questions to ask first

Which dimensions do advertisers query, how soon must numbers appear, and which figure is used for billing?

## Requirements

"Aggregate ad clicks for billing and dashboards." Money is involved, so **duplicates and losses both cost something**, unlike a like counter.

**Functional:** ingest impressions and clicks; join each click to its impression; aggregate by ad, campaign and minute; serve queries; feed budgets and billing.

**Non-functional:** dashboards within a minute; billing exact and auditable; survives a data centre failure; handles late and duplicate events.

## Numbers

10 billion impressions and 100 million clicks a day: about 120k impressions/s average, several times that at peak. At 1 KB each, 10 TB a day of raw events. Aggregates by (ad, minute) are tiny by comparison.

## Architecture

Collectors → durable log → stream job (dedupe, join, window) → aggregate store for queries. In parallel, raw events → object storage → batch job that recomputes the day and **reconciles**.

Two outputs with different promises: fast and near-exact for dashboards and pacing; slow and exact for invoices.

## Deep dive 1: deduplication

Every click carries a unique id minted when it happened. The pipeline must count each id once despite client retries, log redelivery and job restarts.

- Within the stream job, keep seen ids in keyed state for a window of hours.
- Make the sink idempotent: write aggregates keyed by (ad, window) as **replacements**, not increments, so re-running a window is safe.
- Checkpoint state and input offsets together, so recovery resumes consistently.

"Exactly once" is the result of at-least-once delivery plus these.

## Deep dive 2: joining clicks to impressions

A click may arrive seconds or hours after its impression, and occasionally **before** it, from another path.

- Keep impressions in a store keyed by impression id with a lifetime longer than the attribution window.
- On a click, look up; if missing, retry later from a delay queue.
- Give up after the window and count the click as unattributed.

Google's Photon paper describes this problem in their ad system: joining query and click streams across data centres, with no duplicates at any point and near-complete results in real time.

## Deep dive 3: time and windows

Aggregate by **event time**: when the click happened. A **watermark** says "probably everything before T has arrived". Close a window when the watermark passes, but accept late events for a grace period and emit corrections. Events later than that are handled by the batch path.

Don't trust client clocks for billing; record server receive time too and bound the difference.

## Deep dive 4: hot ads

One campaign during a major event dominates a partition. Key by (ad, random bucket) for the first aggregation stage and combine in a second. Counts are additive, so this is free of semantic cost.

## Fraud and validity

Filter known bots at ingestion, apply rate and pattern rules in the stream, and run heavier detection in batch. Invalid clicks are **marked, not deleted**, so decisions can be reviewed and reversed, and advertisers credited.

## API and data model

```
event: {event_id, type, impression_id, ad_id, campaign_id, user_hash, event_ts, recv_ts, valid}
agg(ad_id, minute, impressions, clicks, spend)   PK(ad_id, minute)
GET /reports?campaign=&from=&to=&group_by=ad|country
```

A click: the collector stamps it and appends it to the log; the job drops duplicates by event id, finds the impression, marks validity, adds it to the window for its event time and, when the watermark passes, writes the row for (ad, minute) with replace semantics. Budget pacing reads these rows; billing reads the nightly recomputation.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Stream job restarts | replay | checkpoints, idempotent sink |
| Region lost | delayed totals | replicated log, failover, reconcile |
| Late flood after an outage | wrong dashboards | corrections; batch is truth |
| Schema change | parse failures | schema registry, dead-letter queue |
| Join store loses data | unattributed clicks | replay impressions from raw storage |

## Rollout, operations and cost

The key checks: difference between stream and batch totals, event-time lag, share of unattributed clicks, duplicate rate. Alert on the first; it is your correctness monitor. Deploy a new job version beside the old reading the same log and compare output before switching.

Cost is storage and shuffle. Use columnar formats, roll minute data into hours, and expire raw data according to legal and billing needs.

## Budget pacing

Advertisers set a daily budget. The ad server needs spend **now**, so it reads the fast path and stops serving slightly early to absorb delay. Overspend is usually the platform's cost, which justifies the margin.

## Going deeper: attribution and billing rules

Define the rules before the pipeline: which click counts if a user clicks twice in a second, how long after an impression a click is attributed, what happens to a conversion a week later. These are product decisions that become window sizes and state lifetimes.

**State size** drives cost. A one-hour dedupe window at 1,200 clicks a second is about 4M ids, trivial. Holding impressions for a 24-hour attribution window is 10 billion records: that is why impressions live in a keyed store with expiry, not in the job's memory.

## Serving the queries

Advertisers ask for slices: campaign by day by country by device. Store minute rows with a few dimensions in a columnar database, roll up to hours and days, and pre-aggregate the common dashboard views. Keep raw-grain queries for the warehouse.

## Backfill without double billing

Recomputation writes a new version of the affected windows. Billing reads the latest version and records which version each invoice used; adjustments after invoicing appear as credits or debits, never as silent edits. Auditability is a requirement: for any charge you should be able to list the events behind it.

## Debugging a billing discrepancy

An advertiser says they were charged for more clicks than their own analytics show. Make this answerable. Every billed count must be traceable to the events behind it, so keep the raw events with their ids, receive times and filtering decisions for the billing period. Then compare step by step: events received, removed as duplicates, removed as invalid, counted into each window, included in the invoice. Differences with the advertiser usually come from definitions (their tool counts page loads, you count clicks), time zones, late events that fell into the next period, or filtering applied on one side only. Write those definitions down and show them in the product.

Run a reconciliation job that recomputes totals from raw events and compares them with the streaming results. A gap beyond a small threshold pages someone before invoices go out.

## Exactly once, precisely

No delivery mechanism makes an event arrive exactly once. What you can build is an exactly-once **effect**: a unique id per click, deduplication within a window long enough to cover retries, a stream processor that commits offsets and state atomically, and a sink that is idempotent, for instance by writing the full total for (ad, minute) rather than adding a delta. Replaying after a crash then produces the same numbers. Say which of these gives you the guarantee, because "Kafka does exactly once" is not an answer once data leaves the log for a database.

## Capacity, worked

At one billion clicks a day the average is around twelve thousand a second and peaks several times higher. A raw event of a few hundred bytes gives hundreds of gigabytes a day, which drives retention and storage tiering choices. Aggregates are far smaller: ads times minutes times a few dimensions. The dimensions are the trap, since adding country, device and placement multiplies rows. Pre-aggregate the combinations advertisers actually query and compute rare ones from raw data on demand.

## Arguing the architecture

A single streaming pipeline with replay is simpler than separate batch and streaming paths, since one codebase defines the numbers. The argument for a separate batch path is independence: it catches bugs the stream job would repeat, and it can apply fraud models that need a whole day of data. A common and defensible answer is one streaming path for dashboards and pacing, and a batch recomputation that is authoritative for billing, with the difference monitored. State the price of maintaining two definitions.

## Harder follow-ups, answered

**An advertiser's budget runs out. How fast do ads stop?** Pacing reads near-real-time spend and stops serving within seconds; a small overspend is absorbed by the platform and should be measured.

**Reprocess last week after a bug.** Replay raw events into a new table with the fixed code, compare totals, then switch readers and issue corrections openly.

## The two-minute answer

"Clicks enter a durable log, are deduplicated and joined, aggregated by event time into windows with idempotent writes, served from an analytics store, and recomputed from raw events for billing."

## Follow-up questions

**Lambda or one pipeline?** A single streaming code path that can replay the log avoids maintaining two implementations; keep an independent reconciliation anyway, because a bug replays faithfully.

**How do you fix a week of wrong aggregates?** Recompute from raw events and replace those windows; idempotent keys make it safe.

**Query "clicks by country for this campaign last month"?** A columnar analytics store over pre-aggregated cubes; don't serve it from the stream state.

**Privacy?** Minimise identifiers, aggregate with thresholds, honour deletion in raw storage.
