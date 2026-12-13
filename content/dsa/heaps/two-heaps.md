## Invariants

1. Every element of `low` ≤ every element of `high`.
2. `len(low)` equals `len(high)` or exceeds it by one.

Insert in O(log n), read the median in O(1).

## Other two-heap problems

Scheduling with "available" and "waiting" sets: one heap ordered by the time a job becomes ready, another by priority among ready jobs.

## Approximate percentiles at scale

Exact medians need all the data. Monitoring systems use histograms or sketches (t-digest) that merge across machines.
