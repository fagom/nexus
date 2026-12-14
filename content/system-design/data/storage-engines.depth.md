## Decisions and trade-offs

- **B-tree or log-structured:** B-trees give predictable reads and update in place; log-structured merge trees absorb writes faster and pay later in compaction.
- **Compaction strategy** trades write amplification against read cost and disk space.
- **Durability:** flushing on every commit is safe and slow; grouping commits adds a little latency for much throughput.

## How it fails

Compaction falls behind a write surge, reads check ever more files and latency climbs, sometimes until writes are stalled deliberately. A disk fills because compaction needs spare space to work. Deleted data lingers as tombstones that slow range reads. A database reports success while data sits in a cache that a power cut loses.

## In production

Keep generous free disk space and alert early. Watch compaction backlog, write stalls, read amplification and fsync latency. Know the durability setting you actually run, and test recovery after killing the process. Choose storage with enough input and output operations for background work as well as queries.
