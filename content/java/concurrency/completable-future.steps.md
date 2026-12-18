## 1
### Fan out: start together

Imagine you're building a **travel booking page** that must show your profile, your upcoming trips and recommended hotels. Each comes from a different service taking about 200 ms. Doing them one after another is like a person visiting three counters in a government office in turn: 600 ms of waiting, though the three clerks could easily have worked at the same time. **Fan-out** means asking all three at once and collecting the answers.

The caption: *"Independent calls run at the same time."* The picture shows one box: `request (one)`.

### The sequential version

```java
Profile p = profileClient.get(userId);          // 200 ms
List<Trip> t = tripClient.upcoming(userId);     // 200 ms
List<Hotel> h = hotelClient.suggest(userId);    // 200 ms
return new Page(p, t, h);                       // ≈ 600 ms
```

The three calls don't depend on each other, so the total is the **sum** of their times for no good reason.

### `Future` isn't enough

`Future<T>` (Java 5) lets you submit work and `get()` the result later, but:

- `get()` **blocks** the calling thread
- You can't say "when this finishes, then do that" without blocking
- You can't combine two futures, handle errors declaratively, or set a timeout elegantly
- Chaining forces nested blocking: a thread sits idle for each step

**`CompletableFuture<T>`** (Java 8) is a `Future` that you can **compose**: attach what to do when the result arrives, without waiting.

### Starting async work

```java
ExecutorService io = Executors.newFixedThreadPool(32);         // YOUR pool, sized for I/O (executors lesson)

CompletableFuture<Profile>    profile = CompletableFuture.supplyAsync(() -> profileClient.get(userId), io);
CompletableFuture<List<Trip>> trips   = CompletableFuture.supplyAsync(() -> tripClient.upcoming(userId), io);
CompletableFuture<List<Hotel>> hotels = CompletableFuture.supplyAsync(() -> hotelClient.suggest(userId), io);
// all three are now running at once; nothing has blocked yet
```

- `supplyAsync(Supplier, executor)`: run and produce a value
- `runAsync(Runnable, executor)`: run, no value
- **Always pass your own executor.** Without one, tasks go to the shared `ForkJoinPool.commonPool()` (the parallel-streams trap): a blocking call there starves unrelated work.
- Other creators: `completedFuture(value)` (already done, great in tests), `failedFuture(ex)`

### Why latency becomes the slowest, not the sum

With all three started together:

```
t=0      start profile, trips, hotels
t=180    profile done
t=200    trips done
t=240    hotels done        ← the slowest
t=240    page ready          (vs 180 + 200 + 240 = 620 ms sequentially)
```

Total ≈ **max(180, 200, 240) = 240 ms**: a 2.6× improvement for three lines of code. With 10 independent calls of 100 ms each, sequential is 1 second; fan-out is ~100 ms (plus overhead).

This reasoning also tells you the **limit**: you can't beat the slowest call, and a chain of dependent calls (A's output feeds B) stays sequential. Dependent stages are the *critical path*.

### Dependent steps: `thenApply`, `thenCompose`

```java
CompletableFuture<Order> order = CompletableFuture
        .supplyAsync(() -> orderClient.fetch(orderId), io)               // step 1: fetch the order
        .thenApply(o -> o.withTotals())                                   // step 2: transform the result (synchronous function)
        .thenCompose(o -> CompletableFuture.supplyAsync(                  // step 3: another ASYNC call that needs step 1's result
                () -> customerClient.attach(o), io));
```

| Method | Function returns | Use |
|---|---|---|
| `thenApply(f)` | a plain value `U` | transform (like `map`) |
| `thenCompose(f)` | a `CompletableFuture<U>` | chain another async call (like `flatMap`): avoids `CompletableFuture<CompletableFuture<U>>` |
| `thenAccept(c)` | nothing | consume the result |
| `thenRun(r)` | nothing | do something after, ignoring the result |

`thenApplyAsync` variants run the function on an executor instead of the completing thread. Unless the function is heavy, the plain version avoids a needless thread hop; but if it's slow, don't run it on a thread that must stay responsive.

No thread sits idle between steps: the pipeline is a chain of callbacks, run by whichever thread completes the previous stage. That's the point: **a thread isn't parked per step**.

### Starting everything: fan-out over a collection

```java
List<CompletableFuture<Price>> futures = skus.stream()
        .map(sku -> CompletableFuture.supplyAsync(() -> priceClient.price(sku), io))
        .toList();                                          // toList() forces all to START before we begin waiting
CompletableFuture<Void> all = CompletableFuture.allOf(futures.toArray(new CompletableFuture[0]));
List<Price> prices = all.thenApply(v -> futures.stream().map(CompletableFuture::join).toList()).join();
```

