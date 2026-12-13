## The problem

An embedding model turns each chunk (and each query) into a vector — say 1,024 numbers — so that texts with similar meaning have nearby vectors. Retrieval becomes: **find the k vectors closest to the query vector**, by cosine similarity or dot product.

With 10,000 chunks, just compare the query with all of them (brute force): 10,000 × 1,024 multiplications is trivial. With 100 million chunks, brute force means ~10¹¹ operations and ~400 GB of float32 vectors per query — far too slow. **Approximate nearest neighbour (ANN)** indexes find *almost* the true nearest neighbours in milliseconds by searching only a small part of the data.

The core trade-off: **recall** (how many of the true top-k you find) vs **latency** vs **memory** (and build time).

## HNSW: navigable graphs

**Hierarchical Navigable Small World** graphs are the most widely used ANN index (pgvector, Qdrant, Weaviate, Milvus, OpenSearch, Elasticsearch, and many more).

- Each vector is a node connected to ~M neighbours (e.g. 16–64).
- The graph has **layers**: a sparse top layer with long-range links and progressively denser lower layers, like express lanes on a motorway.
- Search starts at the top, greedily moves towards the query, drops down a layer, and repeats; at the bottom it explores a candidate list of size **ef_search** (e.g. 64–256) and returns the best k.

Properties: excellent recall-vs-latency (often 95–99% recall in ~1–10 ms), supports incremental inserts; but it's **memory-hungry** (vectors plus graph links, typically held in RAM), slow to build for huge datasets, and deletions need care (tombstones and periodic rebuilds).

Knobs: higher **M** and **ef_construction** → better graph, more memory and build time; higher **ef_search** → better recall, slower queries.

## IVF: clustering

**Inverted file index** partitions vectors into, say, 4,096 clusters with k-means. A query is compared with the cluster centroids, and only the closest **nprobe** clusters (e.g. 16–64) are scanned.

Cheaper to build and lighter than HNSW, works well with disk-based storage and GPUs (FAISS), but recall depends on nprobe and can drop for queries near cluster boundaries.

## Compressing vectors: quantisation

A 1,024-dim float32 vector is 4 KB; 100M of them are 400 GB. To fit more in memory:

- **Scalar quantisation**: float32 → int8 per dimension (4× smaller) with small recall loss.
- **Product quantisation (PQ)**: split the vector into sub-vectors (e.g. 64 × 16 dims) and replace each with the id of its nearest centroid in a small codebook → e.g. 64 bytes per vector (64× smaller). Distances are approximated with lookup tables.
- **Binary quantisation**: one bit per dimension (32× smaller) with Hamming distance — fast and crude; works well with some embedding models.
- **Matryoshka embeddings**: models trained so the first 256 dims are a usable embedding on their own.

The standard pattern is **compressed search + exact rescoring**: retrieve the top 200 using compressed vectors, then rescore those with full-precision vectors (kept on disk or SSD) to get the final top 10.

DiskANN-style indexes put the graph and full vectors on SSD with compressed vectors in RAM, handling billions of vectors on one machine.

## Filtering

Real queries have constraints: `tenant = acme`, `language = en`, `updated after 2025`, and — critically — **the user may only see documents they have access to**.

- **Post-filtering** (search, then drop disallowed results) can return too few results when the filter is selective.
- **Pre-filtering** (restrict the search to allowed items) is correct but can break ANN graph traversal if the allowed set is small; good engines switch to brute force over the filtered set when it's small, or use filter-aware traversal.
- **Partition by tenant** (separate index or namespace per tenant) for strong isolation and simple filtering.

## Choosing a store

- **pgvector** in Postgres: great when you already run Postgres and have up to tens of millions of vectors; transactional consistency with your other data, and SQL filters.
- **Dedicated vector databases** (Qdrant, Weaviate, Milvus, Pinecone…): advanced filtering, quantisation, sharding, multi-tenancy at larger scale.
- **Search engines** (Elasticsearch/OpenSearch, Vespa): vector plus keyword search and rich filtering in one place — attractive for hybrid search.
- **Libraries** (FAISS, ScaNN, hnswlib): embed in your own service for maximum control.

## Worked example: 50M chunks, 1,024 dims

- Raw float32: 50M × 4 KB = **200 GB**. HNSW graph links (M = 32): ~50M × 32 × 2 × 4 B ≈ 13 GB.
- Option A: HNSW with int8 vectors (50 GB) + graph across 2 memory-optimised nodes, replicated ×2 for availability: p99 ~15 ms at 97% recall@10.
- Option B: IVF-PQ (64-byte codes, 3.2 GB) on one node, rescoring top 200 from SSD: p99 ~30 ms at 95% recall@10, far cheaper.
- Choose B if retrieval feeds a reranker anyway (the reranker recovers precision); A if latency is critical.

## What interviewers probe

- **Mid/senior:** why ANN, HNSW vs IVF at a high level, the recall-latency-memory trade-off, and metadata filtering.
- **Staff:** memory sizing and quantisation with rescoring, filter strategies for permissions and multi-tenancy, index rebuilds and freshness, sharding and replication, and choosing between pgvector, a vector DB and a search engine.
