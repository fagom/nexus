## 1
### Speed: keep the answer close

Think of a **chaiwala at a railway station**. Hundreds of commuters ask for the same thing: "one cutting chai". If he brewed a fresh pot for each person, the queue would stretch to the platform's end. Instead he keeps a flask of ready chai on the counter and pours from it. The flask is a **cache**: a nearby, quick copy of an answer that is expensive to produce from scratch. The trade-off is that the chai in the flask may be an hour old.

The caption: *"Repeated reads skip the slow path."* The picture shows one box: `requests (same key)`.

### Why caches work

Most systems read far more than they write, and reads are concentrated: a small share of items (popular products, the home page, a logged-in user's profile) accounts for most requests (the **80/20 rule**, more precisely a long-tail/Zipf distribution). Keeping those hot items in fast memory removes load from the slow, expensive system behind them.

Latency numbers to anchor the idea:

| Access | Typical time |
|---|---|
| In-process memory (a `HashMap`/Caffeine lookup) | ~50–200 ns |
| Redis/Memcached over the network (same data centre) | ~0.3–1 ms |
| Database indexed read | ~1–10 ms (more under load) |
| Cross-region call | ~50–150 ms |
| Remote HTTP service/API | 10–500 ms |

A cache hit turning a 5 ms database query into a 0.1 ms lookup is a 50× speed-up; more importantly, a 90% **hit rate** removes 90% of the load on the database.

```
effective latency = hit% × cache latency + miss% × (cache + origin latency)
90% hit, 0.5 ms cache, 8 ms origin → 0.9×0.5 + 0.1×(0.5+8) = 1.3 ms  (versus 8 ms)
database load: 10% of requests
```

The flip side: at 99% hit rate the database serves 1% of traffic and **may be sized for that**. If the cache then fails or is flushed, the database sees 100× the load: the service that "cannot survive without its cache" from the lesson subtitle.

### Where caches live

| Layer | Examples | Notes |
|---|---|---|
| **Browser / app** | `Cache-Control`, ETag | Free, closest to the user |
| **CDN / edge** | CloudFront, Cloudflare | Static assets, cacheable API responses |
| **Reverse proxy / gateway** | NGINX, Varnish | Whole-response caching |
| **In-process (local)** | **Caffeine**, Guava, Ehcache, a `ConcurrentHashMap` | Fastest, no network; per-instance, so copies diverge |
| **Distributed (shared)** | **Redis**, Memcached, Hazelcast | All instances share; survives instance restarts; network hop |
| **Database buffers / ORM caches** | Postgres shared buffers, Hibernate 2nd-level | Automatic; limited control |
| **Materialised views / read models** | Pre-computed tables | A cache you can query |

### Local caches with Caffeine

```java
Cache<Long, Product> products = Caffeine.newBuilder()
        .maximumSize(10_000)                         // bound the memory: unbounded caches are memory leaks
        .expireAfterWrite(Duration.ofMinutes(10))    // staleness limit
        .recordStats()                               // hit rate, load times: measure it!
        .build();

Product p = products.get(id, k -> productRepo.findById(k).orElseThrow());     // compute on miss, atomically per key
```

Spring's abstraction:

```java
@EnableCaching
@Cacheable(cacheNames = "products", key = "#id")
public Product find(long id) { return repo.findById(id).orElseThrow(); }

@CacheEvict(cacheNames = "products", key = "#p.id")
public Product update(Product p) { return repo.save(p); }
```

(Remember the proxy rule: `@Cacheable` on a self-invoked method does nothing.) Configure Caffeine through `spring.cache.caffeine.spec=maximumSize=10000,expireAfterWrite=10m`, or define the cache manager bean.

### Shared caches with Redis

```java
String json = redis.opsForValue().get("product:" + id);
if (json != null) return mapper.readValue(json, Product.class);
Product p = repo.findById(id).orElseThrow();
redis.opsForValue().set("product:" + id, mapper.writeValueAsString(p), Duration.ofMinutes(10).plus(randomJitter()));
```

Choose between local and shared:

| | Local (Caffeine) | Shared (Redis) |
|---|---|---|
| Latency | ~100 ns | ~0.5 ms + serialisation |
| Consistency across instances | Each has its own copy (stale at different times) | One copy for all |
| Capacity | Limited by the JVM heap (GC pressure) | Large, separate memory |
| Invalidation | Hard across instances (broadcast needed) | Delete once |
| Failure | Dies with the instance (cold start) | Separate failure domain; needs HA |
| Best for | Hot, small, read-mostly, staleness-tolerant data (config, feature flags, reference data) | Shared state: sessions, expensive computed results, rate-limit counters |

A common design is **two levels** (L1 Caffeine with a short TTL in front of L2 Redis) with a short L1 TTL (seconds) bounding inconsistency.

### Caching patterns

| Pattern | How it works | Trade-offs |
|---|---|---|
| **Cache-aside (lazy loading)** | App checks the cache; on miss loads from the database and stores it | Most common; stale until expiry or eviction; first request is slow |
| **Read-through** | The cache library loads on miss (Caffeine `LoadingCache`) | Cleaner code, same semantics |
| **Write-through** | Write to cache and database together | Reads are fresh; writes slower; stores data that may never be read |
| **Write-behind (write-back)** | Write to cache, flush to database later | Fast writes; **risk of loss** on crash; complex |
| **Refresh-ahead** | Reload entries before they expire | No latency spike on expiry; wasted loads for unused keys |

### The hardest problem: invalidation

"There are only two hard things in computer science: cache invalidation and naming things." When the data changes, the cached copy is wrong. Strategies, from simple to strict:

1. **TTL only:** accept staleness up to the expiry (60 s for a product description is fine; for a bank balance it's not)
2. **Delete on write:** after updating the database, delete the key (cache-aside), so the next read reloads. Order matters: update the DB first, then delete the cache; a concurrent reader can still re-populate the old value in a tiny window (mitigate with short TTLs or a delayed second delete)
3. **Event-driven invalidation:** publish "product 7 changed" (via the outbox) and have every instance evict
4. **Versioned keys:** `product:7:v12`: new version, new key; old entries age out
5. **Don't cache** data where staleness is unacceptable (balances, stock at checkout, permissions)

Every cache is a **consistency decision**: say out loud how stale each cached item may be and who decided.

### What to cache (and what not)

Good candidates: expensive and frequently repeated reads (aggregates, rendered fragments, remote API results, permission lookups), data that changes slowly, results that can tolerate staleness. Poor candidates: unique-per-request data (0% hit rate wastes memory), data that must be perfectly fresh, huge objects, cheap queries a database already serves fast. **Negative caching** (briefly caching "not found") protects against repeated lookups of missing keys, with a short TTL.

### Reading the diagram

One box: `requests (same key)`. **Many requests ask for the same key, and that sameness is the whole reason a cache pays off: the first pays for the slow answer, the rest can share it.** Say the effective latency with a 95% hit rate, 1 ms cache and 10 ms origin.

### What an interviewer will push on

*"Local versus distributed cache?"* "A local cache like Caffeine is the fastest and needs no network, but each instance holds its own copy that can be stale at different times and consumes heap; a shared cache like Redis gives one consistent copy, larger capacity and survives restarts, at the cost of a network hop and an extra component to run. I often combine a short-lived local layer with Redis."

*"How do you keep a cache consistent with the database?"* "Decide the acceptable staleness first. Use TTLs, delete the key after updating the database, or invalidate by events, and don't cache data that must be exact. Cache-aside with delete-on-write plus a TTL is the usual baseline."

> **New words**
> - **Cache hit / miss:** found in the cache / not found.
> - **Hit rate:** the fraction of lookups served from the cache.
> - **TTL (time to live):** how long an entry stays valid.
> - **Cache-aside:** the application manages loading and storing.
> - **Write-through / write-behind:** write to cache and store together / later.
> - **Invalidation / eviction:** removing stale / surplus entries.
> - **Caffeine:** a high-performance Java in-memory cache.
> - **Negative caching:** caching "not found" results.

### Check yourself

**1. A 90% hit rate: what share of requests reaches the database?**
10%.

**2. Why bound a local cache's size?**
An unbounded cache grows until it exhausts the heap, effectively a memory leak.

## 2
### Stampede: all miss together

The caption: *"Expiry can send a crowd to the database."* The picture adds `cache (miss)` and `single flight (load once)`: `requests → cache → single flight`.

### The scenario

A product page for a popular phone is read 5,000 times per second. Its details are cached for 10 minutes. The database query to rebuild them takes 400 ms.

At the instant the entry expires, here's what happens:

```
t = 0.000 s : entry expires
t = 0.000–0.400 s : the rebuild takes 400 ms. During this time requests keep arriving at 5,000/s:
                    5,000 × 0.4 = 2,000 requests all see "miss" and ALL query the database for the same row
database: 2,000 identical concurrent queries instead of 1 → connections exhausted, latency rises to 3 s,
          the 2,000 requests each rebuild and write the cache; threads pile up; callers time out and retry
```

This is a **cache stampede** (also "thundering herd" or "dog-piling"): a hot key expiring turns thousands of cheap cache hits into thousands of expensive, identical origin requests. It is the classic cause of "everything was fine, then at 10:00 sharp the database fell over".

Stampede triggers:

1. **A hot key expires** (above)
2. **Many keys expire together:** if you load 100,000 entries at start-up with the same 10-minute TTL, they all expire in the same second: a *mass expiry*
3. **The cache is flushed or restarts** (cold cache): *every* key misses at once
4. **A new deployment** starts with empty local caches on all instances simultaneously
5. **Cache failure/failover** with no replica

### Defences

**1. Single flight / request coalescing (the picture's third box):** when many callers want the same missing key, let **one** load it while the others **wait for that result** (next step covers it in detail).

**2. Jittered TTLs:** add randomness so keys don't expire together:

```java
Duration ttl = Duration.ofMinutes(10).plusSeconds(ThreadLocalRandom.current().nextInt(0, 120));      // 10–12 minutes
```

**3. Refresh-ahead / soft expiry:** keep serving the old value while one background task refreshes it. Caffeine's `refreshAfterWrite(Duration.ofMinutes(8))` with `expireAfterWrite(Duration.ofMinutes(15))` returns the stale value instantly after 8 minutes and reloads asynchronously; callers never see the 400 ms rebuild:

```java
LoadingCache<Long, Product> cache = Caffeine.newBuilder()
        .maximumSize(10_000)
        .refreshAfterWrite(Duration.ofMinutes(8))          // after 8 min: serve old value, reload in the background
        .expireAfterWrite(Duration.ofMinutes(15))          // hard limit
        .build(id -> repo.findById(id).orElseThrow());
```

**4. Probabilistic early expiration (XFetch):** each request, near expiry, has a small random chance of refreshing early, so the refresh happens before the herd arrives.

**5. Locking in a shared cache:** `SET lock:product:7 token NX EX 5`; the winner rebuilds, the rest wait briefly or serve stale data. Always give the lock a TTL (so a crash doesn't strand it), verify ownership on release (Lua compare-and-delete), and design for the lock expiring mid-rebuild.

**6. Pre-warming:** load known-hot keys before a deployment takes traffic (readiness gate), and warm new nodes from a snapshot or by replaying hot keys.

**7. Serve stale on error:** if the rebuild fails or times out, return the last known value (`stale-while-revalidate`, `stale-if-error`) instead of an error.

**8. Rate-limit or bulkhead the origin:** a bounded pool for cache-miss loads (the resilience lesson) so a stampede queues or sheds rather than overwhelming the database.

### Related cache-failure patterns

| Problem | What happens | Defence |
|---|---|---|
| **Penetration** (misses for keys that don't exist) | Attackers/bugs request random ids; every request misses and hits the DB | Negative caching with a short TTL; a **Bloom filter** of valid ids; input validation |
| **Hot key** | One key gets so much traffic that a single Redis shard or CPU saturates | Local L1 cache in front; replicate hot key under several names (`product:7#1..#8`) |
| **Big key** | A giant value blocks Redis's single-threaded command execution | Split values; compress; avoid multi-MB entries |
| **Avalanche** | A large fraction of keys expire/cache dies at once | Jitter; replicas/cluster; pre-warm; circuit breaker + shedding |
| **Inconsistency** | Reader repopulates an old value after a write | Update DB then delete key; short TTL; versioning |
| **Memory pressure/eviction storm** | `maxmemory` reached; important keys evicted | Capacity planning; `allkeys-lru`/`lfu`; separate caches for separate purposes |

### Eviction policies

When the cache is full, which entry goes? **LRU** (least recently used), **LFU** (least frequently used), **TinyLFU** (Caffeine's Window-TinyLFU: near-optimal hit rates, resistant to one-off scans), FIFO, TTL-based. Redis `maxmemory-policy allkeys-lru` / `allkeys-lfu` / `volatile-ttl`. Choose by access pattern, and watch the **eviction rate**: constant eviction means the cache is too small for the working set.

### Reading the diagram

Three boxes: `requests (same key)`, `cache (miss)` and `single flight (load once)`. **The cache box has just failed to find the key for a crowd of callers; the single-flight box is the answer to the crowd, collapsing all of them into one request to the origin.** Say how many database queries the stampede above would issue with and without single flight.

### What an interviewer will push on

*"What is a cache stampede and how do you prevent it?"* "When a hot key expires or the cache is cold, many requests miss simultaneously and all hit the database for the same data. I prevent it with request coalescing so one caller loads and others wait, jittered TTLs, refresh-ahead or serving stale while refreshing, pre-warming, and bounded loading concurrency to protect the origin."

*"What if the cache itself goes down?"* "The database sees full load, so I plan for it: replicas or a cluster for Redis, a local L1 cache as a buffer, circuit breakers and load shedding in front of the database, and capacity or fallbacks so a cold cache degrades rather than collapses the service."

> **New words**
> - **Cache stampede:** many simultaneous misses for the same data.
> - **Mass expiry / avalanche:** many keys expiring or lost at once.
> - **Jitter:** random variation in TTLs.
> - **Refresh-ahead:** reloading before expiry.
> - **Stale-while-revalidate:** serve old data while fetching new.
> - **Bloom filter:** a compact structure that can say "definitely not present".
> - **Hot key / big key:** a key with extreme traffic / an enormous value.
> - **Eviction policy (LRU/LFU):** which entry to remove when full.

### Check yourself

**1. Why do identical TTLs on bulk-loaded keys cause trouble?**
They all expire at the same moment, so every key misses together.

**2. What does `refreshAfterWrite` give you that `expireAfterWrite` alone doesn't?**
Callers keep getting the old value instantly while a background reload happens, so no one waits for the rebuild.

## 3
### Coalesce: one loader, many waiters

The caption: *"Others wait for the first load."* The picture's last box: `database (protected)`.

### Single flight

Recall the chaiwala: 2,000 people ask for a fresh pot at once. A sensible vendor says: "I'm brewing it now, wait a minute", and pours the same pot for everyone. **Single flight** (request coalescing) does this for a cache: the first request for a missing key starts the load; every other request for that key **waits for that same load** and receives its result. The database sees **one** query regardless of how many callers were waiting.

```
without:  2,000 callers → 2,000 identical DB queries (400 ms each, in parallel, until the pool is exhausted)
with:     2,000 callers → 1 DB query → 1,999 callers wait ~400 ms and get the same result
```

Go has `singleflight` in `golang.org/x/sync`; in Java it's built into good caches.

### Caffeine does it for you

`Cache.get(key, loader)` and `LoadingCache` are **atomic per key**: if several threads ask for the same missing key concurrently, **one runs the loader and the rest block until it finishes**:

```java
LoadingCache<Long, Product> cache = Caffeine.newBuilder().maximumSize(10_000).expireAfterWrite(Duration.ofMinutes(10)).build(id -> repo.load(id));
Product p = cache.get(42L);       // 2,000 concurrent callers → loader runs once
```

`AsyncLoadingCache` returns a `CompletableFuture`, and the cache stores the in-flight future, so waiters share it without blocking threads (ideal with virtual threads or reactive code):

```java
AsyncLoadingCache<Long, Product> cache = Caffeine.newBuilder().maximumSize(10_000).buildAsync((id, executor) -> CompletableFuture.supplyAsync(() -> repo.load(id), executor));
CompletableFuture<Product> f = cache.get(42L);
```

A manual implementation, to understand the mechanism:

```java
class SingleFlight<K, V> {
    private final ConcurrentHashMap<K, CompletableFuture<V>> inFlight = new ConcurrentHashMap<>();

    V load(K key, Supplier<V> loader) {
        CompletableFuture<V> mine = new CompletableFuture<>();
        CompletableFuture<V> existing = inFlight.putIfAbsent(key, mine);           // atomic: exactly one caller wins
        if (existing != null) return existing.join();                              // others wait for the winner's result
        try {
            V v = loader.get();
            mine.complete(v);
            return v;
        } catch (Throwable t) {
            mine.completeExceptionally(t);                                         // waiters see the failure too
            throw t;
        } finally {
            inFlight.remove(key, mine);                                            // allow the next attempt
        }
    }
}
```

Design points:

- **Timeouts for waiters:** if the loader hangs, all waiters hang with it. Use `orTimeout`, and bound the loader itself
- **Failures are shared:** all waiters get the same exception. Don't cache failures for long (or use a short negative TTL), and let the next request retry
- **Cancellation:** a waiter giving up shouldn't cancel the shared load
- **Per-instance only:** each JVM coalesces its own callers; with 20 instances you still get up to 20 loads. To coalesce across the fleet use a **distributed lock** or a small number of cache-fronting nodes, or accept that 20 queries is fine
- **Threads and memory:** blocked waiters hold threads (cheap with virtual threads; costly with a platform-thread pool of 200: bound the wait or use async loading)

### Distributed single flight (Redis lock)

```java
String lockKey = "lock:product:" + id;
String token = UUID.randomUUID().toString();
Boolean won = redis.opsForValue().setIfAbsent(lockKey, token, Duration.ofSeconds(5));       // SET NX EX
if (Boolean.TRUE.equals(won)) {
    try {
        Product p = repo.load(id);
        redis.opsForValue().set(cacheKey, serialise(p), ttlWithJitter());
        return p;
    } finally {
        releaseIfOwner(lockKey, token);                                      // Lua: if get(key)==token then del(key)
    }
} else {
    return waitForCacheOrServeStale(cacheKey, Duration.ofMillis(300));        // poll briefly, or fall back to stale/default
}
```

Pitfalls: lock TTL shorter than the load (two loaders run, still fine, just duplicate work), a crashed holder (the TTL clears it), releasing someone else's lock (always compare the token), and Redis failover losing the lock (acceptable for a cache: the worst case is a duplicate load). Locks used for **correctness** (not just efficiency) need much stronger designs (fencing tokens): a cache lock only needs to be *good enough*.

### When the service cannot survive without its cache

Be honest about **cache dependency**. If the cache hit rate is 99% and the database is provisioned for 1% of traffic, then a cache outage, flush or restart makes the service fall over. Checklist:

| Question | Action |
|---|---|
| What load does the database see at 0% hit rate? Can it survive? | Load test with the cache disabled; know the answer |
| What happens on a cold start of all instances? | Pre-warm; staggered rollouts; readiness gating on warm-up; slow start |
| Is the cache a single point of failure? | Redis replicas/cluster, automatic failover; a local L1 fallback |
| How does the service behave if the cache errors? | Treat the cache as **optional**: catch cache exceptions, log, and go to the origin (with a bulkhead and timeouts); don't fail requests because the cache is down |
| Can the origin be protected during a storm? | Concurrency limit on loaders, circuit breaker, **load shedding** (resilience lesson), serve stale |
| Do we alert on hit-rate drops? | Yes: hit rate falling is an early warning of a stampede or key-design bug |
| Are TTLs and sizes right? | Size to the working set; watch evictions |

Put timeouts on cache calls too (a Redis call without a timeout is the same hazard as any other remote call: 10 ms, not 10 s), and make **the cache's failure** a degraded mode instead of an outage.

### Metrics

Hit rate (overall and per cache), miss latency (origin load time), eviction count, entry count and size, load failures, in-flight loads, stale-served count, Redis latency/errors, lock contention. Caffeine's `recordStats()` plus Micrometer's cache binders (`CaffeineCacheMetrics`) expose these.

```
alert: hit_rate < 80% for 5 min (baseline 97%)  → something changed: key design, TTL, flush, traffic pattern
alert: origin_load_p99 rising + evictions rising → cache too small
```

### Testing caching behaviour

```java
@Test void concurrentMissesLoadOnce() throws Exception {
    AtomicInteger loads = new AtomicInteger();
    LoadingCache<Long, String> cache = Caffeine.newBuilder().build(id -> { loads.incrementAndGet(); Thread.sleep(200); return "p" + id; });
    try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
        var futures = IntStream.range(0, 500).mapToObj(i -> pool.submit(() -> cache.get(7L))).toList();
        for (var f : futures) f.get();
    }
    assertEquals(1, loads.get());                          // 500 callers, one load
}
```

Also test: expiry and refresh (with a fake `Ticker`), invalidation after write, cache-down fallback to the origin, and that stale values are served on loader failure.

### The whole answer, in one minute

> "A cache keeps hot answers close: a local Caffeine cache is fastest but per-instance, a shared Redis cache is consistent and larger but costs a hop, often combined; I use cache-aside with bounded size and TTLs, evict or delete on writes, and decide per item how stale it may be, never caching data that must be exact. The danger is a stampede: a hot key expiring, mass expiry from identical TTLs, or a cold cache sends thousands of identical requests to the database at once. I defend with single flight so one caller loads while the rest wait for its result, jittered TTLs, refresh-ahead or serving stale while revalidating, pre-warming, negative caching and bounded origin concurrency. And I treat the cache as an accelerator not a crutch: I know the database load at a zero percent hit rate, make cache errors fall back to the origin with timeouts, and monitor hit rate, evictions and load times so a cache failure degrades the service instead of ending it."

### Reading the diagram

Four boxes: `requests (same key)`, `cache (miss)`, `single flight (load once)` and `database (protected)`. **The database box receives one request however many callers arrived above it; the protection comes from the single-flight box standing in front, not from the database being any stronger.** Say what protects the database across twenty instances if single flight only works inside each one.

### What an interviewer will push on

*"How does single flight work?"* "The first caller for a missing key registers an in-flight load, for example a future in a concurrent map or a Caffeine loading cache, and later callers for the same key wait on that same result instead of querying the origin, so many concurrent misses cause one load; failures and timeouts must be handled for the waiters too."

*"How would you make sure the system survives a cache outage?"* "Load-test with the cache off to know the database's limit, treat the cache as optional with timeouts and fallback to the origin behind a bulkhead and circuit breaker, shed load if needed, serve stale data where acceptable, keep Redis highly available, and pre-warm on restarts."

> **New words**
> - **Single flight / coalescing:** sharing one load among concurrent callers.
> - **In-flight load:** a load that has started but not finished.
> - **`LoadingCache`:** a cache that loads missing values itself.
> - **Distributed lock:** a lock shared across instances.
> - **Fencing token:** a number that prevents stale lock holders acting.
> - **Cold start:** starting with an empty cache.
> - **Pre-warming:** filling a cache before traffic arrives.
> - **Degraded mode:** reduced but functioning behaviour.

### Check yourself

**1. How many database queries do 500 concurrent callers for one missing key cause with a Caffeine loading cache?**
One: the others wait for that load.

**2. Why should cache failures not fail the request?**
The cache is an optimisation, so the service can fall back to the origin, provided that path is protected.
