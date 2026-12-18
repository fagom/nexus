## 1
### Problem: caches and reordering

Imagine **two clerks in a bank sharing a ledger, each with a private notepad**. Clerk A updates the ledger entry for "account balance" but, to save walking, writes the new value first on her notepad and only copies it to the ledger later. Clerk B glances at the ledger and sees the old balance, though A "already did it". Neither clerk is lying: they are working from different copies at different moments. Modern computers are exactly like this, and Java threads inherit it. The **Java Memory Model (JMM)** is the rulebook that says when one thread is *guaranteed* to see another's writes.

The caption: *"Compilers and CPUs may reorder and delay writes."* The picture shows one box: `writer (data then flag)`.

### A bug that looks impossible

```java
class Handoff {
    int data = 0;
    boolean ready = false;

    void writer() {           // thread 1
        data = 42;
        ready = true;
    }
    void reader() {           // thread 2
        while (!ready) { }    // wait for the flag
        System.out.println(data);    // prints 42, right?
    }
}
```

On real hardware this program can:

1. **Spin forever.** The reader's loop reads `ready` once, keeps it in a CPU register, and never rechecks, because as far as a single thread can tell nothing in the loop changes it. The JIT compiler may legally transform it into `if (!ready) while (true) {}`
2. **Print 0.** The writer's two stores may become visible to the reader **in the opposite order**: `ready = true` arrives first, `data = 42` later

Neither outcome violates the rules, because **without synchronisation, Java makes no promise** that one thread sees another's writes, or sees them in order.

### Why: three layers that "cheat" for speed

| Layer | The optimisation | Effect on other threads |
|---|---|---|
| **Compiler / JIT** | Reorders independent statements, keeps variables in registers, hoists reads out of loops | A read may never be repeated; writes may be reordered |
| **CPU** | **Store buffers**: a write goes into a small private queue and reaches the cache later; out-of-order execution | Another core doesn't see the write yet |
| **Cache hierarchy** | Each core has private L1/L2 caches; coherence protocols sync them, but not instantly or in program order | Different cores briefly hold different values |

Rough latencies show why hardware does this: a register access ~0.3 ns, L1 cache ~1 ns, main memory ~80–100 ns. Waiting for every write to reach shared memory would make a program roughly 100× slower, so CPUs defer and batch.

The rule hardware and compilers follow is **as-if-serial**: reorderings are allowed so long as a **single thread** can't tell the difference. The trouble starts when a *second* thread watches.

### Visibility, ordering, atomicity

Three separate problems are tangled in concurrent code:

| Problem | Question | Example failure |
|---|---|---|
| **Visibility** | Does thread B ever see what thread A wrote? | Stale flag, infinite loop |
| **Ordering** | If A writes X then Y, does B see Y without X? | Reads the flag but old data |
| **Atomicity** | Can another thread see a half-done compound action? | `count++` losing updates |

The memory model answers the first two through **happens-before**; atomicity needs locks or atomic classes (step 3).

### Happens-before: the one idea to remember

The JMM defines a partial order called **happens-before** (`hb`). If action A *happens-before* action B, then:

- A's effects (all writes) are **visible** to B, and
- A is **ordered** before B as far as B can tell.

Without a happens-before edge between a write and a read, the read may see the old value, the new value, or (for non-volatile `long`/`double` on some old JVMs) torn bits: all legal.

The edges that exist:

| Rule | Edge |
|---|---|
| **Program order** | Within one thread, each action hb the next one in code order |
| **Monitor lock** | An **unlock** of a monitor hb every later **lock** of that same monitor (`synchronized`) |
| **Volatile** | A **write** to a volatile variable hb every later **read** of it |
| **Thread start** | `t.start()` hb every action in `t` |
| **Thread termination** | Every action in `t` hb `join()` returning (or `isAlive()` false) |
| **Executor / concurrent classes** | Submitting a task hb its execution; a `Future`'s task hb `get()`; putting into a concurrent collection hb retrieving it |
| **Transitivity** | If A hb B and B hb C, then A hb C |
| **Final fields** | Correctly constructed `final` fields are visible to any thread that sees the object reference |

That's why `join()` made `result` visible in the previous lesson: termination hb join-return.

### A timeline of the failure

