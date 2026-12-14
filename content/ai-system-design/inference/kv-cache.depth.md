## Decisions and trade-offs

- **Cache memory against concurrency:** it often limits how many requests fit more than the weights do.
- **Share prefixes** across requests with the same system prompt.
- **Lower precision cache** or evicting and recomputing.

## How it fails

Long contexts crowd out users. Fragmented allocation wastes memory. A request is preempted and recomputed repeatedly under pressure. A prompt that begins with a timestamp never hits the prefix cache.

## In production

Put stable content at the start of prompts and variable content at the end. Monitor cache occupancy, preemptions and prefix hit rate. Keep tenants' caches from leaking through shared state, and account for timing differences if that matters.
