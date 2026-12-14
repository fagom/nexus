## Real costs and memory

Constant time on average, with real overhead: hashing the key, jumping to a distant memory location and resolving collisions. Tables keep spare capacity, so memory is several times the raw data. Resizing causes a pause. Order is not something to rely on, and predictable hashes invite collision attacks, which is why many runtimes randomise them.

## Where it is used

Caches, indexes, deduplication, joins and counting. Bound any map keyed by user input.
