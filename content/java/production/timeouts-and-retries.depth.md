## Going deeper

Separate connect, per-attempt and overall deadlines. A read timeout that restarts on each byte received does not bound a slow trickling response. DNS resolution and waiting for a pooled connection also take time and need limits. Honour `Retry-After`. Retrying on a new instance helps when one is sick, and not when the dependency as a whole is overloaded, which is what the budget is for.

## Harder questions, answered

**The dependency's p99 is 800 ms and your caller allows 1 s. What do you do?** One attempt fits; a retry does not. Improve the dependency, hedge an idempotent read, or make the work asynchronous.

**How do you test this?** Inject delay and errors in a test server, and assert on attempts made and total time.

## A worked example

```java
Duration deadline = Duration.ofMillis(800);
for (int attempt = 1; ; attempt++) {
    try {
        return client.get(url, Duration.ofMillis(300), idempotencyKey);
    } catch (TimeoutException | ServiceUnavailable e) {
        long backoff = (long) (ThreadLocalRandom.current().nextDouble() * (100L << (attempt - 1)));
        if (attempt == 3 || elapsed().plusMillis(backoff).compareTo(deadline) > 0) throw e;
        Thread.sleep(backoff);
    }
}
```

There are two limits: three attempts, and 800 ms overall, so retries never exceed what the caller will wait. The full jitter picks any delay between zero and the exponential value. The idempotency key makes a repeated write safe. In real code, use the retry support of a library and configure these same numbers.

## Common mistakes

- A connect timeout but no read timeout.
- Retrying non-idempotent writes without a key.
- Retrying at several layers.
- Fixed delays that synchronise clients.
- Timeouts longer than the upstream one, so work continues for a caller who has left.

## What interviewers probe

How would you choose a timeout? From the latency distribution of the dependency and the budget of your own request, then adjust with data. What is safe to retry? Reads and idempotent writes, on errors that are likely transient. Then amplification, retry budgets and circuit breakers. Deadline propagation is the senior point: pass the remaining time downstream so every layer stops when the original request is dead.

## Check yourself

**A call timed out. Did it happen?** Unknown. The server may have completed it and the reply was lost. That is why writes need idempotency, or a way to ask for the status afterwards.

**What is a hedged request?** Sending a second copy of a safe read when the first is slow and taking whichever returns first. It cuts tail latency at the price of a little extra load.

## Practice

Make a stub that fails one call in three and another that is down completely. With retries, the first improves a great deal and the second only receives more load. Count the calls that reach the stub in each case, then add a retry budget and count again.

Work out the worst-case duration of your call chain from its timeouts and attempts and compare it with what the user-facing request allows. It is common to find that the inner layer can take longer than the outer one will wait, which wastes capacity exactly when there is least of it to spare.

## In one minute

Every remote call gets a timeout and the whole request a deadline. Retry only safe operations and transient errors, with exponential backoff and jitter, in one layer.
