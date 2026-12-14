### What this is about
Vector search understands meaning but can miss an exact string such as an error code. Keyword search is the reverse. Production systems run both and merge the results.

### What you need to know
- **BM25** scores a document by the query words it contains: rarer words count more, repeats count less each time, and long documents are discounted.
- For each query term: `idf × tf × (k1 + 1) / (tf + k1 × (1 - b + b × length / average_length))`, where `idf = log(1 + (N - df + 0.5) / (df + 0.5))`, `tf` is the count in the document and `df` the number of documents containing the term.
- **Reciprocal rank fusion** combines rankings by position, so their scores need not be comparable.

### What you'll do
Run the first cell, which ranks five short documents by vectors. Then do both tasks.

## Task 1
Write `bm25_rank(query, k1=1.5, b=0.75)` returning all document numbers, best first, using the formula above and the ready `tokens`.

Write `rrf(rankings, k=60)`: each id scores the sum of `1 / (k + position)` over the lists, positions starting at 1. Return ids best first.

**Check expects** the query "E1234" to rank document 0 first.

## Task 2
Write `fuse(rankings, k=60, top=3)`, the same fusion made sturdy.
- A list that is `None` means that search failed: skip it.
- Count an id only once per list (its first position).
- Break equal scores by id.

**Return** the first `top` ids. Raise `RuntimeError` if every search failed.
