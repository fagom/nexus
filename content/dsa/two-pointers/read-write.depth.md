## Real costs and memory

In place, one pass, no allocation. Mutating shared input surprises callers, and in managed languages leftover references past the new length keep objects alive unless cleared.

## Where it is used

Compaction in garbage collectors and buffers, deduplicating sorted streams and filtering without copying.
