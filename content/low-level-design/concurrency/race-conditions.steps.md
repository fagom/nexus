## 1
### Shared: two threads, one counter

Imagine the likes counter on a popular video. Two viewers, Anjali and Bharat, tap the heart at almost the same moment. The counter shows 7. Each tap should add one, so the counter should read 9. Most of the time it does. Occasionally it reads **8**, and a like has silently vanished. Nobody saw an error. That is a **race condition**: a bug where the result depends on the exact timing of concurrent steps.

### The code that looks harmless

```python
likes = 7

def tap():
    global likes
    likes = likes + 1          # or: likes += 1
```

Two threads call `tap()`. The caption: *"Both want to add one. The source line looks like a single operation."* To a human, `likes = likes + 1` is **one thing**. To the machine it's three:

```
1. READ    the current value of likes into a register     (7)
2. ADD     one to the register                            (8)
3. WRITE   the register back into likes                   (8)
```

This is a **read-modify-write** sequence. Between steps 1 and 3 the value in the register is a **stale copy**: it no longer reflects the shared variable if someone else changed it in the meantime.

### The picture

Three boxes: `thread A`, `thread B` and `count = 7`, with arrows `a>v` and `b>v`. **Two threads reach for the same value.** That single shared box is the whole problem. If only one thread touched it, or if the value never changed, there would be nothing to worry about.

### Where the same shape hides

The counter is the classic, but this shape appears whenever one thread **reads a value, computes from it, and writes back**, while another thread may change it in between:

| Everyday code | The read-modify-write inside |
|---|---|
| `balance = balance - 500` | Read balance, subtract, write back |
| `stock -= qty` | Read stock, subtract, write |
| `total += item.price` | Read total, add, write |
| `ids.next_id += 1` | Read, add, write: two requests may get the **same id** |
| `cache[key] = cache.get(key, 0) + 1` | Read, add, write |
| `if seats > 0: seats -= 1` | Read, check, write (two bookings for one seat) |

Each is a place where a lost update, a double sale or a duplicate id can quietly appear.

### Why not "just one line"

Programmers often reason, "it's one line, so it can't be interrupted." But the **unit of interruption is the machine instruction** (or, in Python, the bytecode), not your source line. A single source line can compile to many instructions, and the scheduler may switch threads between any two of them.

```python
>>> import dis
>>> dis.dis("likes = likes + 1")
  LOAD_NAME   likes
  LOAD_CONST  1
  BINARY_OP   +
  STORE_NAME  likes
```

Four bytecodes. Another thread can run after any of them.

### A quick experiment you can run

```python
import threading

count = 0
def work():
    global count
    for _ in range(1_000_000):
        count += 1

ts = [threading.Thread(target=work) for _ in range(4)]
[t.start() for t in ts]; [t.join() for t in ts]
print(count)           # you'd expect 4_000_000
```

