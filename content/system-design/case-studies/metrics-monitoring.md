## Questions to ask first

How many series and samples per second, how long must data be kept, who writes alerts, and how quickly must an alert fire? Must monitoring survive the loss of a region?

## 1. Requirements

**Functional**

- Collect numeric time series from services and hosts (CPU, request rate, latency histograms, business counters).
- Query them for dashboards: aggregate, filter by labels, compute rates and percentiles.
- Alert when rules match, and notify on-call.

**Non-functional**

- **10 million data points per second** ingested.
- Dashboards in under a second for recent data; alerts fire within about a minute.
- Keep raw data ~15 days, downsampled data for a year or more.
- The monitoring system must **stay up when everything else is failing**.

## 2. Estimates

- 100M active series scraped every 10 s = 10M points/s.
- A raw point is 16 bytes (timestamp + value). With time-series compression (delta-of-delta timestamps, XOR values) it is about **1.5 bytes**.
- 10M × 1.5 B = 15 MB/s ≈ **1.3 TB/day**, ×3 replicas ≈ 4 TB/day, ~60 TB for 15 days. Very manageable, because of compression.
- The expensive resource is **memory for active series** and their indexes, so **cardinality** is the real limit.

## 3. Data model

A series is a metric name plus labels:

```
http_requests_total{service="checkout", method="POST", status="500", region="eu"}
```

Each unique label combination is one series. Putting `user_id` or `request_id` in a label creates millions of series and breaks the system. That is the classic failure.

## 4. High-level design

1. **Agents / scrapers** collect metrics. *Pull* (Prometheus style) makes target health obvious; *push* suits short-lived jobs and restricted networks. OpenTelemetry supports both.
2. **Ingestion gateway**: authenticates, validates, enforces per-team cardinality limits.
3. A **durable log** (Kafka) buffers bursts and decouples writers from storage.
4. **Ingesters** keep recent data in memory with a write-ahead log, sharded by hash of the series, replicated ×3.
5. They flush compressed **blocks** (e.g. 2-hour) to **object storage**.
6. **Query service** merges recent data from ingesters with historical blocks.
7. **Rule evaluator** runs alert queries and sends to an **alert manager**.

## 5. Deep dive: storage

- Within a series, samples are stored in compressed chunks in time order.
- An **inverted index** maps `label=value` → series ids, so `service="checkout" AND status="500"` is a set intersection.
- Blocks are immutable, partitioned by time: queries touch only the relevant range, and retention means deleting whole blocks.
- **Compaction** merges small blocks; **downsampling** produces 5-minute and 1-hour rollups (keeping min, max, sum, count) for long ranges.

## 6. Deep dive: percentiles

You cannot average percentiles from different instances. Record **histograms** (bucket counts), which add up across instances, and compute p99 from the merged buckets. Sketches such as t-digest or native/exponential histograms give better accuracy for the same space.

## 7. Queries

- Split a long query by time and by shard, run in parallel, merge.
- Cache results for completed time ranges; dashboards re-ask the same questions.
- **Recording rules** precompute expensive aggregates.
- Limit series and samples per query so one bad dashboard cannot starve alerting.

## 8. Alerting

- Evaluate rules on a schedule against recent data.
- The alert manager **deduplicates, groups and silences**, then routes to paging, chat or tickets.
- Page on user-visible symptoms and **SLO burn rates**, not on every CPU spike.

## 9. Reliability

- Replicate ingesters across zones; write to a quorum.
- Alert evaluation should use the freshest path with the fewest dependencies.
- **Monitor the monitor** from a separate, small, independent system, plus a "dead man's switch" alert that fires if alerts stop arriving.
- Under overload, drop lower-priority metrics first and tell the owner.

## 10. Staff-level concerns

Cardinality budgets and cost attribution per team; multi-tenancy and isolation; a federated or cell-based layout per region with a global query view; retention as a cost decision; how logs and traces link to metrics (exemplars).

## In production

Facebook's Gorilla paper describes an in-memory time-series database holding recent data (26 hours) because most queries ask for it, compressing timestamps as delta-of-deltas and values with XOR to about 1.37 bytes per point, roughly a twelvefold reduction. See [Gorilla](https://www.vldb.org/pvldb/vol8/p1816-teller.pdf).

