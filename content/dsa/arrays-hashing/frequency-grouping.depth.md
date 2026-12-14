## Real costs and memory

Memory grows with the number of distinct keys, not items. A fixed alphabet allows a small array that is much faster than a map. Exact counting of billions of distinct values does not fit; approximate structures such as Count-Min sketches and HyperLogLog trade accuracy for tiny memory.

## Where it is used

Top queries, error grouping, rate limiting and analytics. Normalise keys first, or one value splits into several.
