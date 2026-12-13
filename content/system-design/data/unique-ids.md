## Why this is a design question

A single database hands out IDs with an auto-increment column. Once you have many database shards, many services writing at once, or clients that create records offline, a single counter becomes a bottleneck and a single point of failure. You still need IDs that are **unique**, and usually also:

- **compact** (64-bit integers index and join better than 128-bit strings);
- **roughly time-ordered**, so new rows append to the end of a B-tree index instead of scattering writes, and so you can sort by ID instead of by timestamp;
- **not guessable**, when IDs appear in public URLs;
- **generated without coordination**, so creating an ID never waits on another machine.

## Option 1: UUIDs

A **UUIDv4** is 122 random bits. Collisions are astronomically unlikely (you'd need ~10¹⁸ IDs for a one-in-a-billion chance), and any machine, including a phone, can generate one with no coordination.

The downsides: 128 bits (36 characters as text), and **random order**. Inserting random keys into a B-tree index touches random pages, which hurts cache hit rates and causes page splits; at high insert rates this is a measurable slowdown.

**UUIDv7** (standardised in RFC 9562) fixes the ordering: the first 48 bits are a Unix millisecond timestamp, the rest random. You get roughly time-sorted, coordination-free, standard IDs, and it's now a good default when 128 bits is acceptable. Similar formats: ULID, KSUID.

## Option 2: Snowflake-style 64-bit IDs

Twitter's Snowflake layout packs a 64-bit integer:

| Bits | Field | Meaning |
|---|---|---|
| 1 | sign | always 0 |
| 41 | timestamp | milliseconds since a custom epoch (~69 years) |
| 10 | machine id | 1,024 generators |
| 12 | sequence | 4,096 IDs per millisecond per machine |

Each generator produces up to ~4 million IDs per second with no coordination per ID. IDs sort by time (to the millisecond, across machines), fit in a `BIGINT`, and reveal their creation time, which is handy for debugging and sharding by time.

The hard parts:

- **Assigning machine ids** uniquely: from a coordination service (ZooKeeper/etcd lease), from the deployment (StatefulSet ordinal), or from a database table on start-up. Two generators with the same id produce duplicates.
- **Clock going backwards** (NTP correction, VM migration): the generator must refuse to issue IDs, or wait, until the clock passes the last timestamp it used. Otherwise it may repeat IDs.
- **Sequence overflow** within one millisecond: wait for the next millisecond.

Variants shift the bit budget: more machine bits for big fleets, fewer timestamp bits for shorter lifetimes. Instagram embedded the logical shard id in the ID so the shard can be found from the ID alone.

## Option 3: database ranges (ticket servers, hi/lo)

A central counter hands out **blocks**: a service asks for the next 1,000 IDs, gets 51,000–51,999, and assigns them from memory. The central store is touched once per thousand IDs, so it's not a bottleneck, and IDs are compact and mostly increasing. Run two ticket servers (one issuing odd, one even numbers) for availability. A crash loses the unused part of a block, leaving gaps, which is fine because IDs are not supposed to be dense.

## Public-facing IDs

Sequential IDs in URLs leak business information (`/orders/10345` today and `/orders/10945` tomorrow means about 600 orders a day) and invite enumeration. Either use random IDs publicly (UUIDv4, or a random 64-bit token), or keep a sequential internal key and expose a separate opaque public id or slug. Never rely on unguessable IDs for **authorisation**. Always check access.

## Worked example: a messaging service

- 500k messages per second at peak, across 200 shards. Message ids must sort by time within a conversation.
- Snowflake-style: 41-bit ms timestamp, 10-bit generator id (leased from etcd, renewed every 10 s; a generator that loses its lease stops issuing), 12-bit sequence. Each generator handles 4,096 per ms, and 500k/s spread over ~200 generators is ~2.5 per ms each, with plenty of room.
- The clock-skew guard refuses IDs if the clock steps back more than 5 ms, and alerts.
- Public API exposes the same IDs as decimal strings, because JavaScript numbers lose precision above 2⁵³.

## What interviewers probe

- **Mid level:** why auto-increment doesn't scale out, and UUIDs as a first answer.
- **Senior:** the Snowflake layout and its capacity, ordering and index locality, machine-id assignment and clock issues, and choosing between UUIDv7, Snowflake and ranges.
- **Staff:** ID formats as long-lived contracts (you can't change them easily), embedding shard or region, multi-region uniqueness, exposure and privacy concerns, and migrating ID schemes.
