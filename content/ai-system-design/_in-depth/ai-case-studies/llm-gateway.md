## Questions to ask first

How many teams and providers, what must be enforced centrally, what added latency is tolerable, and may prompts be logged at all? Who owns the budget when it is exceeded?

## 1. Requirements

**Functional**

- One API for all internal teams to call many models, hosted and self-hosted.
- Routing, fallback, quotas, budgets, caching, guardrails and cost attribution.

**Non-functional**

- 50 teams; **provider outages must not take down products**.
- Add little latency (< 20 ms before the first provider byte).
- Some data must **never leave its region**.
- Secure handling of provider keys.

## 2. Estimates

- ~2,000 requests/s peak, long-lived streaming responses (5–20 s) → tens of thousands of concurrent streams. The gateway is **I/O-bound**: a modest stateless fleet handles it.
- Usage events: ~100M a day into a metering pipeline.
- Spend can easily reach millions per month, so attribution matters.

## 3. API

```
POST /v1/chat/completions    Authorization: Bearer <team key>
     {model: "default-chat", messages, stream: true, metadata: {feature, user_hash}}
```

Callers ask for a **logical model** ("default-chat", "cheap-classify"), not a vendor's name, so routing can change without code changes.

## 4. High-level design

1. **Authenticate** the team; check quota and budget.
2. **Guardrails**: PII redaction, safety filters where required.
3. **Policy router**: pick provider and model from task, data classification, region, cost and health.
4. **Adapters** translate to each provider's API and stream back.
5. **Metering**: emit tokens, cost and latency asynchronously.
6. **Control plane**: keys, policies, prices and limits, distributed to the data plane and cached.

## 5. Deep dive: reliability

- Per-provider, per-model **circuit breakers** driven by error rate and latency.
- **Fallback chains** (provider A → provider B → self-hosted), tested regularly. Models differ, so teams opt in and evaluate their fallback.
- Retry only **before the first token** is sent; a half-streamed answer can't be silently restarted.
- Respect provider rate limits with shared token buckets, and give priority to production over batch.
- The gateway itself must not be a single point of failure: stateless, multi-zone, regional, and able to run on cached config if the control plane is down.

## 6. Quotas and cost

Limits in **tokens per minute** and **currency per day**, not just requests. Estimate before the call, reconcile with actual usage afterwards. Alert at thresholds; define whether exceeding a budget blocks or only warns. Report cost per team, feature and model.

## 7. Caching

- Pass through provider **prompt caching** to cut cost on shared prefixes.
- Exact-match cache for deterministic requests, **scoped per team**.
- Semantic caching only where a slightly wrong match is acceptable.

## 8. Security and compliance

Provider keys live only in the gateway. Data classification drives which providers and regions are allowed. Log requests with per-team retention, access control and redaction. Audit who accessed logs.

## 9. Observability

TTFT, tokens per second, errors, fallbacks and cost, by provider and team, with traces.

## 10. Staff-level concerns

Adoption (it must be easier than calling providers directly), keeping up with new provider features without a lowest-common-denominator API, central evals for model upgrades, build vs buy, and clear ownership of incidents.

## In production

