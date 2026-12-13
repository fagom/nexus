## How a hash table works

A hash function turns a key into a bucket number. Keys that land in the same bucket **collide**, and are chained or probed to the next free slot. When the table gets too full it resizes and rehashes. Lookups, inserts and deletes are O(1) on average and O(n) in the worst case.

## What to store

| Question | Store |
|---|---|
| Have I seen x? | a set |
| Where did I see x? | x → index |
| How often? | x → count |
| Which items share a property? | property → list |

## Pitfalls

- **Check before you insert** when an element must not pair with itself.
- Keys must be immutable: use a tuple, not a list, in Python; override both `equals` and `hashCode` in Java.
- Go's map iteration order is random on purpose; never depend on it.
- Go maps are not safe for concurrent writes; Java needs `ConcurrentHashMap`.
