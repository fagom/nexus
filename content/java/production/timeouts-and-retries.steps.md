## 1
### Bound: never wait for ever

Imagine you order a thali at a busy restaurant and tell the waiter, "I'll wait as long as it takes." The kitchen has lost your order. You sit there for three hours, hungry, occupying a table another customer could use. Now imagine the restaurant does this with *every* table: soon all the tables are taken by people waiting for food that will never come, and the restaurant is "full" while serving nobody. A **remote call without a timeout** is that open-ended wait, and a service whose threads all wait on one slow dependency is that full-but-useless restaurant.

The caption: *"A call without a timeout holds a thread as long as the other side likes."* The picture shows one box: `caller (deadline)`.

### What actually happens without a timeout

Your service calls a payment provider. Normally it answers in 80 ms. One afternoon the provider's database stalls and its replies take 90 seconds, or never arrive at all (a half-dead connection: the network drops packets and nobody tells you).

```
thread-1 → payment API ...................................... (waiting)
thread-2 → payment API ...................................... (waiting)
...
thread-200 → payment API .................................... (waiting)     pool of 200 exhausted
request 201 arrives → no free thread → queue grows → latency → clients retry → more load
```

Within seconds, all 200 request threads are parked on one dependency. Your service, which also serves endpoints that never touch payments, now answers nothing: health checks time out, the load balancer removes it, the orchestrator restarts it. One slow neighbour has become your outage. This is the **cascading failure** story the next lesson explores; the timeout is the first line of defence.

Many Java defaults are dangerous here:

| API | Default timeout |
|---|---|
| `java.net.URLConnection` / old `HttpURLConnection` | **Infinite** (connect and read) |
| Apache `HttpClient` 4.x defaults | Often infinite or system-dependent |
| JDBC `Statement` | No query timeout |
| `Socket.read` | Infinite |
| `Future.get()` | Infinite |
| `BlockingQueue.take()` | Infinite |
| JDK `HttpClient` | No request timeout unless you set one (connect timeout separate) |

**Rule: every call that leaves your process gets an explicit timeout.** No exceptions: HTTP, gRPC, database, cache, message broker, DNS, file shares.

### The different timeouts

| Timeout | What it bounds | Typical value |
|---|---|---|
| **Connect timeout** | Establishing the TCP (and TLS) connection | 100 ms – 1 s (the network is either there or not) |
| **Read / socket timeout** | Waiting for data *between* bytes | Based on the slowest legitimate response |
| **Request / call timeout** | The *total* time for the whole exchange | p99.9 latency of the dependency × ~1.5, and within your own deadline |
| **Connection-acquire timeout** (pool) | Waiting for a free pooled connection | 100 ms – 2 s; fail fast so queues don't build |
| **Idle / keep-alive timeout** | How long unused connections are kept | Shorter than the server's/LB's idle limit, else you reuse dead sockets |
| **Query timeout** (DB) | One SQL statement | Seconds, per use-case |
| **Transaction timeout** | A whole unit of work | Short |

A read timeout alone isn't enough: a server that dribbles one byte every 10 seconds never trips a 30-second read timeout yet keeps the call alive for hours. Hence the **total call timeout** (a deadline).

```java
HttpClient client = HttpClient.newBuilder().connectTimeout(Duration.ofMillis(500)).build();
HttpRequest req = HttpRequest.newBuilder(URI.create("https://pay.example/charge"))
        .timeout(Duration.ofSeconds(2))                       // whole-request timeout
        .POST(HttpRequest.BodyPublishers.ofString(body)).build();
try {
    HttpResponse<String> res = client.send(req, HttpResponse.BodyHandlers.ofString());
} catch (HttpTimeoutException e) {
    // decide: fail, fall back, retry (step 2), or surface "payment status unknown"
}
```

In Spring: `RestClient`/`WebClient` with a configured connector, `spring.datasource.hikari.connection-timeout`, `spring.jpa.properties.jakarta.persistence.query.timeout`, `@Transactional(timeout = 5)`, `Future.get(2, SECONDS)`, `CompletableFuture.orTimeout(2, SECONDS)`.

### Choosing a number

Timeouts are a **product decision**, not a guess:

