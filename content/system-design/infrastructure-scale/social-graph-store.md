## Requirements

"Design the store behind profiles, friendships, likes and comments." The data is a graph, the access pattern is overwhelmingly reads, and every page needs many tiny queries.

**Functional:** create, update and delete objects (users, posts) and associations between them (friend, liked, authored); query an object, or "the newest 50 likes on post X", or "do A and B know each other".

**Non-functional:** reads vastly outnumber writes; a very large number of queries per second; p99 of a few milliseconds; a writer sees their own write; availability matters more than global strictness.

## Numbers

Assume 2 billion users, each viewing pages that need 500 graph lookups, 50 times a day: 5 × 10¹³ reads a day, about 600M/s average and well over a billion at peak. Meta's TAO paper reports a billion reads and millions of writes a second. No database serves that directly, so the cache is the system and the database is its durable backing.

## Data model

Two tables are enough:

```
objects(id, type, data)
assocs(id1, type, id2, time, data)     primary key (id1, type, id2)
                                       index (id1, type, time desc)
```

The key idea is the **association list**: all edges from `id1` of one type, newest first. Almost every product query is "a slice of an association list" or "the count of one". Keep the count materialised; counting on demand is far too slow for a post with millions of likes.

Many edges have an **inverse** (friend/friend, authored/authored-by). Writing both keeps reads one-hop in either direction.

## API

```
obj_add / obj_get / obj_update / obj_delete
assoc_add(id1, type, id2, time, data)     assoc_delete(id1, type, id2)
assoc_get(id1, type, id2set)              assoc_count(id1, type)
assoc_range(id1, type, offset, limit)     assoc_time_range(id1, type, high, low, limit)
```

A small, fixed API is a feature: the cache can understand every query and keep answers correct, which a generic SQL cache cannot.

## Architecture

**Storage:** a sharded relational database (MySQL at Meta). `id` embeds the shard number, so an object and all of its outgoing edges live on one shard. The common query never crosses shards. There are many more logical shards than database hosts, so rebalancing means moving shards, not re-hashing keys.

**Cache, two levels:**

- **Followers** serve client reads. There are several follower tiers, each sharded, so read capacity grows by adding tiers.
- **Leader**: exactly one cache tier per shard per region talks to the database. All writes for the shard pass through it.

The leader is why this beats a plain look-aside cache: it serialises writes, updates its own association lists in place, prevents herds on the database, and tells followers what to invalidate or refill.

## Deep dive 1: the write path and consistency

1. A client writes to its follower.
2. The follower forwards to the shard's leader.
3. The leader writes the database, updates its cache, and replies with a version.
4. The follower applies the change before answering, so **that client reads its own write**.
5. Other follower tiers receive invalidation or refill messages asynchronously: they are eventually consistent.

For associations, sending "invalidate the whole list" would throw away a long cached list because one edge changed. The leader sends a **refill** message instead, and followers that have the list fetch the new head.

Inverse edges may live on another shard. Writing both is not atomic here: a failure can leave one side missing, repaired by an asynchronous job. Say this plainly. If the product needs atomicity, you need a cross-shard transaction and you pay for it on every write.

## Deep dive 2: multiple regions

Each region holds a full cache. Each **shard** has one primary region for its database; other regions have replicas.

- Reads are served locally.
- A write in a replica region goes to the local leader, which forwards it to the leader in the primary region. The write path crosses the ocean once; reads never do.
- Replication carries invalidations along with the data, so a region invalidates only after its replica has the new row.

Failover promotes a replica to primary. Writes not yet replicated are lost or must be reconciled: name your recovery point.

## Deep dive 3: hot spots and large lists

A celebrity object concentrates reads on one shard.

- **Shard cloning:** several followers in a tier serve the same hot shard.
- **Client-side caching** of very hot, small objects, validated by version so the server can answer "unchanged".
- **High-degree nodes:** caching 100 million follower edges is impossible. Cache the newest few thousand and the count; an existence check (`does X follow Y?`) is answered from the **small** side by querying Y's list from X's perspective.

