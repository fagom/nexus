## Areas

- **Heap:** objects and arrays, shared by all threads.
- **Thread stacks:** frames and local variables.
- **Metaspace:** class metadata, outside the heap.
- **Direct buffers** and native allocations, also outside the heap.

A container's memory limit covers all of these, not only the heap.

## Collection

The collector marks what is reachable and reclaims the rest, usually compacting. Young collections are frequent and quick when most objects are dead. Old generation collection is more expensive.

## Decisions and trade-offs

Collectors trade throughput, pause time and memory footprint. More heap means fewer collections and, for some collectors, longer ones.

- Allocate freely for short-lived objects; do not pool ordinary objects, which promotes them and adds bugs.
- Cache deliberately, with a bound.

## How it fails

- `OutOfMemoryError: Java heap space` from unbounded growth; `Metaspace` from class generation or repeated redeploys.
- The process is killed by the container runtime with no Java error, because native memory plus heap exceeded the limit.
- Constant full collections: the service is alive but does almost nothing else.

## In production

Enable GC logging (`-Xlog:gc*`) and `-XX:+HeapDumpOnOutOfMemoryError` with somewhere to write it. Watch heap after collection: a floor that keeps rising is a leak. Analyse dumps with a tool such as Eclipse MAT, and remember they contain real user data.
