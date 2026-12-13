## What consensus solves

Many parts of a distributed system need a group of machines to **agree**: which node is the leader, whether a transaction committed, the current cluster configuration, who holds a lock, the order of writes in a replicated log. Agreement is easy when nothing fails. Consensus algorithms make agreement **safe** despite crashed nodes, lost or delayed messages and network partitions. They never let two nodes decide different values, and they make progress as long as a **majority** is alive and connected.

Paxos (Lamport) was first; **Raft** was designed to be easier to understand and implement, and is now the most common (etcd, Consul, CockroachDB, TiKV, Kafka's KRaft, many others). ZooKeeper uses the similar ZAB protocol.

## Replicated state machines

The standard approach is a **replicated log**. Each node runs the same deterministic state machine (e.g. a key-value store). If every node applies the **same commands in the same order**, they all end up in the same state. Consensus is used to agree on the contents and order of that log.

## Raft in three parts

**1. Leader election.** Time is divided into numbered **terms**. Each node is a follower, a candidate or the leader. Followers expect regular heartbeats from the leader; if one hears nothing for a randomised **election timeout** (e.g. 150–300 ms), it becomes a candidate, increments the term, votes for itself and asks the others for votes. A node grants at most one vote per term, and only to a candidate whose log is at least as up to date as its own. A candidate with a **majority** of votes becomes leader. The random timeouts make split votes rare.

**2. Log replication.** Clients send commands to the leader. The leader appends the command to its log and sends `AppendEntries` to followers. Once a **majority** have stored the entry, it is **committed**: the leader applies it and replies to the client, and followers apply it when they learn the commit index. Each entry carries its term, and followers reject entries that don't match their log at the previous index. That consistency check lets the leader find where a follower's log diverges and overwrite the divergent tail.

**3. Safety.** Because a leader must win votes from a majority, and voters only vote for candidates whose logs are at least as current, **any new leader already holds every committed entry**. Two majorities always overlap in at least one node. A committed entry can never be lost or replaced.

## Quorum maths

A cluster of N nodes needs a majority ⌊N/2⌋+1 to make progress:

| Nodes | Majority | Failures tolerated |
|---|---|---|
| 3 | 2 | 1 |
| 5 | 3 | 2 |
| 7 | 4 | 3 |

Even sizes add cost without extra tolerance (4 nodes still tolerate only 1 failure). More nodes also mean slower writes, since the leader waits for more acknowledgements, so 3 or 5 nodes is typical. Put them in different zones; across regions, each commit pays at least one cross-region round trip.

## What consensus costs, and where you meet it

- Every write goes through one leader and needs a majority round trip, so throughput is limited and latency is at least one RTT to the nearest majority.
- During a leader failure, writes pause for the election (typically a second or two, including detection).
- A minority partition can't accept writes. That's the CP choice from CAP.

So you rarely put *all* data through one consensus group. Patterns:

- **Coordination services** (etcd, ZooKeeper, Consul) hold small, critical metadata: leader election, configuration, service registry, distributed locks with **fencing tokens**, shard maps. Kubernetes stores all cluster state in etcd.
- **Distributed databases** (Spanner, CockroachDB, TiDB, YugabyteDB) run **one Raft group per shard** (range), so thousands of groups work in parallel, each with its own leader.
- **Logs**: Kafka uses KRaft for its metadata; some systems replicate their data log with Raft directly.

## Worked example: leader election for a job scheduler

Three scheduler instances must ensure exactly one runs the cron jobs.

- Each tries to acquire a lease key in etcd (`/scheduler/leader`, TTL 10 s) and renews it every 3 s. etcd's Raft group (3 nodes in 3 zones) guarantees that only one holder exists.
- The leader includes the lease's **revision number as a fencing token** in every job it writes. If an old leader paused in a long GC and wakes up after losing the lease, its writes carry a stale token and are rejected by the job store.
- If the leader dies, the lease expires within 10 s and another instance takes over. Jobs are idempotent, so a job started twice around the handover is harmless.

## What interviewers probe

- **Mid level:** why you need a majority, and what a leader does.
- **Senior:** Raft election and replication at a high level, quorum sizes and failure tolerance, using etcd/ZooKeeper for leader election and locks, and fencing tokens.
- **Staff:** where consensus belongs (metadata vs data path), multi-region placement and latency, Raft groups per shard, operational issues (disk latency, membership changes, split brain from misconfigured systems), and when weaker coordination is enough.
