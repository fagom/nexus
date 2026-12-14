## Collectors

`groupingBy`, `partitioningBy`, `toMap`, `joining`, `mapping`, `teeing` and the summing and averaging collectors cover most aggregation. Pass a map factory (`TreeMap::new`) when you need order.

## Parallel streams

`.parallel()` splits the source and runs stages on the common `ForkJoinPool`, whose size is about the number of cores. Combining must be associative and the functions free of shared state. Sources that split badly, such as iterators and linked lists, gain little.

## Decisions and trade-offs

- Measure first. Splitting and merging costs more than the work for small inputs.
- **Ordering** (`forEachOrdered`, `limit`) removes much of the benefit.
- For I/O concurrency use virtual threads or an executor you own, where you control limits and timeouts.

## How it fails

- `toMap` with a duplicate key throws in production on data the tests never had.
- A shared `ArrayList` in `forEach` of a parallel stream loses elements.
- A blocking call inside a parallel stream starves the common pool, and unrelated features stall.

## In production

In a server, request threads already use the cores. Parallel streams inside requests add contention without adding capacity. Reserve them for batch jobs, and in containers check what the runtime thinks the CPU count is, because it sizes the pool.
