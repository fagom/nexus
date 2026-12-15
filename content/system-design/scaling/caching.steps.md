## 1
The reads are repeats, which is exactly what a cache can absorb.

## 2
The TTL is the upper bound on staleness if an invalidation is ever missed.

## 3
Whatever you choose, expect a short window of stale data and decide where that is acceptable.

## 4
Track hit rate and evictions; a sudden fall warns of database load to come.

## 5
The more popular the key, the worse the moment of expiry.

## 6
Each fix addresses a different cause, so know which one you are seeing.