```
Core 1 (writer)                      Core 2 (reader)
 data = 42    → store buffer          ...
 ready = true → store buffer          reads ready from its cache → false  (old)
 [buffer drains: ready first!]        reads ready → true
                                      reads data  → 0          ← the writes arrived out of order
 [data reaches cache]
```

Nothing is broken; there simply was no happens-before edge between the writer's stores and the reader's loads.

### Where this bites in real systems

- **Double-checked locking** without `volatile`: another thread sees a non-null reference to a half-constructed object
- **Stop flags** (`boolean running`) that never become visible, so a "stopped" worker spins forever
- **Config reloads** where readers see a mix of old and new fields
- **Caches and lazy init** read racily
- **Tests that pass on a laptop** and fail on a 64-core production host (stronger memory ordering on x86 hides bugs that appear on ARM, which has weaker ordering; Apple Silicon and Graviton servers are ARM)
- Bugs that vanish under a debugger or when adding `System.out.println` (printing synchronises, changing the timing and the ordering)

### Reading the diagram

One box: `writer (data then flag)`. **The writer's two statements are in a fixed order in the code, but nothing forces other threads to see them in that order: the picture's next boxes add what *does*.** Say which of the three problems (visibility, ordering, atomicity) causes the reader to print 0.

### What an interviewer will push on

*"Why might one thread not see another's write?"* "Compilers can keep values in registers or reorder statements, and CPUs buffer writes and have per-core caches, all permitted as long as a single thread can't tell. Without a happens-before relationship, such as a lock, a volatile or a thread join, the Java Memory Model doesn't guarantee another thread sees the write, or sees writes in order."

*"What is happens-before?"* "It's the JMM's ordering guarantee: if action A happens-before B, A's writes are visible to B and ordered before it. It comes from program order, monitor unlock and lock, volatile write and read, thread start and join, and is transitive."

> **New words**
> - **Java Memory Model (JMM):** the rules for cross-thread visibility and ordering.
> - **Visibility:** whether a write can be seen by another thread.
> - **Reordering:** executing or exposing operations in a different order.
> - **Store buffer:** a CPU queue of pending writes.
> - **Happens-before:** an ordering that guarantees visibility.
> - **As-if-serial:** reordering allowed if one thread can't tell.
> - **Cache coherence:** hardware keeping core caches consistent.
> - **Data race:** conflicting access without happens-before.

### Check yourself

**1. What are the two ways the reader in the example can go wrong?**
It can spin forever (never sees `ready`) or see `ready` true but `data` still 0 (reordering).

**2. Does a `join()` return create a happens-before edge?**
Yes: everything the joined thread did hb the return of `join`.

## 2
### Publish: volatile as a gate

The fix for the bug in step 1. The caption: *"Writing a volatile publishes everything written before it."* The picture adds `volatile (barrier)` and `reader (sees flag)`: `writer → volatile → reader`.

### `volatile`

```java
class Handoff {
    int data = 0;
    volatile boolean ready = false;       // the only change

    void writer() {
        data = 42;                         // (1) ordinary write
        ready = true;                      // (2) volatile write: publishes (1) too
    }
    void reader() {
        while (!ready) { }                 // volatile read: always fetches the current value
        System.out.println(data);          // guaranteed: 42
    }
}
```

What the JMM promises for a volatile field:

1. **Visibility:** a read of `ready` sees the latest write by any thread (no stale register or cache copy)
2. **Ordering / publication:** a volatile **write** happens-before every later **read** of that variable, and everything the writer did *before* the write (including the plain write `data = 42`) is visible to a reader that *sees* the new value
3. The compiler and CPU may not reorder ordinary accesses across it in a way that would break (2)

Think of it as a **gate with a guard**: before the guard lets the flag through, everything written earlier is flushed; after seeing the flag, the reader is guaranteed to see all that was flushed.

```
writer:  data = 42  →  [release fence]  →  ready = true (volatile write)
reader:  sees ready == true (volatile read)  →  [acquire fence]  →  reads data  →  42
```

Behind the scenes the JIT emits memory barrier instructions (on x86 a locked instruction or `mfence` after volatile stores; on ARM `dmb` variants). The cost is small but real: tens of cycles per volatile write, and it prevents some optimisations; volatile **reads** are nearly free on x86.

### When `volatile` is the right tool

