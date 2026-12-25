---
title: The travel booking page
level: advanced
minutes: 11
summary: "Flight, hotel and weather for one page. One after the other takes 900 ms, all at once 400. CompletableFuture describes what depends on what. Plus: time limits, partial failures, and why you'll often write it more simply today."
outcomes:
  - Start independent calls at the same time
  - Combine results
  - Handle errors and time limits per call
  - Decide between CompletableFuture and virtual threads
key_points:
  - What doesn't depend on each other may run at the same time.
  - thenApply for a value, thenCompose for another future.
  - Always your own executor, not the common pool.
  - Each call gets a time limit and a plan B.
  - First start all, then wait.
references:
  - {kind: docs, title: "CompletableFuture", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/CompletableFuture.html", source: Oracle, minutes: 12, why: "About 50 methods. Read the introduction, then only look things up."}
  - {kind: docs, title: "JEP 444: Virtual Threads", url: "https://openjdk.org/jeps/444", source: OpenJDK, minutes: 25, why: "The section on the asynchronous style explains why there was a wish for a simpler way."}
  - {kind: article, title: "Timeouts, retries, and backoff with jitter", url: "https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/", source: AWS, minutes: 15, why: "How to choose the time limits that you set here."}
interview:
  - q: What's the difference between thenApply and thenCompose?
    level: intermediate
    a: "thenApply turns the result into a value, like map. thenCompose is for a function that itself returns a future, like flatMap, otherwise I'd have a future within a future. So load the user, then load the orders for this user: thenCompose."
  - q: On which thread does the code in thenApply run?
    level: advanced
    a: "On the one that completes the future, or on mine, if it's already completed. So that isn't predictable. supplyAsync without an executor takes the common ForkJoinPool, which is sized for computing, and blocking calls in it slow down the whole JVM. So I always pass an executor of my own, and for longer steps the Async variants."
---
A travel page: Goa, 12 to 15 January. You need the flight (400 ms), the hotel (300 ms) and the weather (200 ms). One after the other: 900 ms. But the hotel doesn't have to wait for the flight.

If you ring up three friends and each asks at one counter, it takes as long as the **slowest**: 400 ms.

```java
import java.util.concurrent.*;
String slow(String what, int ms) {
    try { Thread.sleep(ms); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
    return what;
}
var pool = Executors.newFixedThreadPool(10);

var flight  = CompletableFuture.supplyAsync(() -> slow("AI-101", 400), pool);
var hotel   = CompletableFuture.supplyAsync(() -> slow("Sea View", 300), pool);
var weather = CompletableFuture.supplyAsync(() -> slow("sunny", 200), pool);
String page = flight.thenCombine(hotel, (f, h) -> f + " + " + h).thenCombine(weather, (x, w) -> x + ", " + w).join();
page                                               // "AI-101 + Sea View, sunny", after about 400 ms
```

:::slides
title: One after the other or at the same time
nodes:
  u: user 0,1.4 Page
  f: service 5.4,0 Flight | 400 ms
  h: service 5.4,1.4 Hotel | 300 ms
  w: service 5.4,2.8 Weather | 200 ms
frames:
  - title: "One after the other: 900 ms"
    text: "Flight, wait. Hotel, wait. Weather, wait."
    links: ["u ~> f: 1", "u ..> h: 2", "u ..> w: 3"]
    hot: [f]
  - title: "At the same time: 400 ms"
    text: "All three set off. It takes as long as the longest."
    links: ["u ~> f", "u ~> h", "u ~> w"]
    hot: [f, h, w]
:::

## The most common mistake

```java
// all "asynchronous", and yet one after the other:
// String f = supplyAsync(…).join();
// String h = supplyAsync(…).join();
```

Whoever starts and immediately waits has gained nothing. **First start everything, then wait.** The same trap with a stream: `ids.stream().map(id -> supplyAsync(…)).map(CompletableFuture::join)` is lazy, and therefore starts the second one only after the first is done. Collect with `toList()` in between.

:::cards
title: The building blocks
items:
  - {front: "`thenApply(x -> …)`", back: "Turns the result into something else."}
  - {front: "`thenCompose(x -> future)`", back: "The next call needs the result: first the user, then their orders."}
  - {front: "`thenCombine(other, (a, b) -> …)`", back: "Two independent ones together."}
  - {front: "`allOf(…)`", back: "Wait until all are finished."}
  - {front: "`exceptionally(e -> …)`", back: "Plan B in case of an error."}
:::

## When one of them doesn't answer

The weather's nice to have. Without a flight, the page is pointless.

```java
var w2 = CompletableFuture.supplyAsync(() -> slow("sunny", 5_000), pool).completeOnTimeout("unknown", 200, TimeUnit.MILLISECONDS);
w2.join()                                          // "unknown", after 200 ms

var f2 = CompletableFuture.supplyAsync(() -> slow("AI-101", 5_000), pool).orTimeout(300, TimeUnit.MILLISECONDS);
f2.join()                                          // CompletionException: … TimeoutException
```

:::sort
prompt: "The call fails. What should the page do?"
buckets: [Error for the whole page, Plan B]
items:
  - {text: "Flight price", into: Error for the whole page, why: "Never invent a price."}
  - {text: "Weather", into: Plan B, why: "Leave out the box."}
  - {text: "Hotel recommendations", into: Plan B, why: "Yesterday's from the cache."}
  - {text: "\"Is the card valid?\"", into: Error for the whole page, why: "A default value would be dangerous here."}
:::

:::quiz
questions:
  - q: "`orTimeout(300 ms)` fires. What does the call in the background do?"
    options: ["It's broken off", "It starts again", "It runs on and occupies its thread. Only you have stopped waiting", "It's paused"]
    answer: 3
    why: "So the HTTP client itself needs a time limit too. Otherwise the pool fills up with calls nobody's waiting for."
  - q: "Why did we pass `pool` to `supplyAsync`?"
    options: ["For speed", "Without it, it takes the common pool, which is as large as the number of cores and which the whole JVM shares", "It's mandatory", "For better logs"]
    answer: 2
    why: "On a container with 2 cores, that's one or two threads. Three waiting calls, and everything stands still."
:::

## Today it's often simpler

Since Java 21 there are virtual threads. Then "at the same time" looks like perfectly normal code:

```java
String easy() throws Exception {
    try (var ex = Executors.newVirtualThreadPerTaskExecutor()) {
        Future<String> f = ex.submit(() -> slow("AI-101", 40));
        Future<String> h = ex.submit(() -> slow("Sea View", 30));
        return f.get() + " + " + h.get();
    }
}
easy()                                             // "AI-101 + Sea View"
```

:::compare
title: What do you take?
tabs:
  - label: Virtual threads
    text: |
      A few calls at the same time, then go on. Reads from top to bottom, stack traces are complete, exceptions come out normally. **The default for new code since Java 21.**
  - label: CompletableFuture
    text: |
      If it really is a graph of dependencies ("as soon as A or B, then C"), if a library returns it anyway, or on older Java versions.
  - label: Structured concurrency
    text: |
      `StructuredTaskScope`: if one of three fails, the others are cancelled by themselves. Still a preview in Java 25, so not yet for production, but the direction.
:::

:::order
prompt: "Speed up a page with five calls"
items:
  - "Measure how long each takes"
  - "Draw what needs whose result"
  - "Start the independent ones at the same time"
  - "A time limit for each"
  - "Plan B for the unimportant ones"
  - "Measure again, the 99th percentile too"
why: "At best it gets as fast as the longest **chain**. If two of them have to wait for each other, then their sum counts."
:::

:::note
kind: warning
title: The user is gone
text: "Things that hang on the thread (the logged-in user, the trace ID in the log, a transaction) don't come along to another thread by themselves. Suddenly the user's `null` in the log. Pass on as a parameter what you need, or use the framework's tool for passing on the context."
:::

:::video
youtube_id: xpjvY45Hbyg
title: "A Guide To CompletableFuture | Asynchronous Programming in Java | Future vs CompletableFuture | Geekific"
channel: Geekific
minutes: 10
why: "From the simple Future to combining, in a compact form."
:::

:::think
prompt: |
  A page asks 20 services at the same time, each with 99% under 100 ms and 1% at 2 seconds. How often is the page slow? And what do you do about it?
answer: |
  The page is only quick if **all** 20 are: 0.99²⁰ = 0.818. So **18%** of page views take 2 seconds. Although each single service looks fine ("99% under 100 ms!").

  With 100 services it'd be 63%. The more you ask at the same time, the more certainly you hit somebody's bad moment. This is called *tail amplification*.

  What to do:

  1. **Ask fewer.** Do you need all 20 for the first view? Load the rest later.
  2. **Time limit + plan B.** For the 15 less important ones: 150 ms, then leave out. Then only 5 count: 0.99⁵ = 95% fast.
  3. **Ask twice** (*hedged request*): if there's no answer after 100 ms, send the same question to a second copy, and take the quicker one. Only if asking twice does no harm, so only for reading. It costs about 1% more requests, and brings the 1% down to about 0.01%.
  4. **Bundle**: one service that has the 20 values ready, rather than 20 questions.

  And look at the right number: the average of the individual services says nothing about what the user sees. Measure the page as a whole, at the 95th and 99th percentile.
:::
