## Requirements

"Design the caching layer for a social network" is a different question from "add Redis in front of a database". The interviewer wants to hear what goes wrong when the cache is no longer an optimisation but the thing that keeps the database alive.

**Functional:** get, set and delete by key; used by thousands of web servers to assemble pages from hundreds of small items each.

**Non-functional:** about a billion reads a second across several regions; p99 of a few milliseconds inside a data centre; the database must survive cache failures; a user must see their own writes; brief staleness for other users is acceptable.

## Numbers that shape the design

Take 1 billion reads/s with a 99% hit rate. The database still sees 10 million reads/s. A drop to 98% **doubles** database load. That single fact drives most of what follows: protect the hit rate, and never let a failure turn hits into a flood of misses.

| Quantity | Assumption | Result |
|---|---|---|
| Peak reads | given | 1B/s |
| Per cache server | ~500k simple gets/s with batching | ~2,000 servers for throughput |
| Data | 50 TB hot set, 64 GB usable per box | ~800 servers for memory |
| Replication | several frontend clusters | multiply by the cluster count |

Throughput, not memory, sizes the fleet here. Say that out loud; it changes what you optimise.

## Architecture

The standard shape is **look-aside**. A web server reads the cache; on a miss it reads the database and fills the cache. On a write it updates the database and then **deletes** the cache key. Delete rather than update, because deletes are idempotent and can be retried or replayed in any order.

A client-side router (Meta built one called mcrouter) holds the server list, uses consistent hashing to pick a server per key, batches requests, and fans a page's hundreds of gets out in parallel.

Three tiers of scope:

1. **Cluster:** web servers plus their own cache servers.
2. **Region:** several clusters sharing one database primary or replica.
3. **Global:** one primary region takes writes; other regions hold database replicas and their own caches.

## Deep dive 1: stale sets and thundering herds

Two races appear at scale.

**Stale set.** Server A misses and reads version 1 from the database. Before A fills the cache, a write changes the row to version 2 and deletes the key. A then stores version 1. It stays wrong until something else touches it.

**Thundering herd.** A popular key is deleted. Thousands of servers miss at once and all query the database for the same row.

One mechanism fixes both: the **lease**. On a miss the cache server hands the client a token bound to that key.

- A delete invalidates outstanding tokens, so A's late set is rejected.
- The server issues a token for a given key only at a limited rate. Other clients are told to wait briefly and retry; usually the value has arrived by then.

Meta's memcache paper describes exactly this arrangement, and reports leases removing the worst database spikes on their hottest keys.

For keys that tolerate staleness, serve the **previous value** (kept briefly after deletion) instead of making clients wait.

## Deep dive 2: invalidation that cannot be lost

If the web server that wrote the row also sends the delete, a crash between the two leaves a stale entry forever. So make the database the source of invalidations: a daemon tails the commit log, extracts the keys each transaction affects, and broadcasts deletes to every cache cluster in the region. Meta calls theirs *mcsqueal*.

Properties this buys you:

- Nothing is invalidated before it commits.
- A misrouted or dropped delete can be **replayed** from the log.
- Application code stops being responsible for correctness.

Batch the deletes and send them to a few routers per cluster, which unpack and route them; otherwise the all-to-all packet count is ruinous.

## Deep dive 3: failures

**A few servers die.** Re-hashing their keys onto the survivors is dangerous: one very hot key can knock over its new home, then the next, in a cascade. Meta instead keeps a small spare pool called **Gutter** (about 1% of the fleet). Clients that get no reply retry against Gutter and fill it with short expiry. Invalidations are not sent there, so entries must expire quickly.

**A whole cluster starts cold.** Let the cold cluster read from a **warm** cluster's cache on a miss rather than from the database, until its hit rate recovers. This opens its own race, so deletes in the cold cluster briefly block sets for the key.

**Incast.** Fetching hundreds of keys at once makes all replies arrive together and overflow switch buffers. Clients use a sliding window of outstanding requests: too small and latency rises, too large and packets drop.

**Hot keys.** Detect them on the router and replicate those keys to several servers, or cache them in the web server's memory for a second or two.

## Deep dive 4: regions and consistency

Writes go to the primary region. A replica region's database lags, so a delete can arrive, a reader can miss, and it can refill the cache from a replica that has not yet applied the write.

The fix for read-your-own-writes is a **remote marker**: the writer sets a marker in its region before writing to the primary. A later miss that sees the marker reads from the primary region instead of the local replica. The marker is removed once replication catches up. You pay a cross-region round trip only for data that just changed.