| Use | Example |
|---|---|
| **A stop / state flag** written by one thread, read by others | `volatile boolean running` |
| **Safe publication of an immutable object** | `volatile Config current;` replaced by a new `Config` instance each reload |
| **Double-checked locking** for lazy singletons | `private static volatile Instance inst;` |
| **A status read frequently, written rarely** | `volatile State state` |

Safe publication pattern:

```java
class ConfigHolder {
    private volatile Config current = Config.load();                      // immutable Config
    Config get() { return current; }                                       // readers: lock-free
    void reload() { current = Config.load(); }                             // writer swaps the whole reference
}
```

Readers always see a **complete** `Config`, old or new, never a mixture, because the object is immutable and the reference is volatile. This one pattern (**immutable snapshot + volatile reference**) solves a large share of real-world sharing problems with no locks.

### Double-checked locking, done right

```java
class Registry {
    private static volatile Registry instance;       // volatile is REQUIRED
    static Registry get() {
        Registry r = instance;                        // read once into a local
        if (r == null) {
            synchronized (Registry.class) {
                r = instance;
                if (r == null) instance = r = new Registry();
            }
        }
        return r;
    }
}
```

Without `volatile`, `instance = new Registry()` may be reordered into: allocate memory, **assign the reference**, then run the constructor. Another thread could see a non-null `instance` pointing to a **half-constructed** object, a famously subtle bug. (Simpler alternatives: the **initialisation-on-demand holder** idiom with a static nested class, an `enum` singleton, or just a Spring bean.)

### What volatile does NOT do

```java
volatile int counter;
void increment() { counter++; }             // NOT atomic!
```

`counter++` is three steps: read, add one, write. Two threads can both read 5 and both write 6, losing an update. Volatile guarantees each individual read or write is visible and ordered; it does **not** make a **read-modify-write** sequence indivisible. That is step 3.

### `synchronized` also gives visibility

```java
synchronized void set(int v) { data = v; }           // unlock hb later lock
synchronized int get() { return data; }              // sees the latest value
```

Leaving a `synchronized` block flushes writes; entering one refreshes. So a lock gives you **visibility and mutual exclusion**, while `volatile` gives only visibility and ordering. If you use a lock everywhere a variable is touched, you don't need `volatile` on it too.

### `final` fields: the free publication

```java
class Money {
    private final long paise;
    private final String currency;
    Money(long paise, String currency) { this.paise = paise; this.currency = currency; }
}
```

The JMM guarantees that, once the constructor finishes, any thread that obtains a reference to a `Money` (even through a data race) sees its `final` fields correctly initialised. That's one more reason immutable classes (records) are the easiest to share between threads. Warning: don't let `this` **escape** from the constructor (registering it as a listener, starting a thread in it), or another thread may see it before construction completes.

### Safe publication: ways to hand an object to another thread

1. Initialise it in a **static initialiser**
2. Store the reference in a **volatile** field or an `AtomicReference`
3. Store it in a **final** field of a properly constructed object
4. Guard it with a **lock** (writer and reader both synchronise on the same monitor)
5. Pass it through a thread-safe **concurrent collection** or `BlockingQueue`, `Future`, executor submission (each has the hb edge built in)

Anything else (assigning to a plain field and hoping) is an unsafe publication.

### Reading the diagram

Three boxes: `writer (data then flag)`, `volatile (barrier)` and `reader (sees flag)`. **The barrier sits between the two threads: everything the writer did up to the volatile write travels with it, so a reader that sees the flag also sees the data.** Say what would be visible to the reader if only `data` were volatile and `ready` were not.

### What an interviewer will push on

*"What does `volatile` guarantee?"* "Reads always see the most recent write, and a volatile write happens-before later reads of the same variable, so everything written before the volatile write is visible after the read. It also stops reordering around it, but doesn't make compound actions like `count++` atomic."

*"Why is `volatile` needed in double-checked locking?"* "Without it the constructor's writes and the reference assignment can be reordered, so another thread may see a non-null reference to a partially built object. `volatile` forbids that reordering and publishes the object safely."

> **New words**
> - **`volatile`:** a field whose reads and writes are visible and ordered across threads.
> - **Memory barrier (fence):** an instruction constraining reordering.
> - **Safe publication:** making an object visible to other threads correctly.
> - **Immutable snapshot:** an unchangeable object replaced as a whole.
> - **Double-checked locking:** checking before and after taking a lock.
> - **Escape (of `this`):** exposing an object before construction ends.
> - **Initialisation-on-demand holder:** a lazy singleton via a nested class.
> - **`AtomicReference`:** a reference with atomic operations.

