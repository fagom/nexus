### What this is about
The full recommendation funnel: **retrieve** many candidates, **rank** them, **re-rank** for variety, and keep **serving** when a part fails.

### What you need to know
- Each stage looks at fewer items with more care.
- `sigmoid(x) = 1 / (1 + exp(-x))` turns a dot product into something like a probability.
- Blocked items must never appear.
- **Degraded mode**: a worse answer beats an error.

### What you'll do
Run the first cell for 2,000 items, their quality and author, and one user. Do tasks 1 to 3 in order; task 4 stands alone.

## Task 1
Write `retrieve(user, k=200)`: the `k` ids with the highest dot product, leaving out `blocked`.

## Task 2
Write `rank(user, ids)`: order by `sigmoid(dot) × (0.5 + quality)`, best first.

## Task 3
Write `serve(user, k=10)`: retrieve, rank, then keep only the first item of each author until you have `k`.

## Task 4
Write `pipeline(sources, rank, k)`, each source a function returning ids.
- Skip a source raising `TimeoutError`.
- Merge the rest one from each in turn, without duplicates.
- Order by `rank(id)`, highest first; if `rank` times out keep the merged order.

**Return** `(ids, degraded)`, `degraded` True if anything failed.
