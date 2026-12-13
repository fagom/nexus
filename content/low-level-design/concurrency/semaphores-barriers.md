## Semaphores

A semaphore is a counter with two operations: acquire (wait until positive, then decrement) and release (increment and wake a waiter). With N permits it bounds concurrency to N: database connections, outbound calls to a rate-limited service, memory-hungry jobs.

It has **no owner**. Any thread may release, which is what lets it signal between threads, and also what makes a double release silently raise the limit. Python's `BoundedSemaphore` raises on over-release and is a good default.

With zero permits, a semaphore is a gate: B calls acquire and blocks until A calls release. Chains of these express ordering, which the alternating-threads exercise asks you to do.

## Latches

A countdown latch starts at N and opens when N events have been reported. It cannot be reused. Java has `CountDownLatch`, Go has `sync.WaitGroup`, and in Python joining threads or an `Event` set by the last worker does the job. Typical uses are waiting for services to start and waiting for a fan-out to finish.

Decrement in `finally`. A worker that throws and never counts down leaves the waiter hanging.

## Barriers

A barrier makes a group wait for each other and then proceed together, repeatedly. Simulations use it so that no worker starts step 2 while another is still in step 1. If one party fails or times out, the barrier is broken and every waiter should get an error rather than wait for ever; Java and Python model this explicitly.

## Weighted and distributed forms

A weighted semaphore lets a large job take several permits, which models memory or bandwidth budgets. Watch for starvation: small jobs can keep a large one waiting indefinitely unless waiters are served in order.

Across machines, a semaphore becomes leases in a store: each permit expires unless renewed, so a crashed holder does not keep it for ever. Expiry brings its own hazard, a paused holder that believes it still has the permit, which is why stronger systems attach a fencing token.

## Choosing

| Need | Tool |
|---|---|
| Only one at a time | Mutex |
| At most N at a time | Semaphore |
| Wait until N things happened | Latch or wait group |
| Phases in lock step | Barrier |
| Signal from one thread to another | Event, channel or zero-permit semaphore |

Saying why you chose one over its neighbour is usually worth more than the code.
