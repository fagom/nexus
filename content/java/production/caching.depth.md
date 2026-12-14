## Going deeper

Caffeine gives bounded size, expiry and `refreshAfterWrite`, which serves the old value while reloading and so avoids a stall. Spring's `@Cacheable` is convenient and proxy based, and its default key is made from the parameters, which may omit the tenant. Invalidating after a write races with a concurrent read that stores the old value; short expiry bounds the damage, versioned keys avoid it.

## Harder questions, answered

**How do you keep local caches consistent across instances?** Short expiry, or publish invalidation events and accept a brief window.

**What should not be cached?** Anything where staleness is unsafe, such as permissions just revoked or an account balance used to approve spending.

## A worked example

```java
LoadingCache<String, Product> products = Caffeine.newBuilder()
        .maximumSize(10_000)
        .refreshAfterWrite(Duration.ofSeconds(30))
        .expireAfterWrite(Duration.ofMinutes(5))
        .recordStats()
        .build(repository::find);
```

After 30 seconds the next read triggers a reload in the background and still gets the old value at once. After 5 minutes without a successful write the entry is gone. The size bound protects memory, and the statistics show whether the cache earns its place.

With 95% hits at 0.01 ms and 5% misses at 20 ms, the average read is about 1 ms. At 80% hits it is about 4 ms and the database sees four times the load, so the hit rate matters more than the speed of a hit.

## Common mistakes

- No size limit.
- Caching per-user data under a key without the user, which shows one person another's data.
- Updating the cache and the database in two steps with no thought for a failure between them.
- Treating the cache as the only copy.
- A service that cannot survive an empty cache after a restart.

## What interviewers probe

Know cache-aside, read-through, write-through and write-behind, and what each risks. For invalidation, say that you delete the entry after the database commit, keep an expiry as a backstop, and accept a short window of staleness, or you do not cache that data. Expect the difference between a local cache, fast but separate on each instance, and a shared one such as Redis, consistent but a network hop and another thing that can fail. Then stampedes and hot keys.

## Check yourself

**What happens when the cache server goes down?** All load reaches the database. Plan for it: a timeout on cache calls, a small local layer, and limits so the database degrades rather than collapses.

## Practice

Add a cache in front of a slow method and measure hit rate, latency and database queries before and after. Then expire a popular key under load, once with a plain `get` then `put`, and once with `get(key, loader)`, and count how many times the loader runs.

Finally, update the underlying row and see how long stale data is served. Decide whether that is acceptable for a price, a profile picture and an account balance; the three answers differ, and explaining why is the real skill. For the balance, the usual answer is not to cache it at all on the path that decides whether money may move.

## In one minute

Cache what is read often and can be slightly stale. Bound the size, set an expiry with some randomness, let one caller load a missing key while others wait, delete after writing to the database and measure the hit rate. Plan for the cache being empty or unavailable, since that is when the database is tested hardest, and never key user data without the user.

## One more question

**How do you choose an expiry?** From how stale the data may be for the user, then check the hit rate it gives. Shorten it if staleness causes complaints and lengthen it only with a reliable way to invalidate.
