---
title: Mumbai's trains in the monsoon
level: advanced
minutes: 11
summary: "When a line's flooded, no train is sent in. Announcements say so, buses take over, the other lines go on running. That's how a service should deal with failures too: switch off, isolate, offer something in its place."
outcomes:
  - Explain a circuit breaker and its states
  - Isolate failures from one another
  - Plan sensible fallbacks
  - Try out failures deliberately
key_points:
  - After many errors, stop asking for a while. This protects both sides.
  - Limited places per dependency, so that one doesn't pull down all.
  - The replacement must be honest. Never an invented price.
  - A replacement that nobody's ever tested is the next incident.
references:
  - {kind: article, title: "CircuitBreaker", url: "https://martinfowler.com/bliki/CircuitBreaker.html", source: Martin Fowler, minutes: 10, why: "The explanation that made the pattern well known."}
  - {kind: docs, title: "Resilience4j: CircuitBreaker", url: "https://resilience4j.readme.io/docs/circuitbreaker", source: Resilience4j, minutes: 12, why: "All the states and dials of the most widespread Java library for this."}
  - {kind: article, title: "Principles of Chaos Engineering", url: "https://principlesofchaos.org/", source: principlesofchaos.org, minutes: 5, why: "Cause failures deliberately, but in an orderly fashion. One page."}
interview:
  - q: How does a circuit breaker work?
    level: intermediate
    a: "It counts successes and failures over a window. If the error rate goes over a limit, for example 50 percent out of at least 20 calls, it opens, and all further calls fail at once without going over the network. After a waiting time it lets a few through on trial. If they work, it closes, otherwise it opens again. The benefit is on both sides, I don't hold any threads, and the other service gets peace to recover."
  - q: When's a fallback a bad idea?
    level: advanced
    a: "When it hides something wrong. An old price, 'permission granted' because the permission service is down, or an empty list that looks like 'no orders'. And if the fallback puts load on something that isn't designed for it: if the cache drops out and everybody goes to the database, the fallback is the actual outage. I'd rather have a clear error then."
---
July in Mumbai, the Harbour Line is under water. What does a good railway do?

- It **sends no more trains** into the flooded section. They'd only get stuck.
- Every now and then a **test train** goes, to see whether the line's clear.
- The **other lines** run normally, because they have their own tracks.
- For passengers there are **buses**. Slower, but they get there.
- And the announcement tells the truth.

Each of these sentences has a name in software.

## Send no more trains: the circuit breaker

:::slides
title: Three states
nodes:
  a: service 0,1.4 Your service
  b: lock 5,1.4 Breaker
  c: service 10,1.4 Recommendations
frames:
  - title: "Closed: everything passes through"
    text: "The breaker counts along: how many of the last 50 went wrong?"
    links: ["a ~> b", "b ~> c"]
    hot: [c]
  - title: "Open: over 50% errors"
    text: "Calls fail **at once**, within a microsecond and not after a 2 s timeout. The other side gets some rest."
    links: ["a ~> b: at once \"no\"", "b ..> c"]
    hot: [b]
  - title: "Half open: the test train"
    text: "After 30 s, 5 calls may pass. If they work: closed. If not: another 30 s."
    links: ["a ~> b", "b ~> c: only 5"]
    hot: [b]
:::

The core fits on one page. (In real life, take Resilience4j.)

```java
class Breaker {
    private final int limit; private final long openMs; private final java.util.function.LongSupplier clock;
    private int failures; private long openUntil;
    Breaker(int limit, long openMs, java.util.function.LongSupplier clock) { this.limit = limit; this.openMs = openMs; this.clock = clock; }
    synchronized boolean allows() { return clock.getAsLong() >= openUntil; }
    synchronized void ok() { failures = 0; }
    synchronized void failed() { if (++failures >= limit) openUntil = clock.getAsLong() + openMs; }
    <T> T call(java.util.function.Supplier<T> work, T instead) {
        if (!allows()) return instead;
        try { T r = work.get(); ok(); return r; }
        catch (RuntimeException e) { failed(); return instead; }
    }
}
long[] now = {0}; int[] asked = {0};
var b = new Breaker(3, 1000, () -> now[0]);
for (int i = 0; i < 10; i++) b.call(() -> { asked[0]++; throw new RuntimeException("down"); }, "bestsellers");
asked[0]                                    // 3, not 10
now[0] = 1500; b.call(() -> "yours", "bestsellers")     // "yours"
```

Notice the clock as a parameter: this way the test doesn't have to wait a second.

