## 1
### Cascade: one slow part

Think of **Mumbai's suburban trains** during the monsoon. One signal fails at Dadar. Trains behind it wait; the platforms fill; trains further back can't enter their stations; the crowd on platforms spills onto the tracks; within an hour a single failed signal has halted the whole line, including sections that were perfectly healthy. Systems fail the same way: *a slow part, not a dead part, brings down everything that depends on it.* Slow is worse than down, because a dead dependency fails fast and you move on, while a slow one holds your resources hostage.

The caption: *"Waiting requests pile up until everything is waiting."* The picture shows one box: `traffic (surge)`.

### The anatomy of a cascade

A shop's `checkout` service calls `inventory`, `pricing`, `payment` and `recommendations`. Each request occupies one worker thread for its whole duration. The service has 200 threads and normally handles 500 requests per second at 100 ms each (by Little's Law: 500 × 0.1 = 50 threads busy on average).

`recommendations` has a bad deploy and starts answering in 10 seconds instead of 50 ms:

```
Requests per second that touch recommendations: 300
Threads needed: 300 × 10 s = 3,000     (the pool has 200)

t=0 s   : 50 threads busy                        healthy
t=1 s   : ~200 threads waiting on recommendations pool is full
t=1+ s  : new requests queue; unrelated endpoints (login, search) also can't get a thread
t=10 s  : callers time out and retry → more load → requests pile up in memory, GC grows
t=60 s  : health check fails → load balancer removes pods → remaining pods get even more traffic → they fall too
```

Recommendations were a nice-to-have, yet they took down checkout, which makes money. Four amplifiers made it worse: **shared resources** (one thread pool for everything), **no timeouts or long ones**, **retries** multiplying load, and **no way to stop calling** the sick dependency.

### Other cascade mechanisms

| Mechanism | How it spreads |
|---|---|
| **Thread/connection pool exhaustion** | Waiting calls hold the resources others need |
| **Queue buildup** | Unbounded queues turn slowness into memory growth and ever-longer waits (latency of a request stuck behind 50,000 others) |
| **Retry storms** | Retries multiply load on the struggling component |
| **Garbage collection spiral** | Backed-up requests hold memory; GC pauses lengthen; throughput falls further |
| **Load rebalancing** | When instances die, survivors take their load and die too |
| **Cache stampede / cold restart** | A restarted service with empty caches overwhelms its database |
| **Shared fate** | One database, DNS, certificate or configuration service everything depends on |
| **Cross-region failover overload** | Traffic from a failed region swamps the healthy one |

The cure is **containment**: designing so each failure stays small. The next steps give the tools: *bulkheads* (limit blast radius), *circuit breakers* (stop calling the sick), *load shedding* (refuse excess early).

### Classify your dependencies

Before choosing patterns, ask of each dependency: **if it fails, what must still work?**

| Class | Examples | Failure behaviour |
|---|---|---|
| **Critical path** | Database, payment | Fail the request fast and clearly; protect with timeouts and breakers |
| **Degradable** | Recommendations, reviews, personalisation | Return a **fallback**: cached results, empty list, popular items; hide the widget |
| **Optional / async** | Analytics, email, audit export | Never block the request: publish to a queue or fire-and-forget with bounded buffers |

A `recommendations` outage should produce a page *without* recommendations, not an error page. That design decision, made in advance, is worth more than any library.

### Measure saturation

Know how close each resource is to its limit: thread pool active/queue size, connection pool wait time, queue depth, in-flight requests, event-loop lag, GC time. **Saturation signals** (queues growing, waits lengthening) appear before error rates rise, and are the right inputs for shedding and alerts.

### Reading the diagram

One box: `traffic (surge)`. **Traffic grows, or a dependency slows so each request lasts longer; either way more work is in flight than there are threads, and the following boxes show what the service can do about it.** Using Little's Law, work out how many threads 300 requests per second need if each takes 10 seconds.

### What an interviewer will push on

*"Why is a slow dependency worse than a dead one?"* "A dead one fails fast so callers can move on; a slow one holds threads, connections and memory while callers wait, exhausting shared pools, so unrelated requests starve and the failure cascades upstream."

