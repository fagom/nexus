## What a message queue is for

When a user uploads a video, you could transcode it inside the HTTP request: the user waits ten minutes, and if your transcoder is overloaded, uploads fail. Or you could **put a message on a queue** ("transcode video 812"), return `202 Accepted` immediately, and let a pool of workers process messages at their own pace.

A message queue is a durable buffer between **producers** (who send messages) and **consumers** (who process them). It gives you three things:

1. **Decoupling in time.** The producer doesn't need the consumer to be up right now.
2. **Load levelling.** A spike of 50,000 uploads becomes a backlog that workers drain steadily, instead of 50,000 simultaneous transcodes.
3. **Retries.** If processing fails, the message comes back and can be tried again.

Typical systems are Amazon SQS, RabbitMQ, Google Pub/Sub, Azure Service Bus, and Redis-based queues for lighter loads.

## How delivery works

A consumer **receives** a message, processes it, then **acknowledges** (deletes) it. While it's being processed, the message is invisible to other consumers for a **visibility timeout** (say 60 s). If the consumer crashes or doesn't ack in time, the message reappears and another consumer gets it.

That mechanism means delivery is **at least once**. Picture a worker that finishes transcoding, uploads the result, and crashes just before acking: the message is delivered again and the video is transcoded twice. Exactly-once *delivery* isn't achievable in a distributed system in general; what you build is exactly-once *effect*.

**Idempotent consumers** make duplicates harmless:

- Record processed message ids (or a natural key like `video_id + version`) in the same database transaction as the side effect, and skip ids already seen.
- Make the operation naturally idempotent: "set status = transcoded" instead of "increment counter", and write output to a deterministic path so a second run overwrites it.

## Ordering

Most queues don't guarantee order across consumers. With 20 workers, message B can finish before message A even if A was sent first. When order matters per entity (all updates to one account), use **FIFO queues with a group key** (SQS FIFO `MessageGroupId`), which keep order within a group and run different groups in parallel. Alternatively, design the consumer so it tolerates reordering, for example by comparing version numbers and ignoring stale updates.

## Poison messages and dead-letter queues

Some messages will never succeed: a malformed payload, a deleted video, a bug triggered by one specific input. Without care, such a message is retried forever and wastes a worker each time. Set a **max receive count** (e.g. 5). After that, the queue moves the message to a **dead-letter queue (DLQ)**. Alert on DLQ depth, inspect the messages, fix the bug, then **redrive** them back to the main queue.

Retries should use **exponential backoff** (delay messages for longer each time), so a dependency that is down isn't hammered.

## Back-pressure and scaling

Queue depth and the **age of the oldest message** are the key metrics. Autoscale workers on backlog per worker (e.g. keep under 100 messages per worker), not on CPU. Cap the maximum number of workers so you don't overload a downstream database, because the queue exists precisely so you don't have to process everything at once.

## Worked example: video uploads

- 2 million uploads a day, peaking at 200 per second for an hour after a big event.
- One transcode takes ~90 s on a worker. Steady throughput needs 2M × 90 s ÷ 86,400 s ≈ 2,100 concurrent workers on average.
- During the peak, 200/s × 3,600 s = 720k messages arrive in an hour. With 4,000 workers you process ~44/s, so the backlog grows to ~560k and drains over the following hours. The SLO "transcoded within 4 hours" tells you whether that's acceptable, or whether to scale further.
- Messages carry only ids and pointers (`s3://uploads/812.mov`), not the video, because queues have small message size limits (SQS: 256 KB).

## Queue vs log vs direct call

| Use | When |
|---|---|
| Direct synchronous call | the caller needs the answer now and the work is fast |
| Message queue | work items processed once by one of many workers; per-message ack and retry |
| Event log (Kafka) | many independent consumers, replay, ordered streams at high volume (see the next lesson) |

## What interviewers probe

- **Mid level:** why to make work async, and what happens when a worker crashes.
- **Senior:** at-least-once delivery and idempotent consumers, DLQs, backoff, autoscaling on queue depth, and ordering per key.
- **Staff:** end-to-end guarantees across services (combine with the outbox pattern), capacity planning for backlogs vs SLOs, protecting downstream systems, and operational runbooks for redrives and incidents.
