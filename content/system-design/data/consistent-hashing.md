## The problem with `hash(key) % N`

You have a cache cluster of 4 servers and spread keys with `server = hash(key) % 4`. It's simple and even. Then traffic grows and you add a fifth server, so now it's `hash(key) % 5`. For almost every key the answer changes: on average **80% of keys move** (in general, all but 1/(N+1) of them). For a cache, that means a sudden flood of misses hitting the database, which may be exactly the outage you were adding capacity to avoid. Removing a failed server is just as bad.

**Consistent hashing** assigns keys so that adding or removing one server moves only about **1/N of the keys**: just the ones that must move.

## The ring

Imagine the hash space (say 0 … 2³²−1) bent into a circle.

1. Hash each **server** (by name or IP) to a position on the ring.
2. Hash each **key** to a position on the ring.
3. A key belongs to the **first server clockwise** from its position.

When you add server E, it lands at one point on the ring and takes over only the keys between its predecessor and itself, which used to belong to its successor. Every other key stays put. When a server leaves, its keys go to the next server clockwise. Lookups use a sorted array of server positions and a binary search: O(log N).

## Virtual nodes

With only a few servers, random positions split the ring unevenly. One server might own 40% of the space and another 10%. And when a server dies, *all* of its load lands on a single neighbour.

The fix is **virtual nodes**: place each physical server at many points (e.g. 100–256 positions, by hashing `serverA#0`, `serverA#1`, …). Each server then owns many small arcs spread around the ring, so:

- the load evens out (the standard deviation falls roughly as 1/√vnodes);
- a failed server's arcs are spread across *many* survivors instead of one;
- **heterogeneous hardware** gets proportionally more virtual nodes (a machine with twice the capacity gets twice the vnodes).

## Replication on the ring

Distributed databases use the ring for placement and replication. In the Dynamo-style design (Amazon Dynamo, Cassandra, Riak), a key is stored on the first server clockwise **and the next R−1 distinct physical servers**: its *preference list*. Skip virtual nodes that belong to a server you've already chosen, and ideally pick servers in different racks or zones.

## Alternatives

- **Rendezvous (highest-random-weight) hashing**: for each key, compute `hash(key, server)` for every server and pick the highest. It's just as minimal in movement, with no ring to maintain, and gives naturally even spread. It costs O(N) per lookup, which is fine for tens or hundreds of servers.
- **Jump consistent hash** (Google): a tiny, fast function mapping a key to one of N buckets with minimal movement. Buckets must be numbered 0…N−1 and can only be added or removed at the end, so it suits sharded storage more than an ad hoc cache fleet.
- **Fixed slots with a lookup table**: Redis Cluster uses 16,384 hash slots, and a cluster map assigns slots to nodes. Rebalancing moves whole slots explicitly. Many systems (Kafka partitions, Vitess, DynamoDB partitions) prefer this "many fixed partitions + directory" approach because it gives operators explicit control over moves.

## Worked example: growing a cache tier

- 10 cache nodes, 200 virtual nodes each, so 2,000 points on the ring; 50M keys, about 5M per node.
- Add an 11th node. It takes over ~1/11 of the keyspace, roughly 4.5M keys, taken in small slices from all 10 existing nodes. Only ~9% of keys miss once; with modulo hashing, ~91% would have.
- A node dies: its 200 arcs are absorbed by the other 9 nodes, each getting ~11% more load, rather than one neighbour doubling.

## Hot keys still hurt

Consistent hashing balances **keys**, not **load**. If one key (a celebrity's profile) gets 100k requests a second, it still lands on one server. Handle hot keys separately: replicate them to several nodes with random suffixes (`profile:42#3`), cache them locally in the application, or use request coalescing.

## Where you'll meet it

Distributed caches (memcached client libraries, Envoy's ring-hash and Maglev load balancing), Dynamo-style databases, CDN request routing, sticky load balancing to stateful backends, and sharded rate limiters.

## What interviewers probe

- **Mid level:** why modulo hashing reshuffles keys, and how the ring fixes it.
- **Senior:** virtual nodes, replication along the ring, the difference between key balance and load balance, and hot-key mitigation.
- **Staff:** ring vs fixed-slot directories for operability, rebalancing throttles and data movement cost, and membership changes driven by a coordination service.
