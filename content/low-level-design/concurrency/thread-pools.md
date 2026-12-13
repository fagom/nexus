## What a pool is for

A pool separates **what** work exists from **how** it is executed. It caps resource use, amortises thread creation and gives one place to observe and control execution.

## Sizing

For CPU-bound work, about as many threads as cores; more only adds switching. For I/O-bound work, threads mostly wait, so you want more. A useful estimate is cores × (1 + wait time / compute time), or directly from Little's law: concurrency = throughput × latency. 200 requests per second at 100 ms each need 20 threads busy on average; leave headroom. Then ask what the downstream system can take, because a pool of 500 against a database with 50 connections just moves the queue.

## The queue and rejection

A pool with an unbounded queue never creates more than its core threads and never says no. Choose a bounded queue and a rejection policy: fail fast (a server returning 503), run on the caller's thread (natural backpressure), or block. Java's `Executors.newFixedThreadPool` uses an unbounded queue, which is worth knowing.

## Futures

Submitting returns a handle. Reading it blocks until done and re-raises the task's exception. Composition methods (`thenApply`, `gather`, `errgroup`) avoid blocking a pool thread just to wait. An exception in a task whose future is never read is silently stored, so log failures inside the task or always collect results.

In Go the idiom is a fixed set of worker goroutines reading a channel, or `errgroup` with `SetLimit`, which also cancels siblings after the first error.

## Cancellation and timeouts

No runtime can safely kill a thread. Cancellation is a request the task must notice: Go's `context`, Java's interrupt status, a Python `Event`. Blocking calls need their own timeouts, or the worker is stuck long after the caller gave up. Propagate a deadline, not a fresh timeout at every layer, so the total stays bounded.

## Failure modes

- **Pool deadlock**: tasks waiting on subtasks queued behind them.
- **Starvation**: long jobs occupy every worker while short ones wait; separate pools by duration or priority.
- **Leaks**: tasks that never return slowly consume the pool.
- **Shared fate**: one slow dependency fills the only pool. Give each dependency its own, and add a circuit breaker.

## What to measure

Active threads, queue depth, time waiting in the queue, execution time and rejections. Queue wait time is the earliest signal of overload, usually well before error rates move.
