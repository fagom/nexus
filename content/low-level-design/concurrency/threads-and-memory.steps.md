## 1
One process crashing does not corrupt another's memory. Communication needs pipes, sockets or explicit shared memory, which costs more than sharing but makes isolation the default.

## 2
A list created by one thread is reachable by all. Local variables live on each thread's own stack and are safe; anything on the heap that two threads touch needs a rule.

## 3
On one core the operating system slices time, which already allows bad interleavings. On many cores, caches add visibility problems. A test on a single-core machine can pass and still be broken.

## 4
A thousand OS threads reserve about a gigabyte of stack and pay for kernel switches. A million goroutines are feasible because each starts with a few kilobytes and is switched in user space.

## 5
The global interpreter lock means Python threads help with waiting but not with computation; use processes for that. It does not make `x += 1` safe. Recent versions offer an optional build without the lock.

## 6
A thread may set `data` and then `ready`, while another sees `ready` first. The hardware is allowed to do this for speed. Reasoning from the order of lines in the source is therefore not enough.

## 7
When thread A releases a lock and B then acquires it, B sees everything A wrote before releasing. The same holds for sending and receiving on a channel. Without such a pair, nothing is promised.
