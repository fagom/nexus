### What this is about
A billion vectors will not fit in memory as floats. **Product quantisation** stores each as a few bytes, and the collection is split into **shards** across machines, some of which will be slow or down.

### What you need to know
- Cut each vector into `m` pieces; for each piece position, run k-means to get `k` typical pieces (a **codebook**).
- A vector is then stored as `m` small numbers: which typical piece is nearest.
- **Decoding** glues the chosen pieces back, approximately.
- A sharded search asks every shard and merges the results.

### What you'll do
Run the first cell: 2,000 vectors of 32 numbers. Then do both tasks.

## Task 1
Write:
- `train(data, m=8, k=64, iters=5)`: a list of `m` codebooks, each `(k, 32/m)`, from a few k-means rounds on that slice.
- `encode(data, books)`: an `(n, m)` `uint8` array of nearest code numbers.
- `decode(codes, books)`: the rebuilt vectors.

**Check expects** 32× less memory, limited error and the true neighbour still near the top.

## Task 2
Write `search(shards, deleted, k)`. Each shard is a list of `(score, id)` pairs, or `None` if it timed out.

**Return** `(ids, complete)`: the `k` best ids across shards, without deleted or repeated ones, and `False` for `complete` if any shard did not answer.
