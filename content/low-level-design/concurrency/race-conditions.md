## Two shapes to recognise

**Read–modify–write.** `count += 1` loads the value, adds one and stores it. Two threads can both load the same value, and one update disappears. Appending to a shared total, decrementing stock and updating a maximum are the same shape.

**Check-then-act.** A decision is made from a value that may change before the action.

```python
if key not in cache:          # both threads see "missing"
    cache[key] = build(key)   # both build, one overwrites
```

Lazy initialisation, "create the file if absent", and "book the seat if free" are all this. Making `cache` itself thread safe does not help: the two operations together need to be atomic.

A **data race** is the low-level version, unsynchronised access to memory with at least one write. A **race condition** is any timing-dependent bug. You can have a race condition with no data race, for example two correctly locked calls with the lock dropped between them.

## Making steps indivisible

Atomic operations are single hardware instructions exposed by the runtime: add, swap and compare-and-swap. Java has `AtomicInteger`, `LongAdder` and friends; Go has `sync/atomic`. They are fast and right for one independent variable. Python has no atomic integer type; use a lock. Do not rely on a particular statement being atomic because of the interpreter lock, since that depends on implementation details.

Locks cover whole sequences. Choose the lock by naming the **invariant**: "the sum of all balances is constant" or "size equals the number of nodes". Every access that could observe or break the invariant must hold it, including reads. An unlocked reader can see the state halfway through an update.

Concurrent collections help with check-then-act by offering compound operations: `computeIfAbsent`, `putIfAbsent`, `merge`, `LoadOrStore`. Use those instead of two separate calls.

## Designing races away

- **Confinement**: each piece of state is owned by one thread. Others send it messages.
- **Immutability**: an object that never changes can be shared freely. Publish a new version by swapping one reference.
- **Copy and merge**: each worker builds a private result and the results are combined at the end.

These are usually simpler to review than any locking scheme.

## Finding them

Races hide because the window is small. Go's race detector instruments memory accesses and reports conflicting ones that actually occur during the run, so run tests with `-race` under load. For Java, stress-testing tools and static analysis help. In all languages, inserting a sleep or yield inside a suspected window turns a one-in-a-million failure into a reliable one, which is what the sample code here does.

## The distributed version

The same two shapes appear with a database. "Read balance, compute, write" loses updates unless the write is conditional (`WHERE version = ?`), the row is locked (`SELECT ... FOR UPDATE`), or the arithmetic happens in the statement (`SET n = n + 1`). Saying this connects the class-level answer to the system-level one.
