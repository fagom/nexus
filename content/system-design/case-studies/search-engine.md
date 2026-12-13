## Questions to ask first

How many documents, how fresh must they be, which languages, what query volume and latency, and is this the open web or a controlled corpus?

## 1. Requirements

**Functional**

- Index billions of documents (web pages, products or internal documents).
- Given a text query, return the most relevant results, with snippets, filters and pagination.
- New and updated documents become searchable quickly.

**Non-functional**

- Query latency p99 under ~200 ms.
- High availability; partial results are better than none.
- Index freshness: minutes for important content.

## 2. Estimates

- 10B documents × 10 KB of text = **100 TB** of raw text.
- An inverted index with positions is typically 30–50% of the text → ~40 TB; ×3 replicas ≈ 120 TB.
- At ~200 GB of index per node → ~200 shards, ~600 nodes.
- 10k queries/s, each fanning out to all shards → **2M shard requests/s**.

## 3. The inverted index

For each term, a **posting list** of the documents containing it:

```
"cache"  → [(doc 4, tf 3, positions), (doc 19, tf 1, …), …]
"redis"  → [(doc 4, …), (doc 77, …)]
```

A query intersects or unions posting lists. Lists are sorted by document id and compressed (gaps + variable-length encoding), with skip pointers so intersections can jump ahead.

**Text analysis** happens identically at index and query time: tokenising, lowercasing, stemming, handling synonyms and language.

## 4. Indexing pipeline

1. Documents arrive from a crawler or change feed into a queue.
2. Parse, clean, detect duplicates, compute static quality signals.
3. Build small immutable **segments** in memory and flush them.
4. **Merge** segments in the background. Updates and deletes mark old entries with tombstones, removed at merge time.

New segments are opened for search every few seconds or minutes: that interval is your freshness.

## 5. Partitioning

| Scheme | How a query runs | Trade-off |
|---|---|---|
| **By document** (usual) | every shard searches its own documents; merge the top results | simple indexing and even load; every query fans out |
| By term | only shards owning the query terms | less fan-out; huge posting lists move across the network and hot terms overload nodes |

Choose document partitioning. Reduce fan-out with **tiering**: search a small index of high-quality documents first, and the long tail only when needed.

## 6. Query path

1. Parse, spell-correct, expand the query.
2. A broker sends it to one replica of every shard.
3. Each shard returns its top-k document ids and scores.
4. The broker merges them, **re-ranks** the best few hundred with a richer model, fetches snippets for the final 10.

Cache results for popular queries and posting lists for popular terms; query popularity is heavily skewed, so hit rates are high.

## 7. Ranking

Multi-stage, like recommendations:

- **Stage 1**: cheap scoring across all matches (BM25 plus static quality), with early termination.
- **Stage 2**: a learned model over hundreds of candidates using freshness, links or popularity, field matches and user context.
- Optionally **semantic retrieval** with embeddings, fused with keyword results.

Evaluate with judged query sets (nDCG) offline and A/B tests online.

## 8. Tail latency and failure

With 200 shards, some shard is always slow.

- Set a deadline and return results from the shards that answered (say 98%).
- **Hedge** requests to a second replica.
- Lose a whole replica set and results are slightly incomplete, not broken.
- Roll out new index versions gradually and keep the previous one for rollback.

## 9. Staff-level concerns

- Index rebuilds (a new analyser or ranking feature) need a parallel pipeline and a safe switch-over.
- Cost: memory and SSD dominate; tiering and compression are the levers.
- Access control for private search must filter **inside** retrieval.
- Spam and manipulation are an ongoing contest.

## In production

Google's [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/) explains why this design is dominated by slow outliers: when a request fans out to many servers, rare delays become common, and the answer is to build a predictably fast whole from less predictable parts.

## Worked capacity

10B documents × 1,000 unique terms is 10¹³ postings; at a few bytes each after compression, tens of terabytes. At 200 GB of index per shard that is a few hundred shards, each replicated for throughput. If each shard is slow 1% of the time and a query touches 100 shards, **63%** of queries hit at least one slow one (1 − 0.99¹⁰⁰).

