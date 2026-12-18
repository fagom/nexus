## 1
### Guard: one lock per invariant

Think of a **joint bank account** shared by a couple, with one rule: *the balance must equal the sum of all deposits minus withdrawals*. If both walk to different ATMs and withdraw at the same moment, each ATM checks "balance ₹10,000, withdraw ₹8,000, fine" and both pay out: ₹6,000 overdrawn. The bank's fix is a **lock** on the account: while one transaction is checking and updating, the other waits its turn. The important idea isn't "use a lock", it's **which lock guards which rule**.

The caption: *"Everything the rule involves is read and written under it."* The picture shows one box: `T1 (holds A)`.

### What a lock does

A lock (a **mutex**, short for mutual exclusion) lets one thread at a time into a protected region (a **critical section**). It also gives the memory-model guarantee from the last lesson: release hb the next acquire, so the next holder sees everything the previous one wrote.

```java
class Account {
    private long balance;                                    // the shared state
    private final Object lock = new Object();                // or use `this`

    void withdraw(long amount) {
        synchronized (lock) {                                // acquire; released automatically on exit, even on exception
            if (amount > balance) throw new InsufficientFundsException();
            balance -= amount;
        }
    }
    long balance() { synchronized (lock) { return balance; } }   // reads must be guarded too
}
```

Two options in Java:

| | `synchronized` | `ReentrantLock` |
|---|---|---|
| Syntax | Block or method modifier | Explicit `lock()` / `unlock()` in `try/finally` |
| Release | Automatic | You must call `unlock()` in `finally` |
| Timeout / try | No | `tryLock()`, `tryLock(2, SECONDS)` |
| Interruptible wait | No | `lockInterruptibly()` |
| Fairness | No | Optional (`new ReentrantLock(true)`) |
| Multiple wait queues | One (`wait/notify`) | Many `Condition`s |
| Reentrant | Yes | Yes |

```java
private final ReentrantLock lock = new ReentrantLock();
void withdraw(long amount) {
    lock.lock();
    try { ... } finally { lock.unlock(); }                 // never forget the finally
}
```

