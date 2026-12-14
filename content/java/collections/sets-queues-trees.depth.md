## Going deeper

`HashSet` is a `HashMap` without values, `LinkedHashSet` remembers insertion order and `TreeSet` keeps elements sorted, offering `floor`, `ceiling` and range views in logarithmic time. `ArrayDeque` is the default stack and queue. `PriorityQueue` is a binary heap: cheap to take the smallest, unordered when iterated and linear to remove an arbitrary element. `EnumSet` is a bit vector. A `List<Integer>` or `Set<Integer>` stores boxed objects, several times the memory of an `int[]`, which matters in the millions.

## Harder questions, answered

**Why does a `TreeSet` treat two unequal objects as one?** It uses the comparator, not `equals`; a comparator on surname alone drops the second person with that name. Add a unique tie-breaker.

**Which structure for "expire the oldest first"?** A `LinkedHashMap` in access order for a simple least-recently-used cache, a priority queue ordered by expiry time for deadlines, or a library cache once concurrency and size limits matter.
