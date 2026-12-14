## 1
A product lookup taking 20 ms from the database takes microseconds from an in-process cache, and about a millisecond from Redis. At a 95% hit rate only one request in twenty reaches the database. Cache what is read often and changes rarely, and decide how stale it may be.

## 2
A popular key expires while 500 requests per second want it. Each finds nothing and runs the same 200 ms query, about 100 at once. This is a cache stampede. The database slows, loads take longer and even more requests pile up behind them.

## 3
`cache.get(key, this::load)` in Caffeine lets one thread compute while the rest wait for its result. Add a little randomness to expiry times so keys loaded together do not expire together, or refresh in the background and serve the old value meanwhile.
