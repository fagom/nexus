### What this is about
Hash maps are fast because keys spread across buckets; bad hash codes make them slow. You then build a **least recently used** cache, a standard interview question.

### What you need to know
- A lookup costs about the same at any size, unless many keys collide.
- `LinkedHashMap` can keep **access order**: pass `true` as the third constructor argument.
- Its `removeEldestEntry` is asked after each insert whether to drop the oldest.

### What you'll do
Run the first cell to see the cost of collisions. Then do the task.

## Task 1
Write `Lru<K, V>(int capacity)` with `V get(K)` (null if absent), `void put(K, V)` and `int size()`.

Never hold more than `capacity`; evict the entry used least recently. Both `get` and `put`, including an update, count as use.
