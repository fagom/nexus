## The setting

Data is replicated across machines (and often regions) for availability and latency. Replicas communicate over a network, and networks can **partition**: a switch fails, a region link drops, a GC pause makes a node unreachable for 20 seconds. CAP and PACELC describe what you can promise in those moments, and the everyday trade-off when nothing is broken.

## CAP, stated precisely

For a replicated data store, during a **network partition (P)** you must choose between:

- **Consistency (C)**, specifically linearisability: every read sees the most recent completed write, as if there were one copy. Nodes that can't confirm they're up to date must refuse requests (or block).
- **Availability (A)**: every request to a non-failed node gets a non-error response, even if it might be stale or might conflict with writes on the other side of the partition.

You don't "choose two of three". Partitions are not optional in a distributed system; they will happen. The real choice is **what you do when one happens**: refuse some requests to stay consistent (**CP**), or answer everything and reconcile later (**AP**).

Example: two data centres, a link failure, and a user updating their shipping address.

- **CP**: the minority side can't reach a quorum, so writes (and linearisable reads) there fail until the link recovers. No one ever sees conflicting addresses.
- **AP**: both sides accept writes. If the user changes the address on one side and support changes it on the other, you now have two values and need a merge rule (last writer wins, keep both, application merge).

## PACELC: the everyday trade-off

CAP only talks about partitions, which are rare. PACELC adds the common case: **if Partitioned, choose A or C; Else, choose Latency or Consistency.**

Even with a healthy network, strong consistency costs latency: a write must reach a quorum, often across zones or regions, before it's acknowledged, and linearisable reads must confirm they're current. Weaker consistency lets a replica answer locally and immediately.

| System (typical config) | Partition | Else |
|---|---|---|
| Spanner, CockroachDB, etcd, ZooKeeper | PC | EC: pays quorum latency |
| DynamoDB, Cassandra (default levels) | PA | EL: fast local replicas, eventual consistency |
| MongoDB (majority writes and reads) | PC | EC |
| Async-replicated Postgres with read replicas | primary-only writes | EL for replica reads (lag) |

Many systems are **tunable** per request. Cassandra's `QUORUM` vs `ONE`; DynamoDB's strongly consistent vs eventually consistent reads (strong costs twice as much and isn't available on global secondary indexes).

## Consistency is a spectrum

Between "linearisable" and "eventually consistent" sit useful guarantees:

- **Read-your-writes**: after I update my profile, *I* see the update (others may lag). Implement by routing a user's reads to the primary for a few seconds after a write, or by tracking the version they wrote.
- **Monotonic reads**: I never see data go backwards. Pin a user's session to one replica.
- **Causal consistency**: if I see a reply, I also see the message it replies to.
- **Bounded staleness**: reads lag by at most, say, 5 seconds.

Often the right answer is "eventual consistency overall, plus read-your-writes for the author".

## Quorums

With N replicas, writes waiting for W acknowledgements and reads querying R replicas: if **R + W > N**, every read overlaps at least one replica with the latest write. With N = 3, W = 2, R = 2, you tolerate one failed replica for both reads and writes. W = 1, R = 1 is fast but may read stale data. (Overlap alone isn't full linearisability under concurrency and failures; consensus protocols close that gap.)

## Worked example: choosing per feature in an e-commerce site

- **Inventory decrement at checkout**: overselling the last item costs real money and trust, so choose **CP/EC** for this path: a strongly consistent store or conditional write. Accept a few milliseconds of extra latency and occasional errors during partitions.
- **Product catalogue and reviews**: **AP/EL**. Serve from local replicas and caches; a review appearing 3 seconds late is harmless.
- **Shopping cart**: AP with merge. Amazon's Dynamo paper famously merged divergent carts by union: an item might reappear after deletion, but adding to the cart never fails.
- **User's own profile edits**: eventual consistency plus read-your-writes.

## What interviewers probe

- **Mid level:** state CAP correctly, including "P isn't optional", and give a CP vs AP example.
- **Senior:** PACELC and latency costs, quorum maths, consistency levels per operation, and read-your-writes techniques.
- **Staff:** choose consistency per business invariant, explain multi-region implications (cross-region quorum latency), conflict resolution strategies, and how to communicate these guarantees to product teams.
