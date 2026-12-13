## Two kinds of relevance

**Keyword (lexical) search** — typically BM25 over an inverted index — matches the exact words in the query. It's excellent for:

- identifiers and codes: `ERR_CONN_RESET`, `SKU-44810`, `RFC 9110`, invoice numbers;
- names and rare terms: product names, people, acronyms;
- precise phrases users copy and paste.

It fails when the query and the document use **different words** for the same idea ("cancel my plan" vs "terminate subscription") and it has no notion of meaning.

**Vector (semantic) search** matches meaning, so paraphrases and synonyms work, and it handles natural-language questions well. But it's often **weak on exact tokens**: an error code or a rare product name may be smeared into an embedding that's "about errors" or "about products" in general, and the precise document loses to semantically similar but wrong ones.

In practice, each method catches documents the other misses. **Hybrid search** runs both and merges the results — one of the most reliable improvements to a RAG system.

## How BM25 scores

For each query term, BM25 rewards documents where the term appears (with diminishing returns for repeats), weights rare terms more heavily (inverse document frequency), and normalises for document length. Its parameters k1 (term-frequency saturation, ~1.2) and b (length normalisation, ~0.75) rarely need tuning. It needs a good **analyser**: tokenisation, lowercasing, sometimes stemming, and care with code-like tokens (don't split `user_id` badly).

## Fusing the two lists

The two retrievers produce scores on incompatible scales (BM25 scores are unbounded; cosine similarity is roughly −1 to 1), so you can't simply add them.

**Reciprocal Rank Fusion (RRF)** uses only ranks:

score(d) = Σ over retrievers of 1 / (k + rank(d)), with k ≈ 60.

A document ranked 1st by keyword and 4th by vector scores 1/61 + 1/64 ≈ 0.032; a document only in one list at rank 1 scores 1/61 ≈ 0.016. RRF needs no tuning and is robust — a strong default.

**Weighted score fusion**: normalise each list's scores (min-max or z-score) and combine with a weight α: `α·vector + (1−α)·keyword`. It can do better than RRF when tuned on your data, but is more sensitive to score distributions.

**Learned fusion**: features from both retrievers fed into a learning-to-rank model; worthwhile at large scale with training data.

Then pass the merged top 50–100 to a **reranker** (next lesson), which often matters more than the exact fusion method.

## Other forms of hybrid

- **Sparse learned retrievers** (e.g. SPLADE-style models) produce weighted term vectors that expand queries and documents with related terms — keyword-like precision with some semantic matching, served from an inverted index.
- **Query routing**: detect code-like or ID-like queries (regex, a classifier) and weight keyword search more for them.
- **Metadata filters and boosts**: recency, document type, popularity, authority.

## Infrastructure options

- One engine for both: Elasticsearch/OpenSearch, Vespa, Weaviate, Qdrant (sparse vectors), or Postgres with full-text search plus pgvector — simpler operations and consistent filtering.
- Two systems (a search engine and a vector DB) fused in the application — more flexible, more to keep in sync (updates, deletions and permissions must hit both).

## Worked example: developer documentation assistant

- Queries mix natural language ("how do I paginate results?") and exact identifiers ("what does `ERR_QUOTA_429` mean?").
- Eval set of 400 queries with labelled relevant chunks:

| Retrieval | recall@10 |
|---|---|
| BM25 only | 72% (strong on IDs, weak on paraphrase) |
| Vector only | 78% (strong on paraphrase, misses 40% of ID queries) |
| Hybrid (RRF) | 88% |
| Hybrid + reranker (top 50 → 8) | 93% recall@8 |

- Implementation: OpenSearch with a BM25 index and a k-NN field on the same documents; both queries filtered by product version and access level; fusion with RRF in the query service.

## What interviewers probe

- **Mid/senior:** what BM25 and vector search each miss, and RRF as a fusion method.
- **Staff:** measuring the gain with evals by query type, query routing, sparse learned retrieval, keeping two indexes consistent (updates, deletes, permissions), and where reranking fits into the latency budget.
