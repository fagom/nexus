## Questions to ask first

What object sizes and counts, what durability and availability targets, and what access pattern over time?

## Requirements

"Design S3." The interesting parts are durability arithmetic and keeping metadata scalable.

**Functional:** buckets and objects from bytes to terabytes; put, get, delete, list by prefix; multipart upload; versioning; lifecycle rules.

**Non-functional:** designed for extremely high durability (eleven nines is the usual target); high availability; exabyte scale; cheap per byte.

## Numbers

1 EB of user data. With three copies you buy 3 EB of disk; with erasure coding at 1.33× overhead, 1.33 EB. The difference is tens of thousands of drives. With 100,000 drives and a 1% annual failure rate, three drives fail **every day**: repair is a permanent background workload, not an incident.

## Architecture

Separate the two problems.

- **Metadata service:** `(bucket, key, version) → location, size, checksum, policy`. Billions to trillions of small records.
- **Data service:** storage nodes holding large append-only **extents**; small objects are packed into them.
- **Front end:** authentication, request routing, streaming.
- **Placement manager:** decides which disks, in which failure domains.
- **Background:** repair, scrubbing, garbage collection, lifecycle.

A write goes: front end → choose extent → write replicas → commit metadata. Committing metadata **last** means a crash leaves orphaned bytes (cleaned later), never a name pointing at nothing.

## Deep dive 1: replication against erasure coding

Reed–Solomon splits data into *k* fragments plus *m* parity; any *k* rebuild it. RS(6,3) survives any three losses at 1.5× overhead.

The catch is repair: rebuilding one fragment reads *k* others across the network. **Local reconstruction codes** add parity over small groups, so a single loss reads only its group. Microsoft's Azure Storage paper describes LRC(12,2,2): 12 data, 2 local and 2 global parity, about 1.33× overhead, with cheaper common-case repair.

A common lifecycle: write new data replicated (fast, simple), then erasure-code sealed extents in the background.

## Deep dive 2: durability

Durability comes from three things together:

1. **Redundancy** across failure domains: disks, hosts, racks, zones.
2. **Repair speed.** Data is lost when more failures arrive before repair finishes. Spreading each disk's fragments over thousands of others lets all of them rebuild it in parallel.
3. **Detecting silent corruption.** Checksum on write, verify on read and scrub cold data.

Most real losses come from software and operators, not hardware: a bad deletion job, a wrong lifecycle rule. Defend with soft delete, delayed garbage collection, versioning and rate limits on destructive operations. Saying this is a staff signal.

## Deep dive 3: metadata at scale

Listing by prefix needs keys kept in order, so partition by **key range**, splitting hot ranges. Hash partitioning spreads load better but makes listing a scatter-gather.

A burst of keys with the same prefix (timestamps) hits one range; splitting helps, and clients can randomise prefixes.

Strong read-after-write means a successful put is immediately visible to get and list. That needs a consistent metadata store (consensus per partition) and cache invalidation on the front ends.

## Deep dive 4: large and small objects

**Large:** multipart upload in independent parts, each retried alone, then a commit that lists them. Abandoned uploads need cleanup.

**Small:** millions of tiny files waste disk seeks and metadata. Pack them into large extents and index by offset; deleting leaves holes that compaction reclaims.

**Downloads:** support byte ranges; serve popular objects through a CDN; hand out signed URLs so bytes never cross your application servers.

## Failure modes

| Failure | Effect | Defence |
|---|---|---|
| Disk loss | reduced redundancy | parallel repair |
| Rack or zone loss | many fragments gone | placement across domains |
| Bit rot | corrupt reads | checksums, scrubbing |
| Metadata partition hot | slow requests | split, cache |
| Crash mid-write | orphaned data | commit metadata last, collect garbage |
| Operator deletes data | loss | versioning, delayed purge |

## Rollout, operations and cost

Track under-replicated data and **time to repair**, scrub coverage, request latency by size, and capacity headroom. New storage software goes to one failure domain at a time, so a bug cannot corrupt all copies.

Cost: capacity, then network, then requests. Levers: tier cold data to denser, slower media; wider erasure codes; delete what nobody needs.

## In production