1. **Measure** the dependency's latency distribution (p50, p99, p99.9)
2. Set the timeout slightly **above the p99.9 of healthy behaviour**: too low and healthy-but-slow calls fail (and retries add load); too high and the protection is useless
3. Ensure it is **shorter than your own caller's timeout**; otherwise your caller gives up while you keep working on an answer nobody wants (wasted work, still holding a thread)
4. Consider what a user can tolerate: a checkout page that spins for 30 s is a failed checkout

Example budget: the mobile app waits 10 s for `POST /orders`. Your service must finish inside that, so it might spend: inventory 800 ms, pricing 600 ms, payment 4 s, database 300 ms, margin 4 s. Each call gets a timeout from this budget, not an arbitrary 30.

### Deadlines propagate

When service A calls B calls C, each hop shouldn't start its own fresh 5-second clock. If A's caller will give up at 10:00:05, there's no value in C working until 10:00:09. **Deadline propagation** passes the *remaining time* down the chain:

```
client (deadline 10:00:05) → A (3.8 s left) → B (2.9 s left) → C (1.4 s left, fails fast if it can't finish)
```

gRPC does this natively (`withDeadlineAfter`). For HTTP, pass a header (`X-Request-Deadline` or `grpc-timeout`-style) and have each service subtract its elapsed time. Check remaining time *before* starting expensive work ("only 50 ms left: return a fast failure instead").

### When the timeout fires: what is the state?

A timeout means **you don't know the outcome**: the request may have failed before reaching the server, failed on the server, *succeeded* on the server with the response lost, or still be running. For idempotent reads, simply retry or fall back. For writes (charging a card), a timeout is ambiguous: the money may have moved. You then need **idempotency keys** to retry safely or a **status query** to find out (the idempotency lesson). Never assume "timeout = didn't happen".

Also **cancel** the work when you give up: closing the connection, `Future.cancel(true)`, interrupting, cancelling the HTTP request, so you don't leak threads and sockets. Virtual threads make waiting cheap, but a missing timeout still leaks resources (connections, memory, the dependency's capacity).

### Fail-fast beats slow failure

A call that fails in 50 ms with "dependency unavailable" is *better* than one that fails after 30 s: the user gets an answer (and can retry), the thread is freed, and the queue doesn't grow. Short timeouts plus fallbacks (cached data, default values, "try again shortly", queueing the work for later) are the core of graceful degradation.

### Reading the diagram

One box: `caller (deadline)`. **The caller owns the clock: it decides how long it will wait before it begins the call, and gives up on its own schedule rather than the dependency's.** Say what happens to your thread pool when a call has no timeout and the dependency stops answering.

### What an interviewer will push on

*"Why must every remote call have a timeout?"* "Without one, a slow or dead dependency holds threads and connections indefinitely; the pool fills, the service stops serving even unrelated requests, and a partial failure becomes a full outage. I set connect, read and total call timeouts from the measured latency of the dependency and my own deadline."

*"How do you pick the timeout value?"* "Slightly above the dependency's healthy p99.9, and always below my caller's timeout, derived from a latency budget for the whole request, with the remaining deadline propagated downstream."

> **New words**
> - **Timeout:** the longest we'll wait before giving up.
> - **Connect / read / call timeout:** limits for connecting / between bytes / total.
> - **Deadline:** an absolute time by which the work must finish.
> - **Deadline propagation:** passing the remaining time to downstream calls.
> - **Latency budget:** time allotted to each step of a request.
> - **Fail fast:** reporting failure quickly rather than waiting.
> - **Cascading failure:** one failure spreading through dependencies.
> - **Ambiguous outcome:** a timeout that doesn't reveal whether the work happened.

### Check yourself

**1. Why isn't a read timeout enough on its own?**
A server sending bytes slowly never trips it; a total call deadline is also needed.

**2. What does a timeout on a payment call tell you about whether the charge happened?**
Nothing: the outcome is unknown, so retry only with an idempotency key or check the status.

## 2
### Retry: wait, then wait longer

The caption: *"Exponential backoff with a random factor."* The picture adds `retry (backoff)` and `dependency (slow)`: `caller → retry → dependency`.

### Why retry at all

Many failures are **transient**: a packet dropped, a pod restarting, a leader election taking two seconds, a brief rate limit, a deadlock victim. Trying again moments later usually works. With 99% per-attempt success, a single retry lifts success to 99.99% (1 − 0.01²). That is a large reliability gain for tiny cost, *if* done carefully.

