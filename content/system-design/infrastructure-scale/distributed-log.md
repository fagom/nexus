## Questions to ask first

What throughput, how long is data retained, what ordering and delivery guarantees do consumers need?

## Requirements

"Design Kafka." Not *use* a queue: build the log.

**Functional:** producers append to topics; many independent consumer groups read at their own pace and can rewind; retention by time or size.

**Non-functional:** millions of messages a second; no acknowledged message lost when a broker dies; ordering within a partition; horizontal growth.

## Numbers

1M messages/s × 1 KB = 1 GB/s in. With 3 replicas that is 3 GB/s of disk writes. Three days of retention: 1 GB/s × 259,200 s ≈ 260 TB per copy, 780 TB replicated. At 200 MB/s of sustainable write per broker you need 15+ brokers for writes alone, but storage, at say 20 TB each, needs about 40. **Retention, not throughput, sizes the cluster** unless old data moves to object storage.

## The log as data structure

A partition is an append-only file cut into segments, plus a sparse index from offset to file position. Appends and sequential reads are what disks do best: the Kafka design notes contrast hundreds of MB/s for linear writes with around 100 KB/s for random ones on the same disks.

Two more tricks:

- Rely on the **operating system page cache** instead of an application cache.
- Send file bytes to the socket with `sendfile` (zero copy). TLS removes this advantage.

Batch on the producer, compress the batch, and keep it compressed on disk and on the wire.

## API

```
produce(topic, key, records, acks) → offsets
fetch(topic, partition, offset, max_bytes) → records        (long poll)
commit(group, partition, offset)
```

## Architecture

- **Brokers** store partition replicas.
- One replica of each partition is **leader**; followers fetch from it.
- A **controller** backed by a consensus log holds cluster metadata and elects leaders.
- A **group coordinator** assigns partitions to consumers.

## Deep dive 1: replication and durability

The leader tracks the **in-sync replica set** (ISR): followers that have kept up recently. A record is committed when every member of the ISR has it, and consumers see only committed records.

| Setting | Behaviour |
|---|---|
| `acks=1` | leader only; lost if it dies before followers copy |
| `acks=all` | all in-sync replicas |
| minimum in-sync 2 of 3 | refuse writes rather than accept a single copy |

If every in-sync replica dies, you choose: wait for one (no loss, unavailable) or elect a stale one (**unclean election**: available, data lost). Name the choice.

Compared with majority quorum, ISR tolerates more failures per replica but waits for the slowest in-sync one.

## Deep dive 2: delivery semantics

- A producer retry after a lost acknowledgement duplicates. An **idempotent producer** adds a producer id and per-partition sequence number so the broker drops repeats.
- Consumers committing **before** processing lose data on crash; **after** processing they repeat it.
- **Transactions** let a consume–process–produce step write output and offsets atomically inside the log. A side effect in an outside system still needs idempotency.

## Deep dive 3: partitions and rebalancing

The partition is the unit of order and of parallelism. More partitions mean more consumers but more open files, metadata and election time.

Hot keys overload one partition: salt them and re-aggregate downstream, at the cost of order. Adding partitions changes the key mapping and breaks ordering across the change.

When consumers join or leave, partitions move. Stop-the-world rebalancing pauses the whole group; **incremental cooperative** rebalancing moves only what must move.

## Deep dive 4: tiered storage and compaction

Keep the recent hours on broker disks and push closed segments to object storage. Brokers become small and quick to replace; rewinds read from the object store at higher latency.

**Compaction** keeps only the latest value per key, turning a topic into a restartable table. Deletes are tombstones retained long enough for readers to see them.

## Failure modes

| Failure | Effect | Defence |
|---|---|---|
| Leader broker dies | brief pause per partition | elect from ISR |
| Slow follower | shrinks ISR | alert on under-replication |
| Disk full | writes refused | retention limits, quotas |
| Consumer lag beyond retention | data missed | lag alerts, longer retention |
| Poison record | consumer stuck | skip to dead-letter topic |
| Rack loss | replicas lost together | rack-aware placement |

