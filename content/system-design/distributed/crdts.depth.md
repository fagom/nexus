## Decisions and trade-offs

- **Automatic merge** removes coordination and fixes the merge rule in advance; it cannot enforce invariants such as "never below zero".
- **State-based or operation-based:** shipping state tolerates lost messages; shipping operations is smaller and needs reliable delivery.
- **Or use a server to order edits** when one is always available.

## How it fails

Metadata and tombstones grow until documents are slow to load. A concurrent delete and edit resolve in a way users find surprising, though consistently. Two replicas accept spending the same last unit. A replica identifier reused after restore corrupts counters.

## In production

Use an established library. Plan compaction and measure document size over time. Keep invariants that must hold on a server with transactions. Test merges in random orders with duplicates, which should always converge, and watch for divergence between replicas in live systems.
