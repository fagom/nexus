## Decisions and trade-offs

- **Partition by document or by term:** by document is simple and queries every shard.
- **Freshness:** small, frequent index segments appear quickly and must be merged.
- **Two-stage ranking:** a cheap first pass, an expensive model on few candidates.
