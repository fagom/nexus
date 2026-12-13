## Why this shape is everywhere

Request handling, logging, video encoding and data pipelines all split into something that creates work and something that performs it, running at different and varying speeds. A queue between them absorbs bursts and lets each side be scaled separately.

## The bounded queue

A blocking queue has `put`, which waits while full, and `take`, which waits while empty. The bound is the important part. Unbounded queues convert overload into latency and then into an out-of-memory crash, far from the cause.

Sizing follows from latency. If each item takes 20 ms and four consumers drain the queue, 200 queued items mean a full second of waiting. If nobody will still want the answer after a second, the queue is too long. It is often better to reject early than to serve late.

| Language | Bounded queue |
|---|---|
| Python | `queue.Queue(maxsize=n)`, `asyncio.Queue` |
| Go | buffered channel |
| Java | `ArrayBlockingQueue`, `LinkedBlockingQueue(n)` |

## Channels

A Go channel is a typed queue with blocking semantics built into the language. An unbuffered channel is a rendezvous: the send completes when a receiver takes the value. `select` waits on several channels at once, which gives timeouts and cancellation:

```go
select {
case jobs <- job:
case <-ctx.Done():
    return ctx.Err()
}
```

Rules that prevent panics and leaks: the sender closes, never the receiver; with several senders, coordinate with a wait group and close once; a goroutine blocked on a channel nobody will use again is a leak.

## Shutdown

Clean shutdown is where candidates stumble. The order is: stop producers, signal that no more items will come, let consumers drain, join them, then release resources. Python and Java use a sentinel object per consumer (or Java's executor shutdown); Go closes the channel and ranging consumers exit on their own. Give the drain a deadline.

## Errors and delivery

A consumer that lets an exception escape may die, and the pool shrinks until nothing is consumed. Catch per item, record, and continue. If the work must not be lost, an in-memory queue is not enough: persist it, acknowledge after processing, expect redelivery and make processing idempotent, and park repeatedly failing items in a dead letter queue.

## Ordering and priority

With several consumers, completion order is not submission order. If items with the same key must be processed in order, route by key hash to a particular consumer. Priority queues serve urgent work first and can starve the rest.

## Pipelines

Chains of stages connected by queues let each stage have its own number of workers. Throughput is set by the slowest stage, and bounded queues make its slowness visible upstream. Measuring queue depth per stage tells you where to add capacity.