But careless retries are one of the most common causes of outages. Consider the thought experiment: a database that can handle 1,000 requests per second is struggling at 1,100. Clients see failures and **each retries three times immediately**. Load becomes 1,100 × 4 = 4,400 per second. It struggles more, fails more, gets more retries. A system that needed *less* load to recover is given *four times more*: a **retry storm** (metastable failure). The art is retrying in a way that helps rare blips and doesn't amplify real overload.

### What is safe to retry?

| Retry? | Examples |
|---|---|
| **Yes** (idempotent, transient errors) | `GET`, `PUT`, `DELETE`; connection refused; timeout on a read; 503 with `Retry-After`; 429; deadlock/serialisation failure; leader change |
| **Only with an idempotency key** | `POST /payments`, order creation, sending a message |
| **No** (permanent errors) | 400 validation errors, 401/403, 404, 409 conflicts, business rule failures, `IllegalArgumentException`: the same request will fail the same way |
| **Careful** | 500: may be a bug that retrying won't fix, or a transient crash; limit attempts |

Classify errors: **retryable** versus **non-retryable**, and retry only the first group.

### Backoff: don't hammer immediately

Wait between attempts, and wait **longer each time**. Exponential backoff doubles the delay:

```
attempt 1 fails → wait 100 ms
attempt 2 fails → wait 200 ms
attempt 3 fails → wait 400 ms
attempt 4 fails → wait 800 ms   (cap at, say, 5 s; stop after N attempts or when the deadline is near)
```

This gives a struggling dependency breathing space and spreads attempts over time.

### Jitter: add randomness

Plain exponential backoff has a flaw: clients that failed at the *same moment* retry at the *same moments* (100 ms later, 200 ms later), producing synchronised waves of traffic: a **thundering herd**. Add **jitter**, a random factor, to spread them out:

```
delay = random(0, min(cap, base × 2^attempt))        // "full jitter" (AWS Architecture Blog's analysis found it best)
```

```
without jitter: 1,000 clients retry at t=100ms, t=300ms, t=700ms (three spikes of 1,000)
with jitter:    attempts smeared evenly across each window → peak load a fraction of the spike
```

```java
Duration backoff(int attempt) {
    long capMs = 5_000, baseMs = 100;
    long ceiling = Math.min(capMs, baseMs << Math.min(attempt, 20));
    return Duration.ofMillis(ThreadLocalRandom.current().nextLong(ceiling + 1));
}

<T> T callWithRetry(Callable<T> op, Instant deadline) throws Exception {
    for (int attempt = 0; ; attempt++) {
        try { return op.call(); }
        catch (Exception e) {
            if (!isRetryable(e) || attempt >= 3) throw e;
            Duration wait = backoff(attempt);
            if (Instant.now().plus(wait).isAfter(deadline)) throw e;      // not enough time left for another attempt
            Thread.sleep(wait);
        }
    }
}
```

Honour server hints: if the response carries **`Retry-After`** (429/503), wait at least that long.

### Libraries

Don't hand-roll in production; use **Resilience4j** (`Retry`, with `IntervalFunction.ofExponentialRandomBackoff`), **Spring Retry** (`@Retryable(maxAttempts = 3, backoff = @Backoff(delay = 100, multiplier = 2, random = true))`), or the retry settings of the HTTP/gRPC client:

```java
RetryConfig cfg = RetryConfig.custom()
    .maxAttempts(3)
    .intervalFunction(IntervalFunction.ofExponentialRandomBackoff(Duration.ofMillis(100), 2.0, 0.5))
    .retryOnException(e -> e instanceof IOException || e instanceof HttpTimeoutException)
    .ignoreExceptions(IllegalArgumentException.class)
    .build();
Retry retry = Retry.of("payments", cfg);
Supplier<Receipt> guarded = Retry.decorateSupplier(retry, () -> gateway.charge(req));
```

Rules for placement:

- Retry at **one layer** only. If the browser retries 3×, the gateway 3×, the service 3× and the client library 3×, one user click becomes 81 calls to the database (**retry amplification**). Choose the layer closest to the failure that has the context to decide (usually the immediate caller), and make the others not retry
- Retry **outside** transaction boundaries (the transactions lesson), not inside an aborted transaction
- Respect the **overall deadline**: don't start an attempt that can't finish in time
- **Log** each retry with the attempt number and reason, and **count** them (a metric): a rising retry rate is an early warning of a sick dependency

