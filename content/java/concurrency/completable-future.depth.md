## Going deeper

Non-async callbacks run on whichever thread completed the future, or on the caller if already complete, so a slow callback can occupy an I/O thread. `allOf` returns no values; join each afterwards. `anyOf` takes the first completion including a failure. Exceptions arrive wrapped in `CompletionException`, so inspect the cause. A pipeline with no terminal handler drops errors.

## Harder questions, answered

**How do you cancel the other calls when one fails?** `CompletableFuture` will not do it for you: track the futures and cancel them, give each call a client timeout, or use structured concurrency.

**What about tracing context?** Thread locals do not follow; wrap the executor so context is captured at submission and restored in the task.

## A worked example

```java
ExecutorService io = Executors.newVirtualThreadPerTaskExecutor();

CompletableFuture<Price> price = CompletableFuture.supplyAsync(() -> prices.get(id), io);
CompletableFuture<List<Review>> reviews = CompletableFuture
        .supplyAsync(() -> reviewClient.get(id), io)
        .orTimeout(300, TimeUnit.MILLISECONDS)
        .exceptionally(e -> { log.warn("reviews unavailable", e); return List.of(); });

Page page = price.thenCombine(reviews, Page::new).join();
```

The price is essential, so its failure propagates and `join` throws `CompletionException` wrapping the cause. Reviews are optional, so they are bounded in time and replaced by an empty list. Writing down which parts of a response are essential is the design work; the code follows from it.

Stages added with `thenApply` may run on the thread that completed the previous step, or on the caller's thread if it was already complete. Use the `Async` variants with an explicit executor when the stage does real work or blocks.

## Common mistakes

- Calling `get` or `join` straight after each `supplyAsync`, which makes the calls sequential.
- Forgetting that nothing observes an exception if no one reads the future.
- Blocking calls on the common pool.
- Assuming `orTimeout` or `cancel` interrupts the running task. Set timeouts on the client too.
- Losing request context such as trace IDs when work moves to another thread.

## What interviewers probe

Expect `thenApply` against `thenCompose` (map against flat map), `allOf` for many calls, and how errors travel down a chain: later stages are skipped until `exceptionally` or `handle`. A good follow-up answer compares this with virtual threads, where ordinary blocking code and `try`/`catch` achieve the same fan-out more readably. Finish with the operational points: a bound on concurrency toward each dependency, a deadline for the whole request, and a metric for each fallback.

## Check yourself

**Five calls take 100 ms each and can run together. What is the latency?** About 100 ms plus overhead, but the chance that at least one is slow rises with each call, so the tail gets worse as fan-out grows.

## Practice

Write a method that asks three price providers at once and returns the first successful answer, using `anyOf` or a loop with `handle`, and decide what to do when all three fail. Note that `anyOf` completes with the first result even if it is an error, so a failure that arrives early wins unless you handle it.

Then add an overall deadline, count fallbacks and write a test with fake providers that sleep or throw. Testing with real delays of a few milliseconds is acceptable here; better still, complete futures by hand so the order is under your control. Finish by rewriting it with virtual threads and compare which version a new colleague would debug faster.

## In one minute

Start independent calls together, combine the results, give each a timeout and each optional one a fallback, run blocking work on your own executor and remember that a timed-out call may still be running. Count the fallbacks, or a broken dependency goes unnoticed.
