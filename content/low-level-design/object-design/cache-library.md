## Treat it as a library

The interviewer is asking how you design something other engineers depend on. Start with the smallest useful API and its guarantees.

```python
class Cache(Generic[K, V]):
    def get(self, key: K) -> V | None: ...
    def put(self, key: K, value: V, ttl: float | None = None) -> None: ...
    def invalidate(self, key: K) -> None: ...
    def get_or_load(self, key: K, loader: Callable[[K], V]) -> V: ...
```

State what `None` means (absent, or a cached "not found"?), whether values are copied, and whether the cache is safe for concurrent use. Negative caching, remembering that something does not exist, protects the source from repeated lookups of missing keys and needs a shorter lifetime.

## Eviction

The policy observes accesses and names a victim. LRU is a hash map plus a doubly linked list. LFU is a map of frequency to ordered keys plus the minimum frequency. Both are constant time. Keeping the policy separate from storage lets you swap them and test each alone, at the price of one more lookup.

A long scan over cold keys empties an LRU of everything useful. Admission policies such as TinyLFU let a new key displace an old one only if it has been seen more often, using compact approximate counters.

## Capacity

Counting entries is easy and often wrong: one value may be a thousand times larger than another. A weight function (bytes, roughly) with a maximum total weight is the library-grade answer.

## Expiry

Store an absolute deadline per entry and check it on read, using an injected clock. A background sweeper, or a timing wheel, frees entries nobody reads again. Add random jitter to lifetimes so entries written together do not all expire together.

## Loading once

```python
with self.lock:
    future = self.inflight.get(key)
    leader = future is None
    if leader:
        future = self.inflight[key] = Future()
```

The leader loads outside the lock and completes the future; followers wait on it. If the load fails, fail the waiters and remove the entry so the next caller retries. Consider refresh-ahead: reload a popular key shortly before expiry while still serving the old value.

## Concurrency

Reads in an LRU are writes, because they reorder the list, so a read-write lock does not help. Options in order of effort: one mutex; many shards, each with its own mutex; or buffered access records applied in batches by one maintenance task. Mention that in Go a plain map is not safe for concurrent use and that Java's `ConcurrentHashMap` solves storage but not eviction order.

## Observability and limits

Expose hits, misses, evictions, load latency and load failures. Without them nobody can set the capacity. Be explicit that this cache is per process: several servers hold independent, possibly different copies. If that matters, the answer moves to a shared cache or an invalidation channel, which is a system design conversation.