### Idempotency

Retrying a non-idempotent operation can double the effect. The remedies:

1. Make the operation naturally idempotent (`PUT` with a client id, upserts, "set status to PAID")
2. Attach an **idempotency key** that the server uses to de-duplicate (next lesson)
3. Check state before retrying (query "did my order get created?")

### Reading the diagram

Three boxes: `caller (deadline)`, `retry (backoff)` and `dependency (slow)`. **The retry box sits between the caller and the slow dependency and decides when the next attempt goes out; its backoff and randomness are what keep a hundred callers from knocking on the same door at the same instant.** Say why delays of 100, 200 and 400 ms with no jitter still produce spikes.

### What an interviewer will push on

*"How should retries be implemented?"* "Only for transient, retryable errors and idempotent or keyed operations; with exponential backoff plus jitter, a small attempt limit, honouring `Retry-After` and the overall deadline; at a single layer; and with metrics so rising retries are visible."

*"What is a retry storm?"* "When failing clients retry aggressively, the retries multiply the load on an already struggling dependency, so it fails more and receives more retries; backoff, jitter, retry budgets and circuit breakers prevent it."

> **New words**
> - **Transient failure:** a brief fault that often clears itself.
> - **Exponential backoff:** doubling the wait after each failure.
> - **Jitter:** randomness added to the wait.
> - **Thundering herd:** many clients acting at the same moment.
> - **Retry storm:** retries amplifying an overload.
> - **Retry amplification:** retries at several layers multiplying.
> - **`Retry-After`:** server-supplied wait before retrying.
> - **Resilience4j:** a Java fault-tolerance library.

### Check yourself

**1. Which of these should not be retried: a 503, a 404, a connection reset?**
The 404: it is a permanent, client-side error that will fail the same way.

**2. Why add jitter to exponential backoff?**
Without it, clients that failed together retry together, producing synchronised bursts.

## 3
### Budget: limit the extra load

The caption: *"Stop retrying when most calls are already failing."* The picture's last box: `budget (stop)`.

### Per-call limits are not enough

"Retry up to 3 times" caps each *request's* extra work but not the *fleet's*. If the dependency is truly down, every request retries three times: the failing dependency sees 4× its normal load at the worst possible moment. And each retrying request holds a thread for the extra backoff time, which also strains *your* service.

The fix is to limit retries as a **proportion of total traffic**: a **retry budget**.

### Retry budget

Allow retries only while they stay within, say, **10% of recent requests**:

```
Last 10 seconds: 1,000 requests, 30 were retries (3%)        → budget available, retry allowed
Dependency degrades: 1,000 requests, 100 retries (10%)        → budget exhausted
Next failing request: do NOT retry, fail immediately          → extra load capped at +10%, never ×4
```

Google's SRE book describes this: a per-client token-bucket-style allowance in which each successful request adds a fraction of a token and each retry spends a whole one. When the dependency is healthy, tokens refill and retries are available for rare blips; when most calls fail, tokens run out and retries stop automatically.

```java
class RetryBudget {
    private final double ratio;                       // e.g. 0.1: retries may add 10%
    private final AtomicLong tokens = new AtomicLong(0);       // milli-tokens
    private final long cap = 10_000;
    RetryBudget(double ratio) { this.ratio = ratio; }
    void onRequest()     { tokens.updateAndGet(t -> Math.min(cap, t + (long) (ratio * 1000))); }   // each request earns 0.1 token
    boolean tryRetry()   { return tokens.getAndUpdate(t -> t >= 1000 ? t - 1000 : t) >= 1000; }    // a retry costs 1 token
}
```

Where available use library support: Envoy/Istio **retry budgets** and `max_retries` per cluster, gRPC's retry throttling (`retryThrottling`: `maxTokens`, `tokenRatio`), Resilience4j's circuit breaker combined with retry.

### Arithmetic worth knowing

With `r` retries per failed request and failure probability `p` per attempt, expected attempts per request: `1 + p + p² + … + p^r`.

