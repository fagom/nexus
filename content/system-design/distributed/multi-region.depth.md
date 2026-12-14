## Decisions and trade-offs

- **One write region or many:** a single writer is simple and gives distant users slow writes; several need conflict handling.
- **Why at all?** Latency, availability and data residency lead to different designs.
- **Automatic regional failover** is fast and risky; many teams keep the final step manual.

## How it fails

The standby region lacks capacity, quotas or a configuration that only the primary has. Both regions depend on something global that fails. Asynchronous replication loses recent writes on failover, and writes made in both sides must be merged. Traffic shifts to a region whose caches are cold.

## In production

State the recovery time and data loss you accept, then test them by evacuating a region. Deploy region by region. Keep regions as self-contained as possible and watch replication lag. Count the cost honestly: duplicate capacity and cross-region data transfer can exceed the value for a service that could tolerate a rare regional outage.
