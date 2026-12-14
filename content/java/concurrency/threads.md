## Threads

`new Thread(task).start()` or, better, submit to an executor. All threads share the heap, which is what makes communication easy and bugs subtle. `join` waits for a thread and also guarantees you see what it wrote.

A platform thread reserves stack memory (often about 1 MB of address space) and is scheduled by the operating system. A few thousand are fine; hundreds of thousands are not.

## Cancellation

There is no safe way to kill a thread. `interrupt()` requests a stop. Code that catches `InterruptedException` should exit or restore the flag.

## Decisions and trade-offs

- **CPU or I/O?** CPU-bound work is limited by cores; extra threads add switching. I/O-bound work spends its time waiting, so many can be in progress.
- **Raw threads or executors?** Executors give reuse, limits, naming and shutdown.

## How it fails

- A swallowed interrupt makes shutdown hang until the process is killed.
- One thread per request without a limit collapses under a burst.
- An uncaught exception ends a background thread silently, and the work simply stops.

## In production

Name threads so a thread dump is readable. Set an uncaught-exception handler. On shutdown, stop accepting work, wait a bounded time, then interrupt. Orchestrators give a fixed grace period; finish inside it.
