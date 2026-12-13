## Making checks cheap

A queen at (r, c) occupies column c and the diagonals `r − c` and `r + c`. Three sets (or bitmasks) give O(1) checks.

## Grid search

For word search, mark the current cell before recursing and **restore it** afterwards. The visited state belongs to the current path, not to the whole search.

## Pruning strength

Good pruning changes what is feasible: check constraints as early as possible, try the most constrained variable first, and stop at the first solution when only one is needed.