Careful: a lazy stream `skus.stream().map(supplyAsync...).map(CompletableFuture::join)` without collecting in between would start, wait, start, wait: **sequential again**. Collect the futures first, then join.

### Bound the fan-out

Starting 10,000 calls at once overwhelms the downstream service (and your pool queue). Limit concurrency with a bounded executor, a `Semaphore` (acquire before calling, release in `whenComplete`), or process in batches of, say, 50. Fan-out multiplies load: a page making 8 parallel calls per request, at 1,000 requests/s, puts 8,000 calls/s on your dependencies.

### Reading the diagram

One box: `request (one)`. **A single incoming request is about to become several concurrent calls: this box is the fork, and the next boxes are the branches that run side by side.** Say what the total latency is for three calls of 120, 90 and 150 ms made in parallel versus in sequence.

### What an interviewer will push on

*"How do you call three independent services without waiting for each in turn?"* "Start each with `CompletableFuture.supplyAsync` on a dedicated executor so they run concurrently, then combine them; the latency is the slowest call rather than the sum."

*"`thenApply` versus `thenCompose`?"* "`thenApply` maps a result to a plain value; `thenCompose` takes a function that itself returns a `CompletableFuture`, flattening it, which is how you chain a dependent async call, like flatMap."

> **New words**
> - **`CompletableFuture`:** a composable future that can run callbacks.
> - **Fan-out:** starting several tasks at once.
> - **`supplyAsync` / `runAsync`:** start an async task with / without a result.
> - **`thenApply` / `thenCompose`:** transform / chain an async step.
> - **Critical path:** the longest chain of dependent steps.
> - **Callback:** code run when a result arrives.
> - **Common pool:** the shared `ForkJoinPool` default executor.

### Check yourself

**1. Why pass your own executor to `supplyAsync`?**
Otherwise tasks run in the shared common pool, where blocking calls can starve unrelated work.

**2. What does fan-out not improve?**
Dependent steps and the slowest single call, which set the minimum latency.

## 2
### Combine: join results

Collecting the answers. The caption: *"Latency becomes the slowest call, not the sum."* The picture adds `profile (async)` and `orders (async)`: `request → profile`, `request → orders`.

### Combining two or more results

```java
CompletableFuture<Profile> profile = supplyAsync(() -> profileClient.get(userId), io);
CompletableFuture<List<Order>> orders = supplyAsync(() -> orderClient.recent(userId), io);

CompletableFuture<Dashboard> dashboard = profile.thenCombine(orders, Dashboard::new);   // when BOTH are done, combine
Dashboard d = dashboard.get(1, TimeUnit.SECONDS);
```

| Method | Meaning |
|---|---|
| `a.thenCombine(b, fn)` | Wait for **both** a and b, then compute from both |
| `a.thenAcceptBoth(b, consumer)` | Both, then consume |
| `a.runAfterBoth(b, runnable)` | Both, then run |
| `a.applyToEither(b, fn)` | **Whichever finishes first** (a hedged request or the faster replica) |
| `CompletableFuture.allOf(a, b, c...)` | Done when **all** are done (returns `Void`) |
| `CompletableFuture.anyOf(a, b, c...)` | Done when **any** finishes (returns the first result as `Object`) |

For three or more results, use `allOf` and then read each future (they're all complete, so `join()` returns immediately without blocking):

```java
CompletableFuture<Void> all = CompletableFuture.allOf(profile, trips, hotels);
CompletableFuture<Page> page = all.thenApply(v -> new Page(profile.join(), trips.join(), hotels.join()));
```

### `get` versus `join`

| | `get()` | `join()` |
|---|---|---|
| Checked exceptions | `InterruptedException`, `ExecutionException` | None: wraps failure in `CompletionException` (unchecked) |
| Timeout | `get(timeout, unit)` | No overload; use `orTimeout` (below) |
| Typical use | Top-level boundary | Inside lambdas, after `allOf` |

Block **once, at the edge** (the controller or the main thread), not deep inside business code. Inside the pipeline keep composing; each `join()` in the middle ties up a thread again and brings back the cost async was meant to remove.

### Hedged requests: use the fastest

Tail latency is dominated by the unlucky slow call. If two replicas can answer the same query:

```java
CompletableFuture<Quote> a = supplyAsync(() -> replicaA.quote(req), io);
CompletableFuture<Quote> b = CompletableFuture.supplyAsync(() -> replicaB.quote(req),
        CompletableFuture.delayedExecutor(30, TimeUnit.MILLISECONDS, io));     // send the second only after 30 ms of silence
Quote first = a.applyToEither(b, Function.identity()).get(500, TimeUnit.MILLISECONDS);
```

Google's "tail at scale" paper reports hedging after the 95th-percentile latency cuts p99 dramatically for ~5% extra load. Only hedge **idempotent** reads, and cancel the loser if you can (cancellation of a `CompletableFuture` doesn't interrupt the running task, so the work continues unless it checks).

