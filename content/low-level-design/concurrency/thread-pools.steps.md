## 1
A thread costs around a megabyte of reserved stack and time to create. Ten thousand concurrent requests mean ten thousand threads, mostly waiting, with the machine busy switching between them.

## 2
Eight workers loop: take a task, run it, repeat. Concurrency is capped at eight regardless of demand. The queue absorbs short bursts, and its length tells you when you are overloaded.

## 3
For pure computation on 8 cores, 8 threads is about right. If a task waits 90 ms and computes 10 ms, each core can keep about 10 in flight. Check that the database can take what you calculate.

## 4
`future = pool.submit(fetch, url)` then `future.result(timeout=2)`. The exception raised inside the task is re-raised here; if no one asks, it is lost. Submit all first, then collect, or the calls run one by one.

## 5
A bounded queue needs a policy when full. Rejecting returns an error quickly, running in the caller slows the producer and blocking holds the request. The default in several libraries is unbounded, which only delays the failure.

## 6
A running thread cannot safely be killed. The task must check for cancellation between steps, and blocking calls need timeouts so it gets the chance. A cancelled future that already started keeps running otherwise.

## 7
With separate pools for payments and recommendations, a hung recommendation service fills only its own workers. With one shared pool it would take checkout down with it.
