## 1
### Optimism: try, do not lock

Picture a shared wall calendar at a small clinic in Jaipur. The pessimistic way: whoever wants to book a slot takes the single marker pen from a hook, writes the booking, hangs it back, and everyone else waits for the pen. The **optimistic** way: look at the calendar, decide "10:30 is free", write your booking, and just before you commit **check that nobody has written at 10:30 since you looked**. If somebody did, shrug, look again and pick another slot. Nobody ever holds anything while thinking.

That's **compare-and-swap**, the heart of lock-free programming. The caption: *"Read the current value, compute the new one, and swap only if nothing changed."* The picture shows `thread 1` and a `head` box connected by `t1>head:CAS`.

### The primitive

**Compare-and-swap (CAS)** is one indivisible hardware instruction (`CMPXCHG` on x86, `LDXR/STXR` or `CAS` on ARM):

```
CAS(address, expected, new):
    atomically:
        if *address == expected:
            *address = new
            return True
        else:
            return False        (and, in many APIs, the actual current value)
```

"Atomically" means no other core can see or alter the memory between the compare and the swap. The hardware guarantees it, typically by holding the cache line exclusively for those few nanoseconds.

### A counter with CAS

```java
AtomicInteger counter = new AtomicInteger(0);

void increment() {
    while (true) {
        int old = counter.get();                          // 1. read
        int next = old + 1;                               // 2. compute (private, no one sees it)
        if (counter.compareAndSet(old, next)) return;     // 3. swap only if still `old`
        // else: someone changed it; loop and try again
    }
}
```

No lock is taken. In Python a CAS isn't directly exposed (the GIL and `threading.Lock` are the norm), but the idea is the same; Go has `atomic.CompareAndSwapInt64`, C++ `std::atomic<T>::compare_exchange_weak`, Rust `AtomicUsize::compare_exchange`.

### Why this is a different kind of safe

With a mutex, other threads **wait** while one thread works. With CAS:

- Nobody waits for **a thread**; they only retry if **a value changed**
- A thread that is **pre-empted, crashes or stalls** in the middle holds nothing, so it can't block the others (a stalled lock holder blocks everyone)
- There are no deadlocks, no priority inversion, and no lock convoys

The price: you may do work twice (a retry), and the technique only works directly on **one machine word** at a time.

### The terms

| Term | Meaning |
|---|---|
| **Atomic operation** | An operation that appears to happen all at once |
| **Lock-free** | Some thread always makes progress, though individual threads might retry repeatedly |
| **Wait-free** | *Every* thread finishes in a bounded number of steps (strongest, rarest) |
| **Obstruction-free** | A thread makes progress if it runs alone |
| **Blocking (locks)** | A stalled thread can stop everyone |

Lock-free doesn't mean *no cost*: the atomic instruction costs ~5–20 ns uncontended and more when cores fight for the cache line, but there's no sleeping, no scheduler involvement.

### Atomic variables you use every day

- **Counters and flags:** `AtomicLong`, `LongAdder` (Java), `atomic.Int64` (Go), `std::atomic<int>`
- **Reference counts** in smart pointers (`Arc`, `shared_ptr`)
- **Sequence numbers and IDs:** `fetch_add` hands out unique numbers without a lock (a hardware **fetch-and-add** instruction, even simpler than a CAS loop)
- **Publishing a pointer to an immutable object**: `AtomicReference<Config>`: a single CAS swaps the whole configuration

```java
AtomicReference<Config> current = new AtomicReference<>(loadConfig());
Config c = current.get();                  // readers: one volatile read, no lock
current.set(newConfig);                    // writer replaces the whole immutable snapshot
```

### Reading the diagram

Two boxes: `thread 1` and `head`, joined by `t1>head:CAS`. **The arrow is labelled with the operation, not with a lock: the thread acts directly on the shared word, with the hardware refusing the write if it changed.** Say what thread 1 does if the CAS returns false.

### What an interviewer will push on

*"What is compare-and-swap?"* "An atomic hardware instruction: it writes a new value to a memory location only if it currently holds an expected value, and tells you whether it succeeded. Code reads, computes privately and then CASes; on failure it re-reads and tries again. It lets threads update shared state without holding locks."

*"What's the advantage over a lock?"* "A stalled or pre-empted thread can't block the others, and there's no deadlock or sleeping. The costs are retries under contention and the difficulty of using it for anything bigger than a single word."

> **New words**
> - **Compare-and-swap (CAS):** an atomic conditional write.
> - **Atomic:** appears to happen as one indivisible step.
> - **Lock-free:** some thread always makes progress.
> - **Wait-free:** every thread finishes in bounded steps.
> - **Fetch-and-add:** an atomic add that returns the old value.
> - **Optimistic concurrency:** do the work, then check for conflicts.

### Check yourself

**1. What are the three steps of an optimistic update?**
Read the current value, compute the new one privately, then CAS it in, retrying if it changed.

**2. Why can't a stalled thread block others in lock-free code?**
It holds no lock; at worst its own CAS fails later and it retries.

## 2
### Retry: losing is fine

The loop. The caption: *"A thread whose swap fails reads again and repeats. No thread ever holds anything."* The `changes` line reads `+ CAS loop`, and the picture adds `thread 2` with its own arrow `t2>head:CAS` to the same `head`.

### Two threads, one value