:::quiz
questions:
  - q: "How does an open breaker help **you** and not just the other service?"
    options: ["Your threads no longer hang in the timeout for 2 s each. The page is quickly there, without recommendations", "Not at all", "It saves electricity", "It repairs the error"]
    answer: 1
    why: "Failing fast is a feature. A slow failure takes others down with it, a fast one doesn't."
  - q: "A 404 or a 400 comes back. Does that count as an error for the breaker?"
    options: ["Yes, everything over 399", "No: the service answered and is healthy. Count timeouts, 5xx, broken connections", "Only 404", "Only 400"]
    answer: 2
    why: "Otherwise one customer with a wrong input switches off the service for everybody."
:::

## Tracks of their own: bulkheads

:::diagram
title: Each dependency gets a limited number of places
nodes:
  s: service 0,2 Shop
  q1: lock 4.6,0 20 places
  q2: lock 4.6,2 5 places
  q3: lock 4.6,4 10 places
  p: service 9.4,0 Payment
  r: service 9.4,2 Recommendations | hangs
  l: service 9.4,4 Warehouse
links: ["s -> q1", "s -> q2", "s -> q3", "q1 -> p", "q2 ..> r", "q3 -> l"]
hot: [q2]
caption: "Recommendations hangs: at most 5 are stuck, number 6 gets \"no\" at once. Payment doesn't notice."
:::

In code it's a `Semaphore` with `tryAcquire`, or since Spring 7 `@ConcurrencyLimit`. With virtual threads this is even more important than before, since the thread pool is no longer there as an unwitting limit.

## Buses: the replacement

:::sort
prompt: What do you offer in its place?
buckets: [Something simpler, Something older, An honest error]
items:
  - {text: "Personal recommendations are down", into: Something simpler, why: "Bestsellers. Nobody notices."}
  - {text: "Exchange rate service is down, for displaying", into: Something older, why: "The rate from an hour ago, with \"as of 14:00\"."}
  - {text: "Payment is down", into: An honest error, why: "\"Payment isn't possible at the moment. Your basket is saved.\""}
  - {text: "Permission check is down", into: An honest error, why: "Never \"then simply allow it\"."}
  - {text: "Star ratings are down", into: Something simpler, why: "Leave out the box."}
:::

:::note
kind: warning
title: The replacement that brings everything down
text: "\"If the cache is gone, we ask the database directly.\" The cache was intercepting 95%. So now the database gets **twenty times** the load, and falls over. Test it, or limit the way there."
:::

## All together, in the right order

:::order
prompt: "From the outside to the inside: what encloses what?"
items:
  - "Replacement (catches everything that fails inside)"
  - "Repetition"
  - "Circuit breaker (counts every single attempt)"
  - "Limited places"
  - "Time limit"
  - "The actual call"
why: "If the breaker's open, repeating makes no sense: exclude that exception from retries. And the time limit applies per attempt."
:::

But don't build all six around everything. A time limit always. The rest where a failure really hurts.

## Try it before it happens

:::compare
title: How do you know that it works?
tabs:
  - label: In the test
    text: |
      A test server (WireMock) that answers after 5 s, returns 500, or breaks off in the middle. Does the page come anyway?
  - label: In the test environment
    text: |
      Toxiproxy in between: slow network, lost packets. Or simply switch off a dependency under load.
  - label: In production
    text: |
      *Game day*: in the morning, announced, with an emergency stop. "We're switching off recommendations for ten minutes for 1% of the users." What do we expect? What happens?
:::

:::video
youtube_id: b6R4dElDtRc
title: "Spring Boot | Resilience4J | Circuit Breaker Microservices Example | JavaTechie"
channel: Java Techie
minutes: 25
why: "The library in use, with states that you can watch."
:::

:::think
prompt: |
  The home page asks eight services. Each is available 99.9% of the time. If all eight are needed: how often's the page down? Which of the eight would you make expendable, and what does that bring?
answer: |
  0.999⁸ = 0.99203. So down **0.8%** of the time: about 5.7 hours a month (0.8% of 720 hours). And yet each single service would only be down for 43 minutes.

  Dependencies multiply. A page can't be better than the product of everything it **needs**.

  Go through them: login, products, price, stock, recommendations, ratings, "recently viewed", advertising.

  - Without login: show the page for guests. Expendable (for looking).
  - Products and price: necessary. Without them there's no page.
  - Stock: "Availability is checked in the basket". Expendable.
  - Recommendations, ratings, recently viewed, advertising: leave out.

  What's left is two: 0.999² = 0.998. Down 0.2%, that's 1.4 hours. **Four times better**, without one of the services getting more reliable.

  And for products and price, a cache with "old but usable" for a few minutes, and most short outages disappear altogether.

  That's the actual work with resilience: not installing a library but asking for each dependency: *what does the page look like without it?* That's a conversation with the product manager. The breaker is afterwards five lines of configuration.
:::
