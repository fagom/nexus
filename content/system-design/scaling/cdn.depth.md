## Decisions and trade-offs

- **Long expiry with versioned file names** is the safest way to cache static assets: a new version is a new URL, so nothing needs purging.
- **Cache dynamic content briefly?** A few seconds can absorb a surge and may show stale prices.
- **One provider or several:** a second adds resilience and leverage, and lowers hit rates and adds configuration to keep alike.

## How it fails

A response with a user's data is cached because a header was missing, and served to others. Query strings or cookies in the cache key split one object into thousands of entries, so everything misses. A purge sends all traffic to the origin at once. An error page gets cached and outlives the error.

## In production

Set cache headers deliberately on every response type, and default private content to not cacheable. Use an origin shield so misses from many locations are collected. Watch hit ratio by path, origin request rate and errors by region. Protect the origin so it cannot be reached directly. Cost is mostly data transferred, so compress and serve modern image and video formats.
