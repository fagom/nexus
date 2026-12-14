### What this is about
Comparing a query with every stored vector is exact but too slow at millions of items. An **IVF index** groups vectors and searches only the nearest groups, trading a little accuracy for a lot of speed.

### What you need to know
- **k-means** gives each group a centre (**centroid**); `assign` says which group each vector is in.
- `nprobe` is how many groups you search. More means better **recall** and more work.
- `np.argsort`, `np.isin` and `np.flatnonzero` do most of the job.
- Filtering results afterwards can leave you with too few.

### What you'll do
Run the first cell: 4,000 vectors and 50 queries, with `exact` as the reference. Then do both tasks.

## Task 1
The starter builds `centroids` and `assign`. Write `search(q, nprobe=4, k=5)`: pick the `nprobe` centroids closest to `q`, gather the vectors in those groups, and return `(ids of the k nearest, number scanned)`.

**Check expects** probing all 32 groups to equal exact search, and 8 groups to find over 90% while scanning far fewer.

## Task 2
The index returns neighbours first and you filter afterwards (by permission, say), so too few may survive. Write `filtered(order, allowed, k, start=10)`.
- `order(n)` returns the `n` nearest ids; `allowed(id)` says whether you may use one.
- Ask for `start`, then double, until at least `k` allowed ids are found, or `order` returns fewer than asked (nothing more exists).

**Return** at most `k`.
