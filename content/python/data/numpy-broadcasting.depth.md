## The rule

Shapes are compared from the right. Two dimensions are compatible when they are equal or one of them is 1; missing leading dimensions count as 1. The size-1 dimension is repeated to match. So `(1000, 3) - (3,)` subtracts a row from every row, and `(4, 1) * (1, 5)` makes a 4 by 5 table. Anything else raises an error, which is the friendly case. The unfriendly case is two shapes that are compatible but not what you meant.

## Adding axes deliberately

`a[:, None]` turns shape `(n,)` into `(n, 1)`, a column. `keepdims=True` on a reduction keeps the reduced axis with size 1, so the result still lines up with the original: `x / x.sum(axis=1, keepdims=True)` normalises each row.

## Cost

Broadcasting does not copy the repeated operand, but the result has the full broadcast shape. All pairwise differences between `n` points of `d` dimensions need `n × n × d` values: for 100,000 points that is far beyond any machine. Process in blocks, or use an algorithm that does not need every pair.

## Matrix operations

`@` is matrix multiplication, distinct from element-wise `*`. To solve a system use `np.linalg.solve`, not the inverse, which is slower and less accurate. For similarity search, normalise vectors once, then a matrix product gives cosine similarities for many queries at once.

## Worked example: top matches by cosine similarity

```python
import numpy as np

def top_k(queries, documents, k):
    q = queries / np.linalg.norm(queries, axis=1, keepdims=True)
    d = documents / np.linalg.norm(documents, axis=1, keepdims=True)
    scores = q @ d.T                                  # (n_queries, n_docs)
    k = min(k, documents.shape[0])
    best = np.argpartition(-scores, k - 1, axis=1)[:, :k]
    order = np.argsort(-np.take_along_axis(scores, best, axis=1), axis=1)
    return np.take_along_axis(best, order, axis=1)
```

One matrix product replaces two nested loops. `argpartition` finds the `k` largest in linear time without ordering the rest, and only those `k` are then sorted. `take_along_axis` picks a different set of columns for each row. A zero vector would divide by zero, so real code should reject or handle it at the boundary. Normalising documents once and storing them is the obvious next step for a service.

## Reading and testing broadcast code

Write the shapes in a comment beside each step, as in `# (n, 1, d) - (1, m, d) -> (n, m, d)`. It takes seconds and shows the memory cost immediately: multiply the dimensions by eight bytes for `float64`. Test with inputs whose dimensions are all different, such as 2, 3 and 5. With square inputs a transposed axis still produces the right shape and the bug passes. Compare the vectorised function with a plain loop on small random data; the loop is slow, obviously correct and makes a good oracle. Before adopting a clever expression, ask whether the next reader can explain it, and whether a named intermediate variable would make that easier without costing memory that matters.

## Decisions and trade-offs

- **Broadcast or loop?** Broadcasting is fast and can be hard to read. A comment giving the shapes pays for itself.
- **Block size** trades memory for the number of passes.
- **Exact or approximate search?** Exact matrix products are simple and grow linearly with the number of documents; at large scale an approximate index trades a little recall for much less work.
- **Precompute** normalised vectors when reads far outnumber writes.

## How it fails

- `(n,) - (n, 1)` silently yields `(n, n)`.
- Normalising over the wrong axis; the numbers look plausible and are wrong.
- Division by zero producing `inf` or `NaN` with only a warning.
- A batch job that works on a sample and exhausts memory on the full data.

## In production

Assert shapes at function boundaries, and name dimensions in docstrings. Turn floating-point warnings into errors in tests with `np.errstate`. Benchmark with realistic sizes, since behaviour changes sharply once data no longer fits in cache or memory. When a service computes similarities per request, watch latency as the collection grows and set the point at which you will move to a vector index.

## Debugging it

Print the shapes of every operand before the line that fails, and of the result after a line that succeeds with the wrong numbers. The dangerous case raises nothing: a column of shape `(n, 1)` minus a row of shape `(n,)` gives an `n` by `n` matrix. An assertion on the expected shape at the boundary of a function catches it early.

## Testing it

Use small arrays whose answers you can work out by hand, with different sizes on every axis. A square test input hides transposed operations, because both orders fit.

## Interview follow-ups

**State the broadcasting rule.** Compare shapes from the right; each pair of sizes must be equal or one of them 1.

**What is the memory cost?** The broadcast operand is not copied, but the result has the full shape, and `n` by `n` grows fast.

When the full result is too large, process one block of rows at a time and keep only what you need from each, such as the best few matches, so memory depends on the block size rather than on the whole problem.

## Check yourself

Predict the result shape of `(4, 1, 3)` combined with `(5, 3)`, then verify it.