## Worked capacity

10,000 servers × 1,000 series each, sampled every 10 seconds, is 1M points per second, about 86B a day. At 16 bytes raw that is 1.4 TB a day; at 1.4 bytes, about 120 GB. Compression decides whether recent data fits in memory.

## Deep dive: cardinality

A series is a unique combination of labels. Adding a user id label turns one metric into millions of series and takes the system down. Enforce limits per team at ingestion, reject or drop new series beyond them, and report who is consuming.

## Deep dive: alert evaluation

Alerts are queries run on a schedule. Require the condition to hold for a period to avoid flapping, group related alerts into one page, inhibit symptoms when a cause is firing, and watch for **missing data**, which looks like silence but may be total failure.

## Deep dive: downsampling

Keep raw points for days, one-minute rollups for weeks and hourly for years. Store min, max, sum and count so averages stay correct; keep histogram buckets if you need percentiles later.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Monitoring shares failing infrastructure | blind during outage | separate failure domain, external checks |
| Cardinality explosion | ingest collapse | per-tenant limits |
| Ingest backlog | late alerts | log buffer, prioritise alerting data |
| Alert storm | on-call overwhelmed | grouping, inhibition |

## Rollout and cost

Alert on user-visible symptoms and error budgets rather than every machine. Cost is driven by series count and retention, so charge it back to teams.

## Debugging the monitoring itself

A flat graph can mean a healthy system or a dead collector. Alert on absence: every target should report a heartbeat, and missing data must not silently evaluate as zero errors. Monitor the monitoring system from outside it, in a different failure domain, with a simple dead man's switch that fires when an expected periodic alert stops arriving.

When queries slow down, look at cardinality first. A label holding a user id or a full URL creates millions of series and exhausts memory. Enforce per-team series limits, reject or drop offending labels at ingestion, and show teams what they are creating and what it costs.

## Alerts people can act on

Page on symptoms users feel, such as error rate and latency against an objective, using how fast the error budget is being consumed over both a short and a long window. That catches fast outages and slow leaks without waking someone for a brief blip. Every page needs an owner, a runbook link and an action; alerts that are routinely ignored should be deleted. During a large incident, group and suppress dependent alerts so the responder sees one cause, not four hundred effects. Review alert volume per on-call shift as a health metric of its own.

## Arguing retention

Raw samples are needed for recent debugging and rarely afterwards. Downsample to coarser resolution with minimum, maximum and count preserved, because averages alone hide spikes. State how long each tier is kept and what question it answers.

## Harder follow-ups, answered

**Ingestion doubles during an incident, exactly when you need it. How do you survive?** Buffer at the collectors and in a durable queue, shed low-priority series first, keep the alerting path separate from ad hoc queries and limit expensive queries. Test this with a load spike before it happens.

**How long do you keep what?** Full resolution for a couple of weeks, one-minute aggregates for a few months, hourly for years, adjusted to who asks what of the data. State the storage arithmetic for each tier.

**How would you alert on something that rarely happens?** With few events a rate is noisy. Alert on a count over a longer window, or on the absence of an expected success, and run a synthetic probe that exercises the path regularly.

## The two-minute answer

"Agents push or collectors scrape metrics, a queue absorbs bursts, and a time series store keeps compressed chunks indexed by labels, with downsampled tiers for history. Queries fan out over shards; alert rules run continuously against recent data and route through grouping, silencing and escalation. The enemies are cardinality, which I limit per team, and the monitoring system sharing fate with what it watches, which I avoid with a separate failure domain and an external dead man's switch. Alerts are on user symptoms and error budget burn, each with an owner and a runbook. I would state the ingestion rate, bytes per sample and retention to size it."

## What interviewers look for

- **Mid level:** agents, a time-series database, dashboards, alerts.
- **Senior:** compression, labels and cardinality, sharding and replication, downsampling, histograms.
- **Staff:** multi-tenancy, cost control, monitoring the monitor, alert quality and organisational ownership.
