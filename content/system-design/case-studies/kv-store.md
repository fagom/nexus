## Questions to ask first

What are the key and value sizes, the read to write ratio, and the durability promise? Is stale data acceptable after a write, and must the store survive the loss of a whole region?

## 1. Requirements

**Functional**

- `put(key, value)`, `get(key)`, `delete(key)`; values up to 1 MB.
- Callers choose per request between stronger and faster consistency.

**Non-functional**

- Petabytes of data, millions of operations per second.
- **Always writable**: accept writes while some nodes, or a whole zone, are down.
- Low, predictable latency (single-digit milliseconds at p99).
- Grow by adding nodes, with no downtime.

This is a Dynamo-style design that leans **AP**: availability over strict consistency, with tunable quorums.

## 2. Estimates

- 1 PB of user data × 3 replicas = 3 PB on disk, plus ~30% for compaction headroom → ~4 PB.
- At 8 TB usable per node → about **500 nodes**.
- 3M ops/s across 500 nodes is 6k coordinator requests per node, and roughly 3× that in replica operations. Comfortable for SSDs and a log-structured engine.

## 3. Partitioning

Use **consistent hashing with virtual nodes**. Hash the key onto a ring; each physical node owns many small ranges. Adding a node takes a little data from many peers, and a failed node's load spreads across the cluster. Bigger machines get more virtual nodes. Rebalancing is throttled so it doesn't hurt live traffic.

## 4. Replication and quorums

A key is stored on the first **N = 3 distinct physical nodes** clockwise from its position, placed in different zones (its *preference list*). Any node can act as **coordinator**.

- A write is sent to all N and succeeds after **W** acknowledgements.
- A read asks replicas and waits for **R** responses, returning the newest version.
- With **R + W > N** (e.g. 2 + 2 > 3), a read overlaps the latest successful write.

| Setting | Behaviour |
|---|---|
| W=2, R=2 | balanced, the default |
| W=1, R=1 | fastest, may read stale data |
| W=3, R=1 | fast reads, writes fail if any replica is down |

### Sloppy quorum and hinted handoff

If a replica is unreachable, the coordinator writes to the **next healthy node** with a *hint* naming the intended owner. When the owner returns, the hinted data is handed back. Writes stay available, at the cost that R + W > N no longer strictly guarantees overlap during the failure.

## 5. Versioning and conflicts

Concurrent writes to the same key on different sides of a failure are inevitable.

- **Version vectors** record which writes each version has seen. If one dominates, discard the older. If neither does, they are **concurrent**: keep both as *siblings* and let the application merge them (union of cart items, for example).
- **Last-writer-wins** by timestamp is simpler and silently loses data when clocks disagree. Offer it only where that is acceptable.

Deletes write a **tombstone**, kept long enough that a lagging replica cannot resurrect the value.

## 6. Failure detection and repair

- **Gossip**: each node periodically exchanges membership and heartbeat state with a few random peers. Failure detection (for example phi-accrual) is a suspicion level, not a yes or no.
- **Read repair**: a read that sees stale replicas writes the newest version back to them.
- **Anti-entropy**: for data nobody reads, replicas compare **Merkle trees** of each key range and transfer only the branches that differ.

## 7. The storage engine on each node

A **log-structured merge tree**:

1. Append to a **commit log** (durability).
2. Insert into an in-memory **memtable**.
3. When full, flush to an immutable sorted file (**SSTable**).
4. A **Bloom filter** per file skips files that cannot hold the key.
5. **Compaction** merges files, drops overwritten values and expired tombstones.

Writes are sequential and fast. Compaction competes for I/O, so it must be throttled and leave disk headroom.

## 8. Request path

1. The client library knows the ring and sends the request to a replica directly, saving a hop.
2. The coordinator sends to the preference list in parallel and waits for W or R.
3. Slow replicas can be **hedged** to keep the tail low.

## 9. Trade-offs and staff-level concerns

- **Hot keys**: partitioning spreads keys, not load. Add caching, or split a hot key.
- **No range scans or multi-key transactions** in this design. If they are needed, use range partitioning with consensus per range instead.
- Operations: node replacement, rolling upgrades, repair scheduling, capacity headroom for losing a zone.
- **Multi-region**: replicate asynchronously between regions with local quorums.

