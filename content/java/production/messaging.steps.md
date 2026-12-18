## 1
### Log: append and read by offset

Think of a **school's attendance register kept as a long, ever-growing notebook**. The teacher only ever *adds* a line at the end; she never erases or rewrites. Anyone who wants to know what happened reads from a page number onward. A parent who last checked at page 40 comes back later and reads from page 41. Nobody has to tell the notebook who has read what: each reader keeps their own bookmark. That, in essence, is a **log-based message broker** such as **Apache Kafka**.

The caption: *"Consumers track their own position."* The picture shows one box: `producer (key by customer)`.

### Queues versus logs

Two models of messaging:

| | Traditional queue (RabbitMQ, SQS, ActiveMQ) | Log (Kafka, Pulsar, Kinesis) |
|---|---|---|
| **Message after being read** | Removed (acknowledged and deleted) | **Stays** in the log until retention expires |
| **Who tracks progress** | The broker, per message | The **consumer**, as an *offset* (a position) |
| **Replay** | Not possible once consumed | **Yes**: reset the offset to re-read |
| **Multiple independent readers** | Need copies/fan-out exchanges | Each consumer group reads the same log independently |
| **Ordering** | Per queue (broken by competing consumers/redelivery) | **Per partition**, strictly |
| **Throughput** | Thousands–tens of thousands per second | Hundreds of thousands to millions per second |
| **Best for** | Task distribution, routing, per-message TTLs, priorities | Event streams, event-driven architectures, analytics pipelines, change capture |

Both appear in production Java services; here we focus on the Kafka model because its concepts (partitions, offsets, consumer groups) come up constantly in interviews.

### Topics, partitions and offsets

- A **topic** is a named stream (`orders`)
- It is split into **partitions**, each an **ordered, append-only log** stored on disk, replicated across brokers
- Every record in a partition has an **offset**: 0, 1, 2, 3… (a position, unique within that partition)
- A record = optional **key**, value (payload), headers, timestamp

```
topic "orders", 3 partitions
 P0: [0: cust-17 OrderPlaced] [1: cust-17 Paid]   [2: cust-42 OrderPlaced] ...
 P1: [0: cust-88 OrderPlaced] [1: cust-31 Shipped] ...
 P2: [0: cust-55 OrderPlaced] ...
```

### How a producer picks a partition: the key

The producer chooses the partition by **hashing the key**: `partition = hash(key) mod numPartitions`. Same key → same partition → **strict order for that key**. Key by `customerId` (or `orderId`) and all of one customer's events stay in sequence: "placed" can never be read after "shipped" for that customer.

```java
ProducerRecord<String, String> rec = new ProducerRecord<>("orders", customerId, json);   // key = customerId
producer.send(rec, (meta, ex) -> { if (ex != null) log.error("send failed", ex); });
```

Order is guaranteed **only within a partition**, never across partitions. If you need "all events for X in order", make X the key; if you need a global order across everything, you've given up parallelism (a single partition).

Choosing a key well:

| Good key | Why |
|---|---|
| `customerId`, `orderId`, `accountId` | Even spread across many values; per-entity ordering |
| ✗ A constant or low-cardinality value (`country`, `status`) | A **hot partition**: one partition (and one consumer) does all the work |
| ✗ `null` key | Round-robin spread; no ordering guarantee |

