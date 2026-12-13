## Why limit rates

Without limits, one misbehaving client (a bug in a retry loop, a scraper, an attacker, or simply your biggest customer having a busy day) can consume all your capacity and take the service down for everyone else. A **rate limiter** caps how many requests a key (user, API token, IP address, tenant) may make per unit of time, and rejects or delays the excess. It protects your infrastructure, shares capacity fairly, enforces paid tiers, and controls costs for expensive operations such as LLM calls or SMS.

## The algorithms

**Fixed window counter.** Count requests per key per calendar window (`user:42:2026-12-13T14:05`), and reject above the limit. It's one counter and cheap. Its flaw is boundary bursts: with a limit of 100 per minute, a client can send 100 at 14:05:59 and 100 more at 14:06:00, which is 200 in two seconds.

**Sliding window log.** Store the timestamp of every request and count those in the last 60 s. It's exact but needs memory per request, so it's impractical at high volume.

**Sliding window counter.** Approximate the sliding window by weighting the previous window: `count = current + previous × (1 − elapsed_fraction)`. At 15 s into the current minute, with 40 requests so far and 80 in the previous minute, the estimate is 40 + 80 × 0.75 = 100. It's accurate enough for most uses with two counters per key, and this is what many production limiters use.

**Token bucket.** Each key has a bucket holding up to `capacity` tokens, refilled at `rate` tokens per second. Each request takes a token; an empty bucket means rejection. The state is just `(tokens, last_refill_time)`, computed lazily on each request:

```
tokens = min(capacity, tokens + (now - last) * rate)
if tokens >= 1: tokens -= 1; allow
else: reject
```

It allows **bursts up to capacity** while enforcing the long-run average, which matches real client behaviour (a page load fires 20 requests at once, then nothing). It's the most common choice for API limits.

**Leaky bucket.** Requests enter a queue that drains at a fixed rate. Output is perfectly smooth, but bursts are delayed rather than served. It's good in front of something that needs a steady rate, such as a downstream partner API.

## Distributed limiting

With 50 API servers, each keeping its own counters, a client spread across servers gets 50× the limit. The options:

1. **Central store.** Keep counters or buckets in Redis. Do the check-and-update atomically with a Lua script or `INCR` + `EXPIRE`, so two servers can't both take the last token. It adds ~0.5–1 ms per request and makes Redis a dependency, so decide whether to **fail open** (allow requests if Redis is down) or **fail closed**.
2. **Local limits with a global budget.** Each server enforces `limit / N` locally, with periodic syncing. It's fast and tolerant of store outages, but less precise, and it's skewed if traffic isn't spread evenly.
3. **Sharded counters.** Hash keys to Redis shards. The limiter's data scales out like any other key-value workload.

At very high rates, a hybrid is common: a local token bucket handles the fast path and reconciles with the central store every few hundred milliseconds.

## What clients should see

- Respond with **`429 Too Many Requests`** and a **`Retry-After`** header.
- Include `RateLimit-Limit`, `RateLimit-Remaining` and `RateLimit-Reset` headers so well-behaved clients can pace themselves.
- Clients retry with **exponential backoff and jitter**, never in a tight loop.

## Where to enforce

- **At the edge / API gateway**: coarse per-IP and per-token limits that stop abuse before it costs anything.
- **In the service**: business-aware limits (5 password attempts per account per hour, 100 messages per minute per user).
- **Before expensive dependencies**: concurrency limits (max 20 in-flight requests to the PDF renderer) protect against slow requests as well as many requests.

## Worked example: a public API

- Free tier: 10 req/s with bursts of 50 (token bucket, capacity 50, rate 10). Paid: 100 req/s with bursts of 500.
- 2 million active API keys, but only ~50k active in any minute. Redis holds `(tokens, ts)` per active key, about 100 bytes each, so ~5 MB. That's trivial.
- 200k req/s across the fleet means 200k Redis script calls/s. Shard across 4 Redis primaries (50k ops/s each) in the same zone as the API servers.
- If Redis is unavailable, fail open for paid tiers (don't break paying customers) and fall back to strict per-server local limits for the free tier.

## What interviewers probe

- **Mid level:** explain token bucket vs fixed window and return 429 with Retry-After.
- **Senior:** distributed counters with atomic updates, the choice between failing open and failing closed, the right key for each limit, and per-tier configuration.
- **Staff:** global vs regional limits, fairness under overload (weighted shares, priority classes), combining rate limits with load shedding and concurrency limits, and limits as a product feature (quotas, billing, communication with customers).
