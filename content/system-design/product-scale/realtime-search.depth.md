## Decisions and trade-offs

- **Visibility delay against indexing efficiency.**
- **Partition by time** so recent queries touch few shards, or by document for even load.
- **Stop early** once enough recent results are found.

## In production

Deletions and privacy changes must reach the index quickly, often more urgently than new posts. Watch indexing lag, query latency by shard and segment count. Keep the ability to rebuild from the source of truth, and rehearse it. Expect query and write spikes to arrive together during major events, and reserve capacity for that.