Counter = 10. Both threads want to add 1:

```
T1: reads 10                 T2: reads 10
T1: computes 11              T2: computes 11
T1: CAS(10 → 11)  ✓ succeeds (counter is 11)
                             T2: CAS(10 → 11) ✗ fails: the counter is 11, not 10
                             T2: reads 11, computes 12, CAS(11 → 12) ✓
Result: 12. No update was lost.
```

Compare with the unprotected `counter += 1` from the race-conditions lesson, where both would have written 11. The CAS **detects** the interference at the moment of writing and the loser retries on fresh data.

### Cost of retries

Retries are wasted work. With `k` threads hammering one location:

- Each round, one thread succeeds and `k − 1` fail and retry
- Total attempts to finish `k` updates are about `k(k+1)/2` in the worst case

```
k = 2  → 3 attempts for 2 updates
k = 16 → up to 136 attempts for 16 updates
```

Under **heavy contention** a CAS loop can be slower than a lock because every failed attempt bounces the cache line between cores. That's when a mutex's queuing, or a different design, wins (step 6's `LongAdder`).

### Back-off in a CAS loop

```java
int attempts = 0;
while (true) {
    int old = value.get();
    if (value.compareAndSet(old, f(old))) return;
    if (++attempts > 4) Thread.onSpinWait();         // hint to the CPU: we're spinning
    // optionally exponential back-off / yield to reduce contention
}
```

`Thread.onSpinWait()` (the `PAUSE` instruction) lowers power use and helps hyper-threads; back-off thins out the collisions.

### Rules for a correct CAS loop

1. **The computation must be pure** (no side effects), because it may run several times. `f(old)` must not send an email or write to a log
2. **Re-read inside the loop.** Computing from a stale `old` and CASing is exactly what the CAS guards against, but only if `old` is the value you passed as `expected`
3. **Keep it short.** The longer between read and CAS, the likelier a conflict
4. **Handle spurious failure:** `compare_exchange_weak` (C++/Rust) may fail even if the values match (on LL/SC hardware), so it must be used in a loop; `compare_exchange_strong` doesn't (cheaper to write, sometimes slower)

### What you can build from CAS on one word

```java
// atomic maximum
void updateMax(AtomicLong max, long v) {
    long cur;
    do { cur = max.get(); } while (v > cur && !max.compareAndSet(cur, v));
}

// atomic "claim" flag: only one thread wins
AtomicBoolean claimed = new AtomicBoolean(false);
if (claimed.compareAndSet(false, true)) { doOnce(); }

// a simple spin lock (illustrative; real locks park rather than spin)
while (!locked.compareAndSet(false, true)) { Thread.onSpinWait(); }
...
locked.set(false);
```

Java 8+ added functional helpers: `counter.updateAndGet(x -> x * 2)`, `accumulateAndGet`, `AtomicReference.updateAndGet(...)`, each hiding the loop.

### Memory ordering

An atomic operation also has **memory-ordering** semantics: how it synchronises other reads and writes (the happens-before story from the first lesson). Java's atomics and Go's `sync/atomic` are **sequentially consistent** by default (simple, a bit slower). C++ and Rust let you choose weaker orders (`relaxed`, `acquire`/`release`) for speed, which is a minefield for non-experts. Rule: *use the default ordering unless you can explain why not.*

### Progress guarantee, precisely

A CAS loop is **lock-free** (if my CAS fails, it is because someone else's succeeded, so the system as a whole advanced), but not **wait-free**: an unlucky thread can keep losing. With bursty or adversarial scheduling a particular thread could starve, though in practice it rarely does.

### Lock-free versus lock-based performance

| Contention | Mutex | CAS loop |
|---|---|---|
| None | ~20–50 ns | ~5–20 ns |
| Low | Good | Good |
| High, few cores | Fine | Fine |
| Very high, many cores, one hot word | Queues, context switches | Cache-line ping-pong, wasted retries; sharded counters are the cure |
| A thread stalled mid-operation | **Everyone blocked** | Others proceed |
| Complex multi-word invariants | Easy | Very hard |

So lock-free is a **tool for specific shapes** (counters, flags, single pointers, queues from libraries), not a universal speed-up.

### Reading the diagram

Two threads aim `t1>head:CAS` and `t2>head:CAS` at the same `head`. **Only one CAS lands per round; the loser's arrow goes round again with a fresh read.** Say how many attempts three threads need in the worst case to each add 1.

### What an interviewer will push on

*"What happens when two threads CAS the same variable?"* "One succeeds; the other's CAS fails because the value changed, so it re-reads, recomputes and retries. No update is lost, and a failure means another thread made progress, which is why it's lock-free. The computation inside the loop must be side-effect free since it may repeat."

*"Is lock-free always faster than locking?"* "No. Uncontended it's a bit cheaper, and it avoids blocking if a thread stalls, but under heavy contention on one location the retries and cache-line bouncing can be worse than a lock, which is why we use striped counters or reduce sharing."

> **New words**
> - **CAS loop:** read, compute, CAS, retry on failure.
> - **Spurious failure:** a weak CAS failing though the values match.
> - **Spin / `onSpinWait`:** busy-wait with a CPU hint.
> - **Sequential consistency:** atomics behave as if in one global order.
> - **Acquire/release:** weaker memory orderings for pairs of operations.
> - **Pure function:** no side effects; safe to re-run.

### Check yourself

**1. Why must the work inside a CAS loop have no side effects?**
It may run multiple times before the CAS succeeds.

**2. When can a CAS loop be slower than a mutex?**
Under heavy contention on one location, where failed attempts waste work and bounce the cache line between cores.

## 3
### Stack: swing one pointer

A real data structure: the **Treiber stack** (1986), the classic lock-free stack. The caption: *"Push sets the new node's next to the head, then swaps head. Pop swaps head to its next."* The picture adds `head` pointing at `node A → node B → node C`, with `thread 1` and `thread 2` both aiming CAS at `head`.

### The structure

A stack as a singly linked list, with one shared pointer `head` to the top:

```
head ──▶ [A] ──▶ [B] ──▶ [C] ──▶ null
```

Only `head` is shared and mutable; nodes, once published, are never changed (immutable `next`).

### Push

```java
class Node<T> { final T value; Node<T> next; Node(T v) { value = v; } }

AtomicReference<Node<T>> head = new AtomicReference<>();

void push(T v) {
    Node<T> n = new Node<>(v);
    while (true) {
        Node<T> h = head.get();                  // current top
        n.next = h;                              // new node points at it (private, nobody sees n yet)
        if (head.compareAndSet(h, n)) return;    // swing head to the new node
    }
}
```

```
Before:  head → A → B
Push X:  n.next = A;  CAS(head: A → X)
After:   head → X → A → B
```

If another thread pushed in between, `head` is no longer `A`; the CAS fails, we re-read the head and rebuild the link.

### Pop

```java
T pop() {
    while (true) {
        Node<T> h = head.get();
        if (h == null) return null;               // empty
        Node<T> next = h.next;                    // the node below
        if (head.compareAndSet(h, next)) return h.value;   // swing head down
    }
}
```

```
Before:  head → X → A → B
Pop:     CAS(head: X → A)   returns X.value
After:   head → A → B
```

### Why it's linearisable

Each operation takes effect at a **single point**: the successful CAS. Before it, the operation hasn't happened; after it, it has. All operations are ordered by those instants, so the stack behaves as if each push/pop were instantaneous (**linearizability**, the correctness criterion for concurrent structures).

### A trace with two threads

Stack: `head → A → B`.

```
T1 (pop):   reads h = A, next = B
T2 (pop):   reads h = A, next = B
T2:         CAS(head: A → B) ✓ → returns A
T1:         CAS(head: A → B) ✗ (head is now B) → retries: h = B, next = null → CAS(B → null) ✓ → returns B
Result: T2 got A, T1 got B; no item was returned twice.
```

### Simple FIFO queues are harder

A **queue** needs two ends (`head` and `tail`) updated in a coordinated way, which needs more than one CAS. The standard answer is the **Michael–Scott queue** (1996), used in Java's `ConcurrentLinkedQueue`: it adds a dummy node, and threads **help** each other: if one sees `tail` lagging behind the real last node (a push is half-finished), it advances `tail` itself before proceeding. That "helping" technique makes the structure lock-free (no thread's stall blocks others), but it's intricate; correct implementations took years of research.

### Other lock-free structures

| Structure | Where you meet it |
|---|---|
| Stack (Treiber) | Free lists in allocators, work stacks |
| Queue (Michael–Scott) | `ConcurrentLinkedQueue`, Rust's `crossbeam` |
| Ring buffer (single producer, single consumer) | LMAX **Disruptor**, audio, kernel `kfifo`; very fast, since each end is written by one thread |
| Hash map (lock-free reads, segmented or CAS-based writes) | `ConcurrentHashMap` (CAS for empty buckets, locks for collisions), Go's `sync.Map` |
| Skip list | `ConcurrentSkipListMap` |
| Counters | `LongAdder`, atomics |
| Read-copy-update (RCU) | Linux kernel routing tables: readers lock-free, writers copy and swap |

Notice that "lock-free" in the wild is often **hybrid**: CAS for common paths, a lock for rare, complicated ones.

### Memory reclamation: who frees a popped node?

In languages **with garbage collection** (Java, Go, C#), a popped node is freed when nobody references it, which also dodges a nasty hazard: a thread that read `h` might still be using it after another thread popped and freed it. In **C and C++** you must solve it by hand: **hazard pointers**, **epoch-based reclamation**, or **reference counting**: a research topic of its own, and the reason lock-free in C++ is expert territory. (Rust's `crossbeam-epoch` provides it as a library.)

### Reading the diagram

`head` leads to `node A`, then `node B`, then `node C` (`head>na`, `na>nb`, `nb>nc`), and both threads aim CAS at `head`. **Only `head` is ever swapped; the chain behind it is never edited, so a CAS on one pointer changes the whole stack.** Say what `head` points to after a push of node X, and after a following pop.

### What an interviewer will push on

*"Implement a lock-free stack."* "A linked list with an atomic head pointer. Push creates a node, sets its next to the current head and CASes head to the new node, retrying if head changed. Pop reads head and its next and CASes head to next, retrying on failure. Each operation takes effect at its successful CAS."

*"Why is a lock-free queue harder?"* "It has two ends to update, which one CAS can't do atomically, so implementations such as Michael–Scott use a dummy node and let threads help finish each other's half-done tail updates. Memory reclamation in non-GC languages adds another difficulty."

> **New words**
> - **Treiber stack:** the classic CAS-based stack.
> - **Linearizability:** each operation appears to take effect instantly at one point.
> - **Helping:** one thread completing another's pending update.
> - **Michael–Scott queue:** the standard lock-free queue.
> - **Hazard pointers / epoch reclamation:** schemes for safely freeing nodes.
> - **RCU (read-copy-update):** readers use old versions while writers swap in new ones.
> - **Disruptor:** a high-speed ring-buffer messaging pattern.

### Check yourself

**1. What does push CAS, and what does it compare against?**
It CASes `head` from the head value it read to the new node, which already points to that old head.

**2. Why does a garbage-collected language make lock-free structures easier?**
Popped nodes are reclaimed only when no thread still references them, avoiding use-after-free.

## 4
### ABA: same value, different world

CAS has a subtle blind spot. The caption: *"Head was A, became B, then A again. The swap succeeds on stale assumptions."* The callout: *"This bites hardest where memory is reused manually."*

### The problem

CAS asks only "is the value **equal** to what I saw?", not "has it **changed since**?". A value can change **and change back**.

```
Stack: head → A → B → C

T1 (pop): reads h = A, next = B, and is pre-empted before the CAS.

T2: pop → returns A       (head → B → C)
T2: pop → returns B       (head → C)
T2: push A back           (head → A → C)         ← A is back on top, but A.next is now C, not B

T1 resumes: CAS(head: A → B) ✓  succeeds, because head == A again.
Result: head → B, but B was already popped and is no longer in the stack!
        The stack is now corrupt: it points to a node that T2 owns/freed, and C is lost.
```

The comparison passed, yet T1's assumption (*"A's next is B"*) was **stale**. The value `A` was the same; the world around it was different. That's the **ABA problem**: the value goes A → B → A, and CAS can't tell.

### When it really happens

It requires an **A** to reappear:

- **Manual memory reuse** (C/C++): `free(A)`, then `malloc` hands the same address to a *new* node, so a "new" node has the *same pointer value* as the old A. The callout says exactly this: *"bites hardest where memory is reused manually"*
- **Free lists and object pools:** nodes recycled deliberately (A is pushed back after popping)
- **Counters that wrap around**
- **Boolean/enum states** that go on → off → on (`locked` false → true → false) when you rely on "unchanged" meaning "nothing happened"

In a **garbage-collected language**, a node can't be reallocated while any thread still holds a reference to it. T1's reference to `A` keeps `A` alive, so a *new* node can't reuse that address, and the classic pointer ABA mostly disappears (unless you pool objects yourself). Mostly: pooled objects and value-based comparisons (like integers) can still hit it.

### The cost of getting it wrong

ABA corruption is the nastiest kind of concurrency bug: a rare interleaving needing three specific events, producing **lost nodes, cycles in the list, or use-after-free** (a crash far from the cause, or silent memory corruption exploited as a security vulnerability). It passes stress tests for months.

### Real-world example: a counter that wraps

A 32-bit version counter incremented on every change can wrap around to a previous value after 4 billion updates: at 1 million updates a second, that's about **71 minutes**. A thread paused (a long GC pause, a descheduled VM) for that long could see its stale CAS succeed. Use 64-bit counters (wrapping takes ~585,000 years at a million per second).

### Detecting it in design review

Ask of any CAS-based code: **"After I read value `v` and before I CAS it, could `v` leave and return, with other state changed in the meantime?"** If yes, the CAS proves nothing about what happened in between.

### Not an issue for some operations

Many CAS uses are immune because the **new value depends only on the old value**, not on other state: `counter.compareAndSet(10, 11)`: if the counter went 10 → 12 → 10, setting 11 is still correct. The ABA danger arises when your decision was based on **other memory reachable from the value** (such as `A.next`).

### Reading the diagram

Same picture: threads aimed at `head`, with `node A`, `node B` and `node C` behind it. **Imagine node A removed, B removed and A returning, with its `next` arrow now pointing at C: `head` still shows A, so the CAS sees nothing wrong.** Say which pointer in the diagram has the wrong value after thread 1's stale CAS succeeds.

### What an interviewer will push on

*"What is the ABA problem?"* "CAS checks only that a location still holds the value I read, but it can have changed and then returned to that value, such as a node being popped and pushed back. The CAS succeeds although my assumptions about the surrounding state, like what the node points to, are stale, which can corrupt a lock-free structure."

*"Why is it worse in C++ than in Java?"* "In C or C++ freed memory can be reallocated with the same address, so a new node looks identical to the old one. With a garbage collector, a node I still reference can't be reused, which prevents the pointer form of ABA."

> **New words**
> - **ABA problem:** a value changes and changes back, fooling CAS.
> - **Stale assumption:** a belief about surrounding state that's no longer true.
> - **Use-after-free:** using memory that was already released.
> - **Free list / object pool:** recycled nodes or objects.
> - **Wraparound:** a counter returning to its starting value.

### Check yourself

**1. What does CAS actually compare, and why isn't that enough?**
Only equality of the value, not whether it changed in between, so a change-and-return goes unnoticed.

**2. Why do 32-bit version counters risk ABA?**
They can wrap around to an old value after about 4 billion updates, which a long-paused thread might mistake for no change.

## 5
### Versions: count the changes

The standard fix for ABA. The caption: *"Swap the pointer together with a counter so old readers fail."* The picture adds a `version 42` box beside `head`.

### The idea: tag each change

Pair the value with a **version number** (a *stamp* or *tag*) that **increases on every change**. The CAS must match **both**:

```
CAS( (ptr=A, ver=7)  →  (ptr=B, ver=8) )
```

Now the earlier scenario plays out differently:

```
T1 reads (A, v7) and is pre-empted.
T2 pops A:   head = (B, v8)
T2 pops B:   head = (C, v9)
T2 pushes A: head = (A, v10)        ← pointer is A again, but version is 10, not 7
T1 resumes:  CAS((A, v7) → (B, v8)) ✗ FAILS, because the head is (A, v10)
T1 retries from scratch with fresh data. ✓
```

Because the version only goes up, a returning `A` never looks identical to the old one.

### How it's done in practice

**Java:** `AtomicStampedReference<V>` holds a reference and an `int` stamp, updated together:

```java
AtomicStampedReference<Node> head = new AtomicStampedReference<>(null, 0);

Node pop() {
    int[] stamp = new int[1];
    while (true) {
        Node h = head.get(stamp);                     // value and stamp, read atomically
        if (h == null) return null;
        Node next = h.next;
        if (head.compareAndSet(h, next, stamp[0], stamp[0] + 1)) return h;
    }
}
```

(`AtomicMarkableReference` is the one-bit variant.)

**C++/Rust on 64-bit hardware:** pack a pointer and counter into **two adjacent words** and use a **double-width CAS** (`CMPXCHG16B` on x86-64, `std::atomic<struct{ptr; uint64 tag;}>` where lock-free), or exploit that pointers are 48 bits and use the spare high 16 bits as a small tag (with care: only 65,536 values, so it can still wrap).

```cpp
struct TaggedPtr { Node* ptr; uint64_t tag; };
std::atomic<TaggedPtr> head;          // 16 bytes, needs double-width CAS (check is_lock_free)

TaggedPtr old = head.load();
TaggedPtr desired{ old.ptr->next, old.tag + 1 };
head.compare_exchange_weak(old, desired);
```

### Other defences

| Defence | Idea |
|---|---|
| **Version / stamp** (above) | Detect any change, even a return to the same value |
| **Hazard pointers** | A thread announces "I'm using node A"; nobody may free or reuse it while announced |
| **Epoch-based reclamation** | Memory is freed only after all threads have passed an epoch in which it could be referenced |
| **Reference counting** | A node isn't reused while counted |
| **Garbage collection** | Same effect: a referenced node can't be reallocated |
| **LL/SC** (load-linked/store-conditional) | ARM, POWER primitive: the store fails if *anyone wrote* to the location since the load, **even with the same value**, so ABA is detected by hardware (weak CAS on those machines builds on it) |
| **Don't recycle nodes** | Always allocate fresh ones (the GC approach) |

### How big should the version be?

Wraparound again: a counter of `b` bits repeats after `2^b` changes.

```
16 bits: 65,536 changes (milliseconds under heavy load)       ← too small to rely on
32 bits: 4.3 billion (≈ 71 minutes at 1M changes/sec)          ← marginal
64 bits: 1.8 × 10^19 (≈ 585,000 years at 1M/sec)               ← safe
```

Pick 64 bits unless space is truly tight and you have reasoned about the maximum pause a thread could suffer.

### Versions beyond CAS: optimistic locking in databases

The same pattern appears at the database level, which is the interview-friendly connection:

```sql
UPDATE accounts
   SET balance = 80, version = 8
 WHERE id = 7 AND version = 7;        -- 'compare' on the version
-- 0 rows updated → someone else changed it: re-read and retry
```

This is **optimistic concurrency control** (a `version` or `updated_at` column, HTTP `ETag` / `If-Match`): read, compute, write only if the version matches. It's CAS with a counter, at the row level, and it has the same retry loop, the same "work must be repeatable" rule, and the same protection against a "change and change back" (a version never repeats). Many APIs use the same shape: a `PUT` carrying the version you read, answered with `409 Conflict` on a mismatch.

### Trade-offs of version stamps

- **Space:** an extra word per shared pointer
- **Double-width CAS** may not be lock-free on all platforms (check `is_lock_free()`; if not, the "lock-free" structure silently uses a lock)
- **More contention on the same cache line**: the stamp changes on every update
- **Still hard to get right**: pair the stamp scheme with a reclamation scheme for C/C++

### Reading the diagram

A `version 42` box sits next to `head`. **Think of every arrow into `head` as carrying two numbers now: where `head` points and which version it is on.** Say why the CAS in step 4's scenario would fail when `head` is `(A, v10)` and the thread expects `(A, v7)`.

### What an interviewer will push on

*"How do you fix ABA?"* "Make the compared value change whenever the state changes: pair the pointer with a monotonically increasing version, and CAS both together, like Java's `AtomicStampedReference` or a double-width CAS. Alternatives are hazard pointers or epoch reclamation to stop reuse of memory, or a garbage collector. A 64-bit counter doesn't realistically wrap."

*"Where else do you see this idea?"* "Optimistic locking in databases and HTTP: a version column or ETag, with an update that succeeds only if the version still matches, retrying on conflict. It's a CAS at row or resource level."

> **New words**
> - **Version / stamp / tag:** a counter paired with a value to detect any change.
> - **`AtomicStampedReference`:** Java's reference-plus-stamp atomic.
> - **Double-width CAS:** CAS on two adjacent words.
> - **LL/SC:** load-linked/store-conditional, a hardware primitive that detects any intervening write.
> - **Epoch-based reclamation:** freeing memory once all threads have moved past an epoch.
> - **Optimistic locking:** updating only if the row's version is unchanged.
> - **ETag / `If-Match`:** HTTP's version check.

### Check yourself

**1. Why does a version number defeat ABA?**
It increases on every change, so even if the pointer returns to the same value the version differs and the stale CAS fails.

**2. What is the database equivalent?**
A version column checked in the `WHERE` clause (optimistic locking): zero rows updated means a conflict, so re-read and retry.

## 6
### Library: reach for these

In practice you almost never write a lock-free structure; you **use** one. The caption: *"Concurrent maps, blocking queues, adders and atomics are written by people who test them for a living."*

### The decision table

| Need | Java | Python | Go | Notes |
|---|---|---|---|---|
| Shared counter, one hot value | `LongAdder` (heavy contention), `AtomicLong` | `itertools.count()` for IDs; a lock or `threading.Lock` for the rest | `atomic.Int64` | Adders stripe the counter across cells |
| Flag / reference swap | `AtomicBoolean`, `AtomicReference` | Plain reference assignment is atomic (GIL) | `atomic.Pointer[T]`, `atomic.Value` | Swap an **immutable** snapshot |
| Concurrent map | `ConcurrentHashMap` | `dict` (individual ops are atomic under the GIL, compound ones aren't) + lock; or sharded | `sync.Map` (read-mostly/disjoint keys), or `map` + `RWMutex` | Know which operations are atomic (`computeIfAbsent`) |
| Producer–consumer queue | `LinkedBlockingQueue`, `ArrayBlockingQueue` | `queue.Queue`, `collections.deque` (thread-safe append/pop) | buffered channel | Blocking, with back-pressure |
| Non-blocking queue | `ConcurrentLinkedQueue`, `ConcurrentLinkedDeque` | `collections.deque` | channel + `select` | When blocking isn't wanted |
| Very fast hand-off, one producer | **Disruptor** ring buffer | n/a | channel | Latency-critical, pre-allocated |
| Sorted concurrent map/set | `ConcurrentSkipListMap/Set` | `sortedcontainers` + lock | tree + mutex | Range queries |
| Read-mostly list | `CopyOnWriteArrayList` | immutable tuple replaced under a lock | immutable slice swapped via atomic pointer | Writers copy the whole list |
| Per-thread data | `ThreadLocal` | `threading.local()` | goroutine-local via context/args | No sharing at all |
| Run something once | `Lazy` holder idiom, `AtomicReference` | `functools.cache`, module import | `sync.Once` | Safe lazy init |
| Rate limiting, concurrency limits | `Semaphore`, Guava `RateLimiter` | `asyncio.Semaphore` | `x/time/rate` | Semaphore lesson |
| Reference counting | `AtomicInteger` | `sys.getrefcount` internal | `atomic.Int32` | Careful with ordering |

### Counters: why `LongAdder` beats an atomic

A single `AtomicLong` under 64 threads is a CAS free-for-all on one cache line: each success invalidates the line on every other core; most CASes fail and retry. **`LongAdder`** keeps several **cells**; each thread (hashed) updates its own cell with a CAS that rarely collides, and `sum()` adds the cells:

```
AtomicLong:   64 threads, 100M increments → ~3 s on a 32-core box (contended CAS)
LongAdder:    the same → ~0.2 s   (illustrative; typically 5–20× faster under heavy contention)
```

Trade-off: `sum()` is not an atomic snapshot (it's weakly consistent), and it uses more memory. It's perfect for metrics, and wrong for "generate unique IDs" (use `AtomicLong.incrementAndGet`, `AtomicLong` or a sequence).

### The same trick in Python and elsewhere

- Per-thread counters merged on read (`threading.local` plus a registry)
- **Sharded counters**: `counters[thread_id % N]` each with its own lock
- Prometheus client libraries use these under the hood

### Know what is atomic and what isn't

```java
// NOT atomic as a pair: another thread can interleave between the two calls
if (!map.containsKey(k)) map.put(k, v);

// atomic: one operation
map.putIfAbsent(k, v);
map.computeIfAbsent(k, key -> expensive(key));      // the function runs at most once per key
map.merge(k, 1, Integer::sum);                      // atomic counter per key
```

```python
# Under CPython's GIL a single dict operation is atomic, a compound sequence is not:
d[k] = d.get(k, 0) + 1          # RACE: read and write are separate steps → use a lock or Counter + lock
```

```go
var m sync.Map
v, loaded := m.LoadOrStore(key, newValue)    // atomic get-or-insert
```

"Thread-safe collection" means **each operation is safe**, not that **your sequence of operations** is. Check-then-act on a concurrent map is still a race unless you use its compound operations.

### Choosing between locks and lock-free structures

Process:

1. **Start with the simplest correct thing:** a lock around plain structures, or a standard concurrent collection
2. **Measure.** Is it a bottleneck? (A profile of lock waits, throughput under realistic load)
3. If yes: shorten the critical section, shard, use a better structure, then consider atomics/adders for hot counters or flags
4. **Hand-written lock-free** structures only when measurements demand it *and* a library doesn't provide it, with a model checker/stress test and an expert review

### Testing concurrent code

You can't prove concurrency correct by running it once. Tools:

| Tool | Finds |
|---|---|
| **ThreadSanitizer** (`-fsanitize=thread`, Go `-race`) | Data races at runtime |
| **Stress tests**: many threads, millions of ops, random delays, run in CI for minutes | Rare interleavings |
| **jcstress** (Java), **loom** (Rust), **Relacy**, **CDSChecker** | Systematically explore interleavings and memory-model behaviours |
| **TLA+ / model checking** | Design-level protocol bugs (used for lock-free designs at AWS, etc.) |
| **Linearizability checkers** (Jepsen's Knossos, Porcupine) | Whether recorded histories are linearizable |
| Property tests with invariant assertions | Counts, sums, no duplicates, no lost items |

```python
def test_queue_no_loss_no_duplicates():
    q, produced, consumed = MyQueue(), set(range(10_000)), []
    with ThreadPoolExecutor(8) as pool:
        for i in produced: pool.submit(q.put, i)
        futures = [pool.submit(lambda: [q.get() for _ in range(1250)]) for _ in range(8)]
        for f in futures: consumed += f.result()
    assert sorted(consumed) == sorted(produced)          # every item exactly once
```

### The honest guidance

> Use the library. If you must write your own, say so out loud in an interview, explain what you would test and why a lock would be the baseline.

### Reading the diagram

The picture reduces to `thread 1`, `thread 2` and `head`. **A library collection is that same picture with the hard parts already solved behind the box: the CAS loops, the reclamation and the memory ordering.** Say which of the table's rows you would pick for a request counter exported as a metric, and why not a plain atomic.

### What an interviewer will push on

*"Which concurrent collections do you use and why?"* "I use the standard library's: a concurrent hash map with atomic compound operations like `computeIfAbsent`, blocking queues for hand-off, atomics for flags and counters, and adders where many threads hit one counter. They're heavily tested; I wouldn't write my own lock-free structure unless profiling demanded it and no library fit."

*"Is `ConcurrentHashMap` enough to make my check-then-put thread-safe?"* "Not if I call contains and put separately: each is safe but the pair isn't. I'd use `putIfAbsent`, `computeIfAbsent` or `merge`, which are atomic."

> **New words**
> - **`LongAdder`:** a striped counter for heavy contention.
> - **Copy-on-write collection:** every write copies the whole structure.
> - **Compound operation:** a single atomic method doing check and act.
> - **ThreadSanitizer / `-race`:** a runtime data-race detector.
> - **Model checking:** systematic exploration of all interleavings.
> - **Linearizability checker:** verifies a history could come from an atomic structure.
> - **`sync.Once`:** run an initialiser exactly once.

### Check yourself

**1. Why is `LongAdder` faster than `AtomicLong` under heavy contention?**
Threads update separate cells, so their CASes rarely collide, and the cells are summed only when read.

**2. Why is `if not in map: put` unsafe on a concurrent map?**
Each call is safe, but another thread can insert between them; use an atomic compound operation.

## 7
### Limits: one word at a time

Why not make *everything* lock-free? The caption: *"An invariant over several locations is very hard without locks. That is usually the reason to use one."* And the callout: *"Say 'I would use a mutex here and measure' unless the interviewer asks for the lock-free version."*

### The core limitation: atomic on one word

CAS makes **one memory word** change atomically (two with a double-width CAS). Real invariants usually span **several** locations:

- "Debit account A **and** credit account B"
- "Remove the item from the list **and** decrement the size **and** update the index"
- "The total equals the sum of the parts"

Between two separate CASes, another thread can observe a state where **only one** has happened. To protect a multi-word invariant lock-free you must either:

1. **Squeeze it into one word** (pack fields together, e.g. a 64-bit value holding two 32-bit counters, or an immutable snapshot object swapped with one pointer CAS)
2. Use **multi-word CAS (MCAS/DCAS)**: software constructions exist but are slow and complex (or **hardware transactional memory**, e.g. Intel TSX, which was disabled in many CPUs after security flaws)
3. Use **descriptors and helping**: publish a descriptor of the whole operation; other threads help finish it (research-level)
4. Use a **lock** (the practical answer)

### The snapshot trick, and its limit

```java
record Balances(long a, long b) {}                    // immutable pair
AtomicReference<Balances> state = new AtomicReference<>(new Balances(100, 50));

void transfer(long amount) {
    while (true) {
        Balances old = state.get();
        Balances next = new Balances(old.a() - amount, old.b() + amount);
        if (state.compareAndSet(old, next)) return;     // both change in ONE swap
    }
}
```

This works because the invariant lives in **one immutable object**. It costs an allocation per update and doesn't scale to large state (copying a million-entry map per update is absurd), so there it's the **copy-on-write** read-mostly pattern, or a persistent (structure-sharing) data structure (Clojure, Scala, Immutable.js).

### Why lock-free can lose in practice

| Reason | Detail |
|---|---|
| **Complexity** | Subtle interleavings, memory-ordering rules, ABA, reclamation; bugs survive years |
| **Retries under contention** | Wasted work and cache-line bouncing |
| **Not always faster** | A well-sharded lock is often just as quick; locks park threads and free the CPU, spinning CASes burn it |
| **Hard to extend** | Adding a second field to a lock-free structure is a redesign; with a lock it's a line |
| **Hard to test and debug** | Failures are rare, timing-dependent, and vanish under a debugger |
| **Starvation possible** | Lock-free doesn't promise fairness to each thread |
| **Memory model dependence** | Code correct on x86 (strong ordering) may break on ARM (weaker) |

Published lock-free algorithms have repeatedly turned out to contain subtle bugs found years later, so even experts get them wrong. Lock-free is a specialist's tool for **hot, small, well-understood** structures.

### Where lock-free *is* worth it

- **Counters, flags, sequence numbers, reference counts**: single words, where atomics are simple and correct
- **Publishing immutable snapshots** (config, routing tables, feature flags)
- **Single-producer single-consumer ring buffers** (audio, network drivers, trading engines)
- **Latency-critical paths** where a lock's worst-case wait (a pre-empted holder) is unacceptable: real-time, kernels, interrupt handlers (which **can't sleep**)
- **Libraries** you can reuse (the previous step)
- **Read-mostly structures** with RCU or copy-on-write

### How to answer in an interview

The callout is practical advice: *"Say 'I would use a mutex here and measure' unless the interviewer asks for the lock-free version."* For most design questions (an LRU cache, a rate limiter, a bank transfer, a parking lot):

1. State the **invariant** and which operations must be atomic
2. Use a **mutex** (or the standard library's concurrent structure) as the baseline: correct and clear
3. Say you'd **measure contention** (lock wait and hold times), then **reduce** it with shorter critical sections, sharding, or atomics for simple counters
4. **Mention** lock-free (CAS loops, Treiber stack, ABA, versions) to show you understand the trade-off, and **implement** it only if asked

If asked "now make it lock-free", you have the pattern: *read, compute privately, CAS, retry; mind ABA; mind memory reclamation; keep the invariant in one word or one immutable object.*

### Summary of the lesson

| Step | The point |
|---|---|
| Optimism | CAS: read, compute, swap only if unchanged |
| Retry | Loser retries; no lock held; work must be pure; contention costs retries |
| Stack | Treiber stack swings one pointer; queues need helping |
| ABA | Value changes and returns; CAS is fooled |
| Versions | Stamp with a counter (or hazard pointers, GC) to detect any change |
| Library | Use concurrent collections, adders, atomics; know which ops are atomic |
| Limits | One word at a time; multi-location invariants need locks; baseline with a mutex and measure |

### The whole answer, in one minute

> "Compare-and-swap is an atomic instruction that updates a location only if it still holds the value you read, so threads update shared state optimistically: read, compute privately, CAS, and retry if it failed. Nobody holds a lock, so a stalled thread can't block the others, and a failed CAS means someone else progressed. A Treiber stack is the classic: push links a new node to the head and swings head; pop swings head to its next. The catch is ABA, where a value changes and returns, so CAS succeeds on stale assumptions; I'd pair the pointer with a version counter, use hazard pointers or epochs where memory is reused manually, or rely on garbage collection. In practice I use library structures, concurrent maps with atomic compound operations, blocking queues, atomics and striped adders, rather than writing my own, because atomics work one word at a time and multi-location invariants are far easier and safer with a mutex. So my default is a mutex, measure the contention, and reach for lock-free techniques only where the numbers justify them."

### Reading the diagram

The final diagram combines everything: two threads, `head`, the chain of nodes and the `version 42` stamp. **Every arrow in it is a single-word operation; the moment an invariant needs two arrows to change together, the picture needs a lock drawn around them.** Say which invariant from your own code would need that lock.

### What an interviewer will push on

*"Why not make all concurrent code lock-free?"* "CAS is atomic on one word, but real invariants span several locations, which lock-free code can handle only by packing them into one immutable snapshot or using very complex multi-word schemes. Lock-free code is hard to write, test and extend, can waste work under contention, and often isn't faster than a well-sharded lock. I use it for simple counters, flags and snapshots, and otherwise start with a mutex and measure."

*"How would you answer a design question about a concurrent cache?"* "A mutex around the data structure, or sharded locks, with short critical sections and no I/O inside; measure contention; offer atomics or a concurrent map for hot spots; and say a lock-free version is possible with CAS and versioning but isn't justified without evidence."

> **New words**
> - **Multi-word CAS (MCAS / DCAS):** an atomic update of several words.
> - **Hardware transactional memory:** CPU support for atomic multi-word transactions.
> - **Descriptor:** a published record of an in-progress multi-step operation.
> - **Persistent data structure:** an immutable structure that shares most of its parts between versions.
> - **Invariant:** a property that must hold between operations.
> - **Memory model:** the rules for what orderings of reads and writes are visible.

### Check yourself

**1. Why are multi-field invariants hard without locks?**
CAS changes one word at a time, so another thread can observe a state where only some fields have changed.

**2. What is the practical way to keep a two-field invariant lock-free?**
Put both fields in one immutable object and swap it with a single pointer CAS.

**3. What should your default be in an interview, and why?**
A mutex plus measuring contention, since it's correct and simple, mentioning lock-free techniques and building them only on request.
