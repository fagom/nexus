## Decisions and trade-offs

- **Coarse or fine locking.**
- **Read-write locks** help only when reads dominate and hold time is significant.
- **Fairness** against throughput.

## How it fails

A lock not released on an error path, a slow call held under it, one hot lock serialising everything and writer starvation.

## In production

Release with `defer`, `with` or `finally`, keep sections short, document what each lock protects and measure contention from profiles before splitting.
