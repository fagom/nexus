## Decisions and trade-offs

- **Objects and associations over general graph queries:** a narrow interface is what makes caching and scale possible.
- **Read-after-write for the writer, eventual for others.**
- **Precompute counts** rather than counting edges on read.

## How it fails

A celebrity's edges make one shard and key very hot. The two directions of a relationship are written separately and diverge, so a repair process is needed. A follower cache serves a permission or block that was just removed, which is a safety problem and not merely staleness.