## API and data model

```
search(q, page) → [(doc, score, snippet)]
postings(term) → [(doc_id, tf, positions)]      sorted by doc_id, block-compressed
doc(doc_id, url, length, static_rank)
```

## Deep dive: intersecting lists

For an AND query, start from the rarest term and use skip pointers to jump through the longer lists. Keeping per-block maximum scores lets the engine skip blocks that cannot reach the current top k, which saves most of the work.

## Deep dive: taming the tail

Send a second request to another replica if the first is slow, after a delay near the 95th percentile, which adds little load. Set a deadline and return results from the shards that answered.

## Deep dive: fresh documents

The main index is rebuilt or merged in batches. New documents go to a small in-memory index searched alongside, then merged.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Shard replica down | less capacity | others absorb; re-replicate |
| All replicas of a shard | missing results | serve partial, mark it |
| Bad index build | wrong ranking | versioned indexes, quick rollback |
| Expensive query | resource hog | limits and timeouts |

## Rollout and cost

Roll a new index or ranker to a slice and compare quality metrics. Memory and replicas dominate cost; tier rarely used documents to cheaper storage.

## Debugging a ranking or indexing problem

A page is missing from results. Check discovery (is it linked or submitted), crawl (fetched, blocked by robots rules, erroring), processing (rendered, judged duplicate, marked not to index), index inclusion, and finally ranking for the query. Each step should be queryable for a given address. A sudden drop in indexed pages from one site usually means a fetch or parsing change on one side.

For ranking, keep the feature values and scores for a query and document so two results can be compared, and maintain a judged query set that runs before every ranking change.

## Shipping a new index

Index builds are large deployments. Validate before serving: document count within range, important sites present, a set of reference queries returning expected results, and size within capacity. Roll out to one serving cluster or a share of traffic, compare latency and click behaviour, keep the previous index ready to switch back. Since shards are queried in parallel, one slow or missing shard matters; return partial results under a deadline and monitor how often that happens.

## Cost and arguing the design

Document-partitioned indexes spread load and query every shard; term-partitioned ones touch fewer machines and ship large posting lists across the network. Most large systems choose the former and add replicas for throughput. Tiering puts the small set of documents that answer most queries in a fast tier and consults the rest only when needed, which is the main cost lever. State the recall you might lose by stopping early.

## Harder follow-ups, answered

**How do you make new pages searchable within minutes?** Keep a small fresh index fed by a priority crawl of frequently changing sources, search it alongside the large index and merge results, then fold its documents into the main build. Ranking must handle pages with no link or click history.

**One query is extremely expensive. What protects the cluster?** Per-query deadlines, limits on terms and on matched documents scored, early termination on index order by static quality, and caching. Reject pathological queries and count them.

**How is a duplicate detected across billions of pages?** Exact copies by hash; near copies by similarity fingerprints compared within candidate buckets. Pick one canonical page and pass its signals to it.

## The two-minute answer

"Three pipelines: crawl, index, serve. The crawler schedules fetches politely by host and freshness. Processing parses, renders where needed, removes duplicates and computes link and quality signals. The indexer builds inverted index shards partitioned by document, validated before release. Serving rewrites the query, fans out to shards under a deadline, scores cheaply, reranks the best with richer models and builds snippets, with heavy caching for popular queries. Tiering keeps cost down, and a small fresh index covers recent pages. I evaluate with judged queries and online behaviour, and I can explain any result's absence at each stage. Spam and scale are permanent adversaries, so quality signals and capacity headroom are part of the design."

## What interviewers look for

- **Mid level:** an inverted index and basic ranking.
- **Senior:** sharding by document, scatter-gather, segments and merging, caching, freshness.
- **Staff:** tiering, tail-latency techniques, multi-stage ranking and its evaluation, rebuild and rollout strategy, cost.
