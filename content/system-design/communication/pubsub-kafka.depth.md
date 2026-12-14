## Decisions and trade-offs

- **Partition count** sets maximum parallelism; raising it later changes which partition a key goes to and breaks per-key order across the change.
- **Acknowledgements:** waiting for in-sync replicas is durable and slower.
- **Retention or compaction:** keep a window of history, or the latest value per key.

## How it fails

A hot key fills one partition. A consumer lags past retention and data is gone. Frequent rebalances stall a group because processing exceeds the allowed interval. A producer changes a field's meaning and every consumer breaks at once. Offsets committed before processing lose messages on a crash.

## In production

Use a schema registry with compatibility rules, so producers cannot break consumers. Monitor lag per partition in time, under-replicated partitions and disk use. Commit after processing and make processing idempotent. Plan capacity from write rate × retention × replicas. Restrict who can produce to and read from each topic, since a topic is a shared database with history.