*"How would you stop a non-critical dependency from taking down checkout?"* "Isolate it with its own bounded pool or semaphore, short timeout and a circuit breaker, and define a fallback such as cached or empty recommendations, so its failure degrades a widget instead of failing the page."

> **New words**
> - **Cascading failure:** a local failure spreading through dependencies.
> - **Little's Law:** concurrency = arrival rate × time in system.
> - **Saturation:** a resource running at its limit with waiting work.
> - **Blast radius:** how much a failure affects.
> - **Degradable dependency:** one whose absence can be tolerated.
> - **Fallback:** an alternative response when a call fails.
> - **Shared fate:** components that fail together.
> - **Queue buildup:** growing backlog turning slowness into delay.

### Check yourself

**1. If 300 req/s each hold a thread for 10 s, how many threads are needed?**
3,000 (300 × 10), far more than a 200-thread pool.

**2. What should checkout show when recommendations are down?**
The page without recommendations (a fallback), not an error.

## 2
### Isolate: limit and trip

The caption: *"Caps and breakers contain the damage."* The picture adds `shed (excess)` and `breaker (open)`: `traffic → shed → breaker`.

### Bulkheads: separate compartments

A ship's hull is divided into **watertight compartments** (bulkheads): a leak floods one section, not the vessel. In software, give each dependency (or class of work) **its own bounded resource** so one can't consume everything:

```java
// A separate small executor (or semaphore) per dependency
ExecutorService recommendationsPool = new ThreadPoolExecutor(10, 10, 0, SECONDS, new ArrayBlockingQueue<>(20), new ThreadPoolExecutor.AbortPolicy());
ExecutorService paymentPool         = new ThreadPoolExecutor(40, 40, 0, SECONDS, new ArrayBlockingQueue<>(50), new ThreadPoolExecutor.AbortPolicy());
```

or, with virtual threads (the concurrency module), a **semaphore** as the limiter:

```java
Semaphore recommendationsPermits = new Semaphore(10);
Recs fetch() {
    if (!recommendationsPermits.tryAcquire(50, MILLISECONDS)) return Recs.empty();      // can't get a slot quickly: degrade
    try { return client.recommendations(userId); } finally { recommendationsPermits.release(); }
}
```

With Resilience4j: `Bulkhead.of("recs", BulkheadConfig.custom().maxConcurrentCalls(10).maxWaitDuration(Duration.ofMillis(50)).build())`.

Effect: even if `recommendations` hangs for 10 seconds, it can occupy at most **10 threads/permits**; the other 190 keep serving. The ten blocked callers get a fast "bulkhead full" rejection and fall back. Sizing: concurrency needed = rate × normal latency (Little), plus headroom: for 100 calls/s at 50 ms you need ~5, so a limit of 10–15 is sensible.

