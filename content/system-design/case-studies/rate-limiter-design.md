## Questions to ask first

What are we protecting, at what granularity, how accurate must the limit be across regions, and what should callers see when rejected?

## 1. Requirements

**Functional**

- Limit requests per client key (API key, user, IP) according to configurable rules: e.g. 100 req/s with bursts of 200 for paid keys; 10 req/s for free keys; 5 login attempts per account per minute.
- Return `429 Too Many Requests` with `Retry-After` and rate-limit headers when exceeded.
- Rules editable without redeploying.

**Non-functional**

- Sits in front of an API handling **1M requests/s** across ~200 gateway instances in 3 regions.
- Added latency: < 1 ms p99 for the check.
- Highly available: the limiter must never be the reason the API is down.
- Approximately accurate: small overshoot during races or failures is acceptable; systematic 10× overshoot is not.

## 2. Estimates

- 1M checks/s; ~5M active keys per hour, ~1M active in any minute.
- Token-bucket state per key: tokens (float) + last refill timestamp + key ≈ 64–100 bytes → 1M × 100 B ≈ **100 MB** of hot state. Memory is not the problem; **operations per second and latency** are.
- A Redis primary handles roughly 100k–200k simple ops/s with Lua scripts; 1M/s needs ~10 shards (plus replicas), sized for 2× headroom.

## 3. Where it runs

Enforce in the **API gateway / edge proxy** (Envoy, NGINX, a cloud gateway) as a filter, before requests reach services. Business-specific limits (login attempts, messages sent) also live inside the relevant services using the same library.

## 4. Algorithm

**Token bucket** per (key, rule): capacity = burst size, refill rate = sustained limit. It allows short bursts (common for real clients loading a page) while enforcing the average. Implemented lazily: on each request compute tokens = min(capacity, tokens + elapsed × rate), take one if available.

Alternatives: sliding-window counter (two counters per key, good accuracy, also cheap) — fine as well. Fixed windows allow 2× bursts at window boundaries; sliding logs are too memory-hungry at this volume.

## 5. Design options for shared state

**Option A — central store per request.** Each gateway runs an atomic Lua script in Redis (sharded by key) per request. Accurate, simple; costs a network round trip (~0.3–1 ms in-zone) and makes Redis a hard dependency at 1M ops/s.

**Option B — local buckets only.** Each gateway enforces `limit / N` per key locally. Zero latency, no dependency; inaccurate when a client's traffic is unevenly spread (sticky connections) and when N changes with autoscaling.

**Option C — hybrid (recommended).** Each gateway keeps a **local token bucket** per active key and periodically (every 100–200 ms, or after consuming a local allotment) **syncs** with the central store: it reports consumption and claims a share of the remaining global budget. Most requests are decided locally in microseconds; the central store sees far fewer ops (one sync per key per gateway per interval). Accuracy error is bounded by the sync interval × rate.

For very low limits where precision matters (5 login attempts/minute), check the central store synchronously — those endpoints are low-volume anyway.

## 6. Multi-region

Options: per-region limits (simplest; a client spread over regions gets regional limits — usually fine), or a global budget split across regions and rebalanced periodically. Avoid cross-region round trips on the request path.

## 7. Configuration

Rules stored in a config service (`tier: free → 10 rps, burst 20`; per-endpoint overrides), pushed to gateways and cached locally; a rule change applies in seconds. Key resolution: authenticated API key or user id first, IP as fallback for anonymous traffic (careful with shared NATs and mobile carriers).

## 8. Failure behaviour

- **Redis shard down**: fail **open** with local-only limiting (each gateway enforces a conservative local limit) — the API stays up, with less accurate limits. For security-sensitive limits (login), fail **closed** or use a stricter local limit.
- **Hot keys** (one huge customer): local buckets absorb most checks; give enterprise keys dedicated rules and shards.
- **Clock skew**: compute refill using the store's time (Redis `TIME`) in scripts, or monotonic local clocks for local buckets.
- The limiter itself must be protected: timeouts of ~5 ms on store calls, circuit breaker to local mode.

## 9. Response contract

