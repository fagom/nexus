## Decisions and trade-offs

- **Token bucket** allows bursts; a **sliding window** is stricter.
- **Central counter or local shares:** central is accurate and adds a network call; local is fast and approximate.
- **If the limiter is down,** fail open to protect availability or closed to protect the resource. Choose per endpoint.

## How it fails

Limiting by IP address punishes everyone behind one office or carrier gateway and barely slows a botnet. A check then an increment, done as two steps, lets concurrent requests through. Rejected clients retry immediately and make the load worse. A limit meant for abuse blocks a legitimate batch customer at month end.

## In production

Return 429 with a `Retry-After`, and publish limits. Limit by account and by expensive operation, not just request count. Roll a new limit out in log-only mode to see who it would block. Monitor rejections per caller. Apply limits early, at the gateway, and keep a separate concurrency limit for slow operations.
