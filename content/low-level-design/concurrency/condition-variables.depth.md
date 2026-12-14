## Decisions and trade-offs

- **Condition variable or a blocking queue:** use the library type when it fits.
- **Signal one or all.**
- **Always wait with a predicate loop,** and often a timeout.

## How it fails

A lost wake-up when the signal precedes the wait, a spurious wake-up treated as real, waiting without the lock and waiters never released at shutdown.

## In production

Include shutdown in the predicate, use timeouts to detect stalls and keep this code small and tested under repetition.