### Check yourself

**1. Why is the reader guaranteed to see `data == 42` once `ready` is volatile?**
The volatile write to `ready` happens-before the read that sees it, carrying the earlier write to `data` along.

**2. Which pattern gives lock-free, consistent reads of a changing configuration?**
An immutable config object held in a volatile reference that is swapped whole.

## 3
### Atomicity: visibility is not enough

The last gap. The caption: *"Compound actions still need a lock or an atomic."* The picture's last box: `data (visible)`, which is the visible state that can still be wrong.

### The lost update

```java
class Counter {
    private volatile long count = 0;           // visible to everyone...
    void hit() { count++; }                    // ...but the increment is NOT indivisible
    long get() { return count; }
}
```

Run `hit()` from 4 threads, 1,000,000 times each: the expected total is 4,000,000. A typical run prints something like **3,1xx,xxx**, and a different wrong number each time.

Why: `count++` compiles to three steps:

```
1. load  count  → temp        (read)
2. temp + 1     → temp        (modify)
3. store temp   → count       (write)
```

An interleaving that loses an update:

```
Thread A: load 5
Thread B: load 5
Thread A: add → 6, store 6
Thread B: add → 6, store 6      ← both did an increment; the count rose by only 1
```

Each read and write was individually visible; the **sequence** was not indivisible. This is a **race condition** on a **read-modify-write**.

### Compound actions that need atomicity

| Pattern | Hidden steps | Failure |
|---|---|---|
| `count++`, `total += x` | read, modify, write | Lost update |
| **check-then-act**: `if (!map.containsKey(k)) map.put(k, v)` | check, then act | Two threads both insert; second overwrites |
| **read-then-write** on two fields: `balance -= x; log.add(...)` | two separate updates | Observers see them half-done |
| **lazy init**: `if (x == null) x = create();` | check, then assign | Two instances created |
| Transfer: `from.balance -= a; to.balance += a;` | two accounts | Money vanishes or doubles mid-way |
| Iterating a list while another thread modifies it | many steps | `ConcurrentModificationException` or garbage |

### Fix 1: make the compound action exclusive with a lock

```java
class Counter {
    private long count;                            // no volatile needed: the lock gives visibility too
    synchronized void hit() { count++; }
    synchronized long get() { return count; }
}
```

Only one thread at a time can be inside any `synchronized` method of one `Counter`, and lock release/acquire gives happens-before, so everyone sees the latest value. Cost: threads queue up at the lock. Uncontended lock acquisition costs ~20 ns; heavy contention makes threads **block**, with context switches costing microseconds each.

