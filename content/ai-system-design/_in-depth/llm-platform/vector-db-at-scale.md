## Questions to ask first

How many vectors, of what dimension, with what write rate and filters? What recall is good enough, and how quickly must a deletion take effect?

## Requirements

"Design vector search over a billion documents with filtering and continuous updates."

**Functional:** insert, delete, update; nearest-neighbour search with metadata filters; multi-tenant.

**Non-functional:** high recall at p99 tens of milliseconds; fresh within seconds or minutes; affordable.

## Numbers

1B vectors × 1,024 dimensions × 4 bytes = **4 TB** of raw vectors, plus the index. All in RAM is a large, expensive cluster. Product quantisation to 64 bytes each gives 64 GB. That ratio shapes the whole design: compact codes in memory, full vectors on disk.

## Index families

**HNSW**, a layered proximity graph: search starts in a sparse top layer and descends, giving roughly logarithmic scaling with high recall. Fast and memory-hungry; deletes are awkward.

**IVF with quantisation:** cluster vectors, search only the nearest clusters, compare compressed codes. Compact and simple to shard; recall depends on how many clusters are probed.

**DiskANN:** a graph designed to live on SSD with compressed vectors in memory. Its paper reports serving a billion points on one machine with 64 GB of RAM at high recall and a few milliseconds mean latency.

| Need | Choose |
|---|---|
| Millions, low latency | HNSW in memory |
| Billions, cost matters | disk graph or IVF-PQ |
| Heavy updates | segmented IVF or segmented graphs |

## Architecture

Write path: API → log → indexers build **segments** → object storage → query nodes load them. Query path: router → shards → merge → optional rescoring.

This separates storage from compute: replicas are added by loading segments, and a lost node is replaced by downloading them.

## Updates

Graphs are expensive to modify in place. Use a small mutable in-memory index for new items plus immutable built segments; search both; merge in the background. Deletes set a bitmap checked at query time until compaction removes them.

## Filtering

The hard part in practice.

- **Post-filter:** search then filter; selective filters return too little.
- **Pre-filter:** find matching ids first; if few, brute force them; if many, the graph is fine.
- **Filtered traversal:** check during the search; recall can collapse when matches are sparse.

A planner picks by estimated selectivity. For permissions or tenants, partition by tenant so filtering is structural.

## Sharding

By tenant (isolation, uneven sizes) or by hash (even, every query fans out). Large tenants get their own shards; small ones share. Replicate for throughput and availability.

## Embedding model changes

A new model means **re-embedding everything**: vectors from different models are not comparable. Build a parallel index, backfill, dual-write, evaluate, switch, delete the old one. Budget the compute and time. This is a favourite follow-up.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Recall silently drops | worse answers | sample against exact search |
| Selective filter | empty results | planner, brute force fallback |
| Compaction lag | slow queries | scale indexers |
| Node loss | capacity | replicas, reload segments |
| Model mismatch | garbage results | version the index with the model |

## Rollout, operations and cost

Continuously measure recall by comparing a sample with brute force; no error appears when it degrades. Track p99, memory per million vectors, freshness and compaction backlog. Cost levers: quantisation, shorter embeddings, disk-resident indexes, tiering cold tenants to storage.

## Interview pacing

Do the memory arithmetic first; it forces the index choice. Then updates, filtering and re-embedding.

## Going deeper: the parameters you would tune

For graph indexes: the number of neighbours per node (memory against recall) and the search beam width (latency against recall). For cluster indexes: the number of clusters and how many to probe, and the code size used for quantisation. Tune on your own queries against exact ground truth, and re-tune as the data grows, since a setting that gave 98% recall at 10M may give far less at 1B.

## Ingestion and backfills

Bulk loading a billion vectors is its own job: embed in batches on accelerators, write segments directly, and build indexes in parallel without serving traffic from the builders. Estimate the time: at 10,000 embeddings a second a billion documents takes more than a day, which is why a model migration is planned, not casual.

