## Requirements

"Design a database that is sharded across continents but behaves like one database." Banking, inventory, ad budgets and account metadata want this.

**Functional:** SQL-like tables, secondary indexes, multi-row transactions across shards, online schema change.

**Non-functional:** strongly consistent (if transaction T1 commits before T2 starts anywhere, everyone sees them in that order); survives a zone or region loss with no data loss; scales by adding machines; read latency low near the data.

## The central trade-off

Synchronous replication across regions means a write waits for a quorum round trip: roughly 10 ms within a region, 100 ms or more across continents. Nothing removes that cost. Design is about **where the quorum sits** and **which requests can skip it**.

## Architecture

- Data is split into **ranges** (splits) of the primary key. Ranges split and move automatically as they grow or get hot.
- Each range is replicated by its own **consensus group** (Paxos or Raft) across zones or regions, with a long-lived **leader**.
- The leader holds the lock table for its range and coordinates transactions.
- A transaction spanning ranges runs **two-phase commit** where every participant is itself a consensus group. That answers the classic objection to 2PC: a participant is not a single machine whose crash blocks everyone.

## Deep dive 1: ordering without a central clock

To give each transaction a timestamp that respects real-time order, you can:

1. **Ask one timestamp oracle.** Simple and correct; every transaction pays a round trip to it and it must be highly available. Good within a region.
2. **Bound clock error and wait it out.** Spanner's TrueTime returns an interval `[earliest, latest]` that is guaranteed to contain the real time, using GPS receivers and atomic clocks. The coordinator picks a commit timestamp at the top of the interval and then **waits until that time is definitely past** before making the commit visible. Commit latency grows with clock uncertainty, so keeping uncertainty at a few milliseconds is the engineering work.
3. **Hybrid logical clocks** (CockroachDB, YugabyteDB): physical time plus a logical counter, with a configured maximum skew. Reads that encounter a value inside the uncertainty window restart. No special hardware, weaker guarantee if the skew bound is broken.

Explaining commit wait correctly is the most common senior/staff differentiator on this question.

## Deep dive 2: the transaction path

**Read-write transaction:**

1. Read under locks at the range leaders; buffer writes on the client.
2. Pick one participant group as **coordinator**.
3. Prepare: each participant leader locks, chooses a prepare timestamp and logs it through its consensus group.
4. The coordinator picks the commit timestamp (at least as large as every prepare), logs the commit, waits out uncertainty, replies.
5. Participants apply and release locks.

Deadlocks are prevented with a wound-wait rule: an older transaction can abort a younger one holding a lock it needs.

**Read-only transaction:** pick a timestamp and read versions at that timestamp from any replica that is caught up to it. **No locks, no two-phase commit**, served close to the user. This works because storage keeps multiple versions.

**Bounded staleness reads** ("at most 10 s old") are cheaper still, since the nearest replica can almost always answer.

## Deep dive 3: schema and locality

Latency is decided by how many groups a transaction touches.

- **Interleave** child rows with their parent (order lines under the order) so they share a range.
- Avoid monotonically increasing primary keys: they send every insert to the last range. Hash or bit-reverse a prefix.
- Put the leader of a tenant's ranges in the tenant's home region. Writes then pay one local quorum if the replicas are placed well.
- Secondary indexes are themselves ranges; updating one turns a single-group write into two-phase commit.

## Deep dive 4: placement and failure

With 5 replicas over 3 regions (2, 2, 1 where the fifth is a voting-only witness), losing any one region still leaves a majority. Latency is set by the second-closest region, so region choice matters more than replica count.

- **Leader failure:** a new election after the lease expires; the range is unavailable for a few seconds.
- **Minority partition:** it cannot commit; it can serve stale reads if you allow them.
- **Hot range:** split by load; a single hot row cannot be split, so redesign the schema.

## Numbers to quote

