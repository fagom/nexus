### What this is about
In a graph API one small-looking query can ask for millions of records, because lists nest. A gateway estimates the **cost** before running it and refuses the expensive ones.

### What you need to know
- Cost multiplies down nested lists.
- Depth is limited separately, against deeply recursive queries.
- `long` overflow can turn a huge number negative and let it through.
- `Math.addExact` and `multiplyExact` throw on overflow.

### What you'll do
Run the first cell to see how fan-out raises the odds of a slow call. Then do the task.

## Task 1
In `Gateway`:
- `cost(field)`: `cost + listSize × (sum of the children's costs)`, capped at `Long.MAX_VALUE` rather than overflowing
- `admit(field, budget, maxDepth)`: true only if cost ≤ budget and depth ≤ `maxDepth` (a leaf has depth 1)

**Example:** cost 2, list of 50, two children of cost 1: `102`.