*Erasure Coding in Windows Azure Storage* (USENIX ATC 2012) explains local reconstruction codes and the path from three replicas to coded extents.

## Debugging missing or corrupt objects

Verify checksums on write, on read and by continuous background scrubbing, and repair from the other fragments when one fails. A "not found" just after upload points at a metadata commit that failed or a listing served from a stale index. Track the number of fragments below full redundancy and how long repair takes, because durability depends on repairing faster than failures accumulate. Deleting is the riskiest operation: use markers, delayed garbage collection and versioning, so an application bug or a stolen credential cannot destroy data instantly. Offer immutability locks for backups.

## Harder follow-ups, answered

**A customer uploads billions of tiny objects.** Metadata dominates. Pack small objects into large files, and shard the metadata index by key range.

## The two-minute answer

"An API writes data as erasure-coded fragments across failure domains, commits metadata in a sharded index, serves reads by reassembling fragments, and scrubs and repairs continuously, with versioning and delayed deletion as protection."

## Follow-up questions

**Why not one huge filesystem?** A flat namespace with key–value semantics scales horizontally; directory hierarchies and rename are expensive to distribute.

**How do you rename a "folder"?** You copy and delete every object under the prefix. It is not atomic.

**Two writers put the same key?** Last committed metadata wins; offer conditional writes or versioning for those who care.

**How would you verify the durability claim?** Model failure and repair rates, then test with fault injection; the number is a model output, not a measurement.


## A put and a get, end to end

**Put.** The front end authenticates, checks the bucket policy and asks placement for an extent with room. It streams bytes to replicas in different racks, each verifying a checksum. When enough have written durably, it commits `(bucket, key, version) → (extent, offset, length, checksum)` to the metadata partition that owns that key range, and returns success.

**Get.** The front end looks up the metadata (often cached), reads the fragment from a healthy node, verifies the checksum and streams it. If the node is slow or gone, it rebuilds the data from other fragments, a **degraded read**, and queues a repair.

**Delete.** Only metadata changes at first; a marker is written. Space is reclaimed later by compacting extents whose live fraction is low.

## Placement

Place fragments across failure domains in a way that keeps the loss of any one domain survivable. With six data and three parity fragments over three zones, three per zone, losing a zone removes exactly three, which is the limit: no margin left for a second failure during the outage. Saying this, and choosing a wider code or more zones, is a strong answer.

Rebalancing after adding hardware must be throttled, and new empty disks should not receive all new writes, or they become a hotspot and fail together later.

## Metadata scaling

Partition the key space into ranges, each a replicated group. A partition map, cached by front ends, routes requests. Split on size or request rate; merge cold neighbours. List requests walk ranges in order and return a continuation token.

## Multipart and consistency

Parts are stored like small objects under an upload id. Completing the upload writes one metadata record listing them, so the object appears atomically. A lifecycle rule removes uploads never completed, which otherwise cost money forever.

## Security

Encrypt at rest with per-object data keys wrapped by a key service; authorise every request; make public access an explicit, audited setting. Accidental public buckets are the most common real-world failure of this kind of system.


## Durability arithmetic, roughly

With annual disk failure rate 1% and a repair window of 6 hours, the chance a given disk fails during a particular window is about 0.0007%. A nine-fragment stripe that tolerates three losses needs four failures inside overlapping windows, a probability many orders of magnitude smaller still. That is why the model produces many nines, and also why the model is optimistic: it assumes failures are **independent**. A bad firmware batch, a power event or a software bug breaks that assumption, so place a stripe across disk batches as well as racks.

## Cost tiers

| Tier | Media and coding | Trade |
|---|---|---|
| Hot | replicated or narrow code | fast, expensive |
| Warm | local reconstruction code | cheaper repair |
| Cold | wide code on dense disks | slow restore |
| Archive | offline media | hours to retrieve |

Move objects by access age with lifecycle rules. Retrieval fees and minimum storage durations exist because moving data back and forth has a real cost.

## Interview pacing

Clarify object sizes and read/write mix first. Then draw the two planes, do the overhead arithmetic, and spend the deep dive on either durability or metadata, whichever the interviewer leans towards.