On many machines and Python versions, this prints something like `2_913_447`, less than 4,000,000, and a different number every run. (On some versions or lightly loaded machines you might see 4,000,000 and wrongly conclude it's safe. See step 3 for why that is a trap.)

### What a race condition is, precisely

A **race condition** exists when the correctness of a program depends on the relative timing or interleaving of operations in several threads. A narrower, mechanical term, a **data race**, means: two threads access the same memory location at the same time, at least one is a write, and there's no synchronisation between them. Data races are *one cause* of race conditions; check-then-act errors (step 4) can occur even when every individual access is synchronised.

### Reading the diagram

`thread A` and `thread B` both point at `count = 7`. **The arrows say "both read and write this"; the diagram has no ordering at all.** Before the next step, write down on paper the three machine steps for each thread and think about how they could be interleaved.

### What an interviewer will push on

*"What is a race condition?"* "A bug where the result depends on the timing of concurrent operations. The classic case is two threads doing read-modify-write on a shared variable: the increment looks like one operation but is a read, an add and a write, and they can interleave."

*"Is `count += 1` atomic?"* "No. It is a load, an add and a store, and another thread can run between any two of them, so an update can be lost unless I use a lock or an atomic operation."

> **New words**
> - **Race condition:** a bug that depends on the timing of concurrent steps.
> - **Data race:** unsynchronised access to the same location, with at least one write.
> - **Read-modify-write:** reading a value, computing a new one, and writing it back.
> - **Lost update:** one thread's write overwritten by another's stale write.
> - **Atomic:** happening as one indivisible step.

### Check yourself

**1. What are the three machine steps inside `likes = likes + 1`?**
Read the value, add one, write the result back.

**2. Name two other everyday statements with the same shape.**
For example `balance -= 500`, `stock -= qty`, or `next_id += 1`.

## 2
### Interleave: read, then write

Now watch the failure happen, one step at a time. The caption: *"Each reads 7, computes 8 and writes 8. One increment has vanished."*

### The unlucky schedule

Start with `count = 7`. Both threads run `count = count + 1`. Number the steps: R (read), A (add), W (write).

```
time │ Thread A                Thread B                 count (shared)
─────┼──────────────────────────────────────────────────────────────
 1   │ R: reads 7                                       7
 2   │                         R: reads 7               7
 3   │ A: 7 + 1 = 8                                     7
 4   │                         A: 7 + 1 = 8             7
 5   │ W: writes 8                                      8
 6   │                         W: writes 8              8     ← should be 9
```

**Two increments were requested; the counter went up by one.** Thread B's read at time 2 happened *before* Thread A's write at time 5, so B computed from a stale 7. B's write then **overwrote** A's result instead of building on it. A's increment is gone, with no error and no trace.

The picture shows exactly this: `read 7` for A (`a>la`), `read 7` for B (`b>lb`), and `both write 8` (`v>wr`), from the shared value.

### A lucky schedule

The same code, a different timing:

```
time │ Thread A                Thread B                 count
─────┼─────────────────────────────────────────────────────────
 1   │ R: reads 7                                       7
 2   │ A: 8                                             7
 3   │ W: writes 8                                      8
 4   │                         R: reads 8               8
 5   │                         A: 9                     8
 6   │                         W: writes 9              9     ✓
```

Here B starts after A finishes, so the answer is right. **The code is identical; only the timing differs.** That's what makes races so slippery: the program is correct under *some* schedules and wrong under others.

### How many schedules fail?

Each thread has 3 steps (R, A, W). The number of ways to interleave two sequences of 3 steps is `C(6, 3) = 20` schedules. I enumerated all 20 with a small script and replayed each one:

- **Correct (final = 9):** only the **2** fully sequential schedules, A's three steps then B's, or B's then A's
- **Wrong (final = 8):** the other **18**, which is every schedule where the second thread reads before the first thread has written

So 90% of the possible orderings lose an update. In practice you rarely see it because the real scheduler almost always lets one thread finish its few nanoseconds of work before switching (the next step explains why), not because the bad orderings are uncommon in the abstract.

### What "lost update" means in different clothes

| System | The same interleaving |
|---|---|
| Two threads on a counter | Both read 7, both write 8 |
| Two ATMs withdrawing from one balance | Both read ₹10,000, both withdraw ₹6,000, both write ₹4,000: **₹12,000 withdrawn from a ₹10,000 account** |
| Two web requests updating a profile | Each loads the old row, changes a different field, saves the whole row: the second save erases the first's change |
| Two ticket buyers | Both see 1 seat left, both buy |
| Two workers incrementing an order id | Both get id 41 |

All are the same two-reads-then-two-writes shape.

### Tracing a bank example

```
Account balance: ₹10,000. Alice and Bob each withdraw ₹6,000 at the same moment.

Alice: reads 10000 ─ checks 10000 ≥ 6000 ✓
Bob:   reads 10000 ─ checks 10000 ≥ 6000 ✓
Alice: writes 4000
Bob:   writes 4000          ← overwrites: balance 4000, but ₹12,000 has left the account
```

Both checks passed on stale data, and the final balance says only ₹6,000 left. This blends the read-modify-write and check-then-act shapes: the check and the write must be one unit.

### Why this doesn't need "parallel" hardware

On a single core, the scheduler can switch Thread A out right after step 1 (R) and run Thread B. The picture needs no two cores; any switch between read and write will do. (More cores simply make it happen more often.)

### Seeing it in a debugger?

Usually you **can't**. Pausing threads in a debugger changes the timing and typically makes the bug disappear (a **heisenbug**: it changes when observed). To reproduce a race, you tend to *widen the window* artificially:

```python
def tap():
    global likes
    tmp = likes
    time.sleep(0.001)          # force a switch between read and write
    likes = tmp + 1
```

With this sleep, two threads reliably lose an update. This is a useful technique when writing a test for a race, or when demonstrating one.

### Reading the diagram

The picture now has `read 7`, `read 7` and `both write 8` boxes. **Both reads sit before the write box; that ordering in the picture is the bug.** Say which single arrow in your timeline above would have to be reordered to make the result correct.

### What an interviewer will push on

*"Walk me through how two increments get lost."* "Both threads read 7 before either writes. Each computes 8 from its own stale copy and writes 8, so the second write overwrites the first and one increment disappears. It requires both reads to happen before either write."

*"What's a heisenbug?"* "A bug that vanishes or changes when you try to observe it, often a race, because debuggers and logging alter the timing."

> **New words**
> - **Interleaving (schedule):** one ordering of steps from different threads.
> - **Stale value:** a copy that no longer matches the shared variable.
> - **Overwrite:** a write that replaces another's result.
> - **Heisenbug:** a bug that changes behaviour when observed.
> - **Window (of vulnerability):** the time between read and write during which interference can occur.

### Check yourself

**1. What must be true of an interleaving for an increment to be lost?**
Both reads happen before either write.

**2. Why does a debugger often hide a race?**
It changes the timing, so the unlucky interleaving no longer occurs.

## 3
### Why rare: timing decides

If this bug is so serious, why do tests pass? The caption: *"The window is tiny, so tests pass for weeks and production fails under load."* That is the cruelty of races: they hide.

### How small is the window?

The dangerous period is between the read (step 1) and the write (step 3). On a modern CPU, that might be a few **nanoseconds**: say 3 ns. A scheduler time slice is a few **milliseconds**, a million times longer. For a lost update, Thread A must be switched out (or Thread B must be running on another core) *exactly* within that 3 ns window.

Estimate on a single counter incremented a thousand times per second by two threads: each increment has a ~3 ns window out of ~1 ms of spacing. The chance of overlap per increment is roughly `3 ns / 1 ms = 0.0003%`. Over a thousand increments per second that's about **one lost update per 300 seconds**... in a lightly loaded test. Run a unit test for a few seconds and you'll almost never see it.

### Load changes everything

In production:

- **Many more threads** and many more cores: more simultaneous attempts
- **Higher rates:** 100,000 increments per second raises the expected losses to many per second
- **Heavier contention** on hot keys (the single viral product, a global counter)
- **Slower scheduling** under load: a thread stalled by a garbage collection pause, a page fault or a busy CPU makes the window **milliseconds wide** instead of nanoseconds

```
Quiet test machine:    window ≈ 3 ns    →  failure once in millions of runs
Busy production host:  window ≈ 2 ms (a GC pause between read and write)   → failures daily
```

A garbage-collection pause is a nice example: Thread A reads the value, the JVM or Python runtime pauses it for 20 ms for housekeeping, and meanwhile Thread B performs hundreds of updates; when A wakes, it writes its stale result and erases them all.

### Why "it passed for months" proves little

A test suite has typically **low concurrency** and **short duration**. Even a 1-in-a-million bug appears once an hour at a million operations per hour in production. The failure then looks random: a customer is charged twice, a report is off by one, a number "sometimes" doesn't match. People blame cosmic rays or bad data, and the bug survives for years.

Different environments change the odds, too:

| Factor | Effect on how often a race shows |
|---|---|
| Number of cores | More cores → more true parallelism → more overlap |
| Python version | Some versions switch threads less often (so tests pass), others more |
| Compiler / JIT optimisation | May keep a value in a register or reorder, changing the window |
| CPU architecture (x86 vs ARM) | Different reordering rules (see the memory lesson) |
| Debug vs release build | Different instruction sequences |
| Logging added | Changes timing |

### Strategies to find races deliberately

1. **Stress tests:** many threads, many iterations, and *assert the invariant at the end* (`count == threads * iterations`)
2. **Widen the window:** insert `time.sleep(0)` or `yield` between the read and write in a test build, to force bad interleavings
3. **Randomised scheduling:** tools that perturb the schedule (`rr chaos mode`, Java's `jcstress`, Go's `-race` with `-count`)
4. **Race detectors:** `go test -race`, ThreadSanitizer for C/C++/Rust, `helgrind`; they report *potential* races from actual runs, even when the result happened to be right
5. **Property-based concurrency tests:** generate random sequences of operations across threads and check they match some sequential order (**linearizability** checking)
6. **Code review with a checklist:** every shared mutable variable names its guard

```python
def test_counter_is_exact():
    c = Counter()
    ts = [threading.Thread(target=lambda: [c.inc() for _ in range(100_000)]) for _ in range(8)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert c.value == 8 * 100_000      # fails ~always for a buggy Counter once the numbers are big enough
```

Make the numbers **large** so a tiny failure probability multiplies into a near-certain failure.

### The lesson for design reviews

Because testing can't prove the absence of races, **you design them out** (next steps): atomics, locks, ownership, immutability. In a review, "I ran it a lot and it was fine" is not an acceptable argument; "this variable is guarded by lock L, and every access holds it" is.

### A story to remember

A payments team's test suite ran 20,000 tests nightly, always green. A refund service used `balance = balance + amount` with no lock. After a promotion drove traffic up 50×, finance found ₹1.8 lakh missing from the reconciliation over three days: concurrent refunds on the same wallet occasionally overwrote each other. The bug had been in the code for two years. **Rarity bought it a long life.**

### Reading the diagram

The picture is the same as step 2: both reads then `both write 8`. **The diagram doesn't show how often this happens, only that it can.** Say what two production conditions would make that single arrow sequence occur far more often than in a test.

### What an interviewer will push on

*"Why do concurrency bugs pass tests?"* "The vulnerable window is tiny and test loads are low, so the unlucky interleaving is rare. In production, more threads, more cores, hot keys and pauses such as garbage collection widen the effective window and raise the rate. Tests can't prove the absence of a race."

*"How would you test for one?"* "Stress it with many threads and large iteration counts and assert the invariant at the end, widen the window with an artificial yield, and run a race detector such as `go test -race` or ThreadSanitizer. But I'd rely on design, locks, atomics or not sharing, rather than testing alone."

> **New words**
> - **Window of vulnerability:** the span in which a race can strike.
> - **Stress test:** a test using high load to expose rare bugs.
> - **Race detector:** a tool that reports unsynchronised accesses.
> - **Linearizability:** behaving as if each operation took effect at one instant.
> - **Garbage collection (GC) pause:** a moment when the runtime stops threads to free memory.

### Check yourself

**1. Why does a GC pause between the read and write make a race much more likely?**
It stretches the vulnerable window from nanoseconds to milliseconds, during which other threads can change the value.

**2. Why make stress-test iteration counts large?**
A tiny per-operation failure probability becomes near-certain when multiplied by millions of operations.

## 4
### Check-then-act: the second shape

Not every race is a lost increment. The second shape is subtler, and it survives even when every individual operation is "thread safe". The caption: *"'If the key is missing, create it.' Two threads both find it missing and both create it."*

### The pattern

```python
sessions = {}                         # a perfectly safe dict... for single operations

def get_session(user_id):
    if user_id not in sessions:       # CHECK
        sessions[user_id] = Session() # ACT
    return sessions[user_id]
```

Each line is fine alone. But between the check and the act, another thread can do the same thing:

```
time │ Thread A                             Thread B
─────┼──────────────────────────────────────────────────────────────
 1   │ check: "u7" not in sessions → True
 2   │                                      check: "u7" not in sessions → True
 3   │ sessions["u7"] = Session()  (S1)
 4   │                                      sessions["u7"] = Session()  (S2)  ← replaces S1
 5   │ returns sessions["u7"]  → S2         returns S2
```

Worse variants: A built a session S1 and started using it (adding items to a cart) before B replaced it with S2, so the cart contents vanish. Or each thread keeps its own object, S1 and S2, and the "single shared session" is two.

The picture reuses the earlier boxes: `thread A`, `thread B` and the shared value, with arrows `a>v` and `b>v`. **Both threads act on a conclusion ("it's missing") that was true when checked and false when acted on.**

### The callout

*"Calling two thread-safe methods in a row is not thread safe."* Python's `dict`, Java's `ConcurrentHashMap` and Go's `sync.Map` are each safe for **single** operations. But the **sequence** `contains` then `put` is two operations, and another thread can slip between. Safety doesn't **compose**: two safe steps in a row are a new, unsafe operation.

```java
// Java: ConcurrentHashMap, still racy
if (!map.containsKey(k)) {        // thread-safe call #1
    map.put(k, new Session());    // thread-safe call #2: the pair is not atomic
}
```

### Same shape, other costumes

| Code | Check | Act | Consequence |
|---|---|---|---|
| Create if missing | `not in dict` | `dict[k] = ...` | Duplicate objects; lost data |
| Lazy singleton | `if instance is None` | `instance = Foo()` | Two "singletons" |
| Seat booking | `if seats > 0` | `seats -= 1` | Overbooking |
| File creation | `if not os.path.exists(p)` | `open(p, "w")` | Overwrites another's file (TOCTOU) |
| Withdraw | `if balance >= amt` | `balance -= amt` | Overdraft |
| Unique username | `SELECT ... none found` | `INSERT` | Duplicate usernames |
| Rate limit | `if count < limit` | `count += 1` | Limit exceeded |
| Leader election | `if no leader` | `leader = me` | Two leaders ("split brain") |

The file case has a famous name: **TOCTOU**, *time of check to time of use*, and it is also a security vulnerability: an attacker swaps a file between the check and the use.

### The cures

**1. Use one atomic operation that does check and act together:**

```python
session = sessions.setdefault(user_id, Session())      # atomic in CPython for dict, but note
                                                       # Session() is built every call (wasteful)
```

```java
map.computeIfAbsent(k, key -> new Session());          // atomic per key
```

```go
actual, _ := m.LoadOrStore(key, newSession())          // sync.Map: store only if absent
```

```sql
INSERT INTO users(name) VALUES ('asha') ON CONFLICT (name) DO NOTHING;   -- database does check+act
```

**2. Hold one lock across both the check and the act:**

```python
lock = threading.Lock()
def get_session(user_id):
    with lock:                                  # the pair is now one critical section
        if user_id not in sessions:
            sessions[user_id] = Session()
        return sessions[user_id]
```

**3. Let the failure be the check:** try the act and handle the conflict, rather than checking first.

```python
try:
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)   # fails atomically if it exists
except FileExistsError:
    ...
```

This "ask forgiveness, not permission" form (EAFP) moves the check **inside** the atomic operation.

### Bank withdrawal, fixed

```python
def withdraw(self, amount):
    with self._lock:                            # check and act under one lock
        if self._balance < amount:
            raise InsufficientFunds()
        self._balance -= amount
```

In a database: `UPDATE accounts SET balance = balance - 600 WHERE id = 7 AND balance >= 600;` then check that **one row** was updated. The `WHERE balance >= 600` *is* the check, fused with the act.

### Double-checked locking (and why it's tricky)

A common optimisation: check once without the lock (cheap), and only if needed take the lock and check again:

```python
if instance is None:               # first check: no lock (fast path)
    with lock:
        if instance is None:       # second check: under the lock
            instance = Foo()
```

It's correct only if the unlocked read is guaranteed to see a **fully built** object, which needs `volatile` in Java (and care in C++) because of the visibility problem. In Python it's usually fine, but a module-level instance created at import is simpler and safer. If unsure, take the lock every time; the cost is small.

### The mental model

> Whenever a decision is made from a value that **someone else might change**, and then you act on that decision, the decision and the action must be **one indivisible step**, or the value must be protected until you've acted.

### Reading the diagram

The picture is back to the three boxes: `thread A`, `thread B` and the shared value. **There's no read/write pair drawn this time because each access is safe; the bug lives in the gap between two safe accesses.** Say which line of your own code has "if ... then" over a shared structure.

### What an interviewer will push on

*"My map is a ConcurrentHashMap. Is `if not contains then put` safe?"* "No. Each call is atomic, but the pair isn't, so two threads can both see the key missing and both insert. I'd use an atomic compound operation such as `computeIfAbsent` or `putIfAbsent`, or hold a lock across both steps."

*"What's TOCTOU?"* "Time of check to time of use: a condition checked earlier may no longer be true when acted on, as with testing that a file doesn't exist and then creating it. The fix is to make the check and use a single atomic operation, such as opening with an exclusive-create flag."

> **New words**
> - **Check-then-act:** acting on a condition that may have changed since it was checked.
> - **Compound operation:** several steps that must happen together.
> - **TOCTOU:** time of check to time of use.
> - **`setdefault` / `computeIfAbsent` / `LoadOrStore`:** atomic "insert if absent" operations.
> - **EAFP:** "easier to ask forgiveness than permission": try the action and handle failure.
> - **Double-checked locking:** checking before and after taking a lock.

### Check yourself

**1. Why is `if k not in d: d[k] = v` racy even with a thread-safe dict?**
Another thread can insert between the check and the insertion, so two threads both think it's missing.

**2. Name two fixes.**
Use an atomic compound operation such as `setdefault` or `computeIfAbsent`, or hold one lock across both steps.

## 5
### Atomic: one indivisible instruction

For the simplest case, a single counter or flag, there is a tool lighter than a lock. The caption: *"An atomic add or compare-and-swap does the read and write as a unit. It suits single counters and flags."*

### What atomic means

An **atomic** operation is **indivisible**: other threads see it either **not started** or **completely done**, never half-way. The picture labels the value `count = 7(atomic add)`: the add happens as one step, so there's no gap between read and write for B to slip into.

Modern CPUs provide special instructions for it, such as `LOCK XADD` and `CMPXCHG` on x86, or `LDXR/STXR` pairs on ARM. They lock a single memory location for the duration of the instruction, and are far cheaper than operating-system locks.

### Atomic add

```java
AtomicInteger likes = new AtomicInteger(7);
likes.incrementAndGet();          // 8: read-modify-write as one step
likes.addAndGet(5);               // 13
```

```go
var likes atomic.Int64
likes.Add(1)
```

```cpp
std::atomic<int> likes{7};
likes.fetch_add(1);
```

Two threads each calling `incrementAndGet()` on 7 always end at 9: the hardware serialises the two adds.

```
Thread A: fetch_add(1) → returns 7, value becomes 8
Thread B: fetch_add(1) → returns 8, value becomes 9      (never reads the stale 7)
```

### Compare-and-swap (CAS)

The more general primitive is **compare-and-swap**: *"set the value to NEW only if it is currently EXPECTED; tell me whether it worked."* All in one atomic step.

```
CAS(location, expected, new):
    if location == expected:
        location = new
        return True
    return False
```

You build other operations by **retrying in a loop**:

```java
// increment, spelled out with CAS
int old;
do {
    old = counter.get();                          // read
} while (!counter.compareAndSet(old, old + 1));   // write only if nobody changed it; else retry
```

If another thread changed the value between your read and your CAS, the CAS **fails**, and you simply read the new value and try again. This is **optimistic**: assume no interference, detect it cheaply, retry on conflict. No thread ever blocks.

Trace with two threads, value 7:

```
A: old = 7             B: old = 7
A: CAS(7 → 8) ✓ (value now 8)
                       B: CAS(7 → 8) ✗ (value is 8, not 7)   → retry
                       B: old = 8
                       B: CAS(8 → 9) ✓                       final 9 ✓
```

### What CAS is good for

| Use | How |
|---|---|
| **Counters, statistics** | `fetch_add` |
| **Flags** ("stop requested", "initialised") | atomic boolean, set and read |
| **Claim a resource once** | `CAS(owner, None, me)`: only one thread succeeds |
| **Optimistic updates of a reference** | `CAS(head, old_head, new_head)`: the heart of lock-free stacks and queues |
| **Version counters** | Optimistic concurrency in databases uses the same idea (`UPDATE ... WHERE version = ?`) |

### The limits of atomics

Atomics protect **one variable**. They don't protect a relationship between two:

```python
# BROKEN even with atomics for each field
used = AtomicInt(0); total = AtomicInt(100)
def reserve():
    if used.get() < total.get():      # reads two atomics: the pair can change between
        used.increment()              # may exceed total
```

Each variable is individually safe, but the *rule* "used ≤ total" involves both. For that you need a lock (next step), or to pack both into one atomically updated value. Also:

- **The ABA problem:** a value changes A → B → A, and CAS (which only compares equal) thinks nothing happened, though the *structure* changed in between. Fixed with version-stamped references
- **Contention:** under heavy contention, many threads retry CAS in a loop, wasting CPU (a *CAS storm*). A lock or a sharded/striped counter (Java's `LongAdder`) can win at high thread counts
- **Memory ordering:** atomics come with ordering rules (sequentially consistent by default); use the defaults unless you're an expert
- **Complex logic:** lock-free data structures are famously hard to write correctly; use a library's

### Python's situation

CPython doesn't have a public atomic integer in the standard library. Options:

```python
import threading
lock = threading.Lock()

def inc():
    global count
    with lock:
        count += 1                        # a lock is the simple, portable "atomic"

from itertools import count               # next(counter) is atomic in CPython (a C call)
ids = count(1)
new_id = next(ids)
```

`next()` on an `itertools.count` happens in C under the GIL, so it's atomic *in CPython*: handy for ids, but an implementation detail. For correctness you can defend, use a lock. The `queue.Queue` is the other safe tool.

### Cost comparison (rough)

| Operation | Typical time (uncontended) |
|---|---|
| Plain increment | ~1 ns |
| Atomic add | ~5–20 ns |
| Mutex lock+unlock | ~20–50 ns |
| Mutex when contended (thread sleeps) | microseconds |

Atomics are cheap but not free, and under contention the cache line bounces between cores, so the cost rises.

### Reading the diagram

The shared box is now labelled `count = 7(atomic add)` with the same arrows from both threads. **The two arrows still arrive at one place, but the place now accepts one update at a time.** Say what the atomic add returns to each thread in the trace above.

### What an interviewer will push on

*"How do you implement a thread-safe counter?"* "An atomic integer with `fetch_add`, or a lock around the increment. An atomic is cheaper and fine for one variable. In Python I'd use a lock, since CPython has no public atomic integer."

*"What is compare-and-swap?"* "An atomic instruction that sets a location to a new value only if it currently equals an expected value, and reports success. Looping on it gives lock-free updates: read, compute, CAS, retry on failure."

*"When aren't atomics enough?"* "When an invariant spans several variables, or the logic is more than one update. Then I need a lock or one value updated atomically."

> **New words**
> - **Atomic operation:** an indivisible step other threads can't see half-done.
> - **Compare-and-swap (CAS):** set a value only if it still equals what you expected.
> - **Optimistic concurrency:** try without locking and retry on conflict.
> - **Lock-free:** progress without locks, using atomic operations.
> - **ABA problem:** a value returns to its old value after changing, fooling CAS.
> - **Striped counter (`LongAdder`):** a counter split into cells to reduce contention.

### Check yourself

**1. What does a failed CAS tell the caller?**
Someone changed the value since it was read, so it must re-read and retry.

**2. Why aren't two atomic variables enough for "used ≤ total"?**
Each is safe alone, but the rule involves both, and they can change between the two reads.

## 6
### Lock: protect the invariant

Many real rules involve more than one variable. The caption: *"When two fields must change together, hold one lock across both, for readers as well as writers."* An **invariant** is a statement that must always be true between operations. For a bank transfer: **the total money in the system never changes.** For a seat pool: **`available + booked == capacity`**. Atomics on single fields can't protect that.

### The two-field problem

```python
class Account:
    def __init__(self, balance):
        self.balance = balance
        self.history = []                # list of (type, amount): must match the balance

    def withdraw(self, amt):
        self.balance -= amt              # (1)
        self.history.append(("w", amt))  # (2)  ← between (1) and (2), balance and history disagree
```

Between lines (1) and (2), a reader (a statement printer, an auditor) can see a balance that has dropped **without a history entry**. The invariant "history explains balance" is **temporarily false**, and any thread that looks at that moment sees an inconsistent state. No single atomic fixes this; the two updates must look like **one step** to everyone else.

### The fix: one lock around the invariant

```python
class Account:
    def __init__(self, balance):
        self._lock = threading.Lock()
        self._balance = balance
        self._history = []

    def withdraw(self, amt):
        with self._lock:
            if self._balance < amt:
                raise InsufficientFunds()
            self._balance -= amt
            self._history.append(("w", amt))

    def snapshot(self):
        with self._lock:                                  # readers lock too
            return self._balance, list(self._history)    # a consistent pair, copied
```

Inside `with self._lock:`, only one thread runs. The temporary inconsistency between (1) and (2) is hidden: other threads wait at the door, and the lock is released only when the invariant holds again. The picture shows this: a `lock` box with arrows from both threads (`b>lk`, `a>lk`); the `changes` line reads `+ a lock covering the invariant`.

### "For readers as well as writers"

A very common mistake is to lock the **writers** and let readers go free:

```python
def withdraw(self, amt):
    with self._lock:      # writers lock...
        ...
def balance(self):
    return self._balance  # ...but the reader doesn't
```

For a single integer that may be harmless in CPython, but for two related fields, or in languages with weaker memory guarantees (see the memory lesson), the reader can see a **half-updated pair**, or a stale value. A lock only works if **everyone who touches the data takes it**. Rule: *state which lock guards which data, and hold it for every access, read or write.*

### The classic: transfer between two accounts

```python
def transfer(src, dst, amt):
    with src._lock:
        with dst._lock:                # two locks! careful: see the deadlock lesson
            src._balance -= amt
            dst._balance += amt
```

Invariant: `src + dst` is constant. Holding both locks makes the debit and credit appear together. (But if one thread transfers A→B while another transfers B→A, each can hold one lock and wait for the other: a **deadlock**. The fix, ordering the locks, is the subject of the deadlock lesson.)

### Choose the scope of the lock carefully

| Lock scope | Meaning | Trade-off |
|---|---|---|
| **Too small** (just one line) | Misses the invariant | Race remains |
| **Just right** | Covers exactly the operations that must look atomic | Correct and efficient |
| **Too big** (the whole request) | Everything serialised | Safe but slow; one slow step blocks all |

A good method: **write the invariant down in a comment**, then place the lock to cover every operation that temporarily breaks it.

```python
# Invariant: self._balance == sum of deltas in self._history
# Guarded by: self._lock
```

### Locks versus atomics, side by side

| | Atomic | Lock |
|---|---|---|
| Protects | One variable | Any amount of state |
| Blocking | Never (retry loops) | Waiters sleep |
| Complexity of the guarded logic | One update | Arbitrary |
| Risk | ABA, subtle ordering | Deadlock, contention, forgotten lock |
| Best for | Counters, flags, claims | Multi-field invariants, compound operations |

### Context manager discipline (Python)

Always use `with lock:`. The manual `lock.acquire() ... lock.release()` form leaves the lock held forever if an exception occurs between them, and every other thread then hangs. `with` guarantees release, even on exceptions. (Java: `try { lock.lock(); ... } finally { lock.unlock(); }`; Go: `defer mu.Unlock()`.)

### A worked check

Account with ₹1,000. Two threads withdraw ₹600 each:

```
A: lock ✓ → balance 1000 ≥ 600 ✓ → balance 400 → history + → unlock
B: (waits for A) lock ✓ → balance 400 ≥ 600 ✗ → raises InsufficientFunds → unlock
Final: balance 400, one history entry.   Invariant intact. ✓
```

Without the lock both would have passed the check against 1,000, ending at an impossible balance.

### Reading the diagram

A new `lock` box is joined by arrows from both threads (`b>lk`, `a>lk`) alongside the shared value. **Threads reach the data through the lock; that is the box that serialises them.** Say which two operations in `withdraw` the lock must cover so a reader never sees the balance without its history entry.

### What an interviewer will push on

*"Two fields must stay consistent. How do you protect them?"* "One lock that guards both, held across every operation that updates them and across every read that needs a consistent view. The invariant can be temporarily broken inside the critical section but is true whenever the lock is free."

*"Do readers need the lock?"* "If the data has an invariant across fields, or the memory model doesn't guarantee visibility, yes. A lock only protects when every accessor uses it."

> **New words**
> - **Invariant:** a condition that must hold whenever no operation is in progress.
> - **Critical section:** code run while holding a lock.
> - **Guarded by:** the lock that protects a piece of data.
> - **Consistent snapshot:** a read of related fields taken at one moment.
> - **Context manager (`with`):** syntax that guarantees cleanup, such as releasing a lock.

### Check yourself

**1. What does the lock hide from other threads inside `withdraw`?**
The brief moment when the balance has changed but the history hasn't.

**2. Why must `snapshot()` also take the lock?**
Otherwise it could read the balance and history in the middle of an update and see an inconsistent pair.

## 7
### Avoid: share less

The best way to win a race is not to run one. The caption: *"Give each thread its own data, pass ownership over a queue, or make data immutable. The safest race is the one with nothing shared."* Every lock you take is a promise to maintain forever; every shared variable is a place a bug can appear. Experienced engineers first ask **"can this not be shared?"**

### Strategy 1: thread-confinement (each thread has its own data)

If a piece of data is only ever touched by one thread, it can't race.

```python
# Instead of one shared counter updated by all workers:
def worker(items):
    local_total = 0                     # private to this thread: on its stack
    for x in items:
        local_total += x
    return local_total                  # combine once at the end

with ThreadPoolExecutor(8) as ex:
    totals = ex.map(worker, chunks)     # each worker sums its own chunk
grand = sum(totals)                     # merge: a single-threaded step
```

No locks, no atomics, and often **faster**: each thread works at full speed on its own cache lines, then merges. This is the **map-reduce** shape. Other examples: thread-local storage (`threading.local()`), per-request objects in a web server, per-thread random generators, per-thread database connections.

### Strategy 2: pass ownership through a queue

When one thread produces something another must process, don't share the object while both touch it. **Hand it over:** the producer puts the object in a thread-safe queue and **never touches it again**; the consumer takes it and now owns it.

```python
q = queue.Queue()

def producer():
    order = Order(...)           # built privately
    q.put(order)                 # ownership transferred: do not use `order` after this line

def consumer():
    order = q.get()              # now this thread is the only one holding it
    process(order)               # no lock needed
```

At any moment, exactly **one** thread owns the object. The queue does the synchronisation (and provides the happens-before edge from the memory lesson). This is the idea behind Go's slogan *"Do not communicate by sharing memory; share memory by communicating,"* and the **actor model** (each actor owns its state and receives messages). The elevator lesson used it: one control loop per car. Rust's type system enforces ownership transfer at compile time, making a whole class of races impossible.

### Strategy 3: immutability

If the data **never changes**, any number of threads can read it safely with no locks.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Config:
    timeout: int
    retries: int

config = Config(30, 3)          # read by everyone, changed by no one
```

To "change" it, create a **new** object and swap the reference in one atomic step:

```python
current = Config(30, 3)          # a shared reference
def update(timeout):
    global current
    current = Config(timeout, current.retries)   # build a new one, then replace the pointer
```

Readers always see either the old or the new complete object, never a half-edited one. (This is **copy-on-write**; the swap itself should use an atomic reference or a lock, as the memory lesson explains.) Functional languages and persistent data structures (immutable maps that share structure) take this far.

### Strategy 4: reduce what is shared

- **Shard the data** so each thread works on its own partition (hash users to workers)
- **Batch:** accumulate locally, publish in a single synchronised step
- **Use thread-safe building blocks** (queues, concurrent maps with atomic operations) instead of rolling your own
- **Make the shared part small:** only a counter or a queue is shared, everything else private

### A comparison

| Approach | Locks needed? | Cost | Best when |
|---|---|---|---|
| Private data per thread | No | Memory for copies, a merge step | Computation that can be split and combined |
| Ownership via queue | In the queue only | Hand-off latency | Pipelines, producer-consumer |
| Immutable data | No (for readers) | Allocation on change | Read-mostly configuration, snapshots |
| Atomic variable | No | Cheap | Single counters, flags |
| Lock | Yes | Waiting, deadlock risk | Multi-field invariants |

Read the table from top to bottom: that's roughly the **order of preference**.

### The database parallel

The callout: *"In a database the same shapes appear as lost updates and write skew; the fixes are conditional updates and isolation."* Races aren't only in threads; any two concurrent transactions are the same problem:

- **Lost update:** two transactions read a balance, both write: the second overwrites the first. *Fix:* `UPDATE accounts SET balance = balance - 600 WHERE id = 7 AND balance >= 600` (the check and update in one statement), or a **version column** (`WHERE version = 5`, optimistic locking), or `SELECT ... FOR UPDATE` (a row lock)
- **Write skew:** two doctors each check that *at least one other doctor is on call*, both see yes, both go off call: nobody is on call. Each transaction wrote a *different* row, so row locks don't help. *Fix:* serialisable isolation, or lock a shared "guard" row, or a constraint
- **Check-then-insert duplicates:** `SELECT` then `INSERT`: use a **unique constraint** and handle the conflict

The **isolation levels** (read committed, repeatable read, serializable) are the database's memory model: they say how much interference is allowed. The principle matches: **make the check and the act atomic, or avoid sharing.**

### Putting the lesson together: choosing a tool

```
Does the data need to be shared between threads at all?
 ├─ No  → give each thread its own copy; merge at the end
 └─ Yes
     ├─ Does it change?
     │    ├─ No  → make it immutable; share freely
     │    └─ Yes
     │         ├─ One thread can own it at a time? → pass it through a queue
     │         ├─ One variable (counter, flag)?     → atomic
     │         └─ Several fields / compound steps?  → a lock around the invariant
     └─ Always: say which mechanism orders the accesses
```

### The whole answer, in one minute

> "A race condition is a bug that depends on timing. The simplest form is read-modify-write: `count += 1` is a read, an add and a write, so two threads can both read 7 and both write 8, losing an update. It's rare because the vulnerable window is tiny, so tests pass and production fails under load. The second shape is check-then-act, such as creating an entry if it's missing, where two thread-safe calls in a row aren't safe together. For a single counter or flag I use an atomic add or compare-and-swap; when an invariant spans several fields I hold one lock across every read and write of them. But I first try not to share: give each thread its own data and merge, pass ownership through a queue, or use immutable data. The same shapes appear in databases as lost updates and write skew, fixed with conditional updates, constraints or isolation."

### Reading the diagram

The final picture includes the whole story: the two threads, the shared value, both reads and the colliding write, and the `lock`. **The way to remove the problem entirely is to delete the shared box**, so each thread has its own value. Say which of the three non-sharing strategies you'd use for a web server's per-request statistics.

### What an interviewer will push on

*"How do you avoid race conditions in design, not just fix them?"* "I minimise shared mutable state: give each thread private data and merge results, pass ownership of objects through queues so only one thread uses them at a time, and use immutable objects replaced as a whole. When sharing is unavoidable I use atomics for single variables and a lock for multi-field invariants."

*"How do races show up in databases?"* "As lost updates, where two transactions read then write the same row, and write skew, where each transaction checks a condition on rows the other changes. I'd use conditional updates, optimistic version checks, unique constraints, row locks or serialisable isolation."

*"What does 'share memory by communicating' mean?"* "Instead of several threads touching the same data under locks, one thread owns it and others send it messages or hand it over through a channel, so only one thread accesses it at a time."

> **New words**
> - **Thread confinement:** keeping data accessible to only one thread.
> - **Ownership transfer:** handing an object to another thread and no longer using it.
> - **Actor model:** each actor owns its state and communicates by messages.
> - **Immutable:** unchangeable after creation.
> - **Copy-on-write:** changing data by building a new copy and swapping it in.
> - **Write skew:** two transactions each act on a condition the other invalidates, without writing the same row.
> - **Optimistic locking:** checking a version number at write time and failing on conflict.
> - **Isolation level:** how much concurrent transactions may interfere.

### Check yourself

**1. Give three ways to avoid a race by sharing less.**
Private data per thread with a merge, ownership transfer through a queue, and immutable shared data.

**2. What is write skew?**
Two transactions each check a condition that the other's write breaks, writing different rows, so row-level protection doesn't catch it.

**3. In what order of preference do the tools come?**
Don't share; immutable; queue ownership; atomic for one variable; lock for multi-field invariants.
