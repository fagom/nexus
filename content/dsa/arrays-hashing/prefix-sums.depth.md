## Real costs and memory

One pass to build, constant time per range query, one extra number per element. Sums can overflow 32-bit integers; floating-point prefix differences lose precision on long arrays. An update invalidates everything after it, so for changing data use a Fenwick or segment tree.

## Where it is used

Time-bucketed metrics, cumulative statistics in databases and summed-area tables in image processing.
