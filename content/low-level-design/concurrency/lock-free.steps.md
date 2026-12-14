## 1
Compare-and-swap takes an address, the expected old value and a new one, and writes only if the value is still what you read, as a single hardware instruction. It returns whether it succeeded.

## 2
An increment reads 5, tries to swap 5 for 6, and if another thread got there first it reads 6 and tries for 7. No thread can block the others by being paused, though heavy contention wastes work in retries.

## 3
For a stack, push reads the head, points the new node at it and swaps. If the head moved meanwhile, the swap fails and it repeats. The whole structure changes through one atomic pointer.

## 4
A thread reads head A, is paused, and others pop A, pop B and push A again. The pointer compares equal, so the swap succeeds and links to a B that is gone. This is the ABA problem.

## 5
A version number beside the pointer goes up on every change, so A at version 1 differs from A at version 3. Java offers `AtomicStampedReference`. Garbage collection also removes many cases, since a node is not reused while referenced.

## 6
`ConcurrentHashMap.merge`, `LongAdder` and `ArrayBlockingQueue` cover most needs. Writing your own lock-free structure involves memory ordering subtleties that survive testing and fail on different hardware.

## 7
Moving money between two counters cannot be done with two swaps without exposing the in-between state. Either take a lock, or put both values in one immutable object and swap the reference to it.