Use `ReentrantLock` when you need timeouts (`tryLock(1, SECONDS)`), interruptibility, fairness options or multiple conditions; use `synchronized` for simple cases (can't forget to unlock).

### Fix 2: use an atomic class (lock-free)

```java
class Counter {
    private final AtomicLong count = new AtomicLong();
    void hit() { count.incrementAndGet(); }          // one indivisible hardware operation
    long get() { return count.get(); }
}
```

`AtomicLong` uses the CPU's **compare-and-swap (CAS)** instruction: "set the value to NEW only if it is still OLD, and tell me whether it worked". A retry loop makes any update atomic without a lock:

```java
// what updateAndGet does conceptually
long old, next;
do {
    old = value.get();            // read
    next = f(old);                // compute
} while (!value.compareAndSet(old, next));      // if someone changed it meanwhile, retry
```

No thread ever blocks or gets descheduled holding a lock; losers just retry. Under *very* high contention (dozens of threads hammering one counter) the retries pile up; use **`LongAdder`**, which spreads updates over several cells and sums on read, giving several times the throughput for pure counting (statistics, metrics).

| Tool | Best for |
|---|---|
| `AtomicInteger/Long/Boolean/Reference` | A single variable with compound updates |
| `LongAdder` / `DoubleAdder` | Highly contended counters, read rarely |
| `ConcurrentHashMap.merge/compute/putIfAbsent` | Atomic per-key map updates |
| `synchronized` / `ReentrantLock` | Several variables that must change together (an invariant) |
| `ReadWriteLock` / `StampedLock` | Many readers, rare writers |
| Immutable snapshot + `volatile`/`AtomicReference` | Read-mostly shared state |
| Confinement: don't share | Thread-local or single-owner data, message passing |

### Check-then-act, fixed

```java
// racy
if (!cache.containsKey(key)) cache.put(key, load(key));

// atomic: one operation, load runs at most once per key
cache.computeIfAbsent(key, k -> load(k));            // ConcurrentHashMap

// racy lazy init
if (conn == null) conn = open();
// safe: the holder idiom, a lock, or AtomicReference.updateAndGet
```

Using a thread-safe class doesn't make a *sequence* of its calls atomic: `map.get` followed by `map.put` on a `ConcurrentHashMap` still has a gap between them; use its atomic compound methods.

### Invariants spanning several variables

```java
class Range {                        // invariant: lower <= upper
    private final AtomicInteger lower = new AtomicInteger(0);
    private final AtomicInteger upper = new AtomicInteger(10);
    void setLower(int v) { if (v > upper.get()) throw new IllegalArgumentException(); lower.set(v); }   // RACY
}
```

Two atomics don't make a pair atomic: another thread may set `upper` between the check and the set, breaking `lower <= upper`. The rule: **all variables of one invariant must be guarded by the same lock** (or held together in one immutable object swapped atomically). That's the "one lock per invariant" idea of the next lesson.

### Testing and finding races

- Races are **timing-dependent** and often invisible in small tests; run with many threads and iterations (`jcstress`, the JDK's concurrency stress tool, targets memory-model effects precisely)
- Use **thread sanitiser-like** tools (IntelliJ's analysis, SpotBugs, ErrorProne annotations such as `@GuardedBy` with checks)
- Document the policy: annotate fields with `@GuardedBy("lock")`
- Prefer designs that avoid shared mutable state entirely: immutability, message passing, thread confinement, per-thread data merged at the end

### The whole answer, in one minute

> "The Java Memory Model doesn't guarantee that one thread sees another's writes: compilers and CPUs reorder and buffer writes, and cores have private caches. What it does guarantee follows happens-before edges: unlock then lock of the same monitor, volatile write then read, thread start and join, and safe hand-off through concurrent collections and executors. `volatile` gives visibility and ordering, so a volatile flag publishes everything written before it, which is why it fixes stop flags and safe publication of immutable snapshots, and is required in double-checked locking. But visibility isn't atomicity: `count++` is a read, modify and write that loses updates, so compound actions need a lock, an atomic class built on compare-and-swap, a `LongAdder` for hot counters, or atomic map operations like `computeIfAbsent`. Every variable in one invariant must share one guard, and the best option is to share less, with immutable objects."

### Reading the diagram

Four boxes: `writer (data then flag)`, `volatile (barrier)`, `reader (sees flag)` and `data (visible)`. **The data is visible at the end, which fixes visibility and ordering, but nothing in this picture stops two writers from interleaving their read-modify-write steps: that needs a lock or an atomic.** Say which tool you would use for a request counter incremented by 64 threads.

### What an interviewer will push on

*"Is `volatile int count; count++` thread-safe?"* "No. Volatile makes each read and write visible, but the increment is read, add and write, so two threads can read the same value and lose an update. Use `AtomicInteger`, `LongAdder` for heavy contention, or a lock."

*"How does `AtomicInteger` work without a lock?"* "It uses the CPU's compare-and-swap: read the value, compute the new one, and swap it in only if the value is unchanged, retrying otherwise. Threads never block, but retries can pile up under extreme contention, where `LongAdder` helps."

> **New words**
> - **Atomic:** indivisible; no other thread sees a half-done state.
> - **Race condition:** result depends on thread timing.
> - **Read-modify-write:** a sequence like `count++`.
> - **Check-then-act:** testing a condition and acting on it non-atomically.
> - **Compare-and-swap (CAS):** conditional atomic update by hardware.
> - **`LongAdder`:** a striped counter for high contention.
> - **Invariant:** a rule relating several variables.
> - **`@GuardedBy`:** annotation naming the lock that protects a field.

### Check yourself

**1. Why does a `volatile long` counter lose increments?**
`count++` is three steps (read, add, write) and threads can interleave between them.

**2. Which `ConcurrentHashMap` method replaces `containsKey` then `put`?**
`computeIfAbsent` (or `putIfAbsent`), which does the check and the insert atomically.
