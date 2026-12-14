## Real costs and memory

Each element enters and leaves once. Keep the window's aggregate instead of recomputing it. With floating point, repeated add and subtract drifts, so recompute occasionally in long-running streams.

## Where it is used

Moving averages, rate limits and rolling metrics. A stream needs only the window in memory.
