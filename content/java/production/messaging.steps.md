## 1
A Kafka topic partition is an append-only log. Producers add records at the end and each consumer group remembers the offset it has reached. Reading does not delete, so another service can read the same events, and you can rewind to reprocess after fixing a bug.

## 2
Within a group, a partition is read by one consumer at a time, which preserves order per key. With 6 partitions, a seventh consumer sits idle. Choose the key to match the ordering you need, such as the order ID, and watch for one hot key overloading a single partition.

## 3
A record that always fails blocks everything behind it in the partition. Retry with backoff a limited number of times, then publish it to a dead letter topic with the error and commit past it. Alert on that topic and have a way to replay once fixed.
