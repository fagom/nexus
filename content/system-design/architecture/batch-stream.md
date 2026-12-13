## Two ways to process data

**Batch processing** collects data over a period and processes it all at once: last night's 2 TB of click logs, joined with the user table, aggregated into daily reports. **Stream processing** handles each event (or small group of events) as it arrives: update a fraud score seconds after a card is used, refresh a live dashboard, trigger an alert.

The difference is the **latency of results** and how you think about time. Most organisations run both.

## Batch

Engines: Spark, Hadoop MapReduce (historically), warehouse SQL (BigQuery, Snowflake, Redshift), dbt, and orchestrators like Airflow or Dagster to schedule and chain jobs.

- **Input is bounded and complete.** When the job starts, all of yesterday's data is there.
- **Simple correctness**: re-run the job and get the same answer. Write output to a new partition and swap it in, so jobs are **idempotent** and safe to retry or backfill.
- **Efficient**: large sequential scans, columnar formats (Parquet), aggressive parallelism and cheap compute.
- Result latency is hours. If the job fails at 03:00, the morning dashboard is stale.

## Streaming

Engines: Apache Flink, Kafka Streams, Spark Structured Streaming (micro-batches of seconds), Google Dataflow / Apache Beam.

- **Input is unbounded.** There's no "end", so aggregations need **windows**.
- **State**: counts, joins and sessions live in the processor's state, checkpointed periodically to durable storage so that it can recover after a crash.
- Results arrive in seconds or less, but the system runs 24/7 and is harder to change, test and debug.

## Time, windows and late data

Every event has an **event time** (when it happened, e.g. the tap on the phone) and a **processing time** (when the pipeline sees it). They differ: a phone in a tunnel uploads its events ten minutes late. Correct analytics need event time.

**Windows** group events:

- **Tumbling**: fixed, non-overlapping, e.g. every minute 14:00–14:01, 14:01–14:02.
- **Sliding (hopping)**: fixed length, overlapping, e.g. the last 10 minutes, updated every minute.
- **Session**: per-user bursts of activity separated by a gap of inactivity (e.g. 30 minutes).

A **watermark** is the processor's estimate that "events earlier than time T have (probably) all arrived". When the watermark passes a window's end, the window fires its result. Events arriving after that are **late**: you can drop them, send them to a side output, or **update** the result within an allowed lateness (say, 1 hour), which means downstream consumers must accept corrections.

## Exactly-once effects

Streaming engines achieve exactly-once **state** by checkpointing state and input offsets together (Flink takes consistent snapshots across the pipeline). Exactly-once **output** also requires the sink to cooperate: transactional writes (Kafka transactions, two-phase commit sinks) or idempotent upserts keyed by a deterministic id. Without that, you get at-least-once output and need idempotent consumers.

## Architectures that combine both

- **Lambda**: a streaming layer gives fast approximate results; a batch layer recomputes accurate results later; serving merges them. It's accurate and robust but has two codebases computing the same thing.
- **Kappa**: streaming only. Reprocessing means replaying the log (e.g. Kafka with long retention) through a new version of the job. That's one codebase, and needs a replayable log and a stream engine strong enough for heavy reprocessing.
- In practice, many teams use streaming for the fresh, operational path and the warehouse for history, analysis and ML training, with both reading the same event log.

## Worked example: ride-hailing metrics

- **Surge pricing** needs demand vs supply per city zone every 30 s. Use streaming: tumbling 30 s windows by zone, 10 s allowed lateness, results to a key-value store read by pricing. Late events after that are ignored, since pricing is a real-time decision.
- **Driver earnings statements** must be exactly right. Use batch: nightly Spark job over the complete trip and payment tables, idempotent and re-runnable, with corrections handled by re-running a day.
- **Fraud on trips**: streaming features (trips per card in the last hour) plus batch-trained models.

## What interviewers probe

- **Mid level:** know the difference and pick one with a reason (freshness needs vs cost and simplicity).
- **Senior:** windows, event time vs processing time, watermarks and late data, checkpointed state, idempotent outputs and backfills.
- **Staff:** a data platform that serves both paths from one log, correctness contracts (when corrections are allowed), cost of always-on streaming, schema evolution and data quality ownership.
