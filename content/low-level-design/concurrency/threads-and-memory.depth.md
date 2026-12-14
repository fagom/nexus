## Decisions and trade-offs

- **Processes, threads or coroutines:** isolation, sharing and cost per unit.
- **Share memory or pass messages.**
- **How many:** cores for computing, more for waiting.

## How it fails

Unbounded thread creation exhausts memory, shared data is changed without synchronisation and one unhandled error silently ends a worker.

## In production

Set limits, name threads, measure saturation and know how your runtime behaves under a container's CPU limit. Prefer designs with little shared mutable state.
