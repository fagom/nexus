### What this is about
When a popular cache entry is missing, hundreds of requests can all load it at once: a **stampede**. Let one load while the others wait for its result.

### What you need to know
- Store a `CompletableFuture` per key: the winner of `putIfAbsent` loads, the rest `join()` it.
- Don't load inside a single global lock: other keys would wait.
- Record the expiry when loading finishes.
- Remove a failed future so the next call retries.

### What you'll do
Run the first cell to see `computeIfAbsent` load once. Then do the task.

## Task 1
Write `Cache<V>(ttlMillis, clock, loader)` with `V get(String key)`.
- Concurrent misses for a key call `loader` once and all get the value.
- Different keys load in parallel.
- An entry is stale once `clock >= loadTime + ttl`.
- A failed load is not cached, and the exception reaches the caller.