## Rollout, operations and cost

The signals: under-replicated partitions, ISR churn, consumer lag in seconds, request latency, disk headroom. Upgrade one broker at a time, waiting for full replication between them.

Cost is dominated by replicated storage and **cross-zone traffic**. Levers: compression, tiering, reading from the nearest replica.

## In production

The Apache Kafka design documentation is the primary source for the log structure, page cache and zero-copy, batching, the in-sync replica set, idempotent producers and compaction.

## Debugging consumer lag

Lag is the headline signal. A lag growing on all partitions means consumers are too slow or too few; on one partition it means a hot key or a message that keeps failing. Check rebalance frequency too, since a group that constantly reassigns partitions makes no progress, often because processing one batch exceeds the allowed poll interval. A poison message needs a limited number of retries and then a dead letter topic, or it blocks its partition for ever. Changing the partition count moves keys between partitions and breaks per-key order during the transition, so size generously at the start.

## Harder follow-ups, answered

**One consumer needs to reprocess a month.** Retain or tier old segments, run it as a separate group with a quota so it does not disturb live consumers.

## The two-minute answer

"Topics are split into partitions, each an append-only file replicated with a leader; producers choose a partition by key, consumers track offsets in groups, and old segments are tiered or compacted."

## Follow-up questions

**Guarantee global ordering?** One partition, so one broker's throughput. Usually you only need order per entity.

**Delayed delivery?** Not native: use tiered retry topics or a separate scheduler.

**How does a new broker get data?** Reassign partitions and throttle the copy so it does not starve live traffic.

**How is this different from a queue?** A queue tracks each message and deletes it; a log tracks one offset per reader, so it is cheap to have many readers and to replay.


## A message, end to end

1. The producer serialises the record, hashes its key to pick a partition and appends it to an in-memory batch.
2. When the batch reaches a size or a few milliseconds pass, it is compressed and sent to the partition leader.
3. The leader checks the producer's sequence number, appends to the active segment and waits.
4. Followers fetch and append. Once all in-sync replicas have it, the leader advances the **high watermark** and replies.
5. Consumers long-polling below the watermark receive it, process it, and commit their offset.

End-to-end latency is mostly batching delay plus one replication round. Raising the linger time trades latency for throughput and better compression.

## The high watermark and leader changes

Consumers never see past the watermark, so they cannot read data that a failover would erase. Each leadership term has an **epoch** number; a returning old leader truncates its log to where the epochs diverge and then follows. Without epochs, two replicas can silently disagree.

## Controller and metadata

Cluster metadata (which broker leads which partition) is itself a replicated log held by a small controller quorum. Brokers and clients cache it and refresh when told they are wrong. Election time grows with the number of partitions a failed broker led, which is one reason not to create millions of them.

## Sizing partitions

Pick the count from the consumer side: if one consumer processes 5,000 messages a second and you need 100,000, you need at least 20, so choose 30–60 for headroom. Check that each partition's write rate is far below a disk's limit and that the total per broker stays in the low thousands.

## Multi-region

Mirror topics asynchronously to another region. Offsets differ between clusters, so consumers that fail over need translation or must tolerate reprocessing. Active–active needs a way to avoid loops (tag the origin) and accepts that there is no global order.


## Backpressure and quotas

A producer that outruns the brokers fills its buffer and then blocks or drops, so decide which, per use case. Brokers enforce per-client byte-rate quotas by delaying responses. Consumers are naturally protected because they pull. Watch lag in **time**, not messages: "ten minutes behind" means something to the owner of a fraud model; "two million messages" does not.

## When to choose something else

Use a task queue when each job needs its own acknowledgement, retry delay and priority. Use a database when you need to query by content. A log shines for high-volume event streams, change data capture and many independent readers. Recent Kafka versions add queue-like sharing between consumers, which narrows the gap; check what your version actually supports before promising it in a design.

## Interview pacing

Start with the storage layout, then replication, then delivery semantics. Leave tiering and multi-region for the end. The deep dive most likely to be probed is what happens to an acknowledged message when a leader dies.
