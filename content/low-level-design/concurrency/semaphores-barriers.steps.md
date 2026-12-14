## 1
With three database connections and a hundred requests, the extra ones must wait somewhere. Unlimited concurrency makes each query slower and timeouts begin. A semaphore with three permits keeps the excess waiting outside.

## 2
`with semaphore:` takes a permit on entry and returns it on exit. A mutex is like a semaphore with one permit, except that a mutex must be released by its owner.

## 3
If an exception skips `release`, that permit is gone for good. After three such errors the pool is empty and every request hangs. Always release in `finally` or use a `with` block.

## 4
`done = Semaphore(0)`; the second thread calls `done.acquire()` and waits, and the first calls `done.release()` when its work is finished. It works even if the release happens first.

## 5
A countdown latch starts at N; each worker counts down and the main thread awaits zero. Go calls it a `WaitGroup`. Count down in `finally`, or a failed worker leaves the waiter blocked.

## 6
Four threads computing a grid each wait at the barrier before reading each other's results for the next step. If one dies, the others wait for ever, so use a timeout and handle a broken barrier.

## 7
Ask what is being coordinated. Limiting how many is a semaphore, waiting until work finishes is a latch, meeting at each round is a barrier and protecting data is a mutex.