The gateway pattern borrows from API platforms: [Stripe's account of its limiters](https://stripe.com/blog/rate-limiters) covers request and concurrency limits plus load shedding, and failing open when the limiter itself errors. Idempotency keys, as in [Stripe's API](https://docs.stripe.com/api/idempotent_requests), stop a retried request from being billed twice.

## Worked capacity

1,000 requests a second averaging 10 seconds of streaming is 10,000 open connections: trivial for CPU, demanding for connection handling. Added latency should be a few milliseconds, so quota checks use a local or same-zone store and logging is asynchronous.

## API and data model

```
POST /v1/chat {model: "logical-name", messages, stream, idempotency_key}
key(id, team, allowed_models, rpm, tpm, budget)
usage(request_id, team, model, provider, input_tokens, output_tokens, cached, cost, latency)
```

## Deep dive: token quotas

Output size is unknown in advance. Reserve an estimate (input plus max output), then **settle** with the actual count afterwards. Limit both requests and tokens per minute, and enforce a monthly budget with warnings before cutoff.

## Deep dive: failover between models

A fallback model may behave differently: prompt format, tool calling, safety. Only fall back to models that teams have evaluated, say in the response which model answered, and never switch after tokens have been streamed. A circuit breaker stops sending to a failing provider and probes it for recovery.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Gateway down | everything down | stateless replicas, several zones |
| Provider brownout | slow requests pile up | concurrency caps, breaker |
| Quota store down | cannot check | fail open with local limits |
| Prompt logs exposed | data leak | redact, encrypt, short retention |

## Rollout and cost

Onboard teams with observe-only quotas first. Show each team its spend and cache hit rate; visibility alone usually cuts cost.

## Debugging through the gateway

Teams will blame the gateway for any problem, so make attribution instant. For each request record the caller, chosen provider and model, queue time, time to first token, total time, tokens in and out, retries, fallbacks, cache hit and the upstream error verbatim, under a request id returned to the client. A dashboard comparing the same model through different providers or regions shows where a slowdown lives. Do not log prompt content by default; offer sampled, access-controlled capture with redaction for debugging.

## Streaming changes the failure model

Retrying a failed request is straightforward before the first token and awkward after: the client has already received half an answer. Options are to surface the error and let the caller retry, or to buffer until some tokens have arrived before forwarding, adding latency. State the choice. Also propagate cancellation upstream when a client disconnects, or the organisation pays for output nobody reads, and set both a first-token timeout and an idle timeout between tokens.

## Behavioural differences between models

Failing over is not free. Models differ in prompt format, tool calling, output length limits, refusal behaviour and quality. Let each application declare acceptable alternatives and test against them in advance, instead of switching silently to whatever is available. Pin model versions and announce upgrades with an evaluation run, since a silent provider change looks to users like your bug.

## Making adoption attractive

A gateway that only adds restrictions gets bypassed. Offer what teams would otherwise build: one key instead of many, unified billing and budgets, automatic retries, tracing, caching and easy model comparison. Keep added latency to a few milliseconds and measure it publicly. The gateway is now on the critical path of every AI feature, so run it stateless in several zones, keep configuration cached locally, and decide what happens when the quota store is unreachable: allowing traffic for a short period usually beats stopping every product.

## Arguing the alternative

A shared client library gives much of the same consistency without a network hop or a new point of failure, and cannot enforce anything or change behaviour without every team upgrading. A gateway can. Choose the library for a few teams and the gateway when spend, security and auditing matter across many, and say which of those forced the choice.

## Harder follow-ups, answered

**A provider is slow but not failing. Should you fail over?** Use a latency-aware breaker on time to first token, not only on errors. Shift a share of traffic, keep probing the slow one and shift back as it recovers. Hedging by sending a second request doubles cost, so reserve it for latency-critical callers and cancel the loser.

**How do you enforce a budget when cost is known only after the response?** Reserve an estimate from input tokens plus the output limit before the call, then settle with actual usage. Without the reservation, many concurrent requests can all pass the check and overshoot. Accept a small overrun rather than locking globally.

**When is semantic caching dangerous?** When near-identical wording has a different meaning, when answers depend on the user or on time, or across tenants. Restrict it to opted-in, stable, non-personal use, partition by tenant and prompt version, and measure wrong-hit rate on a sample. Exact-match caching is safe and often enough.

**How would you roll out a change to the gateway?** As any critical service: shadow traffic where possible, small canary by caller, watch added latency, error rate and token accounting against the old version, and keep an immediate route back.

## The two-minute answer

"A stateless gateway gives every team one API, authenticates, enforces token and money budgets by reserve and settle, routes by policy, retries and fails over with tested alternatives, streams responses, caches where safe, and records usage and traces. It keeps added latency tiny, avoids logging content by default and keeps working if the quota store blips. Model versions are pinned and changed with evaluation."

## What interviewers look for

- **Mid level:** a proxy with keys and logging.
- **Senior:** routing and fallbacks, token-based limits, streaming, cost tracking.
- **Staff:** data residency, control vs data plane, failure isolation, platform adoption and governance.
