## Decisions and trade-offs

- **Delay it** while a larger machine, replicas, caching or archiving will do.
- **Range or hash:** ranges keep order for scans and create hot ends; hashing spreads load and loses order.
- **The key** decides which queries stay on one shard. Choose it from the main access path, often the tenant or user.

## How it fails

One huge tenant makes one shard hot while others idle. A query without the key fans out to every shard, and its latency is that of the slowest. Cross-shard transactions and unique constraints quietly stop working. Resharding under load moves data while writes continue and can lose or duplicate rows if verification is weak.

## In production

Use many more logical shards than machines, so rebalancing moves whole shards. Keep a routing directory that can move one tenant. Watch size and load per shard, not only totals. Apply schema changes shard by shard, and make backups and restores work per shard.
