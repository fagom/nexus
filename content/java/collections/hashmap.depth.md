## Going deeper

A `HashMap` is an array of buckets whose size is a power of two. The hash is spread by mixing high bits into low ones, then masked to pick a bucket. Collisions chain, and a long chain in a large table becomes a balanced tree, which limits the damage of bad or hostile hashes. Past the load factor (0.75 by default) the table doubles and entries are redistributed, a pause proportional to size. Presizing with `HashMap.newHashMap(n)` (Java 19) avoids repeated resizing.

## Harder questions, answered

**What happens if two threads write without synchronisation?** Lost entries, wrong size and, historically, endless loops during resize. Use `ConcurrentHashMap`.

**Why must keys be effectively immutable?** The bucket is chosen at insertion; a changed hash looks elsewhere.
