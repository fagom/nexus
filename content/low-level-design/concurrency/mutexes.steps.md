## 1
### Exclusion: one at a time

Think of the single toilet at a small office in Pune. There is a key hanging on a hook by the door. Whoever takes the key goes in; everyone else sees the hook empty and waits. When the person comes out, they hang the key back, and the next person takes it. Nobody ever walks in while it's occupied, and nobody has to watch the door: the key *is* the rule.

A **mutex** (short for *mutual exclusion*) is that key. The caption: *"The critical section is the code that must not overlap. A mutex admits one thread into it."*

### The vocabulary

- **Critical section:** a stretch of code that touches shared data and must not run in two threads at once
- **Mutex (lock):** an object with two operations, `acquire` (take the key, waiting if it's taken) and `release` (put it back)
- **Guarded state:** the data the lock protects

```python
import threading

class Counter:
    def __init__(self):
        self._lock = threading.Lock()      # the mutex
        self._value = 0                    # the guarded state

    def inc(self):
        with self._lock:                   # acquire ... release (even on exceptions)
            self._value += 1               # critical section

    def get(self):
        with self._lock:
            return self._value
```

`with self._lock:` means: *acquire before the body, release after, whatever happens.* The picture shows `thread 1` and `thread 2` reaching `mutex`, which sits in front of `guarded state` (arrows `t1>lk`, `t2>lk`, `lk>data`). **Threads never touch the data directly; they pass through the lock.**

### The guarantee a mutex gives

Two promises:

1. **Mutual exclusion:** at most one thread is inside the critical sections guarded by this lock at any time
2. **Visibility and ordering:** everything done in one critical section is visible to the thread that next acquires the same lock (the "unlock then lock" happens-before edge from the memory lesson)

The second is easy to forget and just as important: a mutex isn't only a "turnstile", it also **flushes the writes** so the next thread sees them.

### One lock, one invariant

A mutex protects *data*, not code. The question to ask is: **"which lock guards this variable?"** Every access to that variable, read or write, uses the same lock. Two different locks guarding the same variable is **no protection**, since a thread holding lock A isn't excluded by a thread holding lock B.

```python
# BUG: two different locks, same data
def deposit(self):   with self._lock_a: self._balance += 10
def withdraw(self):  with self._lock_b: self._balance -= 10   # not excluded from deposit
```

A good habit is to write a comment with the data:

```python
self._lock = threading.Lock()
self._items = []            # guarded by self._lock
self._count = 0             # guarded by self._lock
```

### The five-line mental model

```
acquire(L):  if L is free → take it and continue;  otherwise → wait until it's free, then take it
release(L):  mark it free; if anyone is waiting, let one of them proceed
```

The operating system or runtime implements it with an atomic instruction (compare-and-swap on a flag), plus a queue of sleeping waiters.

### What a mutex is not

- It's **not** a way to make code faster. It makes it **correct**, at some cost in waiting
- It doesn't protect against **forgetting** to take it: the compiler won't remind you (Rust's `Mutex<T>` is the exception: the data lives *inside* the lock, so you can't touch it without acquiring)
- It isn't **fair** by default: the longest waiter isn't guaranteed to go next
- It doesn't help across **processes** unless it's a special inter-process lock (a file lock, a semaphore in shared memory)

### The simplest sanity example

Ten threads each add 1 a hundred thousand times to a shared counter, with and without a lock:

```python
# without lock: final value often < 1_000_000
# with lock:    final value always 1_000_000 (but takes longer, since threads take turns)
```

The locked version is *slower* per operation than the unprotected one, which is the price of correctness. Making that price small is the subject of the rest of this lesson.

### Reading the diagram

Four boxes: `thread 1`, `thread 2`, `mutex`, `guarded state`, with arrows `t1>lk`, `t2>lk` and `lk>data`. **Both thread arrows end at the mutex, and only the mutex leads to the data.** Say what would happen to the diagram if one thread had a second arrow straight to `guarded state`.

### What an interviewer will push on

*"What is a mutex?"* "A lock that lets only one thread at a time into a critical section: threads acquire it before touching shared data and release it after. It also gives visibility, so changes made under the lock are seen by the next thread to take it."

*"What does it mean for a lock to guard data?"* "Every access to that data, reads and writes, takes that same lock. If different code paths use different locks for the same data, there is no exclusion between them."

> **New words**
> - **Mutex (mutual exclusion lock):** allows one thread at a time into a section.
> - **Critical section:** code that must not run concurrently.
> - **Acquire / release:** take and give back the lock.
> - **Guarded state:** the data a lock protects.
> - **Context manager:** `with` syntax that releases automatically.

### Check yourself

**1. What two guarantees does a mutex provide?**
Mutual exclusion, and visibility of earlier critical sections' writes to the next thread that acquires it.

**2. Why is it a bug for two locks to guard the same variable?**
A thread holding one lock is not excluded by a thread holding the other, so races return.

## 2
### Waiting: others queue

What happens to the threads that arrive while the lock is held? The caption: *"A thread finding the lock held sleeps until release. It costs a context switch, not correctness."* The picture adds `thread 3`, so now three threads reach for one lock.

### What the waiting thread does

When thread 2 tries `acquire` and finds the lock taken by thread 1, there are two options:

1. **Spin:** keep checking in a tight loop. Fast if the lock is released in nanoseconds, but it burns a CPU core while it waits
2. **Sleep (block):** tell the operating system "wake me when this lock is free" and **park**. The core is freed for other work. The cost: the OS must save this thread's state and later restore it (a **context switch**: a few microseconds)

Real implementations are **hybrid**: spin briefly (a few hundred nanoseconds), and if the lock is still held, go to sleep. In Linux this is a **futex** (fast userspace mutex): uncontended lock operations never enter the kernel, and the kernel is only involved when a thread must sleep or be woken.

### A timeline of three threads

```
time →
Thread 1: [acquire ✓][== critical section ==][release]
Thread 2:    [acquire ✗ → sleep ...............][wake][acquire ✓][== critical ==][release]
Thread 3:       [acquire ✗ → sleep ..................................][wake][acquire ✓][== critical ==]
```

Thread 2 and 3 do nothing while waiting: they **queue**. The critical sections run **one after another**, as if the program were single-threaded at that spot. That's the correctness; the cost is that the three threads' critical sections can't overlap.

### Amdahl's law in one paragraph

If a fraction `s` of each thread's work is inside the critical section (serialised), the best possible speed-up with unlimited threads is `1 / s`. Example: 10% of the work under the lock means at most a **10× speed-up**, however many cores you add. So the most useful performance habit with locks is **keeping the critical section short.**

```
Work per task = 100 µs, of which 5 µs under the lock.
s = 5%.  Max speed-up = 1 / 0.05 = 20×.
Same task with 50 µs under the lock: s = 50% → max speed-up 2×.
```

### Correctness unaffected, performance affected

The caption's phrase *"not correctness"* is reassuring: sleeping waiters don't corrupt anything. But waiting has costs you should know:

| Cost | Size |
|---|---|
| Uncontended acquire + release | ~20–50 ns |
| Contended: park and wake (context switches) | ~5–50 µs |
| Cache-line bouncing between cores | Adds ~100 ns per handover |
| Convoying: threads wake, run briefly, sleep again in turn | Throughput collapse under load |

A contended lock can be **a thousand times slower** than an uncontended one. That's why "measure before optimising" matters: an uncontended lock is almost free; a hot one is a bottleneck.

### Fairness and starvation

Is the first thread to wait the first to get the lock? Not necessarily.

- **Unfair (barging):** when released, the lock becomes free and *any* running thread may grab it, even one that just arrived. Higher throughput (no need to wake a sleeper and wait for it), but a sleeper can be **starved** if new arrivals keep winning
- **Fair:** waiters are served in arrival order. Predictable latency, lower throughput. Java's `ReentrantLock(true)` is fair; plain `synchronized` and Go's `sync.Mutex` (in normal mode) are not, though Go's switches to a starvation mode when a waiter has waited over 1 ms

```
Unfair:  T1 releases → T4 (just arrived) grabs it → T2 (waiting since long ago) still sleeps
Fair:    T1 releases → T2 (the longest waiter) gets it
```

Choose fairness when you need a **bounded wait** (a latency-sensitive path) and accept the throughput cost.

### Timeouts and try-lock

Waiting forever is risky: if the holder is stuck, so are you. Most lock APIs offer:

```python
if lock.acquire(timeout=2.0):          # wait at most 2 s
    try:
        ...
    finally:
        lock.release()
else:
    handle_timeout()                   # fail gracefully, log, retry later

if lock.acquire(blocking=False):       # try-lock: don't wait at all
    ...
```

A **try-lock** is handy to avoid deadlock (back off instead of waiting) and for opportunistic work ("if someone else is already refreshing the cache, skip it").

### Interruptible waits

Some APIs (Java's `lockInterruptibly`) let another thread cancel a waiting thread, for graceful shutdown. A thread blocked forever on `acquire` with no timeout can't be told to stop; for services that must shut down cleanly, prefer timed or interruptible waits.

### What the OS knows

Linux can show you waiting threads: `top -H` (thread view) and `py-spy dump` or `jstack` show stacks where many threads are parked in `lock.acquire`. **Many threads parked on the same lock is the signature of contention.** In a profile, you'd see low CPU but high latency.

### Reading the diagram

Three threads now point at the mutex (`t1>lk`, `t2>lk`, `t3>lk`) with one arrow to the data. **Only one of the three can pass; the other two wait their turn.** Say what each of the two waiting threads does with its CPU core.

### What an interviewer will push on

*"What happens when a thread tries to take a held lock?"* "It waits: usually a brief spin, then it parks in the kernel and is woken on release. That costs a context switch but doesn't affect correctness. The critical sections are serialised, so keeping them short matters for throughput."

*"Are locks fair?"* "Not by default. An unfair lock lets a newly arriving thread grab the lock ahead of sleepers, which is faster but can starve a waiter. A fair lock serves in order, with lower throughput. I'd pick fair only when I need bounded waiting."

> **New words**
> - **Spinning:** repeatedly checking in a loop instead of sleeping.
> - **Blocking (parking):** sleeping until woken.
> - **Futex:** Linux's fast userspace mutex mechanism.
> - **Context switch:** saving and restoring a thread's state.
> - **Amdahl's law:** serial fraction limits maximum speed-up.
> - **Starvation:** a thread that never gets its turn.
> - **Try-lock:** attempt to acquire without waiting.
> - **Convoy:** threads repeatedly queuing behind a lock.

### Check yourself

**1. If 20% of work is under a lock, what's the maximum speed-up?**
`1 / 0.2 = 5×`.

**2. Why does a contended lock cost far more than an uncontended one?**
Waiters must park and be woken (context switches) and the lock's cache line bounces between cores.

## 3
### Reentrancy: taking it twice

A thread holds a lock and calls a method that *also* takes that same lock. What happens? The caption: *"A reentrant lock lets its owner acquire again. Java and Python's RLock can; Go's mutex cannot."* And the callout: *"Needing reentrancy often means a method's locking contract is unclear."*

### The self-deadlock

```python
class Account:
    def __init__(self):
        self._lock = threading.Lock()          # a plain, non-reentrant lock
        self._balance = 100

    def deposit(self, amt):
        with self._lock:
            self._balance += amt

    def deposit_twice(self, amt):
        with self._lock:                       # takes the lock...
            self.deposit(amt)                  # ...and deposit() tries to take it AGAIN
            self.deposit(amt)
```

`deposit_twice` holds the lock; `deposit` tries to acquire the same lock, finds it held (by **this same thread**), and waits for its release, which will never come, because the only thread that could release it is the one now waiting. The thread **deadlocks with itself.** No other thread is involved, and the program simply hangs.

### The reentrant lock

A **reentrant** (recursive) lock remembers *which thread owns it* and a **count**. If the owner acquires again, the count goes up instead of blocking; each release lowers the count, and the lock is truly released at zero.

```python
class Account:
    def __init__(self):
        self._lock = threading.RLock()         # reentrant
        ...
    def deposit_twice(self, amt):
        with self._lock:                       # count 1
            self.deposit(amt)                  # count 2 inside, back to 1 on exit
            self.deposit(amt)
                                               # count 0 → released
```

```
acquire (T1) → owner T1, count 1
acquire (T1) → owner T1, count 2     (no blocking)
release     → count 1
release     → count 0, free
```

Java's `synchronized` and `ReentrantLock` are reentrant by default; Python offers `Lock` (non-reentrant) and `RLock`; C++ has `std::mutex` (not) and `std::recursive_mutex`; **Go's `sync.Mutex` is not reentrant**, and calling `Lock()` twice from the same goroutine deadlocks.

### Why Go refuses

Go's designers argue that reentrancy **hides bad design**. If `deposit_twice` holds the lock and calls `deposit`, `deposit` must be written to work whether or not its caller holds the lock. That subtlety is what the callout is about.

### The cleaner design: locked and unlocked variants

Instead of reentrancy, split each operation into:

- a **public method** that takes the lock and does the work by calling
- a **private "locked" helper** that **assumes** the lock is already held

```python
class Account:
    def deposit(self, amt):
        with self._lock:
            self._deposit_locked(amt)

    def deposit_twice(self, amt):
        with self._lock:
            self._deposit_locked(amt)
            self._deposit_locked(amt)

    def _deposit_locked(self, amt):            # caller must hold self._lock
        self._balance += amt
```

Now the **locking contract** is explicit: public methods take the lock; `_locked` helpers require it. Naming conventions (`_locked`, `_unlocked`, or Java annotations like `@GuardedBy("lock")`) make it visible. No re-acquisition happens, so no reentrancy is needed, and a reader can see in one glance which code runs under the lock.

### Why reentrancy is a smell

If you need it, ask *why*:

1. **A public method calls another public method** of the same class, both locking. Fix with the locked/unlocked split
2. **A callback or overridable method is invoked while holding the lock**, and that code calls back into your class. This is dangerous: you've handed control to code you don't know *while holding a lock*. Better: copy what you need, release the lock, **then** call out
3. **Recursion** under a lock. Fine with an RLock, but check the depth and the invariant at each level

A deeper problem with reentrancy: the **invariant** may be temporarily broken when the inner call re-enters.

```python
def transfer(self):
    with self._rlock:
        self._balance -= 10          # invariant broken: money has left but not arrived
        self.audit()                 # audit() takes the same lock (re-entrant, so it passes)
                                     # and reads an inconsistent balance!
        self._other += 10
```

A non-reentrant lock would have deadlocked and shown you the mistake; a reentrant lock **let the inner code see the inconsistent state**. Locks protect invariants **between** critical sections; inside the owner's own section, nothing protects it from its own calls.

### Cost

An `RLock` is slightly slower than a `Lock` (owner check, counter). In Python, `RLock` is implemented in C and cheap; in tight loops, the difference may matter, otherwise ignore it.

### Condition variables need a lock

Reentrancy has one more wrinkle: waiting on a condition variable (next lesson) releases the lock. With an RLock held at depth 2, `wait` releases it fully and restores the depth afterwards in Python and Java, but reasoning about it is harder. Another reason to keep lock depth at one.

### Releasing from the wrong thread

A mutex is meant to be released by the thread that acquired it. Python's `Lock` allows any thread to release it (it's more like a binary semaphore); `RLock`, Java's `ReentrantLock` and pthread mutexes raise or misbehave. Don't rely on cross-thread release with mutexes; use a semaphore (a later lesson) if you truly want "one thread signals another".

### Reading the diagram

Three threads and one mutex, as before. **Reentrancy is invisible in the picture: it's the same thread arrow entering the same box twice.** Say what the owner and the count would be after `deposit_twice` has called `deposit` once.

### What an interviewer will push on

*"What is a reentrant lock, and when would you need one?"* "A lock that its owning thread can acquire again, tracking a hold count, so a method holding the lock can call another that also takes it without deadlocking itself. I'd rather avoid needing it: I split code into public methods that take the lock and private locked helpers that assume it, which makes the contract explicit."

*"Why doesn't Go have reentrant mutexes?"* "Its designers consider reentrancy a sign the locking contract is unclear, and it can let inner code observe a temporarily broken invariant. They prefer explicit structure."

> **New words**
> - **Reentrant (recursive) lock:** a lock its owner may acquire repeatedly.
> - **Hold count:** how many times the owner has acquired it.
> - **Self-deadlock:** a thread waiting for a lock it already holds.
> - **Locking contract:** the rule for which methods expect the lock held.
> - **`@GuardedBy`:** an annotation documenting which lock protects a field.
> - **Callback:** code supplied by a caller, to be run later.

### Check yourself

**1. What happens if a thread re-acquires a plain `Lock` it already holds?**
It waits for itself and never proceeds: a self-deadlock.

**2. What replaces reentrancy in a cleaner design?**
Public methods that take the lock and private `_locked` helpers that assume it is already held.

## 4
### Slow inside: holding across I/O

A critical section should do **only** what protects the data. The caption: *"A network call under the lock makes every thread wait for the network."* This is one of the most common real-world lock mistakes.

### The mistake

```python
class PriceCache:
    def __init__(self):
        self._lock = threading.Lock()
        self._prices = {}

    def get(self, symbol):
        with self._lock:
            if symbol not in self._prices:
                self._prices[symbol] = fetch_price_from_api(symbol)   # network call: 200 ms
            return self._prices[symbol]
```

It's correct (no race), but terrible for throughput. While one thread waits 200 ms for the network, it **holds the lock**, so every other thread that wants *any* symbol, including ones already cached, waits behind it. With 50 threads, you get a convoy: the critical section took 200 ms, so you serve **5 requests per second** instead of thousands. The picture adds a `network call` box hanging off `guarded state` (`data>slow`): **the slow thing is inside the protected area.**

### What counts as "slow"

Anything whose duration you don't control or that can block:

| Slow operation | Typical time |
|---|---|
| Network call, HTTP, RPC | 1 ms to seconds (or forever without a timeout) |
| Database query | 1 ms to seconds |
| Disk I/O, `fsync` | 0.1 ms to tens of ms |
| Another lock acquisition | Unbounded; and a deadlock risk |
| `sleep`, waiting on a queue | Unbounded |
| Calling user callbacks or unknown code | Unbounded |
| Heavy computation (compressing, hashing, big sorts) | Milliseconds and up |
| Logging (may block on a full queue or disk) | Varies |

Compare with the work the lock is meant to protect: a dictionary update takes ~100 nanoseconds. A 200 ms network call is **two million times** longer.

### The fix: do slow work outside the lock

Pattern: **lock, check, unlock, do slow work, lock, store, unlock.**

```python
def get(self, symbol):
    with self._lock:                                  # short: just a lookup
        price = self._prices.get(symbol)
    if price is not None:
        return price

    price = fetch_price_from_api(symbol)              # slow work, NO lock held

    with self._lock:                                  # short: just a store
        self._prices.setdefault(symbol, price)        # if another thread beat us, keep theirs
        return self._prices[symbol]
```

Now lock hold times are nanoseconds, and 50 threads fetch different symbols **in parallel**. The price paid: **two threads may fetch the same missing symbol at once** (a duplicate load, harmless here, but wasteful for expensive calls). To avoid duplicates, use the **single-flight** pattern from the cache lesson: one in-flight `Future` per key, so the others wait on the result rather than on the lock.

### Don't call out while holding a lock

A related rule: *never invoke unknown code (callbacks, listeners, overridden methods) while holding a lock.*

```python
def notify_all(self, event):
    with self._lock:
        for listener in self._listeners:
            listener.on_event(event)       # could be slow, could throw, could call back into us
```

Copy first, then call out:

```python
def notify_all(self, event):
    with self._lock:
        listeners = list(self._listeners)  # snapshot
    for listener in listeners:             # outside the lock
        listener.on_event(event)
```

(A listener added or removed during the loop is simply seen by the next event: usually fine.)

### What *should* be in a critical section

- Reading and updating the guarded data
- Checking the invariant and restoring it
- Nothing else: no I/O, no logging of large objects, no waiting on other locks, no long computation

If computing something takes long, **compute it from a snapshot outside the lock**, then take the lock only to publish the result:

```python
with lock:
    snapshot = dict(self._data)       # copy: O(n), but memory-speed
result = expensive_report(snapshot)   # unlocked
with lock:
    self._last_report = result
```

### Measuring hold time

A quick way to find offenders: wrap the lock to time how long it's held and log anything over, say, 5 ms.

```python
class TimedLock:
    def __init__(self, name, warn_ms=5): ...
    def __enter__(self): self._lock.acquire(); self._t0 = time.perf_counter()
    def __exit__(self, *a):
        held = (time.perf_counter() - self._t0) * 1000
        if held > self._warn_ms:
            log.warning("lock held long", lock=self._name, ms=round(held, 1))
        self._lock.release()
```

Production profilers (`py-spy`, Java Flight Recorder's lock profiling, Go's mutex profile) show which locks are hot and for how long.

### A table of before and after

| Pattern | Lock hold time | Parallelism |
|---|---|---|
| Fetch under the lock | ~200 ms | None (serialised) |
| Lookup, release, fetch, lock, store | ~200 ns per step | Full |
| Single flight per key | ~200 ns, one fetch per key | Full, no duplicates |

### Related trap: locks and logging

`log.info(...)` under a lock may block if the log queue is full (see the logging lesson), turning a ~1 µs logging call into a stall for all waiters. Log **after** releasing, using values captured inside.

### Reading the diagram

The picture adds `network call`, joined to `guarded state` (`data>slow`). **The slow call is drawn behind the lock, which means every thread queued at the mutex waits for it.** Say how you would redraw this so the network call sits outside the lock.

### What an interviewer will push on

*"Is it OK to call a remote service while holding a lock?"* "No. The lock makes every other thread wait for the network, so a 200 ms call serialises the whole system, and a hung call blocks it indefinitely. I'd read or write the shared state under the lock, release it, make the slow call, then take the lock again to store the result, using single flight if duplicate calls are expensive."

*"What else should stay out of critical sections?"* "Other lock acquisitions, which risk deadlock; callbacks into unknown code; logging that might block; and heavy computation. I snapshot under the lock and work outside it."

> **New words**
> - **Convoy:** many threads queued behind one slow holder.
> - **Hold time:** how long a lock stays held.
> - **Snapshot:** a copy of state taken under the lock for use outside it.
> - **Single flight:** only one in-flight request per key; others share its result.
> - **Lock profiling:** measuring which locks are held or waited on.

### Check yourself

**1. A 200 ms call is made under a lock. How many such operations per second can the system finish?**
About 5, because the lock serialises them.

**2. What is the standard shape that avoids it?**
Lock, check, unlock, do the slow work, lock, store, unlock.

## 5
### Read-write: many readers or one writer

Many data structures are **read often and written rarely**: a configuration table, a routing table, a product catalogue. With a plain mutex, even two *readers* exclude each other, though reading doesn't change anything. The caption: *"Useful when reads dominate and are not trivially short; otherwise its bookkeeping costs more than it saves."*

### The idea

A **read-write lock** (RW lock, shared-exclusive lock) has two modes:

- **Read (shared) mode:** any number of threads may hold it at the same time, provided no writer holds it
- **Write (exclusive) mode:** only one thread, and no readers

```
 state            │ new reader      │ new writer
──────────────────┼─────────────────┼───────────
 free             │ enters          │ enters
 held by readers  │ enters          │ waits
 held by a writer │ waits           │ waits
```

```java
ReadWriteLock rw = new ReentrantReadWriteLock();

String get(String key) {
    rw.readLock().lock();
    try { return map.get(key); } finally { rw.readLock().unlock(); }
}
void put(String key, String v) {
    rw.writeLock().lock();
    try { map.put(key, v); } finally { rw.writeLock().unlock(); }
}
```

Go has `sync.RWMutex` (`RLock/RUnlock`, `Lock/Unlock`); Python's standard library has **no** RW lock (you build one with a condition variable, or use a third-party one); C++ has `std::shared_mutex`.

### When it helps

Readers can overlap, so with 16 reader threads and a read that takes 50 µs, a plain mutex gives about **20,000 reads/second** (serialised), while a RW lock lets them run **in parallel**: up to 16× more on 16 cores. This matters when:

- Reads **vastly outnumber** writes (say 100:1 or more)
- Each read takes **non-trivial time** (microseconds or more, such as scanning a structure)

### When it hurts

The callout in the caption is the key: *"not trivially short"*. A RW lock is **more complex** than a mutex, and its bookkeeping (counting readers atomically) costs time, and, crucially, makes **every reader write to the same shared counter**: a cache line that bounces between cores.

```
Reading a hash map entry:  ~20 ns of real work
RWLock read-acquire + release: ~50–100 ns (atomic increments on a shared counter)
```

The lock costs more than the work it protects, and many readers fight over the counter's cache line, so read throughput **doesn't scale** and may be worse than a plain mutex. For very short reads, alternatives win:

- **Copy-on-write snapshot:** readers read an immutable object via a single atomic reference; writers build a new copy and swap (the "avoid sharing" lesson). Readers take **no lock at all**
- **A concurrent hash map** (lock striping, lock-free reads)
- **Sharding** (the next step)

### Writer starvation and policy

If readers keep arriving, a waiting writer may **never** get in, because there's always at least one reader holding the lock. Policies:

| Policy | Behaviour | Risk |
|---|---|---|
| **Reader preference** | New readers join while a writer waits | Writers starve |
| **Writer preference** | A waiting writer blocks new readers | Readers wait during write bursts; reduced concurrency |
| **Fair (queue order)** | Arrival order decides | Predictable, lower throughput |

Go's `RWMutex` blocks new readers once a writer is waiting (writer preference). Java's `ReentrantReadWriteLock` has a fair mode. Say which you want: *"writers must not starve, so writer preference or fairness."*

### Upgrade and downgrade

- **Upgrade** (hold read, then want write): usually **not supported** and a deadlock if two readers both try (each waits for the other to release their read lock). Instead release the read lock, take the write lock, **and re-check** the condition, since things may have changed
- **Downgrade** (hold write, then read): supported by Java; lets a writer continue as a reader without letting another writer in between

```python
# upgrade pattern: release, reacquire as a writer, re-check
with rw.read():
    value = table.get(key)
if value is None:
    with rw.write():
        value = table.get(key)           # check again: someone may have inserted it
        if value is None:
            value = table[key] = compute(key)
```

### A tiny Python version, to show the shape

```python
class RWLock:
    def __init__(self):
        self._cond = threading.Condition()
        self._readers = 0
        self._writer = False
        self._writers_waiting = 0

    def acquire_read(self):
        with self._cond:
            while self._writer or self._writers_waiting:     # writer preference
                self._cond.wait()
            self._readers += 1

    def release_read(self):
        with self._cond:
            self._readers -= 1
            if self._readers == 0:
                self._cond.notify_all()

    def acquire_write(self):
        with self._cond:
            self._writers_waiting += 1
            while self._writer or self._readers:
                self._cond.wait()
            self._writers_waiting -= 1
            self._writer = True

    def release_write(self):
        with self._cond:
            self._writer = False
            self._cond.notify_all()
```

(It uses a condition variable, next lesson. In real code use a tested library.) Notice how much machinery sits behind two simple names.

### Decision table

| Situation | Choose |
|---|---|
| Short operations, moderate contention | Plain mutex |
| Read-mostly, reads take microseconds or more | RW lock |
| Read-mostly, tiny reads | Immutable snapshot swapped atomically, or concurrent map |
| Write-heavy | Plain mutex (RW overhead without the benefit) |
| Need to avoid writer starvation | Fair or writer-preferring RW lock |

### Reading the diagram

The diagram is the same as step 2, with threads and one mutex. **Imagine thread 1 and thread 2 both reading: with an RW lock, those two arrows pass through the lock together, and only a writer would have to wait for them both.** Say what would happen to a read-heavy workload if each read took only 20 ns.

### What an interviewer will push on

*"When would you use a read-write lock?"* "When reads greatly outnumber writes and each read is long enough that the lock's overhead is small compared with the work, so readers overlap meaningfully. For tiny reads the bookkeeping, including the shared reader counter, can cost more than a plain mutex."

*"What's the risk with RW locks?"* "Writer starvation if readers keep arriving, and deadlock if two readers try to upgrade to write. I'd choose writer preference or a fair lock, and release and re-acquire with a re-check instead of upgrading."

> **New words**
> - **Read-write (shared-exclusive) lock:** many readers or one writer.
> - **Writer starvation:** a writer waiting forever because readers keep entering.
> - **Upgrade / downgrade:** changing from read to write mode or back.
> - **Copy-on-write:** replace data with a fresh copy instead of modifying it.
> - **Cache line bouncing:** a shared variable moving between cores' caches.

### Check yourself

**1. What does a read-write lock allow that a mutex doesn't?**
Several readers at the same time.

**2. Why can a read-write lock be slower for tiny reads?**
Acquiring it updates a shared reader counter, costing more than the read itself and bouncing a cache line between cores.

## 6
### Sharding: more locks, less contention

When one lock is the bottleneck, the next idea is **more locks**. The caption: *"Hash keys into shards, each with its own lock. Unrelated keys no longer wait for each other."* The `changes` line reads `+ per-shard locks`.

### The problem restated

A cache with one lock and 32 threads: even though thread 1 is touching key "apple" and thread 2 key "mango", which could never interfere, they queue on the same lock. The lock protects *more than it needs to*: **it's too coarse** (coarse-grained).

### Lock striping

Split the data into **N shards** (also called stripes or buckets), each with its own lock. A key's shard is chosen by hashing:

```python
class ShardedMap:
    def __init__(self, shards=16):
        self._locks  = [threading.Lock() for _ in range(shards)]
        self._tables = [dict() for _ in range(shards)]
        self._n = shards

    def _idx(self, key):
        return hash(key) % self._n

    def get(self, key):
        i = self._idx(key)
        with self._locks[i]:
            return self._tables[i].get(key)

    def put(self, key, value):
        i = self._idx(key)
        with self._locks[i]:
            self._tables[i][key] = value
```

The picture adds `shard 0` and `shard 1`, with `thread 1` going to one (`t1>s1`) and `thread 3` to the other (`t3>s2`): **threads with keys in different shards run in parallel.**

With 16 shards and uniformly spread keys, the chance that two random threads collide on a shard is about `1/16`, so contention falls by roughly 16×. This is how Java's old `ConcurrentHashMap` (segments), many database buffer pools and Go's `sync.Map` variants reduce lock waits.

### Choosing the number of shards

| Shards | Effect |
|---|---|
| Too few (2–4) | Still much contention |
| About 2–4× the number of cores (e.g. 32–128) | Usually a good start |
| Very many (thousands) | Memory overhead for locks and tables; operations that touch all shards get slow |

Use a **power of two** so `hash & (n-1)` replaces the slower `%`. And make sure the **hash spreads keys evenly**: a bad hash (all keys landing in shard 0) puts you back to one lock.

### Operations that span shards

Single-key operations are easy. Operations over **the whole structure** are the catch:

- **`size()`:** take every lock (in a fixed order, e.g. 0 to N−1, to avoid deadlock) and sum, or keep per-shard counters and accept an approximate total
- **`clear()`, iterate everything, snapshot:** lock all shards, or lock one at a time and accept a **non-atomic view** ("weakly consistent")
- **Moving a key between shards** (renaming): needs **two locks**; take them in index order: the deadlock-avoidance rule from the next lesson
- **Resizing the table:** changing the shard count means re-hashing everything; usually the shard count is fixed at creation

```python
def size(self):
    total = 0
    for lock, table in zip(self._locks, self._tables):    # one shard at a time
        with lock:
            total += len(table)
    return total            # approximate: shards changed while we counted
```

A consistent total would need all locks at once, defeating the purpose, so many concurrent maps document `size()` as **approximate**. Say so.

### Hot keys defeat sharding

If 40% of requests are for one key ("the viral product"), that key's shard is the bottleneck whatever the shard count. Sharding spreads *different* keys, not *the same* key. Ideas:

- **Replicate** the hot value across shards (read from a random replica; update all)
- A **per-thread near-cache** with short TTL
- **Striped counters** (`LongAdder`) for hot counters: each thread updates its own cell, and `sum()` adds them
- Fix at a higher level (cache the response)

### A worked estimate

A cache gets 400,000 operations per second across 16 threads. Each critical section holds the lock for 200 ns.

```
Single lock: busy time = 400,000 × 200 ns = 0.08 s per second → 8% utilised.
```

Eight percent busy sounds fine! But the *arrival is bursty*: with 16 threads, they collide often, and each collision costs a context switch of ~10 µs, not 200 ns. If 10% of acquires collide, that's 40,000 × 10 µs = 0.4 s per second of waiting overhead (spread over threads). With 16 shards, collisions drop to ~0.6%, about 2,400 × 10 µs = 0.024 s. **Waiting, not locking itself, is what sharding removes.**

### Costs of sharding

- **More code and more ways to be wrong** (cross-shard operations, ordering of locks)
- **Memory** for extra locks and tables
- **Less global consistency:** whole-structure views are approximate or expensive
- **Eviction order** (in caches) becomes per-shard, as in the cache lesson

### Alternatives to the same goal

| Approach | Idea |
|---|---|
| **Lock-free / concurrent collections** | Library handles fine-grained locking or atomics |
| **Per-thread data + merge** | No sharing at all (previous lesson) |
| **Partition by owner** | Each thread/actor owns a subset of keys; requests are routed to the owner |
| **Optimistic concurrency** | Read without lock, validate before commit (database style) |

In practice, **use the standard library's concurrent map** (`ConcurrentHashMap`, `sync.Map`, `concurrent.futures`, `queue.Queue`) rather than writing your own sharded one; know *how* they work so you can reason about their guarantees.

### Reading the diagram

Two new boxes, `shard 0` and `shard 1`, appear with arrows from `thread 1` (`t1>s1`) and `thread 3` (`t3>s2`), while thread 2 still goes through the single mutex. **Different keys now travel different paths and don't meet.** Say which operation (put, get, size) would have to touch both shard boxes.

### What an interviewer will push on

*"How do you reduce lock contention on a hash map?"* "Lock striping: split it into N shards, each with its own lock, and route a key by hash. Unrelated keys use different locks and run in parallel, cutting collisions roughly by N. Whole-map operations must take all locks in a fixed order, or be approximate."

*"What's the limit of sharding?"* "A hot key still maps to one shard, so it doesn't help that key; I'd replicate it, use striped counters, or cache above it. Also size and iteration become approximate or expensive."

> **New words**
> - **Coarse-grained lock:** one lock covering a lot of data.
> - **Fine-grained lock:** many locks each covering a little.
> - **Lock striping (sharding):** splitting data and locks by key hash.
> - **Hot key:** a key that receives a large share of traffic.
> - **Weakly consistent:** a view that may not reflect concurrent changes.
> - **Striped counter:** a counter split into cells to reduce contention.

### Check yourself

**1. With 16 evenly used shards, roughly how much does contention fall?**
By about 16 times, since two threads collide only if they hash to the same shard.

**2. Why is `size()` awkward on a sharded map?**
It needs every shard's lock for an exact answer, or returns an approximate value.

## 7
### Guidance: small, named, ordered

Locks have a few rules that experienced engineers apply almost without thinking. The caption: *"Keep critical sections short, say what each lock guards, and fix an order if you ever take two."* And the callout: *"Measure contention before optimising; a single uncontended lock costs tens of nanoseconds."*

### Rule 1: keep critical sections short

Only what protects the data goes inside (the "slow inside" step). A useful test: **if you can move a line outside the lock without breaking the invariant, move it.** Compute values first, lock, update, unlock, then log or notify.

```python
# before
with lock:
    value = expensive(x)
    self._cache[x] = value
    log.info("cached", key=x)

# after
value = expensive(x)               # outside
with lock:
    self._cache[x] = value         # only the shared-state update inside
log.info("cached", key=x)          # outside
```

### Rule 2: name the lock and say what it guards

```python
class Inventory:
    def __init__(self):
        self._stock_lock = threading.Lock()   # guards _stock and _reserved
        self._stock: dict[str, int] = {}
        self._reserved: dict[str, int] = {}
```

- A lock called `lock` guarding "stuff" invites misuse. A name like `_stock_lock` plus a comment lets the next reader (including you) check that **every access holds it**
- In Java use `@GuardedBy("stockLock")`; in Go put the mutex *right above the fields it guards* in the struct, with a comment; in Rust the data lives inside `Mutex<T>`
- One lock per **invariant**, not per object or per function. Two fields that must change together share a lock; unrelated fields may have separate locks

### Rule 3: if you take two locks, fix an order

Taking **two or more locks** is where **deadlock** lives (next lesson in depth). Briefly:

```
Thread 1: lock A, then lock B          Thread 2: lock B, then lock A
T1 holds A, wants B.   T2 holds B, wants A.   Both wait forever.
```

The standard cure: define a **global order** and always acquire in that order, for example by account id or by memory address:

```python
def transfer(src, dst, amt):
    first, second = sorted((src, dst), key=lambda a: a.id)    # same order for everyone
    with first._lock:
        with second._lock:
            src._balance -= amt
            dst._balance += amt
```

Document the order next to the locks: `# lock order: _accounts_lock before account._lock`.

### Rule 4: don't call out while holding a lock

(Covered earlier.) No I/O, no callbacks, no unknown code, and no other lock acquisition unless it's part of the documented order.

### Rule 5: always release: use the structured form

```python
with lock:                    # Python
    ...
```
```java
lock.lock();
try { ... } finally { lock.unlock(); }      // Java
```
```go
mu.Lock()
defer mu.Unlock()                           // Go
```

A forgotten release hangs every other thread. Never hand-pair `acquire` and `release` across code that can raise.

### Rule 6: prefer higher-level tools

A lot of lock use disappears when you use a **queue** (hand-off), a **concurrent collection**, an **executor** or an **atomic**. Reach for a raw mutex when you really have a multi-field invariant.

### Rule 7: measure before you optimise

The callout: *"a single uncontended lock costs tens of nanoseconds."* That's about the cost of a few memory reads. Most locks are **never contended** in most programs, so worrying about their cost, replacing them with clever lock-free code, or splitting them into dozens of shards **before measuring** is a classic mistake that adds bugs and gains nothing.

How to measure:

- **Python:** `py-spy dump`/`top` to see threads parked in `acquire`; time lock waits with a wrapper
- **Java:** Java Flight Recorder's "Java Monitor Blocked" events; `jstack` for stack samples
- **Go:** `runtime.SetMutexProfileFraction(1)` and `go tool pprof` on the mutex profile; `go test -race` for correctness
- **Linux:** `perf` and off-CPU flame graphs for threads sleeping on futexes

Look at: **wait time per lock**, **hold time**, **number of waiters**. If threads spend 1% of their time waiting, leave it alone; if 40%, fix it, starting with *shorter critical sections* (cheapest), then sharding or RW locks or snapshots.

```
Sequence of attempts, cheapest first:
 1. Shorten the critical section (move slow work out)
 2. Reduce what is shared (per-thread data, immutability)
 3. Use a better data structure (concurrent map, atomic counter)
 4. Split the lock (shards, separate locks for separate invariants)
 5. Read-write lock or snapshot for read-mostly data
 6. Lock-free techniques (last resort, expert only)
```

### A checklist for reviewing any lock

- [ ] Is it named and documented: what does it guard?
- [ ] Does every access to that data take it (including reads)?
- [ ] Is the critical section free of I/O, callbacks and logging that can block?
- [ ] Is the release guaranteed (`with`, `finally`, `defer`)?
- [ ] If two locks are ever held together, is the order documented and followed?
- [ ] Does anything wait while holding the lock (condition wait is fine; sleeping is not)?
- [ ] Is there a test that hammers it with many threads?
- [ ] Is there evidence (measurement) that it needs to be anything fancier than a plain mutex?

### Mutexes in the larger picture

| Lesson step | The point |
|---|---|
| Exclusion | A mutex admits one thread; it also publishes writes |
| Waiting | Waiters queue; cost is context switches and serialisation |
| Reentrancy | Avoid needing it: separate locked helpers |
| Slow inside | Never hold across I/O or callbacks |
| Read-write | Only for read-mostly, non-trivial reads |
| Sharding | Many locks for many keys; whole-structure ops get harder |
| Guidance | Short, named, ordered, measured |

### The whole answer, in one minute

> "A mutex lets one thread at a time into a critical section and makes its writes visible to the next thread that takes it; the lock guards specific data, and every access uses it. Waiters sleep, which costs context switches and serialises the section, so I keep critical sections short and never do I/O or call unknown code while holding one; the pattern is lock, copy or update, unlock, then do slow work. A reentrant lock lets the owner re-acquire, but I prefer public methods that lock and private helpers that assume the lock, which makes the contract clear. A read-write lock helps only when reads dominate and aren't trivially short; for contention I shard by key hash so unrelated keys use different locks, accepting that whole-map operations get harder and hot keys remain a bottleneck. I name each lock and what it guards, fix a global order if I ever take two, and I measure contention before optimising, since an uncontended lock costs only tens of nanoseconds."

### Reading the diagram

The final diagram has everything: three threads, the mutex and guarded state, two shards and the network call. **Every box here is a decision: why one lock, why sharded, why the slow call is outside.** Pick one box and say which rule from this step justifies how it's drawn.

### What an interviewer will push on

*"What rules do you follow when using locks?"* "Keep critical sections short and free of I/O and callbacks; name each lock and document what it guards; release with structured constructs; if I need two locks, define and follow a global order; and prefer queues, concurrent collections and atomics when they fit."

*"A lock is slowing us down. What do you do?"* "First measure wait and hold times to confirm it's the bottleneck. Then the cheapest fixes in order: shorten the critical section, reduce sharing, use a better structure, split the lock by key or by invariant, use a read-write lock or snapshot for read-mostly data. Lock-free techniques are the last resort."

> **New words**
> - **Lock order:** the fixed sequence in which multiple locks must be taken.
> - **Lock granularity:** how much data one lock covers.
> - **Contention profile:** measurements of lock waiting and holding.
> - **Off-CPU profile:** a view of where threads spend time waiting.
> - **Invariant (per lock):** the relationship among data a lock protects.

### Check yourself

**1. Name three rules for using locks well.**
Keep critical sections short; name each lock and what it guards; fix a global order when taking two locks (also: always release structurally, avoid I/O under the lock).

**2. Why measure before optimising a lock?**
An uncontended lock is almost free, so most locks never need replacing and "clever" fixes often add bugs for no gain.

**3. What is the cheapest fix for a hot lock?**
Shorten the critical section, moving slow work outside it.
