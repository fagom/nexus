## Going deeper

Count the right failures: timeouts and server errors should open a breaker, a 404 should not. Base the decision on a rate over a sliding window with a minimum volume, per dependency and ideally per operation. In half-open let only a few probes through. Each instance holds its own breaker state, so behaviour differs across a fleet.

## Harder questions, answered

**Breaker, retry or timeout first?** The timeout bounds one attempt, retries wrap it and the breaker observes the outcome and stops both when the dependency is clearly down.

**What fallback for payments?** Usually none that pretends success: accept and queue if the business allows, otherwise fail clearly.

## A worked example

```java
CircuitBreaker breaker = CircuitBreaker.of("recommend", CircuitBreakerConfig.custom()
        .failureRateThreshold(50)
        .slidingWindowSize(20)
        .waitDurationInOpenState(Duration.ofSeconds(10))
        .build());
Bulkhead bulkhead = Bulkhead.of("recommend", BulkheadConfig.custom()
        .maxConcurrentCalls(20).build());

Supplier<List<Item>> call = () -> client.recommend(userId);
call = Bulkhead.decorateSupplier(bulkhead, CircuitBreaker.decorateSupplier(breaker, call));
```

If the call throws, or either guard rejects it, return the best sellers list. With a 500 ms timeout and 20 permits, this dependency can never hold more than 20 request threads, and once the breaker opens it holds almost none.

## Common mistakes

- A breaker without a timeout: slow calls never count as failures.
- One breaker shared by unrelated endpoints.
- A fallback that calls something equally fragile.
- Counting 404 or validation errors as failures.
- Thresholds that have never been tested by breaking the dependency on purpose.

## What interviewers probe

Describe the breaker's three states, closed, open and half open, and why half open sends only a few probes. Explain why shedding load raises useful throughput. Then ask and answer what the user sees: degradation is a product decision, so agree which features may be switched off. A strong candidate adds that these patterns need metrics and drills, since untested failure handling is often wrong in exactly the situation it exists for.

## Check yourself

**Why is an unbounded queue dangerous under overload?** Requests wait longer than clients do, so the server spends its effort on answers nobody is waiting for. Bound the queue and drop what has expired.

**Rate limiting against load shedding?** Rate limiting caps each client by a policy. Shedding protects the server based on its current state, whoever is calling.

## Practice

Point a client at a stub that you can make slow or broken. Watch a service with no limits fail entirely, then add a timeout, a bulkhead and a breaker one at a time and record what changes after each. Seeing the order in which they help is more persuasive than describing them.

Then check recovery: when the stub becomes healthy again, how long until the breaker closes and normal traffic flows? Decide what users see meanwhile, and make sure the fallback itself is tested, since it runs only when things are already going wrong. Put the breaker's state on a dashboard so an open circuit is noticed.

## In one minute

Assume every dependency will become slow. Put a timeout on each call, cap concurrency per dependency, stop calling one that keeps failing, fall back to something simpler and reject excess load early and cheaply. Then break things on purpose to check that all of this behaves as you described. Untested protection is only a hope.

## One more question

**Who decides what may be dropped?** The product owner together with engineering, in advance, not the on-call person during an outage.
