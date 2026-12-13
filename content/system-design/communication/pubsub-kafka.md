## From queues to logs

A queue delivers each message to **one** consumer and deletes it. But many events have several interested parties. An `OrderPlaced` event should reach billing, the warehouse, the email service, analytics and fraud. Each of them should get **every** event, at its own pace, and a new consumer added next month might want to replay history.

**Publish/subscribe** decouples producers from that fan-out. A **distributed log** such as Apache Kafka (or Amazon Kinesis, Redpanda, Pulsar) goes further: events are appended to a durable, ordered log and **kept** for a retention period, and each consumer just remembers *how far it has read*.

## The model: topics, partitions, offsets

- A **topic** is a named stream, e.g. `orders`.
- Each topic is split into **partitions**, each an append-only, ordered sequence of records. Every record has an **offset**: 0, 1, 2…
- A producer chooses the partition, usually by hashing a **key**: `partition = hash(order.customer_id) % 12`. All events with the same key go to the same partition, **in order**.
- Partitions are **replicated** across brokers (replication factor 3). One replica leads; followers copy it. A write is acknowledged once the in-sync replicas have it (`acks=all`), so losing a broker loses nothing.
- Records stay for the retention period (7 days, 30 days, or forever with compaction), whether or not anyone has read them.

## Consumer groups

Consumers that share a **group id** split a topic's partitions between them: with 12 partitions and 4 instances of the billing service, each instance reads 3 partitions. Each group tracks its **committed offset** per partition, so different groups are completely independent: analytics can be hours behind while billing is current.

Two consequences shape designs:

- **Parallelism is capped by partitions.** 12 partitions means at most 12 active consumers in a group. Choose the partition count for expected peak throughput, because increasing it later changes the key→partition mapping.
- **Ordering is per partition only.** If ordering matters per customer, key by customer id. There is no global order across partitions, and you rarely need one.

## Why it's fast

Kafka handles millions of records a second on modest clusters because it does very little per message:

- **Sequential disk writes** to the log, which are fast even on spinning disks and fast on SSDs.
- **Batching and compression** of records on the producer, so one network request carries thousands of records.
- **Zero-copy** reads from the page cache straight to the network socket.
- **No per-message acknowledgement** by consumers; they periodically commit one offset.

## Delivery semantics

Consumers commit offsets after processing. If a consumer crashes after processing but before committing, the next one reprocesses from the last commit, so delivery is **at least once** by default. Within Kafka-to-Kafka pipelines, **idempotent producers and transactions** give exactly-once processing. When effects leave Kafka (writing to a database, calling an API), you still need idempotent consumers, for example by storing the offset in the same database transaction as the result.

## Retention, compaction and replay

- **Time-based retention**: keep 7 days; a consumer that falls more than 7 days behind loses data.
- **Log compaction**: keep only the latest record per key, so the topic becomes a durable table of current state, e.g. the latest profile for every user. New services can bootstrap from it.
- **Replay**: reset a group's offsets to reprocess history after fixing a bug, or to backfill a new consumer. This is one of the biggest practical advantages over queues.

## Worked example: sizing a topic

An e-commerce site emits 50,000 order events per second at peak, ~1 KB each.

- Throughput: 50 MB/s in. With replication factor 3, that's 150 MB/s of disk writes across the cluster.
- One partition comfortably handles ~5–10 MB/s for a typical consumer, so plan **at least 10 partitions, and choose 24** for headroom and future consumers.
- Retention of 7 days: 50 MB/s × 604,800 s ≈ 30 TB per replica, so ~90 TB of disk across the cluster with replication. Peak isn't constant, so real usage is lower, but plan for it.
- Key by `customer_id` so each customer's events stay ordered; watch for a few huge customers creating hot partitions.

## Pitfalls

- **Hot partitions** from skewed keys. Monitor per-partition lag; split hot keys or salt them.
- **Consumer rebalances** pause consumption when instances join or leave. Use cooperative rebalancing and static membership.
- **Schema evolution**. Use a schema registry (Avro or Protobuf) and enforce compatible changes, or one producer's change breaks every consumer.
- **Using Kafka as a job queue**. Per-message retries and delays are awkward. Use a queue when each item is a task for one worker.

## What interviewers probe

- **Mid level:** topics, partitions and consumer groups; why ordering is per partition.
- **Senior:** choosing keys and partition counts from throughput, delivery semantics and idempotent consumers, lag monitoring, and retention for replay.
- **Staff:** events as the integration backbone (schemas, ownership, compatibility), compaction as a source of truth, the multi-region replication strategy, and the cost of keeping data for weeks at high volume.
