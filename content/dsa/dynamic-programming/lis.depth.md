## Real costs and memory

The patience-sorting method is `O(n log n)` with linear memory. Its helper array is not itself an actual subsequence; keep parent links to rebuild one.

## Where it is used

Diff algorithms that anchor on unique lines, and measuring how ordered a sequence is.