| Failure rate p | r = 3 retries | Load multiplier |
|---|---|---|
| 1% | 1 + 0.01 + … | ≈ 1.01× |
| 10% | 1 + 0.1 + 0.01 + 0.001 | ≈ 1.11× |
| 50% | 1 + 0.5 + 0.25 + 0.125 | ≈ 1.875× |
| 100% (dead) | 1 + 1 + 1 + 1 | **4×** |

So retries cost almost nothing when failures are rare, which is when they help, and quadruple the load exactly when the dependency can least bear it. A budget (or a breaker) breaks that unfortunate correlation.

### Hedged requests: a different kind of retry

For **tail latency** (p99 caused by occasional slow servers), a **hedged request** sends a second copy to another replica if the first hasn't answered within the p95 latency, uses whichever replies first and cancels the other. Cost: roughly +5% extra load; benefit: p99 drops sharply (Google's "The Tail at Scale"). Use only for idempotent, cheap-to-duplicate reads, and always with a budget.

### Retry placement and the deadline

```
user clicks → mobile app (retry? no) → gateway (no retries) → order service → payment client (retry 2×, budgeted) → provider
```

Put retries **close to the call that failed**, and nowhere upstream. Pass the deadline down; stop retrying when it's near. Return a clear error instead of an endless wait: "payment is taking longer than usual; we'll email you the result".

### Monitoring retries

Chart: retry rate (retries ÷ requests), budget exhaustion events, attempts per request histogram, success-after-retry versus failure-after-retries. Alerts on a sudden retry rate rise tell you a dependency is sick *before* users scream, and retries that mostly fail (success-after-retry rate near 0) show retrying isn't helping and should stop.

### Retries versus other tools

| Problem | Tool |
|---|---|
| Rare transient blip | Retry with backoff + jitter |
| Dependency really down | **Circuit breaker** (next lesson) so you stop calling |
| Overload on the server | **Load shedding**, rate limits, backpressure |
| Slow tail | Hedging with a budget |
| Unknown outcome of a write | **Idempotency keys**, status query |
| Work that can wait | **Queue** it (asynchronous retry with a durable queue and dead letters) |

### The whole answer, in one minute

> "Every remote call gets connect, read and total timeouts derived from the dependency's measured latency and my own latency budget, with the deadline propagated downstream so no hop works for a caller who has already given up, because a call without a timeout lets a slow dependency hold all my threads and become my outage. I retry only transient, retryable errors on idempotent or keyed operations, with exponential backoff and jitter, a small attempt limit, `Retry-After` honoured, and at a single layer so retries don't multiply. Since retries quadruple load exactly when a dependency is failing, I bound them with a retry budget of around ten percent of traffic, add a circuit breaker, monitor the retry rate, and treat a timed-out write as having an unknown outcome that needs an idempotency key."

### Reading the diagram

Four boxes: `caller (deadline)`, `retry (backoff)`, `dependency (slow)` and `budget (stop)`. **The budget box watches how many retries have gone out compared with normal traffic and, when the allowance is spent, tells the retry box to stop: the failure is then reported at once rather than adding to the dependency's load.** Say what the load multiplier is when every call fails and each is retried three times with no budget.

### What an interviewer will push on

*"What is a retry budget?"* "A cap on retries as a fraction of recent traffic, say ten percent. When the dependency is healthy retries are available for blips; when most calls fail the budget is exhausted and further failures are reported immediately, so retries cannot multiply the load during an outage."

*"What is a hedged request?"* "Sending a duplicate request to another replica when the first is slower than a high percentile, taking the first answer and cancelling the rest. It cuts tail latency for a few percent of extra load, and is only for idempotent reads with a budget."

> **New words**
> - **Retry budget:** a limit on retries relative to traffic.
> - **Token bucket:** a rate-limiting structure refilled over time.
> - **Hedged request:** a duplicate sent to cut tail latency.
> - **Tail latency:** the slowest few percent of requests.
> - **Metastable failure:** a state that persists because of the load retries create.
> - **Load multiplier:** extra attempts per request.
> - **Retry throttling:** gRPC's built-in budget mechanism.
> - **Graceful degradation:** reduced but working behaviour under failure.

### Check yourself

**1. Why does a per-request retry limit not protect a dependency during a full outage?**
Every request still retries, so the dependency receives several times its normal load; a budget caps the total.

**2. When is a hedged request appropriate?**
For idempotent, cheap reads where tail latency matters, with a budget limiting the extra load.
