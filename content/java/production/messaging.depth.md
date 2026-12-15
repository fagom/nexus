## Going deeper

A consumer that pauses too long between polls is assumed dead and its partitions move, causing duplicates. Processing a partition in parallel needs care so that offsets are committed only up to the last contiguous finished message. Retrying in place blocks the partition; retry topics let others proceed and give up ordering. Producers should set the key deliberately, since a null key spreads related events.

## Harder questions, answered

**How do you handle a poison message in an ordered stream?** Decide whether order or progress matters more: park all later events for that key, or dead-letter and accept the gap.

**How do you drain a large backlog?** Scale consumers up to the partition count, protect downstream systems and discard work that has expired.

## A worked example

```java
@KafkaListener(topics = "orders", groupId = "email")
void onOrder(OrderPlaced event, Acknowledgment ack) {
    if (!processed.tryInsert(event.id())) { ack.acknowledge(); return; }
    mailer.sendConfirmation(event);
    ack.acknowledge();
}
```

The offset is committed after the work, so a crash causes a redelivery rather than a loss. The processed-ID check makes redelivery mostly harmless. It is not perfect here: a crash after the insert and before sending would skip the email, so either insert after sending and accept a rare duplicate, or keep a status column. Choosing which failure you prefer is the real design.

## Common mistakes

- Committing before processing, which loses messages on a crash.
- Auto-commit with work handed to another thread.
- Processing that takes longer than the poll interval, causing endless rebalancing.
- Assuming order across partitions.
- A dead letter topic nobody watches.
- Huge payloads in messages; store the file and send a reference.

## What interviewers probe

Compare a log, such as Kafka, with a work queue, where a message is removed once handled and any worker may take the next. Explain delivery guarantees: at most once, at least once, and why most systems choose the second. Expect: how do you scale consumers (more partitions, then more consumers), what is consumer lag (how far behind the end of the log), and how do you handle a poison message. Mention that adding partitions changes which partition a key maps to.

## Check yourself

**Lag is growing. What do you check?** Whether production rose, whether processing slowed, whether one partition is hot and whether a consumer is stuck retrying the same record.

**When is a queue the wrong tool?** When the caller needs the answer now. A request and response hidden inside two topics adds latency and failure modes for no gain.

## Practice

Run a broker locally, produce events keyed by order ID into three partitions and start two consumers in one group. Observe which partitions each receives, then stop one and watch the rebalance. Kill a consumer after it processes but before it commits, and see the message arrive again.

Add a poison message and confirm that it reaches the dead letter topic while others keep flowing. Then decide who looks at that topic, how they are told and how a fixed message is replayed. A dead letter topic without an owner is only a slower way of losing data.

## In one minute

A partitioned log keeps order per key and lets several groups read independently. Commit offsets after the work, expect redelivery, make consumers idempotent, send repeatedly failing records aside after limited retries and watch lag. Choose the key and the partition count early, because both are awkward to change once data is flowing.

## One more question

**How do you replay safely?** With idempotent consumers, a limited rate and a clear start offset, so reprocessing does not flood downstream services or send users duplicate notifications.
