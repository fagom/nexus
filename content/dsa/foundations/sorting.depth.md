## Real costs and memory

Library sorts are highly tuned and adaptive; write your own only to learn. Merge sort is stable and needs extra space; quicksort works in place with a poor worst case that real implementations guard against. Comparing long strings or computing keys can dominate. Data larger than memory needs an external merge sort using disk.

## Where it is used

Index building, merge joins, ordering results with a tie-breaker for stable pagination, and compaction in storage engines.