**Reentrant** means a thread already holding the lock can acquire it again (a synchronized method calling another synchronized method on the same object doesn't deadlock itself).

### One lock per invariant

An **invariant** is a rule that must always be true when no one is mid-update: "`from.balance + to.balance` is unchanged by a transfer", "`size` equals the number of items in the list", "`lower <= upper`". The design rule:

> **Every variable involved in an invariant must be guarded by the *same* lock, for every read and every write.**

Why *same*? If `balance` is guarded by lock A and `history` by lock B, no single thread holds both, so another thread can see the balance already reduced but the history not yet extended, which breaks "balance matches history". Why *every* access? One unguarded read (a "harmless" `getBalance()` without the lock) can observe a half-updated state and hand out a wrong number or, without visibility, a stale one.

A checklist for a shared class:

1. List the shared mutable fields
2. Group them by invariant
3. Pick one lock per group, and document it (`@GuardedBy("lock")`)
4. Take it for **every** access to those fields (reads, writes, iteration)
5. Don't let references to guarded mutable state **escape** (return a copy or an immutable view)

```java
class Roster {
    @GuardedBy("this") private final List<String> names = new ArrayList<>();
    synchronized void add(String n) { names.add(n); }
    synchronized List<String> snapshot() { return List.copyOf(names); }     // copy: the caller can't touch the guarded list
}
```

### Lock scope: small but complete

Hold the lock **long enough to keep the invariant true, no longer**:

```java
// too coarse: the network call blocks everyone
synchronized void process(Order o) {
    validate(o);
    var price = pricingService.quote(o);       // 200 ms remote call inside the lock!
    total += price;
}

// better: do slow things outside, update shared state inside
void process(Order o) {
    validate(o);
    var price = pricingService.quote(o);       // no lock held
    synchronized (this) { total += price; }    // short critical section
}
```

Holding a lock while doing I/O, calling unknown ("alien") code, or sleeping lets one slow operation stall every other thread that needs it, and invites deadlock (next step). Conversely, don't make the section so small that the invariant breaks: *check and act together* (`if (balance >= amt) balance -= amt`) must be in the same critical section.

### Read-write locks and stamped locks

If reads are 95% of the traffic, a plain mutex makes readers wait for each other pointlessly.

```java
private final ReentrantReadWriteLock rw = new ReentrantReadWriteLock();
Value get() { rw.readLock().lock(); try { return v; } finally { rw.readLock().unlock(); } }      // many readers at once
void set(Value n) { rw.writeLock().lock(); try { v = n; } finally { rw.writeLock().unlock(); } }  // exclusive
```

`StampedLock` adds **optimistic reads** (read without locking, then check whether a write happened meanwhile and retry if so), faster still but non-reentrant and easier to misuse. For read-mostly *references*, an immutable snapshot with a `volatile` field (last lesson) is often simpler and faster than any lock.

### Atomics: lock-free for single variables

A lock protects a *group* of variables. For **one** variable, an atomic class avoids locking:

```java
AtomicInteger inFlight = new AtomicInteger();
inFlight.incrementAndGet();
inFlight.compareAndSet(0, 1);
inFlight.updateAndGet(x -> Math.min(x + 1, 100));            // capped increment, atomically (the function must be side-effect free: it may rerun)
AtomicReference<Config> cfg = new AtomicReference<>(initial);
cfg.getAndUpdate(c -> c.withTimeout(5));
LongAdder hits = new LongAdder(); hits.increment(); hits.sum();   // contended counters
```

Rule of thumb: atomics for **one variable**, locks for **several variables that must change together**. Two atomics don't make an atomic pair.

### Lock-free is not "free"

- Under heavy contention CAS loops spin; throughput can drop below a lock's
- **ABA problem:** a value changes A→B→A between your read and your CAS, which succeeds though state changed (matters for linked structures; `AtomicStampedReference` adds a version)
- Lock-free algorithms are hard to write and verify: use the JDK's (`ConcurrentLinkedQueue`, `ConcurrentHashMap`, `LongAdder`) rather than inventing your own

### Measuring contention

A lock that is rarely contended is nearly free (~20 ns). Trouble starts when many threads want it at once: they park (a context switch, microseconds) and wake later. Tools: JFR's "Java Monitor Blocked" events, async-profiler's lock mode, thread dumps showing many `BLOCKED` threads on one monitor. Remedies in order: shorten the critical section, **split the lock** (separate locks for independent state, e.g. `ConcurrentHashMap` locks per bin), use atomics/adders, reduce sharing (per-thread accumulation merged at the end), or change the design (queue + single owner thread).

### Reading the diagram

One box: `T1 (holds A)`. **Thread T1 holds lock A: for as long as it does, no other thread can enter any region guarded by A, which is exactly what keeps A's invariant safe, and exactly what the next two boxes will turn against us.** Say which variables must share lock A in a class that keeps `items` and `totalPaise`.

### What an interviewer will push on

*"How do you protect a shared invariant?"* "Identify every variable the rule involves, guard all of them with one lock for every read and write, keep the critical section short and free of I/O, and don't let guarded mutable state escape. For a single variable I'd use an atomic."

*"synchronized versus ReentrantLock?"* "`synchronized` is simpler and releases automatically; `ReentrantLock` adds try-lock with timeout, interruptible acquisition, fairness and multiple conditions, at the price of a mandatory `unlock` in `finally`."

> **New words**
> - **Mutex / lock:** admits one thread at a time.
> - **Critical section:** code run while holding a lock.
> - **Invariant:** a rule that must hold whenever no update is in progress.
> - **Reentrant:** the same thread can reacquire the lock.
> - **Read-write lock:** many readers or one writer.
> - **Optimistic read:** read first, validate afterwards.
> - **ABA problem:** a value returns to its old state, hiding a change.
> - **Contention:** several threads wanting the same lock.

### Check yourself

**1. Why must even reads of guarded fields take the lock?**
An unguarded read may see a half-updated state or a stale value.

**2. When do atomics suffice instead of a lock?**
When the invariant involves a single variable.

## 2
### Cycle: deadlock

Locks solve one problem and create another. The caption: *"Two threads each hold what the other needs."* The picture adds `B (wants B)` and `T2 (holds B)`: `T1 → B ← T2`.

### The classic story

Two friends, Asha and Bala, each need a **pen and a notebook** to finish. Asha grabs the pen; at the same moment Bala grabs the notebook. Asha waits for the notebook; Bala waits for the pen. Both are polite, both are stuck, and nothing will ever change. That's **deadlock**: a set of threads each holding a resource and waiting for one held by another in the set, forever.

### The code

```java
class Bank {
    void transfer(Account from, Account to, long amount) {
        synchronized (from) {                      // lock source first
            synchronized (to) {                    // then destination
                from.debit(amount);
                to.credit(amount);
            }
        }
    }
}

// Thread 1:  transfer(accountA, accountB, 500)    locks A, then wants B
// Thread 2:  transfer(accountB, accountA, 300)    locks B, then wants A
```

Timeline:

```
T1: lock(A) ✓
T2: lock(B) ✓
T1: lock(B) → blocked (T2 has it)
T2: lock(A) → blocked (T1 has it)
          ↑ both wait forever
```

It works in every test where transfers happen one at a time, and freezes in production when two opposite transfers overlap by a few microseconds. A rare, timing-dependent freeze with **0% CPU use** and no error message is the signature.

### The four conditions (Coffman)

Deadlock requires **all four** at once. Break any one and it cannot occur.

| Condition | Meaning | Break it by |
|---|---|---|
| **Mutual exclusion** | A resource is held by one thread at a time | Use lock-free or immutable data where possible |
| **Hold and wait** | A thread holds one lock while requesting another | Acquire everything at once, or hold only one lock at a time |
| **No preemption** | A lock can't be taken away | Use `tryLock` with timeout and back off |
| **Circular wait** | A cycle of threads, each waiting for the next | **Impose a global lock order** (next step) |

### Other forms of "stuck"

| Problem | What happens | Typical cause |
|---|---|---|
| **Deadlock** | Threads blocked forever, 0% CPU | Cyclic lock acquisition |
| **Livelock** | Threads keep reacting to each other and make no progress, high CPU | Two polite threads both back off and retry in lockstep (two people in a corridor sidestepping the same way) |
| **Starvation** | A thread never gets the resource | Unfair locks, low priority, a flood of readers |
| **Thread-pool deadlock** | Tasks wait for sub-tasks queued behind them in the same full pool | A task `get()`s a future that needs a free worker of its own pool |
| **Lock-ordering with callbacks** | Calling "alien" code (a listener, overridable method) while holding a lock; that code takes another lock | Observer patterns, event buses |
| **Database deadlock** | Two transactions lock rows in opposite orders; the DB detects it and aborts one | Same shape; retry the aborted transaction |

### Thread-pool deadlock example

```java
ExecutorService pool = Executors.newFixedThreadPool(2);
Future<Integer> outer = pool.submit(() -> {
    Future<Integer> inner = pool.submit(() -> 42);      // queued: both workers might be busy
    return inner.get();                                   // waits for a worker that never frees up
});
// with 2 outer tasks running, both workers wait on inner tasks that cannot start
```

Fixes: separate pools for separate levels of work, never block a pool thread waiting on work in the same pool, use `CompletableFuture` composition (`thenCompose`) which doesn't block a thread, or an unbounded/work-stealing pool.

### Finding a deadlock

The JVM detects classic lock cycles. A **thread dump** (`jstack <pid>`, `jcmd <pid> Thread.print`, `kill -3`) ends with:

```
Found one Java-level deadlock:
=============================
"transfer-1":
  waiting to lock monitor 0x00007f8a (object 0x000000076ab..., a Account),
  which is held by "transfer-2"
"transfer-2":
  waiting to lock monitor 0x00007f8b (object 0x000000076ac..., a Account),
  which is held by "transfer-1"
```

Programmatically: `ThreadMXBean.findDeadlockedThreads()` (use in health checks to alert). Look at the stacks to see which line took the first lock. A dump of a hung service where dozens of threads are `BLOCKED` on one monitor and its owner is itself `WAITING` on another is the same story with more victims.

### Prevention techniques beyond ordering

1. **Hold one lock at a time.** Restructure so a critical section never needs two: copy data out under lock A, release, then act under lock B
2. **`tryLock` with timeout and retry/back-off:**

```java
boolean transfer(Account from, Account to, long amt) throws InterruptedException {
    long deadline = System.nanoTime() + TimeUnit.MILLISECONDS.toNanos(50);
    while (System.nanoTime() < deadline) {
        if (from.lock.tryLock()) {
            try {
                if (to.lock.tryLock()) {
                    try { from.debit(amt); to.credit(amt); return true; }
                    finally { to.lock.unlock(); }
                }
            } finally { from.lock.unlock(); }
        }
        Thread.sleep(ThreadLocalRandom.current().nextInt(1, 5));      // random back-off avoids livelock
    }
    return false;                                                      // caller decides: retry later, fail the request
}
```

3. **Don't call alien code while holding a lock:** invoke listeners after releasing, or on a snapshot
4. **Use higher-level tools** (concurrent collections, queues, actors/message passing) so application code seldom takes locks directly
5. **Timeouts on everything** so a stuck system fails visibly instead of hanging silently
6. **Single-writer design:** one thread owns the data and others send it messages

### Reading the diagram

Three boxes: `T1 (holds A)`, `B (wants B)` and `T2 (holds B)`. **The arrows show T1 holding A and wanting B while T2 holds B: the next box adds T2's want of A, which closes the loop.** Say which of Coffman's four conditions you would break by always taking locks in the same order.

### What an interviewer will push on

*"What is a deadlock and what are the conditions for it?"* "Threads blocked forever, each holding a lock another needs. It requires mutual exclusion, hold-and-wait, no preemption and circular wait; removing any one prevents it, most practically circular wait through a global lock order, or no hold-and-wait through tryLock with timeouts."

*"How would you debug a production freeze?"* "Take a few thread dumps with `jstack` or `jcmd`; the JVM reports lock cycles directly, and otherwise I look for threads blocked on the same monitor whose owner is itself waiting. Then fix the lock order or shorten critical sections."

> **New words**
> - **Deadlock:** threads waiting on each other forever.
> - **Livelock:** threads active but making no progress.
> - **Starvation:** a thread never gets its turn.
> - **Coffman conditions:** the four conditions needed for deadlock.
> - **Thread dump:** a snapshot of all threads' states and locks.
> - **`tryLock`:** attempt a lock without waiting forever.
> - **Alien method:** code you don't control called under a lock.
> - **Back-off:** waiting a random time before retrying.

### Check yourself

**1. What is the visible symptom of a deadlock?**
The affected threads hang forever with no CPU use and no error.

**2. Why can a thread pool deadlock without any explicit locks?**
Tasks block waiting on sub-tasks queued in the same, fully busy pool.

## 3
### Order: always the same way

The cure for the cycle. The caption: *"Acquire locks in a fixed order and the cycle cannot form."* The picture's last box: `A (wants A)`, the edge that would close the cycle but no longer can.

### The rule

If **every thread acquires locks in the same global order**, a cycle is impossible. Proof in one line: suppose locks are ranked 1, 2, 3, … and each thread only ever requests a lock ranked higher than any it already holds. A cycle would need some thread to wait for a lower-ranked lock than one it holds, which the rule forbids.

Back to the bank:

```java
void transfer(Account from, Account to, long amount) {
    Account first  = from.id() < to.id() ? from : to;          // order by a stable, unique key
    Account second = first == from ? to : from;
    synchronized (first) {
        synchronized (second) {
            from.debit(amount);
            to.credit(amount);
        }
    }
}
// Thread 1: transfer(A, B)  →  locks A then B
// Thread 2: transfer(B, A)  →  also locks A then B   (B waits for A; no cycle)
```

Whichever direction the money moves, both threads lock the lower-id account first. Thread 2 waits for A while holding nothing, T1 finishes and releases, then T2 proceeds. Same answer, no freeze.

### Choosing the ordering key

| Key | Notes |
|---|---|
| A unique **business id** (account number, primary key) | Best: stable, meaningful, same across machines |
| `System.identityHashCode(obj)` | Works for arbitrary objects, but **collisions are possible**: add a tie-breaking lock (a global "tie" lock taken first when hashes are equal) |
| Lock **level/rank** by layer | "Never take a lower-level lock while holding a higher one": document it as an architecture rule |
| Alphabetical name | Fine if names are unique and immutable |

Edge case: `transfer(A, A, ...)` (same account): the order logic must not lock twice in a way that breaks; with reentrant locks it's fine, otherwise special-case it.

### Ordering across a codebase

A fixed order is easy for one method and hard across a system, because locks are taken in different classes by different people. Practices:

1. **Document the hierarchy**: "`OrderLock` before `InventoryLock` before `AuditLock`"
2. **Keep lock-holding code local:** if a method takes lock A and calls `other.doThing()` which takes lock B, the order A→B is now a hidden rule; surface it in the Javadoc
3. **Avoid calling alien/overridable methods under a lock**
4. **Prefer one lock for the whole related set** when contention allows: a single lock can't deadlock with itself (coarser, but simpler)
5. **Use lock-ordering tools**: some static analysers and runtime checks (e.g. Error Prone's `LockMethodChecker`, tests with a lock-order-recording wrapper) detect inverted acquisition
6. **Test with stress and timeouts**: a test that runs 1,000 opposite transfers concurrently and fails if not finished in 5 seconds catches inversions

```java
@Test @Timeout(10)
void oppositeTransfersDoNotDeadlock() throws Exception {
    var a = new Account(1, 1_000); var b = new Account(2, 1_000);
    var pool = Executors.newFixedThreadPool(8);
    var tasks = new ArrayList<Callable<Void>>();
    for (int i = 0; i < 10_000; i++) {
        boolean flip = i % 2 == 0;
        tasks.add(() -> { bank.transfer(flip ? a : b, flip ? b : a, 1); return null; });
    }
    pool.invokeAll(tasks).forEach(f -> assertDoesNotThrow(() -> f.get()));
    assertEquals(2_000, a.balance() + b.balance());             // the invariant: money is conserved
}
```

### Alternatives to ordering

| Approach | Idea | Trade-off |
|---|---|---|
| **Single lock** for the related state | No second lock to wait for | Less parallelism |
| **tryLock + back-off + retry** | Never block while holding a lock | Complexity, possible livelock without randomisation |
| **Lock-free / atomics** | No locks | Hard to write; single-variable only |
| **Optimistic concurrency** (version number, `UPDATE ... WHERE version = ?`) | Detect conflict at commit and retry | Wasted work under high conflict |
| **Message passing / actor** | One thread owns the account and processes commands | Different architecture; eventual consistency |
| **Database transactions** | `SELECT ... FOR UPDATE` rows in a consistent order (`ORDER BY id`) | Same ordering rule, at the DB level; the DB will also detect and abort deadlocks |
| **Partition / shard** | Each shard has one owner | Cross-shard operations need sagas |

The same ordering rule applies in SQL: update rows in a deterministic order (`ORDER BY id`) in every transaction, or accept deadlock errors and retry them.

### A systematic design checklist

1. Prefer **no shared mutable state**: immutability, thread confinement, message passing
2. If sharing is needed, use **well-tested concurrent classes** (`ConcurrentHashMap`, `BlockingQueue`, atomics)
3. Where locks are needed, **one lock per invariant**, small critical sections, no I/O or alien calls under lock
4. If a thread needs two locks, **define and enforce a global order**
5. Put **timeouts** on lock acquisition and blocking waits; fail visibly
6. **Monitor:** expose thread counts, queue sizes and a deadlock-detector health check; keep `jstack` handy
7. **Test** with stress tests and timeouts, and run with different core counts

### The whole answer, in one minute

> "I guard each invariant with one lock, taken for every read and write of the variables it covers, with short critical sections and no I/O or alien calls inside; single variables use atomics, and read-mostly state uses immutable snapshots. Deadlock needs four conditions, mutual exclusion, hold and wait, no preemption and circular wait, and the practical cure is to break circular wait: acquire locks in a fixed global order, such as by account id, so a cycle cannot form. Where ordering is impractical I use `tryLock` with timeouts and randomised back-off, a single coarser lock, or a single-owner design, and the same ordering rule applies to rows in database transactions. I detect problems with thread dumps, deadlock health checks and stress tests with timeouts."

### Reading the diagram

Four boxes: `T1 (holds A)`, `B (wants B)`, `T2 (holds B)` and `A (wants A)`. **The four boxes form the deadly ring: with a fixed order, T2 would never hold B while wanting A, because it would have taken A first, so the ring cannot close.** Say which account each thread locks first in the corrected `transfer`.

### What an interviewer will push on

*"How do you prevent deadlock?"* "Break one of the four conditions; most commonly by acquiring locks in a consistent global order so there is no circular wait. For example transfers lock the lower account id first. Otherwise use tryLock with timeouts, hold only one lock at a time, or avoid locks with a single-owner design."

*"How would you test for deadlocks?"* "A stress test that runs many concurrent operations in opposite orders with a timeout, asserting both completion and that invariants such as total money are preserved; plus thread dumps and a `ThreadMXBean` check in production."

> **New words**
> - **Global lock order:** a fixed ranking for acquiring locks.
> - **Lock hierarchy:** layers whose locks may only be taken top-down.
> - **`identityHashCode`:** an object's identity-based hash, not unique.
> - **Optimistic concurrency:** detect conflicts at commit and retry.
> - **Actor / single-owner:** one thread owns the state and handles messages.
> - **`SELECT ... FOR UPDATE`:** a SQL row lock.
> - **`@Timeout`:** JUnit's per-test time limit.
> - **Saga:** a sequence of local transactions with compensations.

### Check yourself

**1. Why does locking the lower id first stop the transfer deadlock?**
Both opposite transfers request the same lock first, so neither can hold the second while the other waits for the first.

**2. What is the SQL equivalent of a global lock order?**
Updating rows in a deterministic order, such as `ORDER BY id`, in every transaction.