## In production

Amazon's Dynamo paper is the classic reference: consistent hashing with virtual nodes, replication to a preference list of distinct hosts, tunable N, R and W with (3, 2, 2) common, sloppy quorum with hinted handoff, Merkle-tree repair and vector clocks, with targets set at the 99.9th percentile. See [Dynamo](https://www.allthingsdistributed.com/2007/10/amazons_dynamo.html). Google's [Bigtable](https://research.google/pubs/bigtable-a-distributed-storage-system-for-structured-data/) is the other family, scaling a structured store across thousands of servers.

## Worked capacity

10 TB of data with three replicas is 30 TB; at 2 TB usable per node with free space for compaction, about 20–25 nodes. 100,000 reads a second with R = 2 is 200,000 replica reads, well within that.

## API

```
put(key, value, context?, consistency)    get(key, consistency) → values[], context
delete(key)                                writes a tombstone
```

## Deep dive: deletes

A delete cannot simply remove the data, or a replica that missed it would bring it back during repair. Write a **tombstone**, keep it longer than the longest expected outage, and repair within that window.

## Deep dive: adding a node

With virtual nodes, a new machine takes small ranges from many others, so load spreads. Stream the ranges while still serving from the old owners, then switch ownership. Throttle the streaming or it starves live traffic.

## Deep dive: hot keys

Consistent hashing balances keys, not requests. Detect hot keys and cache them, or split a write-heavy counter into several keys and sum them.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Node down briefly | hints pile up | replay on return |
| Node lost | under-replicated | re-replicate from others |
| Partition | divergent versions | siblings or last-write-wins, stated explicitly |
| Compaction behind | slow reads | monitor, throttle writes |

## Rollout and cost

Upgrade one node per replica set at a time. Cost is disk and the headroom that compaction and rebuilds require.

## Debugging latency and inconsistency

A slow tail in a replicated store usually traces to one node: compaction consuming disk, a garbage collection pause, a hot key or a failing drive. Break latency down per replica, and use hedged reads so that one slow copy does not set the response time. Hot keys need their own answer (caching in the coordinator, or splitting the key) because adding nodes does not help a single key.

When a client reads a value older than one it wrote, check the quorum settings actually used, whether a hinted handoff was still pending, and whether clock skew let an older write win under last-writer-wins. That last case loses data silently; versions from a logical clock, or returning both siblings to the application, avoid it.

## Operating the cluster

Rebalancing and repair move a lot of data and compete with foreground traffic, so throttle them and watch latency while they run. Run anti-entropy often enough that deletion markers are propagated before they are discarded, or deleted data comes back. Test recovery by actually removing nodes and a whole zone, and know how long re-replication takes, since during that time another failure is what loses data.

## Harder follow-ups, answered

**A write succeeded and an immediate read misses it. How is that possible with quorums?** A sloppy quorum may have written to stand-in nodes, or the read used a smaller quorum. Strict quorums with overlapping read and write sets, plus read repair, narrow it; linearisable behaviour needs a consensus-based design.

**Add a node without a latency spike.** Stream its ranges at a limited rate, serve from old owners until it is caught up, then switch ownership.

## The two-minute answer

"Keys are placed by consistent hashing with virtual nodes and replicated across zones. Each node writes to a log and an in-memory table, flushed to sorted files and compacted. Reads and writes use tunable quorums; hinted handoff, read repair and tree comparison bring replicas back together. Conflicts are resolved by versions, not by trusting clocks blindly. Gossip tracks membership. I watch per-replica latency, compaction backlog and hot keys, throttle rebalancing, and test by killing nodes. If the product needs linearisable updates, I would use consensus per partition and pay the latency."

## What interviewers look for

- **Mid level:** hashing keys to nodes and replicating them.
- **Senior:** consistent hashing with virtual nodes, N/R/W quorums, version conflicts, LSM storage.
- **Staff:** hinted handoff and its effect on guarantees, anti-entropy, tombstones, hot keys, operating it, and when a consensus-based (CP) design is the better choice.