```
HTTP/1.1 429 Too Many Requests
Retry-After: 2
RateLimit-Limit: 100
RateLimit-Remaining: 0
RateLimit-Reset: 2
```

Clients should back off with jitter. Log and meter rejections per key — sustained 429s are a signal for sales (upgrade) or abuse teams.

## 10. Staff-level considerations

- **Rate limiting vs load shedding**: rate limits enforce fairness per client; they don't protect against total overload when many clients are each within limits. Pair with concurrency limits and priority-based shedding.
- **Fairness**: weighted quotas per tenant; protect small tenants from big ones.
- **Observability**: per-rule rejection rates, sync lag, store latency, fail-open events.
- **Product**: limits are part of the API contract and pricing; changes need communication and gradual rollout.

## In production

Stripe has described running several limiters together: a per-user request rate limiter, a cap on concurrent requests, and load shedders that keep capacity for critical traffic, built on a token bucket in Redis, and designed to fail open if the limiter itself errors. See [Scaling your API with rate limiters](https://stripe.com/blog/rate-limiters).

## Worked capacity

At 1M requests per second, one Redis operation per request needs a sharded cluster: assume about 100,000 simple operations per second per node, so ten or more nodes plus replicas. State is small: 10M active keys × 100 bytes is 1 GB.

Latency budget matters more. A same-zone round trip is under a millisecond; a cross-region call is tens of milliseconds and must never be on the request path.

## Deep dive: atomicity

Read, refill and subtract must be one step, or two servers both see one remaining token. Run them as a server-side script keyed by the client, using the store's clock to avoid disagreement between gateways.

## Deep dive: local budgets

For very hot keys, a gateway can lease a slice of the quota (say 100 tokens) and spend it locally, returning to the central store when empty. This cuts load by orders of magnitude and allows bounded overshoot equal to the outstanding leases.

## Which limit to apply

Layer them: per user for fairness, per endpoint for expensive operations, per concurrency for slow requests, and a global shedder to protect the service. Return which limit was hit so clients can react.

## Rollout and cost

Introduce a limit in **observe-only** mode, review who would be blocked, then enforce gradually. Keep a fast override for one customer. Dashboards should show allowed, limited and errored counts per rule.

## Debugging unexpected rejections

A customer says they are under their limit and still receiving rejections. Return the limit that applied, the remaining allowance and the retry time on every response, and log the rule and key for rejections. Typical causes are several limits stacked (per user, per address, per endpoint), many clients sharing one address behind a corporate gateway, a limit divided statically across instances while the load balancer sends traffic unevenly, or clients retrying immediately so that rejected requests keep them limited.

Run new or lowered limits in shadow mode first, counting what would have been rejected, and show owners which customers would be affected before enforcing.

## Choosing what to protect

A limiter protects against abuse, against a buggy client and against overload, and these want different designs. Per-customer quotas are about fairness and contracts. Concurrency limits protect a slow resource better than rates do, because they shrink automatically when the service slows. Under overload, shed by priority so that health checks and paying traffic survive. Saying that rate limiting alone is not overload protection is a useful distinction.

## Harder follow-ups, answered

**Limit across five regions without a round trip on each request.** Give each region a share of the budget, rebalance periodically from observed use, and accept a small overshoot. A strict global limit costs a cross-region call.

**The limiter store is down.** Fail open with a local fallback limit for most APIs, fail closed for login attempts and other security limits.

## The two-minute answer

"Token buckets per key, updated atomically in a shared store or approximately at each node with periodic sync, enforced at the gateway with clear headers. Rules are versioned, rolled out in shadow and chosen per endpoint. Fail open or closed by purpose, and pair limits with load shedding."

## Follow-up questions

**Fail open or closed?** Open for availability on most APIs; closed where abuse is costly, such as login attempts.

**How should clients react to 429?** Honour Retry-After and back off with jitter.

## What interviewers look for

- **Mid level:** token bucket or window algorithm, Redis counters, 429 responses.
- **Senior:** atomic updates, sharding the store, latency budget, accuracy vs cost trade-off of local vs central state, fail-open vs fail-closed choices.
- **Staff:** hybrid local/global design with bounded error, multi-region strategy, configuration and fairness across tiers, interaction with load shedding, operations and product implications.
