## 1. Requirements

**Functional**

- Create a short link for a long URL; optionally with a custom alias (`/spring-sale`).
- Redirect `GET /{code}` to the long URL.
- Owners can delete links; links don't expire otherwise.
- Click analytics per link per day (may lag by minutes).

**Non-functional**

- Read-heavy: ~100 redirects per link created.
- Redirect p99 well under 50 ms worldwide for popular links; high availability (a broken redirect breaks someone's campaign).
- Durability: a created link must never disappear or change target.
- Codes should be short and not trivially enumerable.

## 2. Estimates

- 100M new links/month → 100M ÷ 2.6M s ≈ **40 writes/s**.
- 100:1 reads → **~4,000 redirects/s** average; plan for 10× peaks (viral links): **40k/s**.
- Storage: ~500 bytes per row (code, URL up to a few hundred chars, owner, timestamps) → 50 GB/month, **~600 GB/year**, a few TB over 5 years.
- Keyspace: base62 with 7 characters = 62⁷ ≈ **3.5 × 10¹²** codes; 6 billion links over 5 years uses well under 1%.
- Cache: popularity is extremely skewed; the hottest ~1% of links (~60M × 500 B ≈ 30 GB) covers the large majority of traffic.

## 3. API

```
POST   /v1/links        {url, alias?}  → 201 {code, short_url}
GET    /{code}                          → 302 Location: <long url>   (404 if unknown)
DELETE /v1/links/{code}                  → 204
GET    /v1/links/{code}/stats?from&to   → {daily: [...]}
```

**301 vs 302.** A 301 (permanent) lets browsers and proxies cache the redirect, reducing load, but then repeat clicks never reach you — analytics undercount, and you can't change or disable the link for cached clients. A 302/307 keeps every click visible and the link controllable. Most shorteners use 302 and rely on their own CDN/edge caching.

## 4. Data model

`links`: `code` (PK) → `long_url`, `owner_id`, `created_at`, `status` (active/deleted/blocked).

Access is purely by key, at modest write volume and high read volume — a key–value or wide-column store (DynamoDB, Cassandra, or sharded Postgres) partitioned by `hash(code)`, replicated ×3. A secondary index by `owner_id` supports "my links" pages (or a separate owner → codes table).

`daily_clicks`: (`code`, `date`) → `count`, in a separate store fed by the analytics pipeline.

## 5. High-level design

1. **Create**: API service validates the URL (format, length, safety scan), obtains a code, writes the row, returns it.
2. **Redirect**: request hits the edge (CDN/edge function) → regional redirect service → cache (Redis) → key–value store on miss. Return 302 and emit a click event asynchronously.
3. **Analytics**: redirect service publishes click events (code, timestamp, coarse geo, referrer) to Kafka; a stream job aggregates per code per day into `daily_clicks`.

## 6. Deep dive: generating codes

Options:

- **Hash the URL** (e.g. first 7 base62 chars of a hash): same URL → same code (dedup), but collisions must be detected and resolved with retries/salts, and two users shortening the same URL share a code (bad if they want separate analytics).
- **Random codes**: generate 7 random base62 characters, insert with a **conditional write** (fail if exists), retry on collision. Collision probability stays tiny while the keyspace is <1% used. Not enumerable.
- **Counter + base62**: unique without collision checks. Avoid a central counter per request: a **range allocator** (a small strongly consistent store) hands each app node a block of 10,000 IDs; nodes encode locally. Sequential codes are guessable, so apply a reversible bit permutation or block cipher to the ID before encoding.

Choice: range-allocated IDs with a permutation (no collision retries, not enumerable) — or random codes with conditional insert, which is simpler and almost as good at this scale. **Custom aliases** use the same conditional insert; reserve words (`api`, `login`) and block offensive or trademark-abuse aliases.

## 7. Deep dive: the read path

- **Edge caching**: cache `code → URL` at the CDN/edge for a short TTL (e.g. 5–60 minutes) for hot links; deletions purge the edge cache.
- **Redis** in each region with LRU eviction; expected hit rate >90–95%.
- **Negative caching** of unknown codes for a short time to blunt scanners.
- **Multi-region**: links are write-once, so replicate the table asynchronously to all regions and serve redirects locally; a newly created link is readable in its home region immediately and elsewhere within seconds (acceptable; the creator usually tests it from where they are — or fall back to the home region on a miss).
- **Cache failure**: the store must handle the uncached load (40k/s reads by key is fine for a sharded KV store with headroom); protect it with request coalescing for hot keys.

## 8. Abuse and safety

Shorteners are popular with phishers and spammers. Scan URLs at creation (safe-browsing lists, domain reputation), rate-limit creation per account/IP, re-scan periodically, and support blocking a code instantly (status = blocked, purge caches, show an interstitial warning).

## 9. Trade-offs and evolution

- Analytics are eventually consistent (minutes) by design, so redirects never wait on writes.
- Cost is dominated by edge/CDN and cache; storage is small.
- Staff-level extensions: per-tenant domains (`go.brand.com`) with TLS certificate automation, link expiry and retention policies, abuse operations tooling, and an SLO of 99.99% for redirects with multi-region failover — the redirect path should depend on as few components as possible.

## Worked capacity and storage

Take 100M new links a month and 100 redirects per create. Writes are about 40 per second, reads about 4,000 per second on average and perhaps 20,000 at peak. A row (code, URL, owner, timestamps) is around 500 bytes, so five years is 6B rows and about 3 TB before replication: a modest key-value workload. The interesting part is not storage but **latency and availability of the redirect**.

The cache needs only the hot set. If 1% of links take most traffic, 60M entries × 600 bytes is about 36 GB: a few cache nodes.

## Deep dive: code allocation

A range service hands each API server a block of, say, 10,000 ids from a strongly consistent store. The server then encodes ids locally with no coordination per request. A crashed server loses the rest of its block, which is harmless with 62⁷ ≈ 3.5 trillion codes. Sequential codes can be enumerated, so either scramble the id with a reversible permutation before encoding or generate random codes and insert only if absent. **Custom aliases** share the namespace: reserve them with a conditional write and block offensive or brand-impersonating words.

## Deep dive: cache misses that arrive together

When a viral code expires from cache, thousands of requests miss at once and hit the store. Let one request refill while others wait (request coalescing), or use leases as described in Facebook's memcache work. Cache **misses for unknown codes** too, briefly, or a scanner guessing codes reaches the database every time.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Cache cluster down | store takes all reads | size store for it or shed; warm on restart |
| Range service down | creates stop when blocks run out | large blocks, replicated service |
| Region down | redirects fail there | replicate links to every region |
| Deleted link cached at edge | still redirects | short TTL plus purge |
| Malicious URL | users harmed | scan at create and later, disable fast |

## Multi-region and cost

Redirects should be served from every region with asynchronous replication of the link table; a brand-new link may be missing elsewhere for a second, so fall back to the home region on a miss. Creation can stay in one region. Cost is dominated by traffic, so edge caching pays for itself, at the price of losing click visibility where the edge answers: log at the edge instead.

## Follow-up questions

**301 or 302?** 302 when you need analytics or may change the target; 301 reduces load but browsers remember it.

**How do you count clicks exactly?** Give each event an id and aggregate idempotently; approximate is usually acceptable.

**Same long URL twice?** Deduplicate only per user, if at all: different owners want separate statistics.

## What interviewers look for

- **Mid level:** correct API, base62 codes, a KV store, caching.
- **Senior:** quantified estimates, collision-free ID generation without a bottleneck, 301 vs 302 reasoning, async analytics, cache failure behaviour.
- **Staff:** abuse handling, multi-region design, minimising dependencies on the hot path, cost and operational concerns, evolution to custom domains and enterprise features.
