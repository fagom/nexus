## Requirements

"Design search for posts where a new post is findable within seconds." Unlike web search, the index is written as fast as it is read, and **recency** dominates relevance.

**Functional:** full-text queries with filters (author, time, language); newest and top orderings; deletes take effect quickly.

**Non-functional:** indexing delay of a few seconds; p99 under a few hundred milliseconds; handles traffic spikes during events.

## Numbers

6k posts/s, peaks of 30k. 500M posts a day at about 200 bytes of index each is 100 GB a day. A week is 700 GB: fits in memory across a modest cluster. Years of history are hundreds of terabytes and belong on disk or flash. So build **two tiers**: recent in memory, archive on disk.

## Data structure

An **inverted index** maps a term to a posting list of document ids. In a real-time index:

- Ids are assigned in time order, so appending keeps lists sorted and the newest is at the end.
- Queries read lists **backwards** and stop once they have enough results. Recency ordering is free.
- Writers append; readers must never block. A single writer per segment with published "visible up to" markers avoids locks.

## Architecture

Posts → stream → indexers → index shards. A query router fans out to shards, each searches its segments, and the router merges. Engagement signals arrive as a second stream that updates per-document fields.

## Deep dive 1: segments

The index for a shard is a series of **segments** by time. One is active (mutable, memory-optimised); older ones are frozen into compact, immutable form: delta-encoded postings in blocks with skip pointers.

Expiry is dropping the oldest segment. Deletes set a bit that queries check; compaction removes them later.

## Deep dive 2: sharding

| Scheme | Query | Write | Note |
|---|---|---|---|
| By document | all shards | one shard | even load, simple |
| By term | few shards | many shards | hot terms, costly intersections |

Search systems almost always shard **by document** (and here also by time), accepting fan-out. Time partitioning lets a "latest" query stop after the newest tier returns enough.

Fan-out makes the slowest shard the query latency: use replicas, deadlines and hedged requests, and return partial results rather than none.

## Deep dive 3: ranking recent content

Text relevance alone ranks badly for short posts. Combine:

- recency decay,
- engagement so far (which changes by the second),
- author quality and relationship to the searcher,
- a learned re-ranker over the top few hundred.

Keep mutable signals in a side structure keyed by document id so the postings stay append-only. Cheap scoring inside the shard cuts to the best few per shard; the expensive model runs after merging.

## Deep dive 4: spikes

During a big event, both posting and searching jump. The same few queries repeat, so cache results for a second or two: a one-second cache on a query asked 10,000 times a second removes 99.99% of its load. Index writes are buffered by the stream; if indexers lag, freshness degrades before anything fails. Shed by returning fewer shards' results or skipping the re-ranker.

## API, data model and a query

```
GET /search?q=&since=&lang=&order=latest|top&cursor=
segment: term → posting list [doc_id, positions]      docs: doc_id → {author, time, flags}
signals: doc_id → {likes, reposts, replies}
```

A query is parsed into terms and filters; the router sends it to one replica of every shard in the newest tier; each shard intersects posting lists from the newest end, applies filters, scores cheaply and returns its best; the router merges, re-ranks, checks visibility and returns. If "latest" already has enough results, older tiers are never touched. The cursor encodes the last document id, so paging is stable while new posts keep arriving.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Indexer behind | stale results | autoscale, alert on indexing lag |
| Shard replica lost | less capacity | other replicas |
| Whole shard lost | missing fraction | rebuild from the stream or archive |
| Delete delayed | removed post visible | check deletion at render time |
| Hot term | one query very slow | early termination, cached results |

Rebuild speed matters: keep the stream long enough, or snapshot segments, so a new replica doesn't need days.

## Rollout, operations and cost

Build a new index format beside the old, backfill, compare results, then switch reads. Watch indexing delay (time from post to searchable), query p99, fraction of partial responses and zero-result rate.

Memory is the cost: compress postings, drop rarely queried fields, shorten the in-memory window.

## Going deeper: early termination and query cost

Reading newest-first lets a "latest" query stop after collecting enough hits, so common words are cheap. Rare combinations are expensive: the intersection walks far back. Order the intersection by the rarest term and use skip pointers to jump the longer lists. Set a per-query budget of documents examined and return what you have when it is spent.

"Top" results need scoring many matches. Keep a **static quality score** per document at index time and, within a segment, a small "top tier" list per common term, so a popular query does not scan millions of low-quality posts.

## Durability and rebuild

Indexers consume the same log with their own offsets. Each segment, once frozen, is copied to blob storage with the offset it covers. A replacement replica downloads frozen segments and replays only the tail, turning a day-long rebuild into minutes. This also gives you a way to reindex: build a new version from the archive beside the live one, compare results for sampled queries, then switch the router.

## Relevance measurement

Offline, use judged query sets and click logs; online, watch click-through, reformulation rate (the user searching again immediately) and abandonment. Latency and freshness are features too: an A/B test that improves ranking and adds 100 ms may lose.

## Debugging a missing post

"I posted it and search does not find it." Follow the document: accepted by the write path, published to the indexing stream, consumed by the indexer for its shard, written to the live segment, visible to queries after refresh, and not filtered by permissions, safety or quality rules. Indexing lag, the time from creation to searchability, is the headline metric; alert on it per shard, because one stuck consumer hides a slice of all new content while averages look fine.

## Deletions and edits

Removal must be faster than creation. A deleted or restricted post has to disappear immediately, so keep a filter of removed ids consulted at query time, and let segment merges drop the data later. Edits are a delete plus an add with the same logical id and a version, so that an older copy arriving late cannot overwrite a newer one. Privacy changes such as an account becoming private apply to all of that author's documents at once, which argues for filtering by author at query time rather than rewriting the index.

## Ranking under freshness

A brand-new document has no engagement, so ranking by popularity buries exactly what real-time search exists to show. Combine text relevance, recency with a decay suited to the query, author quality, and early engagement rate with smoothing so that two quick likes do not dominate. Query intent matters: for breaking news favour recency strongly; for a name favour authority. Detect spikes in a query's volume and switch behaviour.

## Capacity

Writes are steady and large; reads fan out to every shard of the time range searched. Partitioning by document id spreads writes and makes each query touch all shards; partitioning by term concentrates hot words. Most designs choose document partitioning, then tier by age: recent segments in memory with several replicas, older ones on disk with fewer, and stop a query early once enough good recent results are found. Estimate postings memory from documents per day times terms per document times bytes per posting.

## Arguing the alternative

A standard search engine with a short refresh interval serves many products and is the right first choice. Building custom in-memory segments is justified at very high write rates with a requirement of seconds to visibility. Say the threshold in documents per second and the freshness target that would make you move, and what you would lose by moving: features, tooling and operational familiarity.

## Harder follow-ups, answered

**Search volume spikes on breaking news.** Cache results for the hot query for a second or two, which collapses thousands of identical searches, and add replicas of the recent tier.

## The two-minute answer

"Posts flow through a log into in-memory segments searchable within seconds, sharded by document and tiered by age, with deletions filtered immediately and ranking that balances recency and quality."

## Follow-up questions

**Phrase queries?** Store positions in postings; larger index, checked only for candidates containing all terms.

**Typeahead and hashtags?** Separate, much smaller indexes built from aggregated counts.

**Why not use a general search engine off the shelf?** You can, and most should. At very high ingest with strict freshness, the refresh and merge behaviour becomes the thing you engineer around; say what you would measure before building your own.

**How do privacy changes apply?** Filter at query time against current visibility; never rely on the index having caught up.
