### What this is about
Heaps, queues and sorted maps each answer a different question quickly. A **rate limiter** that looks at a moving window shows why a queue fits.

### What you need to know
- A `PriorityQueue` gives the smallest first, but iterating it is not sorted.
- `TreeMap` has `floorEntry` and `ceilingKey` for nearest keys.
- An `ArrayDeque` adds at the back and drops old entries from the front.
- `map.computeIfAbsent(key, k -> new ArrayDeque<>())`.

### What you'll do
Run the first cell, then do the task.

## Task 1
Write `Limiter(int max, long windowMillis)` with `boolean allow(String user, long nowMillis)`.
- At most `max` allowed requests per user in any window.
- A request exactly `windowMillis` old no longer counts.
- Rejected requests are not recorded.
- Time never goes backwards.