Producer reliability settings worth knowing: `acks=all` (wait for all in-sync replicas: no loss on a broker failure), `enable.idempotence=true` (the broker de-duplicates the producer's own retries and preserves per-partition order), `retries`/`delivery.timeout.ms`, `linger.ms` and `batch.size` (batching for throughput), compression (`lz4`/`zstd`). Idempotence is the same idea as the previous lesson, applied inside the producer-to-broker hop.

### The consumer: read, process, commit offset

```java
props.put("group.id", "inventory-service");
props.put("enable.auto.commit", "false");                      // commit manually, after processing
try (KafkaConsumer<String, String> consumer = new KafkaConsumer<>(props)) {
    consumer.subscribe(List.of("orders"));
    while (running) {
        ConsumerRecords<String, String> batch = consumer.poll(Duration.ofMillis(500));
        for (ConsumerRecord<String, String> r : batch) process(r);
        consumer.commitSync();                                  // "I have processed everything up to here"
    }
}
```

The **committed offset** is the consumer group's bookmark, stored in an internal Kafka topic (`__consumer_offsets`). After a crash or restart the consumer resumes from the last committed offset.

### Delivery semantics: the order of "process" and "commit"

| Approach | On a crash you get | Name |
|---|---|---|
| **Commit first, then process** | Messages lost (committed but not processed) | At-most-once |
| **Process first, then commit** | Messages reprocessed (processed but not committed) | **At-least-once** (the usual choice) |
| Process + commit atomically (transactions, or de-duplication) | Each effect once | **Effectively exactly-once** |

At-least-once with idempotent handlers (the previous lesson) is the practical default. Kafka also offers transactions (`isolation.level=read_committed`, `transactional.id`) for read-process-write pipelines entirely within Kafka (Kafka Streams uses them), but effects outside Kafka (databases, emails) still need idempotency.

Auto-commit (`enable.auto.commit=true`) commits on a timer regardless of whether processing finished: convenient, and a quiet source of lost messages. Prefer manual commits after processing.

### Retention and compaction

- **Time/size retention** (`retention.ms=7d`): old segments are deleted, so a consumer offline for longer than retention loses data (its offset points to deleted records: `auto.offset.reset` decides what happens: `earliest`/`latest`)
- **Log compaction**: keep only the *latest* record per key (a changelog of current state, like a table): useful for "current customer profile" streams

### Reading the diagram

One box: `producer (key by customer)`. **The key chosen here is a promise: every record for the same customer lands in the same partition, so those records will be read in the order they were written.** Say which property is lost if the key were left empty.

### What an interviewer will push on

*"How does Kafka guarantee ordering?"* "Only within a partition. Records with the same key hash to the same partition and are appended in order, so choosing a key such as the customer id gives per-customer ordering; there's no ordering across partitions."

*"Difference between a queue and a log?"* "A queue deletes messages once consumed and the broker tracks delivery; a log retains them for a period and consumers track their own offsets, allowing replay and independent consumer groups reading the same data."

> **New words**
> - **Topic / partition:** a named stream / one ordered log within it.
> - **Offset:** a record's position within a partition.
> - **Key:** the value that determines the partition.
> - **Consumer group:** consumers sharing the work of a topic.
> - **Committed offset:** the group's saved read position.
> - **At-least-once:** messages may repeat but aren't lost.
> - **Retention / compaction:** deleting old data / keeping the latest per key.
> - **Hot partition:** a partition receiving a disproportionate load.

### Check yourself

**1. If you key by `status` and only three statuses exist, what happens?**
At most three partitions receive data, causing hot partitions and limited parallelism.

**2. Why commit the offset after processing rather than before?**
A crash then causes reprocessing (at-least-once) instead of silently losing messages.

## 2
### Scale: one consumer per partition

The caption: *"The partition count limits parallelism."* The picture adds `partition (ordered log)` and `consumer (offset)`: `producer → partition → consumer`.

### Consumer groups: sharing the work

Many instances of the same service run together. To split the work without processing any message twice, they join one **consumer group** (same `group.id`). Kafka assigns each partition to **exactly one** consumer in the group:

```
topic "orders": P0 P1 P2 P3 P4 P5

group "inventory" with 3 consumers:   C1 ← P0,P1   C2 ← P2,P3   C3 ← P4,P5
group "inventory" with 6 consumers:   one partition each
group "inventory" with 8 consumers:   6 busy, 2 idle (no partitions left)
group "analytics" (a different group): reads the same topic independently, with its own offsets
```

Consequences:

1. **The partition count is the ceiling on parallelism** within a group. Six partitions never keep more than six consumers busy
2. Because a partition goes to one consumer at a time, **ordering within a partition is preserved** end to end
3. **Different groups are independent**: inventory, billing and analytics each get every message; each tracks its own offsets. This is how event-driven systems fan out
4. Adding partitions later changes `hash(key) mod N`, so **keys move to different partitions**, breaking ordering during the transition. Plan the partition count up front with headroom (e.g., a target of 3× the expected consumer count, avoiding thousands of partitions per broker)

### Sizing arithmetic

If each message needs 20 ms of processing, one consumer handles 50 messages per second. To process 2,000 messages per second you need 2,000 ÷ 50 = **40 consumers**, hence at least 40 partitions. If processing is I/O-bound, you can instead process records of one partition **concurrently** with a thread pool or virtual threads, but then per-key ordering requires care (e.g., hash by key to worker queues so the same key stays serial) and the offset commit must only advance past records that are *all* done.

```
2,000 msg/s × 0.020 s = 40 messages in flight → 40 parallel workers (partitions or threads) needed
```

### Rebalancing

When a consumer joins, leaves, crashes or stops polling in time, Kafka **rebalances**: it redistributes partitions among the group's members. During a classic "eager" rebalance consumers pause; modern **cooperative** rebalancing (`CooperativeStickyAssignor`) moves only the affected partitions. Rebalances cause: a pause in processing, possible **duplicate processing** of uncommitted records (the new owner restarts from the last committed offset), and cache/state loss.

Settings that cause unwanted rebalances:

| Setting | Meaning | Pitfall |
|---|---|---|
| `max.poll.interval.ms` (default 5 min) | Maximum time between `poll()` calls | If processing a batch takes longer, the consumer is considered dead and kicked out |
| `max.poll.records` | Records returned per poll | Lower it so a batch finishes within the interval |
| `session.timeout.ms` / `heartbeat.interval.ms` | Liveness via heartbeats | Too short → flapping on GC pauses; too long → slow failure detection |

Use **static membership** (`group.instance.id`) so a pod that restarts quickly keeps its partitions without a rebalance. During a Kubernetes rolling update, restarting all pods causes repeated rebalances; cooperative assignors and static membership calm this.

### Consumer lag: the number to watch

**Lag** = (latest offset in the partition) − (the group's committed offset). It measures how far behind the consumer is.

```
partition P2: log end offset 1,250,000; committed offset 1,249,200  → lag 800 messages
at 50 msg/s consumption: 800 ÷ 50 = 16 s behind
```

Alert on **lag growth** and on *time lag* (age of the oldest unprocessed record), not on a fixed number: a steady lag of 800 may be fine; a lag that grows every minute means consumers can't keep up (scale out, optimise, or the downstream is slow). Tools: `kafka-consumer-groups.sh --describe`, Burrow, Prometheus `kafka_consumergroup_lag`, Micrometer's Kafka metrics.

### Spring Kafka in practice

```java
@Component
class InventoryListener {
    @KafkaListener(topics = "orders", groupId = "inventory", concurrency = "3")        // 3 consumer threads in this instance
    void on(OrderPlaced event, Acknowledgment ack) {
        service.reserve(event);                  // idempotent (previous lesson)
        ack.acknowledge();                       // commit after success (AckMode.MANUAL)
    }
}
```
```yaml
spring.kafka.consumer:
  group-id: inventory
  enable-auto-commit: false
  auto-offset-reset: earliest
  max-poll-records: 100
spring.kafka.listener.ack-mode: manual
```

`concurrency` × instances should not exceed the partition count.

### Backpressure and slow consumers

A consumer that can't keep up simply falls behind (the log retains the data), which is gentler than a queue that fills up, but lag eventually hits retention and data is lost. Handle it by:

- **Scaling out** (up to the partition count)
- Making processing **batch-oriented** (insert 500 rows at once) and **non-blocking** for I/O waits
- **Pausing** consumption (`consumer.pause(partitions)`) while a downstream is unavailable, while continuing to `poll()` to stay in the group
- **Isolating slow work** to a separate topic and consumer group, so slowness doesn't hold up the main flow

### Ordering across services and events

If `OrderPlaced`, `OrderPaid` and `OrderCancelled` go to *different topics*, there is no order between them. Put related events on **one topic keyed by the aggregate id** (or include a version number and have the consumer ignore out-of-date events: "apply only if event.version > stored.version").

### Choosing partition counts and the cost

More partitions: more parallelism and throughput; but more open files and replication traffic, longer leader elections after failures, more memory on clients, and key re-mapping when changed. Typical: 6–50 per topic for ordinary services; measure.

### Reading the diagram

Three boxes: `producer (key by customer)`, `partition (ordered log)` and `consumer (offset)`. **One partition feeds exactly one consumer of a group, and that consumer remembers its position as an offset; adding consumers helps only while there are unused partitions to hand out.** Say how many consumers of one group can usefully read a topic with 12 partitions.

### What an interviewer will push on

*"How do you scale a Kafka consumer?"* "Run more instances in the same consumer group: partitions are divided among them, up to one consumer per partition, so the partition count is the parallelism limit. Within a consumer I can use threads for I/O-bound work if per-key order and offset commits are handled carefully."

*"What is consumer lag and what do you do when it grows?"* "It's how far the group's committed offset trails the end of the log. Growing lag means consumption is slower than production, so I check processing time and downstream health, optimise or batch, and scale out up to the partition count, alerting before retention drops unread data."

> **New words**
> - **Consumer group:** consumers that share a topic's partitions.
> - **Rebalance:** reassigning partitions among group members.
> - **Cooperative rebalancing:** moving only the affected partitions.
> - **Static membership:** keeping assignments across quick restarts.
> - **Lag:** distance between the log end and the committed offset.
> - **`max.poll.interval.ms`:** the longest allowed gap between polls.
> - **Pause / resume:** temporarily stop fetching without leaving the group.
> - **Idle consumer:** a group member with no assigned partition.

### Check yourself

**1. Six partitions, ten consumers in one group: how many are active?**
Six; the other four are idle.

**2. Why can a slow batch cause a rebalance?**
If processing exceeds `max.poll.interval.ms`, the consumer is deemed dead and partitions are reassigned.

## 3
### Failure: do not block for ever

The caption: *"Retry a few times, then set the message aside."* The picture's last box: `dead letters (poison)`.

### The poison message

A consumer reads offset 5,017 and fails: the JSON is malformed, a required field is missing, a referenced record doesn't exist yet, or a bug throws on a particular value. What now?

**Option A: retry forever, in place.** The consumer can't commit past 5,017 without skipping it, so it retries 5,017 again, and again. Everything behind it in that partition (5,018 to 9,000) is **blocked**: lag grows, customers' orders for that partition stop flowing, and nothing improves because the message will never succeed. One bad message has halted a partition: a **poison pill**.

**Option B: skip it silently.** Commit and move on: the pipeline keeps flowing, but the message is lost without trace (a missing order, a payment never applied).

Neither is acceptable. The robust answer: **retry a bounded number of times, then move the message to a separate place (a dead-letter topic) with context, and continue.**

### Classify failures first

| Failure kind | Example | Handling |
|---|---|---|
| **Transient** | Database timeout, downstream 503, deadlock | **Retry** with backoff: likely to succeed soon |
| **Permanent / poison** | Deserialisation error, schema violation, business rule violation, `IllegalArgumentException` | Do **not** retry: send to the dead-letter topic immediately |
| **Ordering/dependency** | "Payment" arrives before "order" exists | Retry with delay (the dependency may arrive), then dead-letter |
| **Bug** | `NullPointerException` in your code | After a fix and redeploy, **replay** the dead letters |

### Dead-letter queues/topics (DLQ/DLT)

A **dead-letter topic** (`orders.DLT`) holds messages that couldn't be processed, plus metadata: original topic/partition/offset, the exception class and message, the stack trace, the attempt count and timestamps (as headers). Spring Kafka does this out of the box:

```java
@Bean
DefaultErrorHandler errorHandler(KafkaTemplate<Object, Object> template) {
    var recoverer = new DeadLetterPublishingRecoverer(template);                      // publishes to <topic>.DLT with failure headers
    var backoff = new ExponentialBackOffWithMaxRetries(4);                           // retry 4 times
    backoff.setInitialInterval(500); backoff.setMultiplier(2); backoff.setMaxInterval(10_000);
    var handler = new DefaultErrorHandler(recoverer, backoff);
    handler.addNotRetryableExceptions(DeserializationException.class, ValidationException.class);      // permanent: straight to DLT
    return handler;
}
```

Spring Kafka's `@RetryableTopic` offers **non-blocking retries**: failed messages are published to a series of *retry topics* with increasing delay (`orders-retry-0`, `-1`, `-2`) while the main topic keeps moving, then to the DLT:

```java
@RetryableTopic(attempts = "4", backoff = @Backoff(delay = 1000, multiplier = 2.0), dltStrategy = DltStrategy.FAIL_ON_ERROR)
@KafkaListener(topics = "orders", groupId = "inventory")
void on(OrderPlaced e) { service.reserve(e); }

@DltHandler void dead(OrderPlaced e, @Header(KafkaHeaders.EXCEPTION_MESSAGE) String why) { alerting.notify(e, why); }
```

Trade-off: non-blocking retries **sacrifice ordering** for the retried message (later messages for the same key may be processed first). Use blocking in-place retries (short, bounded) when order matters; use retry topics when throughput matters and handlers tolerate reordering or check versions.

Deserialisation errors happen *before* your listener runs: wrap the deserialiser (`ErrorHandlingDeserializer`) so a bad payload becomes a handled error instead of an infinite fetch loop.

### Operating the dead-letter queue

A DLQ nobody watches is a graveyard where problems go to be forgotten. Treat it as a **work queue for humans**:

1. **Alert** when the DLQ receives anything (or above a rate)
2. **Inspect:** a tool or dashboard to view messages, errors and original coordinates
3. **Diagnose:** is it bad data (reject), a bug (fix then replay), or a missing dependency (replay later)?
4. **Replay:** republish to the original topic (or a replay topic), after the fix, with the same message id so idempotent consumers behave correctly; throttle large replays so they don't swamp live traffic
5. **Discard consciously:** record why
6. **Retention** long enough (weeks) to investigate, and protect sensitive payloads (they contain customer data)

Include enough context in each dead letter to act: the message id/key, correlation/trace id, failure reason, attempt count, consumer version.

### Idempotency and exactly-once, revisited

Each retry or replay re-executes the handler, so handlers must be **idempotent** (the previous lesson: the inbox/processed-event table keyed by event id, atomic with the effect). With that, the whole failure toolkit is safe: retries, redelivery after rebalance, replay from the DLQ, even reprocessing an entire topic after a bug fix.

### Schema evolution and contracts

Messages outlive code. Producers and consumers deploy at different times, so message formats must evolve compatibly (the serialisation lesson): add optional fields, never reuse or retype a field, tolerate unknown fields; use a **schema registry** (Avro/Protobuf/JSON Schema) with compatibility checks (`BACKWARD`/`FULL`) in CI so an incompatible producer change can't reach production. Version event types (`OrderPlaced.v2`) when a break is unavoidable, and run old and new consumers in parallel during migration. Consumer-driven **contract tests** (Pact) verify the expectations.

### Ordering, partial failure and batches

When processing a batch of 100 records, a failure at record 57 means: commit up to 56, retry/skip 57, continue. Spring's `BatchListenerFailedException(index)` tells the container exactly where it failed. Never commit the whole batch if some records failed unhandled, and never silently drop a record from a batch.

### Monitoring a messaging system

| Metric | Why |
|---|---|
| Consumer **lag** and time lag | Falling behind |
| **Throughput** in/out, per topic | Capacity |
| **Error rate**, retry count, DLQ inflow | Health |
| **Processing time** per message (p50/p99) | Slowdowns and consumers nearing `max.poll.interval.ms` |
| **Rebalance** frequency and duration | Instability |
| Producer errors/retries, request latency, `acks` timeouts | Broker trouble |
| Broker disk, under-replicated partitions, ISR shrink | Cluster health |
| **Outbox lag** (previous lesson) | Publishing delay |
| End-to-end **event age** at consumption | The truth about freshness |

Propagate a **trace id** in message headers (OpenTelemetry's Kafka instrumentation does it) so a request can be followed across asynchronous hops.

### The whole answer, in one minute

> "A log broker like Kafka stores each topic as partitioned, append-only logs; producers pick the partition by hashing the key, so keying by customer gives ordering per customer, and consumers track their own offsets, which makes replay and independent consumer groups possible. Within a group each partition goes to one consumer, so the partition count caps parallelism, I size it from rate times processing time, avoid hot keys, and watch lag, rebalances and `max.poll.interval.ms`. I commit offsets after processing for at-least-once delivery and make handlers idempotent. Failures are classified: transient ones are retried with backoff, permanent ones such as bad payloads go straight to a dead-letter topic, so a poison message never blocks a partition, with non-blocking retry topics when ordering can be relaxed; dead letters carry context, are alerted on, inspected and replayed after a fix. Schemas evolve compatibly through a registry, and trace ids travel in headers."

### Reading the diagram

Four boxes: `producer (key by customer)`, `partition (ordered log)`, `consumer (offset)` and `dead letters (poison)`. **The last box is the side exit: when a message has failed its few allowed attempts the consumer moves it there and carries on, so one bad record can't hold up the thousands behind it.** Say what happens to the partition if the consumer instead retries the bad message forever.

### What an interviewer will push on

*"What do you do with a message that keeps failing?"* "Classify the error: transient ones get a few retries with exponential backoff; permanent ones such as deserialisation or validation failures go directly to a dead-letter topic with the exception and original coordinates, so the partition keeps moving. I alert on the DLT, diagnose, and replay after fixing, relying on idempotent handlers."

*"What's the trade-off of retry topics?"* "They keep the main topic flowing but break strict ordering for the retried message, so they suit handlers that tolerate reordering or check event versions; where order matters I use short bounded in-place retries."

> **New words**
> - **Poison message:** one that can never be processed successfully.
> - **Dead-letter topic (DLT/DLQ):** where failed messages are parked.
> - **Non-blocking retry:** retrying via delay topics without halting the main flow.
> - **`ErrorHandlingDeserializer`:** turns bad payloads into handled errors.
> - **Replay:** reprocessing stored messages.
> - **Schema registry:** a service storing and checking message schemas.
> - **Backward compatibility:** new readers can read old data.
> - **Contract test:** verifies producer and consumer agree on a message.

### Check yourself

**1. Why not retry a malformed message forever?**
It blocks the partition behind it while never succeeding; permanent failures should go to a dead-letter topic.

**2. What must a replayed dead letter's handler be?**
Idempotent, since the same message may already have partly or fully taken effect.
