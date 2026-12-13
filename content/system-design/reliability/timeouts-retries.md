## The problem: dependencies fail slowly

When a downstream service crashes, calls to it fail fast and you can handle the error. The more dangerous failure is when it gets **slow**. Each call to it hangs, and every hanging call holds a thread, a connection and memory in the caller. Within seconds the caller's pools are exhausted, and *its* callers start hanging too. One slow dependency can take down an entire request graph: a **cascading failure**. Timeouts, retries, circuit breakers and bulkheads are the standard defences.

## Timeouts

Every network call needs a timeout. Defaults are often infinite or 30–60 s, far too long.

- **Choose from data.** Look at the dependency's latency distribution. If its p99.9 is 180 ms, a 300–500 ms timeout catches genuine hangs without cutting off normal slow requests.
- **Use deadlines, not just per-call timeouts.** If the user-facing request has a 2 s budget and 1.4 s are already spent, the next call should get 600 ms minus a margin, not its usual 1 s. Propagate the **remaining deadline** down the call chain (gRPC does this natively); services should stop working on requests whose deadline has already passed.
- Separate **connect** timeouts (short, ~100–200 ms) from **request** timeouts.

## Retries: helpful and dangerous

Many failures are transient: a dropped packet, a restarting instance, a brief overload. Retrying often succeeds. But naive retries amplify load exactly when the system is weakest.

**Retry only when safe.**

- Only idempotent operations (GET, PUT, or writes carrying an idempotency key).
- Only retryable errors: connection resets, 503, 429, timeouts. Never 400s, which will fail identically every time.

**Exponential backoff with jitter.** Wait 100 ms, 200 ms, 400 ms…, randomised (full jitter: `sleep(random(0, base × 2^attempt))`). Without jitter, thousands of clients retry in synchronised waves that re-create the original overload.

**Cap attempts**: usually 2–3 in total.

**Retry budgets.** Multiply retries across layers: if each of 4 layers retries 3 times, one user request can become 3⁴ = **81** calls to the bottom service during an outage. That's a retry storm. Retry at **one** layer (usually closest to the failing dependency), and cap retries to a fraction of normal traffic (e.g. retries may add at most 10% extra load per client), so retries stop automatically during widespread failure.

**Hedged requests** are a related technique. For read-only calls with long tails, send a second request to another replica if the first hasn't answered by the p95 time, and take whichever arrives first. That cuts tail latency for ~5% extra load.

## Circuit breakers

A circuit breaker wraps calls to a dependency and tracks failures:

- **Closed**: calls pass through normally; failures are counted over a sliding window.
- **Open**: once the error rate passes a threshold (e.g. 50% of the last 100 calls, or 20 consecutive timeouts), calls **fail immediately** without touching the network, for a cool-down period (say 30 s).
- **Half-open**: after the cool-down, a few trial calls pass through. If they succeed, close; if not, open again.

Failing fast frees the caller's resources and gives the struggling dependency room to recover. Pair it with a **fallback**: cached data, a default ("recommendations unavailable"), a degraded feature, or a queued action to retry later.

## Bulkheads

Ship hulls are divided into watertight compartments so one leak doesn't sink the ship. In services, give each dependency **its own limited pool** (threads, connections, concurrency permits). If the recommendations service hangs, it can exhaust only its 20 permits, and checkout calls to the payment service still have theirs.

## Worked example: a product page

The page calls pricing (critical), inventory (critical) and recommendations (optional). The total budget is 800 ms.

- Pricing: timeout 250 ms (p99.9 = 120 ms), 1 retry with jitter, breaker at 50% errors. Fallback: none; show an error, because prices must be correct.
- Inventory: timeout 200 ms, 1 retry. Fallback: show "check availability at checkout".
- Recommendations: timeout 150 ms, **no retry**, bulkhead of 30 concurrent calls, breaker open for 30 s on failure. Fallback: hide the widget.
- When recommendations degrade and their p50 jumps to 2 s, the page still loads in ~400 ms without the widget, and the breaker stops the flood of doomed calls.

## What interviewers probe

- **Mid level:** always set timeouts; retry transient errors with backoff.
- **Senior:** deadline propagation, idempotency as a precondition for retries, jitter, retry amplification across layers, circuit breakers with fallbacks, and bulkheads.
- **Staff:** organisation-wide policies (retry budgets, standard client libraries, service mesh configuration), load shedding and graceful degradation plans per feature, and chaos testing to prove they work.
