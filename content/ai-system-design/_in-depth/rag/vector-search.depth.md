## Decisions and trade-offs

- **Exact or approximate:** exact is simple and fine for thousands to low millions of vectors.
- **Index type:** graph indexes are fast and memory hungry; partitioned and compressed ones save memory and lose recall.
- **Dedicated store or your database's extension.**

## How it fails

Recall drops silently as data grows if search settings stay fixed. A restrictive metadata filter applied after search returns too few or no results. Deletions leave entries that slow and confuse. Rebuilding the index takes longer than the maintenance window.

## In production

Measure recall against exact search on a sample, along with latency and memory. Test filtered queries specifically. Plan shard, replica, backup and rebuild as for any database.