Other bulkhead forms: **separate connection pools** per dependency or tenant, **separate thread pools** for health checks versus business work, **separate deployments** for critical versus bulk traffic (checkout and a nightly export shouldn't share instances), **per-tenant quotas**, **cell-based architecture** (independent full copies of the stack, each serving a subset of customers, so a bad deploy or noisy customer hits one cell).

### Circuit breakers: stop calling the sick

An electrical **circuit breaker** trips when current is dangerous, cutting the circuit until someone resets it. A software breaker watches calls to a dependency and, when too many fail, **opens**: subsequent calls fail *immediately* (no waiting, no load on the sick service) for a cooling-off period, then cautiously tests recovery.

```
        failures exceed threshold
CLOSED ───────────────────────────▶ OPEN
 (calls flow, outcomes counted)       (calls rejected instantly with CallNotPermittedException)
   ▲                                    │ after wait duration (e.g. 30 s)
   │ trial calls succeed                ▼
   └─────────────────────────────── HALF-OPEN
     (trial calls fail → back to OPEN)    (let a few trial calls through)
```

```java
CircuitBreakerConfig cfg = CircuitBreakerConfig.custom()
    .slidingWindowType(SlidingWindowType.COUNT_BASED).slidingWindowSize(50)           // look at the last 50 calls
    .minimumNumberOfCalls(20)                                                         // don't judge on too little data
    .failureRateThreshold(50)                                                         // open at ≥50% failures
    .slowCallDurationThreshold(Duration.ofSeconds(1)).slowCallRateThreshold(80)        // count SLOW calls as failures too
    .waitDurationInOpenState(Duration.ofSeconds(30))
    .permittedNumberOfCallsInHalfOpenState(5)
    .build();
CircuitBreaker cb = CircuitBreaker.of("recommendations", cfg);

Recs recs = Try.ofSupplier(CircuitBreaker.decorateSupplier(cb, () -> client.fetch(userId)))
               .recover(CallNotPermittedException.class, e -> Recs.cached(userId))     // open: instant fallback
               .recover(Exception.class, e -> Recs.empty())
               .get();
```

Important details:

- **Count slow calls as failures.** The cascade came from slowness, not errors; a breaker that sees only exceptions never trips
- Needs a **minimum call volume** so two failures at 3 a.m. don't open it
- **Per dependency (and often per endpoint/host)**, not one global breaker
- **Fallbacks** must be cheap and safe: cached data, defaults, "feature temporarily unavailable"; a fallback that calls another remote service just moves the problem
- Combine with a timeout (so slow calls become failures) and a bulkhead (so in-flight calls are bounded). A common order: `Retry( CircuitBreaker( RateLimiter( TimeLimiter( Bulkhead(call) ) ) ) )`
- **Expose its state** (metrics, health endpoint): an open breaker is a key signal to alert on
- Test it: a chaos/fault-injection test that makes the dependency slow and checks that the breaker opens, the fallback is served and the service recovers

### Rate limiting vs. bulkhead vs. breaker

| Tool | Protects | Decision based on |
|---|---|---|
| **Rate limiter** | A resource from too many requests per time unit | Request *rate* (token bucket, sliding window) |
| **Bulkhead** | Your own resources from being monopolised | *Concurrency* (in-flight count) |
| **Circuit breaker** | You and the dependency from futile calls | Observed *failure and latency* |
| **Timeout** | Your threads from unbounded waiting | Elapsed time |
| **Load shedding** (next step) | Your service from overload | Own *saturation* |

### Fallback design

| Strategy | Example |
|---|---|
| **Cached/stale data** | Show yesterday's recommendations |
| **Default value** | Standard delivery estimate; "price unavailable" badge |
| **Reduced functionality** | Disable personalisation; hide reviews |
| **Queue for later** | Accept the order; send the confirmation email when the mail service recovers |
| **Fail clearly** | For critical operations where a wrong answer is worse than none: return 503 with `Retry-After` |

Never fall back to something that silently produces **wrong money or wrong permissions** (e.g. "if the entitlement service is down, allow everyone"): choose **fail closed** for security and money, **fail open** for cosmetics.

### Reading the diagram

Three boxes: `traffic (surge)`, `shed (excess)` and `breaker (open)`. **The shed box discards what the service can't take on, and the breaker box, once it has seen enough failures, stops sending anything to the sick dependency: both turn a long, resource-hogging wait into a quick, cheap answer.** Say which pattern limits concurrent calls and which one reacts to the failure rate.

### What an interviewer will push on

*"How does a circuit breaker work?"* "It counts recent outcomes, including slow calls; when failures pass a threshold it opens and rejects calls immediately for a wait period, then goes half-open to let a few trial calls through, closing if they succeed or reopening if not. That stops pointless waiting and gives the dependency room to recover."

*"What is a bulkhead?"* "A bounded, separate pool, semaphore or deployment per dependency or tenant, so one slow component can use only its share of threads and connections and everything else keeps working."

> **New words**
> - **Bulkhead:** a separate bounded resource per dependency.
> - **Circuit breaker:** a switch that stops calls to a failing dependency.
> - **Closed / open / half-open:** normal / rejecting / testing recovery.
> - **Slow-call threshold:** latency above which a call counts as failed.
> - **Fallback:** the response used when a call is rejected or fails.
> - **Fail closed / open:** deny / allow when a check can't be made.
> - **Cell-based architecture:** independent copies of the stack serving subsets of users.
> - **Rate limiter:** caps requests per unit time.

### Check yourself

**1. Why should a circuit breaker treat slow calls as failures?**
Cascades start with slowness rather than errors, so a breaker watching only exceptions would never trip.

**2. For an entitlement-check outage, should the fallback allow or deny access?**
Deny (fail closed): security and money decisions must not default to permissive.

## 3
### Shed: goodput over throughput

The caption: *"Serve fewer requests well."* The picture's last box: `dependency (recovers)`.

### Throughput versus goodput

**Throughput** is how much work the system accepts; **goodput** is how much *useful, successful, on-time* work it completes. Beyond a saturation point, accepting more makes goodput *fall*:

```
offered load →      500/s   800/s   1,000/s   1,500/s   2,500/s
capacity  ≈ 1,000/s
accepted            500     800     1,000     1,500     2,500
completed in time   500     800     1,000       400        50      ← goodput collapses: queues, timeouts, wasted work
```

Why it collapses: queues lengthen so requests wait past their callers' timeouts; the service finishes them anyway (the answer is thrown away); retries add more; memory and GC pressure rise. A service that tries to serve everything serves nobody.

**Load shedding** deliberately rejects excess requests **early and cheaply**, keeping the rest within capacity so they succeed quickly. Rejecting 30% of requests to serve 70% well is better than serving 100% badly, because the rejected can retry later or see a clear message ("busy, try again"), while the accepted are completed on time.

### How to shed

| Mechanism | How |
|---|---|
| **Concurrency limit** | Reject when in-flight requests exceed N (a semaphore or `Netflix concurrency-limits` adaptive limit) |
| **Bounded queues** | A small queue with `AbortPolicy`: when full, fail immediately instead of waiting 30 s. Unbounded queues are a bug |
| **Rate limiting** | Per client/API key/IP token bucket; return **429** with `Retry-After` |
| **Latency-based (adaptive) limits** | Lower the limit as latency rises (AIMD, Vegas-style) so the service self-tunes |
| **Deadline checks** | Drop requests whose deadline has already passed in the queue: don't do work nobody wants |
| **Priority-based shedding** | Drop low-value traffic first: batch jobs, prefetches, anonymous crawlers; keep checkout and payments |
| **Load-balancer/gateway** | Envoy/NGINX connection and request limits, outlier ejection |
| **Admission control by cost** | Reject expensive queries first (large exports) |

```java
// A simple server-side concurrency limit that sheds with 503
class ShedFilter implements Filter {
    private final Semaphore inFlight = new Semaphore(150);
    public void doFilter(ServletRequest req, ServletResponse res, FilterChain chain) throws IOException, ServletException {
        if (!inFlight.tryAcquire()) { ((HttpServletResponse) res).setStatus(503); ((HttpServletResponse) res).setHeader("Retry-After", "1"); return; }
        try { chain.doFilter(req, res); } finally { inFlight.release(); }
    }
}
```

Pick the limit from measurement: the in-flight count at which latency starts to rise sharply (by Little's Law, throughput × healthy latency, plus a margin). Tomcat's `server.tomcat.threads.max`/`accept-count`/`max-connections` are blunt versions; prefer an explicit limit plus a short accept queue.

### Be kind to the client

- Return **429** (you're being limited) or **503** (we're overloaded) with **`Retry-After`**
- Clients must **honour** it and use backoff and budgets (the previous lesson) so shedding doesn't turn into a storm
- Shed *at the edge* (gateway) before expensive work, and as early as possible in the request (cheaply, before deserialising the body or taking a DB connection)
- Return a **small response**: don't build a big error page under overload
- Keep the **health endpoint** separate and cheap, and decide whether readiness should fail under shedding (usually *no*: pulling instances makes the rest worse; shed instead)

### Backpressure

Shedding is one answer to a general idea: **backpressure**, where a slow consumer tells the producer to slow down. Forms: bounded queues that block or reject, TCP windows, reactive streams `request(n)`, Kafka consumer pause, HTTP 429. Systems with no backpressure buffer without limit and fail by running out of memory. Make every queue **bounded**, decide what happens when it's full (block, drop oldest, drop newest, reject), and measure its depth.

### Graceful degradation ladder

Prepare a ladder of reductions, flipped by flags or automatically on saturation:

```
level 0: normal
level 1: serve recommendations from cache only; skip personalisation
level 2: disable expensive search facets; reduce page size
level 3: reject anonymous browsing; keep logged-in checkout
level 4: static "we're busy" page for new sessions; protect payments and order status
```

Rehearse it in **game days** so the first time you pull the lever isn't during an incident.

### Recovery: the careful part

When the dependency recovers (the picture's last box), traffic must return **gradually**:

1. The breaker half-opens and admits a few trial calls, then more
2. Load balancers use **slow start** for returning instances
3. Caches may be cold: expect a surge on the database (stampede protection, next lesson)
4. Queued work and retries can arrive as a **spike**: drain at a controlled rate
5. Watch the **second wave**: services often fall over again when load snaps back at once

### What to measure and alert on

- In-flight requests, queue depth, rejection count and rate (shed and 429/503), breaker state transitions, bulkhead rejections, fallback usage
- **Alert on symptoms users feel** (error ratio, latency SLO burn) and have dashboards for the causes (saturation signals)
- Alert if shedding persists: it means capacity is insufficient (scale up) or a leak/bug exists

### Capacity and autoscaling

Shedding buys time; capacity solves the problem. Autoscaling lags by minutes (pod start-up, JIT warm-up), so shedding bridges the gap; keep headroom (N+1 or N+2 instances) so losing one doesn't overload the rest, and load-test to find the breaking point *before* production does.

### The whole answer, in one minute

> "Cascading failures start with a slow dependency, not a dead one: waiting calls pile up and exhaust shared threads and connections until unrelated work starves, and retries and unbounded queues make it worse. I contain it by classifying dependencies into critical, degradable and optional, then giving each its own bounded bulkhead, a timeout, and a circuit breaker that counts slow calls as failures, opens to reject instantly, half-opens to test recovery, and serves a cheap fallback, failing closed for security and money. Under overload I shed load early and cheaply: bounded queues, concurrency limits, rate limits and priority-based rejection with 429 or 503 and `Retry-After`, because goodput collapses beyond saturation and serving fewer requests well beats serving all of them badly. Recovery is gradual with slow start and stampede protection, and I rehearse a degradation ladder and alert on saturation and symptoms."

### Reading the diagram

Four boxes: `traffic (surge)`, `shed (excess)`, `breaker (open)` and `dependency (recovers)`. **The first three form the defence while the problem lasts; the last box is the end of the story, where the breaker half-opens and traffic returns slowly instead of all at once.** Say what the goodput looks like at 2,500 requests per second for a 1,000 per second service with no shedding.

### What an interviewer will push on

*"What is load shedding and why would you reject requests deliberately?"* "Rejecting the excess early and cheaply, with 429 or 503 and `Retry-After`, keeps in-flight work within capacity so accepted requests finish on time; beyond saturation, accepting everything makes queues, timeouts and wasted work collapse the goodput."

*"Throughput versus goodput?"* "Throughput counts what's accepted; goodput counts what completes successfully within the caller's deadline. Past saturation throughput can rise while goodput falls to near zero."

> **New words**
> - **Goodput:** useful work completed on time.
> - **Load shedding:** deliberately rejecting excess load.
> - **Backpressure:** a slow consumer signalling producers to slow down.
> - **Concurrency limit:** a cap on in-flight requests.
> - **Admission control:** deciding which requests to accept.
> - **Adaptive limit:** a limit that adjusts with observed latency.
> - **Degradation ladder:** prepared steps of reduced functionality.
> - **Slow start:** gradually increasing traffic to a recovering instance.

### Check yourself

**1. Why is an unbounded queue a reliability bug?**
It converts overload into ever-growing delay and memory use, so requests time out and the service eventually fails.

**2. What headers/status should a shed response carry?**
429 or 503 with `Retry-After`, so clients back off.