Note what is *not* promised: other users may briefly see old data. Say which consistency you give to whom.

## Memory management

Memory is split into size classes, so a shift in item sizes can starve one class while another has room: rebalance slabs from the class evicting youngest items. Separate workloads into **pools**, so a flood of cheap, churny keys cannot evict items that are expensive to recompute. Items that are large but rarely read can live in one **regional pool** shared by clusters instead of being copied into each.

## Operating it

- Watch hit rate, database QPS, delete-pipeline lag, Gutter traffic and p99 per pool.
- Deploy cache servers slowly; restarting one loses its contents. Keeping data in shared memory across restarts avoids that.
- Rehearse the loss of a cluster with real traffic shifting.

## Follow-up questions

**Why not write-through?** It couples write latency to the cache and still races between concurrent writers unless the cache serialises them. TAO does it that way, with a leader per shard, at the cost of building a graph-aware cache.

**How do you know the cache is consistent?** Sample keys continuously, compare cache with database after the delete pipeline has had time to run, and alert on the mismatch rate.

**What breaks first at 10×?** Usually connection counts and all-to-all traffic, not memory. Use UDP or connection pooling per host, and keep clusters bounded in size.


## A request, end to end

Walk through one page load; it shows you understand the pieces together.

1. The web server computes the keys it needs. Good code builds a **dependency graph** of the data first, so independent keys are fetched in one parallel round rather than one after another.
2. The router groups keys by destination server and sends batched gets.
3. Most return as hits within a millisecond.
4. For each miss, the server received a lease. It queries the database, then sets the value with the lease token.
5. A miss without a lease means someone else is already filling; wait a few milliseconds and retry.
6. On a write: update the database in a transaction that also records which keys are affected; delete those keys in the local cluster immediately for read-your-own-writes; let the log-tailing daemon deliver deletes everywhere.

## Designing keys and values

Most cache incidents are modelling mistakes.

- Put a **version** in the key (`user:42:v7`) when the value's shape changes, so old and new code can run together during a deploy.
- Avoid values that aggregate many rows: every change to any of them invalidates the whole thing.
- Cache **absence** ("this user has no avatar") with a short lifetime, or nonexistent keys hammer the database forever.
- Add **jitter** to expiry times so keys written together do not expire together.
- Cap value size. A few megabyte-sized values can saturate a server's network card.

## Failure modes at a glance

| Failure | Symptom | Defence |
|---|---|---|
| One server lost | misses for its keys | spare pool with short expiry |
| Popular key deleted | database spike | leases, serve-stale |
| Delete lost | permanently stale value | invalidate from the commit log, replay |
| Cluster cold | hit rate near zero | warm from a sibling cluster |
| Hot key | one server saturated | replicate or cache locally |
| Big fan-out | packet loss, latency spikes | request windows, batching |
| Whole tier down | database collapses | shed load, admit a fraction of traffic while refilling |

The last row deserves a sentence in the interview: if the cache tier is gone, the database cannot serve full traffic, so **the recovery procedure is admission control**, not a restart.

## Rollout and cost

Change the fleet gradually and compare hit rate and latency against the unchanged part. New key formats need a period where both are written or both are read.

Cost is memory plus network. Levers: compress large values; move rarely read, cheap-to-recompute data out; use flash-backed cache for large, low-rate items; share one regional copy of big items instead of one per cluster. Each lever trades latency or database load, so measure the hit-rate change before and after.

## In production

Meta's paper *Scaling Memcache at Facebook* (NSDI 2013) is the primary source for leases, the Gutter pool, log-driven invalidation, remote markers, regional pools and cold-cluster warmup. It is worth reading in full: it is the clearest account of how a simple cache became a distributed system.

## Harder follow-ups

**A celebrity's profile key gets 2M reads/s. Walk me through it.** One server cannot serve that. Detect by sampling on the router; then replicate the key across a pool (suffix the key with a replica number and pick one at random), accepting that a delete must now hit every copy. A one-second in-process cache on web servers removes most of the load with bounded staleness.

**How do you guarantee a user sees their own edit after being routed to another region?** The marker lives in one region. Either pin the user to a region for a short window after writing, or carry a version in their session and require reads at least that fresh.

**Why delete on write instead of updating the cache with the new value?** Two writers can update the cache in the opposite order to the database. Deletes commute; updates do not.

**What would you measure to justify adding cache capacity?** Eviction age per pool and the marginal hit rate: how much database load the next unit of memory removes.