Intra-region commit: a few ms. Multi-region commit: tens to hundreds of ms depending on geography. A single range handles thousands of writes a second; throughput comes from having many ranges. A single row updated by every request (a global counter) is limited to one group's serial rate, whatever the cluster size: shard the counter.

## Operating it

Watch transaction abort rate, lock wait time, clock uncertainty, replication lag, leader placement and range hot spots. Schema changes are rolled through intermediate states so servers on two adjacent versions remain compatible.

## Follow-up questions

**Is this a violation of CAP?** No. During a partition the minority side refuses writes: it is a CP system with very high availability in practice because partitions that cut a majority are rare.

**When would you not use it?** When the data partitions cleanly by tenant and cross-tenant transactions never happen; sharded single-region databases with async replicas are far cheaper.

**How is serializability different from external consistency?** Serializable means equivalent to some serial order. External consistency also requires that order to respect real time.


## A worked transaction: move money between two accounts in different ranges

1. The client reads both balances; each range leader takes a lock.
2. It sends buffered writes: debit A, credit B. It names range A as coordinator.
3. Range B's leader locks, picks a prepare time and replicates a prepare record through its group.
4. Range A's leader picks a commit time no earlier than any prepare time or its own clock, replicates the commit record, waits until that time has certainly passed, then answers.
5. Both apply the change and release locks.

Count the delays: one consensus round at B, one at A, one message between them, plus the wait. If both leaders are in the same region and replicas are nearby, this is a few milliseconds; if leaders are on different continents it is hundreds. **Leader placement is a performance feature.**

If the client disappears mid-way, the participants' timeouts abort it. If the coordinator leader dies after committing, its group still holds the record, and the new leader finishes the protocol.

## Data modelling for performance

| Choice | Effect |
|---|---|
| Sequential primary key | all inserts hit one range |
| Hashed or random prefix | writes spread; range scans by time get harder |
| Child interleaved under parent | parent and children commit in one group |
| Global secondary index | writes become multi-group transactions |
| Covering index | reads avoid a second lookup |

A frequent design: primary key `(tenant_id, entity_id)`. Transactions stay inside one tenant and usually one range, and a tenant can be placed near its users.

## Replication topologies

- **Zonal replicas in one region:** fastest writes; a region loss means downtime.
- **Three regions, five replicas:** survives a region; write latency is the round trip to the second-nearest.
- **One region plus async replicas elsewhere:** fast writes, stale remote reads, data loss on region failure.

Offer these as choices per table, not one setting for the whole database.

## Failure modes, rollout and cost

- **Long transactions** hold locks and cause aborts; keep user think-time out of transactions.
- **Retries:** aborted transactions must be retried by the client library, so transaction bodies need to be free of side effects.
- **Clock problems** (for hybrid clocks): a node with a skew beyond the bound must remove itself.

Migrating from sharded MySQL: copy with change data capture, verify row by row, dual-read, then move writes one tenant at a time with a way back.

Cost: every byte is stored several times and every write crosses the network to a quorum. Cross-region traffic is often the surprise line item. Keep strongly consistent global tables for the small data that needs them; put logs and events elsewhere.

## In production

Google's *Spanner* paper (OSDI 2012) describes TrueTime, commit wait, two-phase commit over Paxos groups and lock-free read-only transactions. CockroachDB and YugabyteDB publish design documents for the hybrid-logical-clock approach.

## Harder follow-ups

**Why does waiting make timestamps correct?** The timestamp is at or after the latest possible current time when chosen. Once every clock must be past it, any transaction that starts afterwards will get a larger timestamp.

**What happens if clock uncertainty grows to 100 ms?** Commits slow by about that much; correctness holds as long as the bound is honest.

**A single "tickets remaining" row is updated 50k times a second.** No topology fixes this. Split the inventory into buckets, or serialise through one in-memory owner and persist batches.

**How do you do a consistent backup?** Read all ranges at one timestamp; multi-versioning makes that a normal read-only transaction.
