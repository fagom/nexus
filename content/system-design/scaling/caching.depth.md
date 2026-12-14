## Decisions and trade-offs

- **Expiry or explicit invalidation:** expiry is simple and serves stale data for up to its length; invalidation is fresh and easy to miss.
- **Cache-aside or write-through:** the first caches only what is read; the second keeps written data warm at the cost of write latency.
- **What goes in the key:** everything that changes the answer, including tenant and permissions.

## How it fails

A popular entry expires and thousands of requests recompute it together. The cache restarts empty and the database, sized for the hit rate, collapses. A delete lost during a failover leaves stale data until expiry, or for ever without one. One very hot key overloads a single cache node while the rest idle. Personalised pages cached under a shared key show one user another's data.

## In production

Set expiry with random jitter, coalesce concurrent misses and bound memory with an eviction policy you chose. Watch hit ratio, evictions, latency and load on the source. Know the request rate the database can take with no cache, and have a way to shed load up to that point.

## At large companies

Amazon's article on caching describes services becoming dependent on a cache that began as an optimisation, so that losing it causes an outage, and recommends deciding in advance how the service behaves without it.