### Timeouts

An async call without a timeout is a thread leak waiting to happen:

```java
CompletableFuture<Profile> p = supplyAsync(() -> profileClient.get(userId), io)
        .orTimeout(300, TimeUnit.MILLISECONDS);                          // fail with TimeoutException after 300 ms (Java 9+)
CompletableFuture<Profile> q = supplyAsync(() -> profileClient.get(userId), io)
        .completeOnTimeout(Profile.ANONYMOUS, 300, TimeUnit.MILLISECONDS);   // or complete with a fallback value
```

Know what it does and doesn't do: the future *completes exceptionally*, but the underlying task **keeps running** in the pool until it ends. Set a **client-level timeout** (HTTP client connect/read timeouts, JDBC query timeout) so the work itself is bounded, and treat `orTimeout` as the caller's deadline.

Budget deadlines across the chain: a request with a 1-second SLA that fans out should give each branch less than 1 s (say 600 ms) so there's time left to combine and respond.

### Where code runs: threads and executors

`CompletableFuture` callbacks run on **whichever thread completes the previous stage** (or the caller, if already complete), unless you use the `...Async(fn, executor)` variants. Consequences:

- A slow `thenApply` function may run on the **I/O thread** that delivered the response, blocking it. Use `thenApplyAsync(fn, cpuPool)` for heavy work
- **Thread-locals don't propagate** (security context, MDC logging ids, transaction): capture and restore explicitly, or use a wrapper executor / context-propagation library (Micrometer `ContextSnapshot`, Spring's `DelegatingSecurityContextExecutor`)
- Never run a blocking call in a callback on a thread you don't own
- Don't `join()` inside a pool task waiting for another task in the **same** pool (thread-pool deadlock from the locks lesson)

### Testing async code

```java
@Test void combinesProfileAndOrders() {
    var service = new DashboardService(
        id -> completedFuture(new Profile("Asha")),                       // fakes returning completed futures: no threads, deterministic
        id -> completedFuture(List.of(new Order("A1"))));
    Dashboard d = service.load("u1").join();
    assertEquals("Asha", d.profile().name());
}
```

Design the service to take interfaces returning `CompletableFuture`, so tests use `completedFuture` and `failedFuture` and need no sleeps. For timing-sensitive behaviour, inject the executor (a same-thread executor in tests).

### A common anti-pattern

```java
// ✗ "async" that is secretly sequential and blocking
public Page load(String id) {
    var p = CompletableFuture.supplyAsync(() -> profile(id)).join();       // waits here
    var t = CompletableFuture.supplyAsync(() -> trips(id)).join();         // then here
    return new Page(p, t);
}
// ✓ start both, then combine
var p = supplyAsync(() -> profile(id), io);
var t = supplyAsync(() -> trips(id), io);
return p.thenCombine(t, Page::new).join();
```

### Reading the diagram

Three boxes: `request (one)`, `profile (async)` and `orders (async)`. **The two async boxes run side by side from the same request; the next box (combine) can only proceed when both have answered, so the elapsed time is whichever is slower.** Say what `allOf` returns and how you read each individual result afterwards.

### What an interviewer will push on

*"How do you combine several async results?"* "`thenCombine` for two, or `allOf` followed by reading each already-completed future with `join` for more; `anyOf` or `applyToEither` for the first to finish, which supports hedged requests. I block only once, at the boundary, with a timeout."

*"What does `orTimeout` actually do?"* "It completes the future exceptionally with a `TimeoutException` after the delay, but doesn't stop the underlying work. So I also set client-level timeouts so the work itself is bounded."

> **New words**
> - **`thenCombine`:** combines two futures' results.
> - **`allOf` / `anyOf`:** complete when all / any complete.
> - **`join`:** wait for the result, unchecked.
> - **`orTimeout` / `completeOnTimeout`:** deadline handling.
> - **Hedged request:** a duplicate request sent after a delay to cut tail latency.
> - **Tail latency:** the slowest few percent of requests.
> - **Context propagation:** carrying thread-local data across threads.
> - **`delayedExecutor`:** an executor that waits before running.

