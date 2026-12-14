## 1
`count += 1` looks atomic but compiles to a load, an add and a store. A thread can be interrupted between any of them, even in Python with its interpreter lock.

## 2
Thread A loads 7, B loads 7, both store 8. Run 1,000 increments from two threads and the total can come out below 2,000. Nothing raises an error; the number is simply wrong.

## 3
The bad interleaving needs both threads inside a window of nanoseconds. More load, more cores or a slower disk change the timing. Race detectors, such as `go test -race`, find these far better than repeated testing.

## 4
Two requests check that a username is free and both insert it. This is check-then-act. Use an operation that does both at once: `setdefault` under a lock, `computeIfAbsent` or a unique constraint in the database.

## 5
`AtomicInteger.incrementAndGet` never loses a count. Two atomics that must agree are still not atomic together: a reader can see one updated and the other not.

## 6
If `items` and `total` must match, update both while holding one lock and have readers take it too. A reader without the lock can observe the state half changed.

## 7
Count per thread and add at the end, or send updates to one owner through a queue. Frozen objects can be shared freely. Designing the sharing away removes the bug instead of guarding it.