## Multi-tenancy

Small tenants share a segment with a tenant filter; large ones get their own. Make the tenant id part of routing, so a bug in a filter cannot return another tenant's data.

## Debugging poor recall

Approximate search fails silently: it returns results, only not the best ones. Keep a sample of queries with exact nearest neighbours computed by brute force, and measure recall continuously. When it drops, check whether search parameters were lowered to meet latency, whether many deletions have degraded the graph, whether clusters in an inverted file no longer match the data distribution after drift, and whether a filter is removing candidates after the search so that fewer than the requested number survive.

Also check the embeddings themselves. A mismatch between the model used for documents and for queries, a missing normalisation, or a different distance measure in the index produces plausible but poor results, and no index tuning will repair it.

## Consistency and deletion

Users expect a document they just added to be searchable and one they deleted to vanish. Write to a log first, apply to a small in-memory segment that is searched alongside the large indexes, and merge in the background. Deletions are markers filtered at query time until compaction removes them. For access control and legal deletion, the filter must be applied on the query path immediately, without waiting for the index to be rebuilt.

## Failure and recovery

Indexes are derived data. Keep vectors and metadata in durable storage and be able to rebuild any shard from them, and know how long a rebuild takes, since for billions of vectors it is hours. Replicate shards for availability and search throughput. Decide what a query returns when a shard is down: partial results with a flag are usually better than an error for search, and unacceptable where completeness matters.

## Cost

Memory is the main bill: count vectors, dimensions, bytes per value, graph links and replicas. Options in rising effort are shorter embeddings, scalar quantisation, product quantisation with re-scoring from full vectors on disk, and disk-resident indexes. Each trades some recall or latency. Present a table of the estimate for the given scale and pick the cheapest option meeting the recall target.

## Arguing whether you need one

For a few million vectors, an extension inside the existing database or an in-process index is often enough and avoids a new system with its own backups, access control and on-call. A dedicated engine earns its place at large scale, high query rates, heavy filtering or frequent updates. State the thresholds you would use, and begin simple.

## Harder follow-ups, answered

**A filter matches only 0.1% of documents. What happens?** Searching the graph and filtering afterwards returns almost nothing, and filtering during traversal can disconnect the graph and lose recall. For very selective filters, skip the index and scan the matching subset exactly, which is cheap because it is small. The engine needs an estimate of selectivity to choose. If one filter value is very common, such as tenant id, partition by it.

**How do you change the embedding model with no downtime?** Write new documents with both models, backfill the old corpus into a second index, compare recall and downstream quality on real queries, then switch the query path and keep the old index for a while. Vectors from different models are not comparable, so never mix them in one index. Budget for double storage and the backfill's compute, and checkpoint it, since it may run for days.

**Recall is fine on average and bad for one tenant. Why?** Small tenants inside a large shared graph are poorly connected once filtered; their vectors may also cluster in a region the index partitions coarsely. Measure recall per tenant, move large or sensitive tenants to their own index, and use exact search for tiny ones.

**What do you alert on?** Recall against the sampled ground truth, query latency at the tail, indexing lag, memory headroom and the share of deleted entries awaiting compaction.

## The two-minute answer

"I estimate vectors times dimensions times bytes plus index overhead, then choose: graph indexes for recall and speed in memory, inverted file with compression when memory binds, disk indexes for very large sets. Writes go to a log and a small fresh segment, merged later; deletes are filtered until compaction. Shard by tenant or hash, replicate for throughput, and fan out with a deadline. Filtering strategy depends on selectivity. I track recall against brute force, indexing lag and memory, and version the embedding model with its index. For modest sizes I would use the database we already run."

## Follow-up questions

**Do you need a vector database at all?** Under a few million vectors, an extension in your existing database is usually enough.

**How do you combine with keyword search?** Run both and fuse ranks, then rerank.

**Exact results required?** Approximate indexes cannot promise that; brute force on a filtered subset can.
