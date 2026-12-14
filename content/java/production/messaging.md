## The model

A topic is split into partitions, each an ordered log. A producer's key chooses the partition. In a consumer group each partition has one consumer, which commits offsets to record progress.

The sandbox has no broker, so the lab simulates a partition as a list. The rules are the same.

## Delivery

At-least-once is the usual choice, with idempotent processing. Kafka's idempotent producer removes duplicates from producer retries, and its transactions can commit output messages and offsets together; effects outside Kafka still need their own deduplication.

## Decisions and trade-offs

- **Partition count:** more gives parallelism and costs resources; increasing it later changes which partition a key maps to.
- **Queue or log?** A queue suits independent jobs; a log suits replay and many readers.

## How it fails

- A poison message is retried for ever and the partition stops.
- A hot key overloads one partition while others idle.
- Processing slower than the rebalance timeout causes repeated rebalances.

## In production

Alert on consumer lag in time, not only in messages. Give dead-letter queues an owner and a way to replay; an unread dead-letter queue is data loss with extra steps.