That last trick is worth saying in an interview: choose the query direction by degree.

## Failure handling

- A follower dies: clients go to another follower tier; read-after-write can briefly be violated for them.
- A leader dies: followers route around it, sending reads straight to the database and writes to a substitute leader.
- Replication lags: stale reads, bounded by monitoring and by sending critical reads to the primary.

Design for the database being unreachable: cached reads continue, writes fail fast.

## Where graph queries do not fit

This store is built for one-hop lookups. "Friends of friends who live in Lisbon" fans out to millions of edges. Do that offline (batch) or in a specialised index, not on the request path. Refusing to make the serving store do analytics is the senior answer.

## Operating it

Track hit rate per tier, leader queue depth, replication lag, invalidation delivery lag and the largest association lists. Capacity is planned by follower tiers for reads and shard count for writes.

## Follow-up questions

**Why not a graph database?** The workload is shallow and enormous. A simple model on sharded storage with a purpose-built cache is predictable; general traversal engines are not.

**How do you add a new edge type?** Declare it with its inverse and sort key; storage does not change.

**How do privacy checks fit?** They run above this layer on every read, and are themselves graph lookups, which is why the lookups have to be so cheap.


## A worked query: rendering one post

A post page needs: the post object, its author, the newest comments with their authors, the like count, and whether the viewer has liked it.

1. `obj_get(post)` and `assoc_get(post, authored_by)`.
2. `assoc_range(post, comment, 0, 20)`, then `obj_get` for each comment and its author.
3. `assoc_count(post, liked_by)`: one materialised number.
4. `assoc_get(viewer, likes, {post})`: asked from the viewer's side, whose list is small.

That is dozens of lookups, run in a few parallel rounds, almost all cache hits. Privacy checks then add more lookups of the same kind. This is why per-lookup latency and hit rate dominate the design.

## Sharding in detail

- Assign each new object to a shard at creation and encode the shard in its id. Objects never move between shards by themselves; **shards move between hosts**.
- Map shards to cache servers with consistent hashing, and keep the map in a configuration service that all clients watch.
- Placement matters: co-locating a new comment on its post's shard makes the common traversal local.

The trap is **skew**. Shards are equal in key count, not in load. Plan for moving hot shards, splitting the busiest hosts, and adding followers rather than re-sharding.

## Failure modes at a glance

| Failure | Effect | Response |
|---|---|---|
| Follower dies | its clients fail over | another follower tier; brief loss of read-your-writes |
| Leader dies | writes for its shards reroute | substitute leader; followers read the database |
| Database primary dies | writes pause | promote a replica; reconcile the tail |
| Replica lag | stale reads remotely | route sensitive reads to primary |
| Lost refill message | stale list on a follower | versions on lists; refetch on mismatch |
| Half-written inverse | edge visible one way | repair job compares both directions |

## Migration, rollout and cost

Teams usually meet this design as a migration: from direct SQL with a look-aside cache to a graph API. Do it type by type: dual-write, shadow reads, compare, switch, delete the old path.

Cost is dominated by cache memory and the fan-out of writes to follower tiers. Levers: trim cached association lists to the recent head; give rarely accessed types a smaller pool; batch invalidations.

## In production

Meta's paper *TAO: Facebook's Distributed Data Store for the Social Graph* (USENIX ATC 2013) describes objects and associations, association lists, leader and follower cache tiers, and read-after-write behaviour, and reports a billion reads and millions of writes a second.

## Harder follow-ups

**"Mutual friends of A and B" quickly.** Fetch both friend id lists (ids only, cached as sorted arrays) and intersect. For very large lists, intersect the smaller against membership checks on the larger.

**"People who liked this, friends first."** Never scan all likers. Start from the viewer's friends and check each against the post's likers, or intersect the friend list with a recent window of likers.

**Exact like counts with millions of concurrent likes on one post.** The leader for that shard serialises updates. Batch increments for a few hundred milliseconds, or shard the counter and sum on read; show an approximate number for large counts.

**Can a client ever see an edge without its object?** Yes, briefly: they replicate independently. Readers must tolerate a missing object and skip it.
