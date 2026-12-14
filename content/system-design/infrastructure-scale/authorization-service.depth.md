## Decisions and trade-offs

- **Relationship model** expresses sharing and nesting and needs graph traversal at check time.
- **Freshness:** a consistency token prevents a check from using permissions older than the content.
- **Cache aggressively** and accept the complexity of invalidation.

## How it fails

Deeply nested or cyclic groups make checks slow or endless. A stale cache lets a removed member read a new document. The service is down and every product is down with it, so decide what, if anything, may proceed without it.