### Check yourself

**1. How do you read three results after `allOf(a, b, c)` completes?**
Call `join()` on each; they're already complete, so it returns immediately.

**2. Why shouldn't you `join()` in the middle of a pipeline?**
It parks a thread per step, bringing back the blocking cost async avoids.

## 3
### Partial: degrade, do not fail

The most valuable habit. The caption: *"A fallback keeps the page useful when one part is slow."* The picture's last box: `combine (page)`.

### The all-or-nothing trap

Consider the combined page of profile, trips and recommendations. The recommendation service has a bad afternoon: its p99 climbs to 8 seconds. With `allOf` and an exception propagating, **every page load waits for it or fails**, though recommendations are a nice-to-have. A non-essential component just took down your main product. With ten dependencies each 99.9% available and all required, the page is only ~99% available: `0.999¹⁰ ≈ 0.990`. That's 7 hours a month of failures from components that individually look reliable.

### Classify each dependency

| Dependency | If it fails or is slow | Policy |
|---|---|---|
| **Essential** (the user's own order, authentication) | The page is meaningless | Fail the request (clear error) |
| **Important but substitutable** (profile photo, loyalty points) | A default or cached value works | Fallback to default/stale cache |
| **Optional** (recommendations, ads, social proof) | Page is fine without it | Omit it, log, move on |

Decide this *per dependency, in the design*, with product input, not at 3 a.m.

### Fallbacks with `CompletableFuture`

```java
CompletableFuture<List<Hotel>> hotels = supplyAsync(() -> hotelClient.suggest(userId), io)
        .orTimeout(200, TimeUnit.MILLISECONDS)                       // don't wait longer than the page can afford
        .exceptionally(ex -> {                                        // timeout, 5xx, anything
            metrics.counter("page.degraded", "part", "hotels").increment();
            log.warn("hotel suggestions unavailable: {}", ex.toString());
            return List.of();                                         // omit the section
        });

CompletableFuture<Profile> profile = supplyAsync(() -> profileClient.get(userId), io)
        .orTimeout(400, TimeUnit.MILLISECONDS)
        .exceptionally(ex -> profileCache.getStale(userId).orElse(Profile.ANONYMOUS));     // cached or default

CompletableFuture<List<Trip>> trips = supplyAsync(() -> tripClient.upcoming(userId), io)
        .orTimeout(600, TimeUnit.MILLISECONDS);                        // essential: no fallback; failure propagates

Page page = CompletableFuture.allOf(profile, trips, hotels)
        .thenApply(v -> new Page(profile.join(), trips.join(), hotels.join()))
        .get(1, TimeUnit.SECONDS);
```

Error-handling methods:

| Method | Use |
|---|---|
| `exceptionally(fn)` | Recover from an exception with a value |
| `handle((value, ex) -> ...)` | Inspect both outcomes, produce a result either way |
| `whenComplete((value, ex) -> ...)` | Side effect (logging, metrics, release a semaphore) without changing the outcome |
| `exceptionallyCompose(fn)` | Recover by starting another async call, e.g. a secondary service (Java 12+) |

Important details about exceptions: a failure in a stage is wrapped in `CompletionException` when it flows into later stages; `exceptionally` receives the **wrapper**, so unwrap with `ex.getCause()` when matching types. And if you never attach a handler or call `join/get`, **a failed future's exception disappears silently**: always terminate chains with handling or logging.

### Degrade visibly

Partial results are a feature only if the system and the user both know:

- **Mark it:** include `"degraded": ["recommendations"]` in an API response so the UI can show "recommendations unavailable"
- **Count it:** a `page.degraded` metric by part, with alerts when the rate climbs: a silent fallback can hide a dead service for weeks
- **Cache stale-on-error:** keep the last good value for a few minutes ("stale-while-revalidate / stale-if-error")
- **Don't cache the failure** as if it were a real value (an empty hotel list cached for an hour)
- **Cap the retries:** a fallback that retries three times with 200-ms timeouts blows the page budget; budget the *whole* chain

### Related patterns

| Pattern | What it protects |
|---|---|
| **Timeout** | Caller's thread and latency budget |
| **Retry with backoff + jitter** | Transient failures; only for idempotent calls, and with a cap |
| **Circuit breaker** (Resilience4j) | After N failures, stop calling a sick service for a cool-off period and fail fast, giving it room to recover |
| **Bulkhead** | Separate pools/semaphores per dependency so one slow service can't consume all threads |
| **Rate limiter** | Protect a dependency from your own load |
| **Fallback** | Give a degraded but useful answer |
| **Hedging** | Cut the tail on idempotent reads |
| **Load shedding** | Reject early when saturated |

The production-grade combination is typically Resilience4j or a service mesh providing timeout + retry + circuit breaker + bulkhead around each client, with `CompletableFuture` (or virtual threads) composing the calls.

### Budgeting time

Give the whole request a deadline and divide it:

```
page SLA 800 ms
 ├─ trips      (essential)    ≤ 500 ms
 ├─ profile    (substitutable)≤ 300 ms → stale cache
 ├─ hotels     (optional)     ≤ 200 ms → omit
 └─ assembly + serialisation  ~ 50 ms
```

Branches run concurrently, so the page's worst-case latency is the longest branch timeout (+ assembly), here ≈ 550 ms, comfortably inside 800 ms even if two of three services misbehave.

### Alternatives to callbacks: structured concurrency and virtual threads

`CompletableFuture` chains are powerful but can read like plumbing: errors flow through wrappers, stack traces point into the framework, and cancellation doesn't propagate. With **virtual threads** (next lesson) and Java 21's **structured concurrency** (`StructuredTaskScope`, a preview API), you can write the same fan-out in plain blocking style and get proper cancellation and error propagation:

```java
try (var scope = new StructuredTaskScope.ShutdownOnFailure()) {
    var profile = scope.fork(() -> profileClient.get(userId));
    var trips   = scope.fork(() -> tripClient.upcoming(userId));
    scope.joinUntil(Instant.now().plusMillis(800));
    scope.throwIfFailed();
    return new Page(profile.get(), trips.get());
}
```

Use whichever your codebase and Java version support; the *design* (fan out, deadline, classify dependencies, degrade) is identical.

### The whole answer, in one minute

> "To cut latency I fan out independent calls with `CompletableFuture.supplyAsync` on a dedicated, bounded executor, so total time is the slowest call instead of the sum, chain dependent steps with `thenCompose`, combine with `thenCombine` or `allOf`, and block once at the boundary with a timeout. Every branch gets a deadline from a latency budget with `orTimeout`, plus client-level timeouts because the underlying work isn't cancelled. I classify each dependency as essential, substitutable or optional and give the non-essential ones fallbacks with `exceptionally` or `handle`: stale cache, a default, or omission, so a slow recommendation service can't take the whole page down. Degradation is marked in the response and counted in metrics, never silent, and I combine it with retries with jitter, circuit breakers and bulkheads. Caveats: use your own executor, mind context propagation, and never join in the middle of a pipeline."

### Reading the diagram

Four boxes: `request (one)`, `profile (async)`, `orders (async)` and `combine (page)`. **If either async box fails or runs late, the combine box can still produce a page, just with that part replaced by a fallback: the picture shows where the decision happens.** Say which dependency in the example you would let fail the whole page and which you would omit.

### What an interviewer will push on

*"How do you stop one slow dependency from breaking a page?"* "Classify dependencies, give each a timeout from a latency budget, and use fallbacks, such as stale cache, defaults or omission, for the non-essential ones, with a circuit breaker and bulkhead around the client. I report degradation in the response and in metrics so it's not silent."

*"How do exceptions behave in CompletableFuture chains?"* "A failing stage completes exceptionally and the failure propagates to dependent stages wrapped in `CompletionException`; `exceptionally`, `handle` and `whenComplete` intercept it. An unhandled failure in a future nobody joins is silently lost, so I always end chains with handling or logging."

> **New words**
> - **Graceful degradation:** reduced but useful function when parts fail.
> - **Fallback:** a substitute result.
> - **`exceptionally` / `handle` / `whenComplete`:** error-handling stages.
> - **`CompletionException`:** wrapper for failures inside a pipeline.
> - **Circuit breaker:** fails fast after repeated failures.
> - **Stale-if-error:** serving old cached data when the source fails.
> - **Latency budget:** dividing a request deadline among steps.
> - **Structured concurrency:** treating related tasks as one unit.

### Check yourself

**1. If ten required dependencies are each 99.9% available, roughly what is the page's availability?**
About 99.0% (0.999¹⁰).

**2. Why count fallbacks in a metric?**
A silent fallback can hide a dead dependency for weeks.
