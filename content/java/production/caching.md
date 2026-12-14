## Patterns

Cache-aside: look in the cache, load on a miss, store. Write-through and write-behind update on writes. Caffeine is the usual in-process cache; Redis the usual shared one.

## Decisions and trade-offs

- **Expiry:** longer means fewer loads and staler data. Add jitter so many keys do not expire together.
- **Negative caching** protects against repeated lookups of missing things, and delays seeing new ones.
- **What to cache:** expensive, read often, tolerably stale.

## How it fails

- A stampede on a popular key.
- Stale data after a write because invalidation was missed.
- A key without the tenant in it serves one customer's data to another.
- The database cannot handle the load when the cache is flushed.

## At large companies

Amazon's article on caching warns of a service becoming "addicted to its cache": what began as an optimisation becomes necessary to stay up, so a cold or failed cache causes an outage. It advises deciding in advance how the service behaves without it.

## In production

Track hit rate, load time and evictions. Test with an empty cache at full load before you need to find out.
