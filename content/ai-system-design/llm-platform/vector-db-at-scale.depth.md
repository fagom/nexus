## Decisions and trade-offs

- **Memory or disk indexes:** latency against cost.
- **Shard by tenant or by vector space.**
- **Compression** with re-scoring of the best candidates.

## In production

Monitor recall as well as latency. Plan re-embedding as a dual-index migration, propagate deletions promptly, isolate large tenants and rehearse rebuilding from source data.
