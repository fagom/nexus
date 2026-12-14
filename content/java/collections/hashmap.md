## Inside

A `HashMap` is an array of buckets whose length is a power of two. The key's hash is spread so that high bits matter, then masked to an index. Each bucket holds a small chain; once a chain reaches eight entries (and the table is at least 64), it becomes a red-black tree.

When size exceeds capacity × load factor, the table doubles. That single `put` costs O(n). `HashMap.newHashMap(n)` allocates enough to hold `n` entries without resizing.

## Useful operations

`getOrDefault`, `computeIfAbsent` (build a value once), `merge` (counting and summing) and `entrySet` (avoid a second lookup). `LinkedHashMap` keeps insertion or access order; `TreeMap` keeps keys sorted.

## Decisions and trade-offs

- **Memory:** each entry costs tens of bytes beyond the key and value. For millions of primitive pairs, a specialised primitive map saves a great deal.
- **Ordering:** iteration order of `HashMap` is unspecified and can change after resizing. If output must be stable, use a linked or tree map.
- **Keys:** immutable, with a well-distributed hash.

## How it fails

- Mutating a key after inserting it loses the entry.
- Sharing a `HashMap` between threads that write can lose updates or corrupt it. Use `ConcurrentHashMap`.
- `computeIfAbsent` that modifies the same map inside its function throws or misbehaves.
- A map used as a cache with no eviction grows until the process dies.

## In production

Watch heap usage by dominator in a heap dump: oversized maps are a frequent finding. A cache needs a size limit, an expiry and a hit-rate metric; use a cache library such as Caffeine rather than a bare map.
