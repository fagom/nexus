## 1
Each thread has a private stack for its calls and local variables, and all threads share the heap. Two threads on two cores can run at the same instant. A platform thread reserves about a megabyte of stack and is scheduled by the operating system, so tens of thousands of them become expensive.

## 2
`t.join()` returns when t finishes, and everything t wrote is then visible to you. `Thread.sleep(100)` hopes the work is done, which fails on a loaded machine and wastes time on a fast one. Sleeping in tests is the most common source of random failures.

## 3
`t.interrupt()` sets a flag; blocking calls such as `sleep` or `take` notice it and throw `InterruptedException`. The task then closes what it holds and returns. If you catch the exception and cannot stop, restore the flag with `Thread.currentThread().interrupt()` so callers still see the request.
