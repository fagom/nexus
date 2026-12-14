## Decisions and trade-offs

- **Look-aside or write-through** tiers, and whether clients or a proxy route requests.
- **Consistency:** leases and delete-based invalidation cost extra work and close stale-set races.
- **Replicate hot keys** at the price of harder invalidation.

## How it fails

A failed node's keys miss at once and hit the database. An invalidation is lost and stale data persists without an expiry. A thundering herd recomputes a popular value. Network incast from very wide fan-out drops replies. Always bound entry lifetime as a backstop.
