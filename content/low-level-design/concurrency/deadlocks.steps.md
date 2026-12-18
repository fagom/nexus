## 1
### Setup: two locks, opposite order

Picture a narrow lane in an old Delhi market where two handcarts meet head-on. Each cart-puller will not reverse until the other moves out of the way, and neither can pass. They are both perfectly polite and perfectly stuck. Nobody did anything wrong individually; the problem is the *combination*.

That is a **deadlock**: threads each holding something the other needs, so none can ever continue. The caption gives the smallest software version: *"One transfer locks A then B; the reverse transfer locks B then A."*

### The bank transfer

```python
class Account:
    def __init__(self, name, balance):
        self.name, self.balance = name, balance
        self.lock = threading.Lock()

def transfer(src, dst, amount):
    with src.lock:                       # take the source's lock first
        with dst.lock:                   # then the destination's
            src.balance -= amount
            dst.balance += amount
```

Looks sensible: both accounts are locked so the debit and credit appear together (the invariant from the race-conditions lesson). Now two threads run at almost the same moment:

```
Thread 1:  transfer(A, B, 100)      locks A first, then wants B
Thread 2:  transfer(B, A, 50)       locks B first, then wants A
```

The picture shows exactly this: `thread 1(A → B)`, `thread 2(B → A)`, `lock A`, `lock B`, with arrows `t1>a:holds`, `t2>b:holds`, `t1>b:wants`, `t2>a:wants`.

### How likely?

Each transfer holds its first lock for only a few microseconds before asking for the second. The two threads must each take their first lock **in the same few-microsecond window**. In a quiet test, that never happens. With hundreds of transfers per second between popular accounts, it happens eventually: say once a week, at 2 a.m., when the nightly job overlaps with a customer. As with races, rarity buys it a long life.

### Where else this shape appears

| Code | Lock 1 | Lock 2 | The reverse order lives in... |
|---|---|---|---|
| Transfer A→B and B→A | A's lock | B's lock | The other transfer |
| `a.merge(b)` and `b.merge(a)` | a's lock | b's lock | The mirrored call |
| `parent.add(child)` and `child.set_parent(parent)` | parent | child | Opposite call chains |
| Two services each calling the other while holding a lock | local | remote | The other service |
| A method that locks `X` then calls a callback that locks `Y`, while another path locks `Y` then calls into `X` | X | Y | Another thread's path |
| Two database transactions updating the same two rows in different order | row 1 | row 2 | The other transaction |

The hidden version is the nastiest: you never write two `with` statements side by side. A lock is held in one function and the second is taken three calls deeper, in code you didn't write.

### Not just locks

Anything that is **held while waiting for something else** can deadlock:

- A thread pool where tasks wait for other tasks submitted to the **same** pool, so all workers are waiting and none is free to run the awaited task
- A bounded queue where producers and consumers each wait for the other to make room or items
- Two processes with file locks
- Threads waiting for connections from a pool while holding one

### Why "deadlock" is worse than a crash

A crash is loud: a stack trace, an alert, a restart. A deadlock is **silent**. The process stays alive, health checks may even pass (a separate thread answers `/health`), and the CPU graph goes flat. Requests just start timing out. The step after next covers how to find it.

### Reading the diagram

Four boxes: `thread 1(A → B)`, `thread 2(B → A)`, `lock A` and `lock B`, with four arrows. **Two say "holds" and two say "wants"; each thread holds one lock and wants the other.** Before the next step, trace the four arrows with your finger and notice that they form a loop.

### What an interviewer will push on

*"What is a deadlock? Give an example."* "Threads each holding a resource another needs, so none can proceed. The classic is transferring money: one thread locks account A then B while another locks B then A; each holds one lock and waits for the other forever."

*"Why is a deadlock hard to notice?"* "There's no exception or crash. The threads simply stop, CPU goes quiet, and the symptom is requests timing out, often under load that's hard to reproduce."

> **New words**
> - **Deadlock:** threads permanently waiting for each other.
> - **Lock order:** the sequence in which a thread takes several locks.
> - **Holds / wants:** the resources a thread owns and the one it's waiting for.
> - **Hung process:** alive but making no progress.
> - **Thread-pool starvation deadlock:** tasks waiting for tasks queued behind them.

### Check yourself

**1. What does each thread hold and want in the transfer example?**
Thread 1 holds A and wants B; thread 2 holds B and wants A.

**2. Why might the test suite never catch it?**
The overlapping window is a few microseconds, so it needs rare timing or heavy load.

## 2
### Cycle: each holds what the other needs

Follow the timeline step by step. The caption: *"Both wait for ever. No error, no CPU, only silence."*

### The unlucky timing

```
time │ Thread 1: transfer(A → B)         │ Thread 2: transfer(B → A)
─────┼───────────────────────────────────┼─────────────────────────────────
 1   │ acquire A.lock ✓                  │
 2   │                                   │ acquire B.lock ✓
 3   │ acquire B.lock … B is held → WAIT │
 4   │                                   │ acquire A.lock … A is held → WAIT
 5   │ (waiting for T2 to release B)     │ (waiting for T1 to release A)
 ∞   │ still waiting                     │ still waiting
```

Thread 1 will release A only after finishing the transfer, which needs B. Thread 2 will release B only after the transfer, which needs A. **Each is waiting for an event that only the other can cause, and the other is waiting for it.** There's no way out without outside help.

### The wait-for graph

A tidy way to reason about deadlocks is to draw a graph: a node per thread, with an arrow `T1 → T2` meaning "T1 is waiting for a lock that T2 holds".

```
T1 ──waits for B (held by)──▶ T2
T2 ──waits for A (held by)──▶ T1
```

An arrow loop, **a cycle**, means deadlock. No cycle, no deadlock (someone can always finish and release). The picture draws it with the four lock arrows. Databases and some runtimes build this **wait-for graph** to detect deadlocks automatically (step 7).

### What it looks like from outside

| Observation | Meaning |
|---|---|
| Requests to certain endpoints hang, then time out | Threads serving them are stuck |
| CPU near zero while load is high | Nobody is working |
| Thread count rises, then the pool is exhausted | New requests wait for stuck threads |
| Memory and GC normal | It's not a leak |
| Other endpoints still work (for a while) | Only some locks are involved |
| Restarting "fixes" it, until next time | Typical deadlock folklore |

### Why no error

Waiting on a lock is a legitimate state. The runtime can't tell "waiting a long time" from "waiting forever". A plain `lock.acquire()` has no timeout by default, so the thread sits in the kernel, consuming no CPU. Unlike an infinite loop, there isn't even a hot core to spot.

### A close relative: the self-deadlock

From the mutexes lesson: a thread that tries to re-acquire a non-reentrant lock it already holds waits for itself. A cycle of length one. The wait-for graph has an arrow from the thread to itself.

### Deadlock in two threads is the easy case

Real deadlocks can involve a ring of many threads:

```
T1 holds A wants B      T2 holds B wants C      T3 holds C wants D      T4 holds D wants A
```

Any ring of any length is a deadlock; and the more locks and threads, the harder to see by reading code. Even if each pair looks fine, the **global** picture has a cycle.

### A sleep makes it reproducible

To show a deadlock to yourself or in a test, widen the window between the two acquisitions:

```python
def transfer(src, dst, amount):
    with src.lock:
        time.sleep(0.1)                 # make the interleaving near-certain
        with dst.lock:
            ...
```

Now two opposite transfers started together deadlock on almost every run. Don't ship the sleep; use it to prove a suspected cycle and to verify that a fix works.

### Reading the diagram

The same four boxes and four arrows. **Follow them: thread 1 → lock A (holds), thread 1 → lock B (wants), thread 2 → lock B (holds), thread 2 → lock A (wants), and you're back where you began.** That closed loop is the whole bug. Say which of the four arrows you'd have to remove to break it.

### What an interviewer will push on

*"Walk me through how the deadlock happens."* "Thread 1 takes A and thread 2 takes B. Then thread 1 asks for B, held by thread 2, and thread 2 asks for A, held by thread 1. Each will release its lock only after getting the other, so both wait forever. It's a cycle in the wait-for graph."

*"How would you tell a deadlock from a slow system?"* "A deadlock shows near-zero CPU, threads parked in lock acquisition, and no progress however long you wait. A thread dump shows the cycle: each thread waiting for a lock another holds."

> **New words**
> - **Wait-for graph:** a graph with an edge from a thread to the thread holding the lock it wants.
> - **Cycle:** a closed loop of edges.
> - **Self-deadlock:** a cycle of length one.
> - **Hot core:** a CPU core running flat out.
> - **Widening the window:** adding a delay to make a race or deadlock likely.

### Check yourself

**1. What in a wait-for graph signals a deadlock?**
A cycle: a closed chain of threads each waiting for the next.

**2. Why is a hung deadlocked process often "quiet"?**
The blocked threads sleep in the kernel, so there is no CPU use, no error and no log output.

## 3
### Conditions: all four are required

In 1971 Coffman and his colleagues named four conditions that must **all** hold for a deadlock. The caption: *"Exclusive resources, holding while waiting, no forced release and a circular chain. Remove any one."* This is both a diagnostic checklist and a menu of cures.

### The four conditions

| # | Condition | Meaning | In the transfer example |
|---|---|---|---|
| 1 | **Mutual exclusion** | A resource can be held by only one thread at a time | A lock is held by one thread |
| 2 | **Hold and wait** | A thread holds one resource while waiting for another | T1 holds A while waiting for B |
| 3 | **No pre-emption** | A resource can't be taken away from a holder; it must be released voluntarily | Nobody can force T1 to give up A |
| 4 | **Circular wait** | A cycle of threads, each waiting for a resource held by the next | T1 waits on T2, T2 waits on T1 |

If **any one** is false, deadlock is impossible. So prevention means choosing one condition to break.

### Breaking each condition

**Break 1: mutual exclusion.** Avoid exclusive resources.

- Use **immutable** data or **read-only** access (no lock needed)
- Use **lock-free** structures or atomics
- Use **read locks** shared by many readers
- Give each thread its own copy

*Limit:* many resources are inherently exclusive (a file being written, a bank balance).

**Break 2: hold and wait.** Acquire everything at once, or hold nothing while waiting.

```python
# take both locks "atomically" or take neither
def transfer(src, dst, amount):
    while True:
        if src.lock.acquire(blocking=False):
            if dst.lock.acquire(blocking=False):
                try:
                    ...transfer...
                    return
                finally:
                    dst.lock.release(); src.lock.release()
            src.lock.release()              # couldn't get the second: give up the first
        time.sleep(random.uniform(0, 0.01)) # back off (step 5)
```

Or use **one coarse lock** for both accounts (a single lock around the whole bank), trading parallelism for simplicity. Or have a single thread own both operations.

**Break 3: no pre-emption.** Allow a lock to be taken away or given up on timeout.

```python
if not dst.lock.acquire(timeout=0.5):
    src.lock.release()                      # forced to let go: pre-emption by timeout
    retry_later()
```

Databases do this: they **kill one transaction** (the victim) to free its locks (step 7).

**Break 4: circular wait.** Impose a **global order** on locks and always acquire in that order. A cycle would need some thread to wait for a lock *earlier* in the order than one it holds, which the rule forbids. This is the **most practical** cure, and the subject of the next step.

### Which to choose?

| Strategy | Pros | Cons |
|---|---|---|
| **Lock ordering** (break circular wait) | No runtime cost; simple rule; static checking possible | Needs discipline; hard if locks are discovered dynamically |
| **Try-lock with back-off** (break hold-and-wait / no-preemption) | Works when ordering isn't known | Risk of livelock; retries cost CPU |
| **Coarse lock** (break hold-and-wait) | Simplest | Less concurrency |
| **Avoid sharing** (break mutual exclusion) | Eliminates the class | Not always possible |
| **Detection and recovery** (databases) | Maximum concurrency | Needs victim-selection and retries |

### A mnemonic

> **E**xclusive, **H**old-and-wait, **N**o preemption, **C**ircular. If you're asked "what are the four conditions?" say them, then say *"and the practical cure is to break circular wait with a global lock order."*

### Deadlock avoidance versus prevention

- **Prevention:** structure the program so one condition can never hold (ordering rules)
- **Avoidance:** the system checks, before granting a request, that it won't lead to an unsafe state (the **banker's algorithm** in operating systems textbooks). It needs to know in advance each thread's maximum needs: rare in application code
- **Detection and recovery:** allow deadlocks, detect them, and break them (databases)
- **Ignore ("ostrich algorithm"):** what many general-purpose operating systems do for user-level locks: deadlocks are your bug

### Seeing the four in a thread dump

When you diagnose a hang (step 7), you verify that exactly these things are true: exclusive locks, each thread holding at least one, no timeouts, and a ring. The dump will show this directly in Java (`jstack` prints "Found one Java-level deadlock") and, with a little reading, elsewhere.

### Reading the diagram

The picture is the same four boxes. **Label the arrows with the four conditions: the lock boxes are exclusive (1), the "holds" arrows show hold-and-wait (2), nothing in the picture can take a lock away (3), and the four arrows form a ring (4).** Say which of the four conditions a lock timeout removes.

### What an interviewer will push on

*"What are the necessary conditions for deadlock?"* "Mutual exclusion, hold and wait, no pre-emption, and circular wait. All four must hold, so breaking any one prevents deadlock. In practice the usual cure is breaking circular wait with a global lock ordering."

*"Which conditions can't you usually remove?"* "Mutual exclusion, for resources that really are exclusive, and no pre-emption for locks, though timeouts can simulate it. That's why ordering or avoiding holding while waiting are the common approaches."

> **New words**
> - **Coffman conditions:** the four necessary conditions for deadlock.
> - **Mutual exclusion:** a resource held by one thread at a time.
> - **Hold and wait:** holding one resource while waiting for another.
> - **No pre-emption:** resources can't be forcibly taken away.
> - **Circular wait:** a ring of threads each waiting on the next.
> - **Banker's algorithm:** a deadlock-avoidance method.
> - **Victim:** the transaction a database aborts to break a deadlock.

### Check yourself

**1. Name the four conditions.**
Mutual exclusion, hold and wait, no pre-emption, circular wait.

**2. Which condition does a global lock order break?**
Circular wait.

## 4
### Ordering: everyone takes A first

The most reliable cure is a rule. The caption: *"With one global order a cycle cannot form. Order by a stable id."* The `changes` line reads `+ lock ordering`, and the picture adds the note `order: A before B`.

### Why ordering works

Give every lock a **rank** (a number). Rule: *a thread may only acquire a lock whose rank is higher than any lock it already holds.* Suppose a cycle existed: `T1 holds L1 wants L2`, `T2 holds L2 wants L1`. For T1, rank(L2) > rank(L1). For T2, rank(L1) > rank(L2). Both can't be true. **No cycle is possible**, so no deadlock, whatever the timing.

```
Rank: A = 1, B = 2
T1: A then B ✓            T2: A then B ✓ (it also takes A first now)
T2 arrives while T1 holds A: T2 waits for A (not holding anything), so T1 can take B, finish, release both.
```

The second thread **waits without holding anything the first needs**, so the first always makes progress.

### Applying it to transfers

Order by a **stable, unique id**, such as the account number:

```python
def transfer(src, dst, amount):
    first, second = (src, dst) if src.id < dst.id else (dst, src)
    with first.lock:
        with second.lock:
            src.balance -= amount
            dst.balance += amount
```

Now `transfer(A, B)` and `transfer(B, A)` both lock the lower id first. The debit and credit directions are unchanged; only the **lock order** is normalised.

**Edge case:** `src is dst` (a transfer to the same account). Locking `first` and `second` would try to take the same non-reentrant lock twice: a self-deadlock. Handle it:

```python
if src is dst:
    raise ValueError("cannot transfer to the same account")
```

### Choosing the ordering key

| Key | Good for | Watch out for |
|---|---|---|
| **A database primary key / account number** | Entities with ids | Ids must be unique and immutable |
| **Memory address** (`id(obj)` in Python, `System.identityHashCode`) | Arbitrary objects | `identityHashCode` isn't unique (collisions need a tie-breaker lock); addresses can change in moving collectors, `id()` is stable for an object's lifetime in CPython |
| **A name or string** | Named resources | Must be unique |
| **A fixed class-level rank** (e.g. `DB_LOCK < CACHE_LOCK < FILE_LOCK`) | A small set of well-known locks | Needs documenting |
| **Hierarchy** (parent before child) | Trees | Operations that go "up" the tree break the order |

For dynamic locks (an unknown number of accounts), sort by id; for fixed locks, document a hierarchy.

### Several locks at once

```python
def lock_all(*accounts):
    ordered = sorted(accounts, key=lambda a: a.id)
    for a in ordered:
        a.lock.acquire()
    return ordered

def unlock_all(ordered):
    for a in reversed(ordered):
        a.lock.release()
```

Or use `contextlib.ExitStack` to enter several locks in sorted order and unwind on exceptions.

### Document and enforce the order

An order that lives only in people's heads will be broken. Make it visible:

```python
# LOCK ORDER (always acquire in this order):
#   1. registry_lock
#   2. account.lock  (lower id first)
#   3. audit_lock
```

Ways to enforce it:

- **Code review checklists**
- **A tiny lock wrapper that checks order** in debug builds: it keeps a thread-local stack of held ranks and raises if a lower rank is requested

```python
_held = threading.local()

class RankedLock:
    def __init__(self, rank, name):
        self.rank, self.name, self._lock = rank, name, threading.Lock()
    def __enter__(self):
        stack = getattr(_held, "stack", [])
        if stack and stack[-1].rank >= self.rank:
            raise RuntimeError(f"lock order violation: {self.name} after {stack[-1].name}")
        self._lock.acquire()
        _held.stack = stack + [self]
    def __exit__(self, *a):
        _held.stack = _held.stack[:-1]
        self._lock.release()
```

- **Tools:** ThreadSanitizer's deadlock detector (it records the order locks are taken and warns about *potential* inversions even when no deadlock occurred), Java's lock-order checkers, Linux kernel's `lockdep`

### Hidden orders: callbacks

Ordering fails quietly when a lock is taken inside a **callback** or an **overridable method**. Code in module X holds lock `X` and calls `listener.onEvent()`, which in module Y takes lock `Y`; elsewhere Y holds `Y` and calls into X. The cure here is the "don't call out while holding a lock" rule: release `X` before calling the listener (copy the data first).

### Limits of ordering

- You must **know all locks** a code path will need before taking the first, or at least their order. In large systems where locks are discovered during processing (walking a graph), that isn't always possible
- Merging two modules with different orderings can introduce inversions
- It doesn't cure **other** waits: a thread holding lock A waiting on a queue or a network response can still be part of a cycle with a thread that needs A to send that response

### A worked trace with ordering

Accounts: id 7 and id 12. Two simultaneous calls: `transfer(12 → 7, 50)` and `transfer(7 → 12, 100)`.

```
Both compute first = account 7, second = account 12.
Thread 1 takes lock 7 ✓.
Thread 2 tries lock 7 → waits (holding nothing).
Thread 1 takes lock 12 ✓ → transfers → releases 12, then 7.
Thread 2 takes lock 7 ✓ → takes 12 ✓ → transfers → releases.
```

No cycle: Thread 2 never held anything while waiting.

### Reading the diagram

The picture adds a box `order: A before B`. **The four arrows are the same, but the rule says thread 2's "holds B, wants A" arrow can never occur, because it must take A first.** Say which of the two threads would wait, and what it would be holding while it waits.

### What an interviewer will push on

*"How do you prevent deadlocks in a transfer between two accounts?"* "Impose a global order on the locks, for example by account id, and always acquire the lower id first regardless of the transfer direction. With a fixed order no cycle can form. I'd handle the same-account case separately, since it would lock twice."

*"What if the locks aren't known in advance?"* "Then ordering is harder: I'd acquire with timeouts and back off, restructure so I need only one lock at a time, or hold a single coarser lock. I'd also avoid calling unknown code while holding a lock."

> **New words**
> - **Lock ordering (hierarchy):** a global rule for the sequence of acquisition.
> - **Rank:** a number defining a lock's place in the order.
> - **Stable id:** an identifier that never changes.
> - **Lock inversion:** acquiring locks in opposite orders in different places.
> - **`lockdep`:** a Linux kernel tool that checks lock ordering.
> - **ExitStack:** a Python helper for entering many context managers.

### Check yourself

**1. Why can't a cycle form under a global order?**
A cycle would need one thread to wait for a lock of lower rank than one it holds, which the rule forbids.

**2. What special case breaks the sorted-ids transfer?**
Source and destination being the same account, which would try to lock the same lock twice.

## 5
### Back off: try, then release

Sometimes you can't impose an order, because you don't know which locks you'll need until you're already holding some. The caption: *"Attempt the second lock with a timeout; on failure release the first, wait a random time and retry."* This breaks **hold and wait** by never waiting indefinitely while holding.

### The pattern

```python
import random, time

def transfer(src, dst, amount, max_tries=20):
    for attempt in range(max_tries):
        if src.lock.acquire(timeout=0.05):               # got the first
            try:
                if dst.lock.acquire(timeout=0.05):       # try the second, briefly
                    try:
                        src.balance -= amount
                        dst.balance += amount
                        return True                      # done
                    finally:
                        dst.lock.release()
            finally:
                src.lock.release()                       # give up the first before retrying
        time.sleep(random.uniform(0, 0.01) * (2 ** min(attempt, 5)))   # random, growing back-off
    raise TransferBusy("could not lock both accounts")
```

If the second lock isn't available within 50 ms, we **release the first** and try again later. The other thread, which may have been waiting for *our* first lock, can now proceed. So there's no permanent hold-and-wait.

### The callout: livelock

*"Without randomness both retry in step for ever: livelock."* Suppose both threads use **the same fixed retry delay**:

```
T1: lock A ✓, try B ✗ (T2 has it) → release A, sleep 10 ms
T2: lock B ✓, try A ✗ (T1 has it) → release B, sleep 10 ms
(both wake together)
T1: lock A ✓, try B ✗ ... T2: lock B ✓, try A ✗ ...    ← exactly the same again
```

Neither is blocked, both are *busy* (acquiring, failing, releasing, sleeping), and **nothing gets done**. That's a **livelock**: threads actively responding to each other and making no progress. A real-life version: two people in a corridor who each step aside to let the other pass, in the same direction, repeatedly.

**Cure: randomness.** Each thread waits a **random** duration, so they fall out of step:

```
T1 sleeps 3 ms, T2 sleeps 8 ms → T1 retries first, takes both locks, finishes.
```

Plus **exponential back-off** (double the range each failure) to thin out contention under heavy load. This is the same approach as Ethernet's collision handling and TCP retries.

### Deadlock versus livelock versus starvation

| | Deadlock | Livelock | Starvation |
|---|---|---|---|
| Threads | All blocked | All running, busy | One (or some) never gets a turn |
| CPU use | Near zero | **High** | Normal for others |
| Progress | None | None | Others progress |
| Cause | Cycle of waits | Reactive retrying in lockstep | Unfair scheduling |
| Cure | Ordering, timeouts | Randomised back-off | Fair queues |

### Try-lock without waiting

An even lighter variant uses non-blocking attempts:

```python
def transfer(src, dst, amount):
    while True:
        if src.lock.acquire(blocking=False):
            if dst.lock.acquire(blocking=False):
                ...do it...; dst.lock.release(); src.lock.release(); return
            src.lock.release()
        time.sleep(random.random() * 0.001)
```

Java has `tryLock()` and `tryLock(timeout, unit)`; Go's `sync.Mutex` has `TryLock()` (added in Go 1.18, with a recommendation to use sparingly); C++ has `std::try_lock` and `std::scoped_lock` (which locks several mutexes with a built-in deadlock-avoidance algorithm: prefer it).

```cpp
std::scoped_lock lock(a.mutex, b.mutex);      // acquires both without deadlock, in any order
```

### Costs of back-off

- **Wasted work:** each retry redoes lock acquisitions; under heavy contention many cycles are wasted
- **Latency:** the unlucky operation waits through several back-offs
- **Needs a retry limit** and a failure path: what does the caller do if you give up?
- **Fairness:** unlucky threads may retry many times (a form of starvation)
- **Idempotent work only inside:** you must be able to abandon the attempt cleanly before changing state. Try to get **all** locks first, *then* modify

### Timeouts everywhere as a safety net

Even with ordering in place, using **timeouts on lock acquisition** turns a silent hang into a loud error:

```python
if not lock.acquire(timeout=30):
    log.error("lock wait exceeded 30 s", lock=name, holder=holder_thread_name)
    raise LockTimeout()
```

A deadlock you didn't prevent becomes an exception in your logs with a stack trace, plus an alert, instead of a mystery. Choose a timeout far above any legitimate hold time (say 100× the typical).

### A related idea: optimistic approaches

Another way to avoid holding while waiting is **optimistic concurrency**: read without locking, compute, then commit only if nothing changed (CAS or a version check), retrying on conflict. No locks are held while computing, so there's nothing to deadlock on. The next-but-one lessons build on this.

### Reading the diagram

The four arrows are the same. **Imagine thread 1's `t1>b:wants` arrow carrying a timer: when it expires, thread 1 lets go of lock A (breaking the ring) and tries again after a random pause.** Say what would go wrong if both threads used exactly the same pause.

### What an interviewer will push on

*"What if you can't order the locks?"* "I'd use try-lock with a timeout: take the first lock, try the second for a short time, and if that fails release the first, wait a random, growing delay and retry. That removes hold-and-wait."

*"What is livelock and how does it differ from deadlock?"* "In a livelock, threads keep running and reacting to each other, such as repeatedly backing off and retrying in lockstep, but make no progress. Deadlock is threads blocked; livelock is threads busy. Randomised back-off breaks the symmetry."

> **New words**
> - **Try-lock:** an attempt to take a lock without waiting indefinitely.
> - **Back-off:** pausing before retrying.
> - **Exponential back-off:** doubling the pause range after each failure.
> - **Jitter:** randomness added to delays.
> - **Livelock:** threads active but making no progress.
> - **`std::scoped_lock`:** C++ helper that locks several mutexes safely.

### Check yourself

**1. What makes back-off retries fail to resolve a conflict?**
Identical, fixed delays, so the threads retry in lockstep and collide again.

**2. What must you do before retrying after a failed second lock?**
Release the first lock, so the other thread can proceed.

## 6
### Starvation: never your turn

The third liveness failure is quieter than deadlock or livelock. The caption: *"A thread can be passed over indefinitely by unfair locks or a stream of readers. Fair queues fix it and cost throughput."* **Starvation** is when a thread is ready to run but **never gets** the resource it needs, while others keep going.

### How it arises

**1. Unfair locks (barging).** From the mutexes lesson: when a lock is released, a newly arriving thread can grab it ahead of sleepers. If new arrivals keep coming, a waiting thread may lose every time.

```
Lock released → T9 (just arrived) takes it → released → T10 takes it → ...
T2 has been waiting for ten minutes.
```

**2. Readers starving a writer.** With a read-write lock that lets readers in whenever other readers hold it, a continuous stream of readers means the **count never reaches zero**, so the writer waits forever.

```
R1 reading → W waits → R2 arrives, joins (readers allowed) → R1 leaves → R3 arrives... 
The reader count never hits 0, W starves.
```

**3. Priority issues.** A low-priority thread is never scheduled because higher-priority threads always have work. Worse is **priority inversion**: a low-priority thread holds a lock that a high-priority thread needs, while a medium-priority thread keeps pre-empting the low one, so the high-priority thread effectively waits on the medium. This famously caused system resets on the Mars Pathfinder spacecraft in 1997 (fixed by priority inheritance: the lock holder temporarily runs at the waiter's priority).

**4. Unfair work distribution.** A queue consumed by workers who each grab several items; one task type is always pushed behind others (a long job at the back of a LIFO stack never runs).

**5. Resource hogs.** A greedy tenant sending enormous batches monopolises a shared pool, and small tenants wait indefinitely (a "noisy neighbour").

### Starvation versus deadlock

| | Deadlock | Starvation |
|---|---|---|
| Is anyone making progress? | No (the involved threads) | **Yes**, others do |
| Will it resolve by itself? | Never | Possibly, if the load drops |
| Detectable by a cycle? | Yes | No: it's about *policy and load* |
| Typical symptom | Hang | One request type has terrible latency; "some users always time out" |

Starvation often shows as a **tail latency** problem: p50 is fine; p99.9 is awful because a few unlucky requests get passed over many times.

### The cures and their costs

| Fix | Mechanism | Cost |
|---|---|---|
| **Fair lock** | Waiters are served in arrival order (FIFO). Java `new ReentrantLock(true)`, `Semaphore(n, true)` | Lower throughput: a sleeping thread must be woken even though a running thread could take the lock instantly |
| **Writer preference** in RW locks | A waiting writer blocks new readers | Readers wait during writes |
| **Ticket locks / queued locks** | Take a number; served in order | Slightly slower uncontended |
| **Priority inheritance** | The lock holder inherits the waiter's priority | Needs OS or runtime support (POSIX `PTHREAD_PRIO_INHERIT`) |
| **Aging** | A waiting task's priority rises with its wait time | A little bookkeeping |
| **Per-tenant quotas / weighted fair queuing** | Each tenant gets a share; no tenant can take it all | Complexity |
| **Time limits on holders** | A thread can hold the lock for at most a given time | Possible interruption of work |

**The trade-off in one line:** *fairness costs throughput.* An unfair lock lets the running thread keep the CPU-warm lock and avoids a context switch; a fair lock forces hand-off to the longest waiter, which needs a wake-up (tens of microseconds). Choose fairness where **bounded waiting** matters more than peak throughput: user-facing latency, shared multi-tenant resources.

### An example: fair worker queue

```python
# a FIFO queue naturally serves in arrival order
tasks = queue.Queue()
# each worker repeatedly takes the oldest task
# vs a LIFO stack, where an old task at the bottom can starve under a steady stream of new ones
tasks = queue.LifoQueue()      # beware: starvation of old items under constant load
```

For priorities, use a priority queue with **aging**: effective priority = base priority + (time waited × factor), so old low-priority work eventually outranks fresh high-priority work.

### Detecting starvation

- **Per-request wait times**, not just averages: look at the **maximum** and the **99.9th percentile** of lock/queue wait
- **Per-tenant or per-type latency** breakdowns
- Metrics: `lock_wait_seconds` histogram; `queue_age_seconds` (the age of the oldest item): a growing oldest-age with a flat throughput means starvation
- Thread dumps showing the same thread waiting in the same place across several dumps taken minutes apart

### Formal terms (briefly)

- **Lock-free:** some thread always makes progress (system-wide), though individual threads may retry forever (starvation possible)
- **Wait-free:** every thread finishes in a bounded number of steps (no starvation, rarely practical)
- **Obstruction-free:** a thread makes progress if it runs alone

Useful for the vocabulary when discussing the last lesson on lock-free structures.

### Reading the diagram

The four-box diagram is unchanged. **Picture a third thread arriving over and over, always grabbing lock A just before thread 1 gets its turn: thread 1's "wants" arrow never resolves though nothing is deadlocked.** Say what a fair lock would do for thread 1, and what it would cost.

### What an interviewer will push on

*"What is starvation, and how does it differ from deadlock?"* "A thread is ready but never gets the resource, because others keep winning, for example barging on an unfair lock or a stream of readers blocking a writer. Unlike deadlock, others progress and there's no cycle. Fair queues, writer preference, aging and quotas fix it, at some cost to throughput."

*"What is priority inversion?"* "A low-priority thread holds a lock a high-priority thread needs, and medium-priority threads keep pre-empting the low one, so the high-priority thread is effectively delayed by the medium. Priority inheritance, temporarily boosting the holder, fixes it."

> **New words**
> - **Starvation:** a thread never gets the resource it needs.
> - **Barging:** a new arrival takes a lock ahead of waiting threads.
> - **Priority inversion:** a high-priority thread waits on a low-priority one.
> - **Priority inheritance:** a holder temporarily takes the waiter's higher priority.
> - **Aging:** raising the priority of long-waiting work.
> - **Noisy neighbour:** a heavy tenant degrading others on shared resources.
> - **Wait-free:** every thread finishes in bounded steps.

### Check yourself

**1. How can readers starve a writer?**
If readers keep arriving while others hold the lock, the reader count never reaches zero, so the writer never enters.

**2. Why does a fair lock reduce throughput?**
It hands the lock to the longest waiter, forcing a wake-up, instead of letting a running thread take it immediately.

## 7
### In the large: same bug, bigger boxes

The same four conditions turn up far above single processes. The caption: *"Database transactions deadlock too; the database kills one and you retry. Services with synchronous cycles exhaust each other's pools."* And the callout: *"Design so that only one lock is ever needed, and ordering becomes moot."*

### Databases

Transactions take **row locks** as they update, and hold them until commit.

```
Transaction 1:  UPDATE accounts SET ... WHERE id = 1;   (locks row 1)
Transaction 2:  UPDATE accounts SET ... WHERE id = 2;   (locks row 2)
Transaction 1:  UPDATE accounts SET ... WHERE id = 2;   (waits for T2)
Transaction 2:  UPDATE accounts SET ... WHERE id = 1;   (waits for T1)   ← cycle
```

The same ring. But databases don't hang: they run a **deadlock detector**, which builds the wait-for graph (step 2) periodically (PostgreSQL after `deadlock_timeout`, default 1 second; MySQL InnoDB immediately) and, on finding a cycle, **aborts one transaction** (the *victim*) with an error such as PostgreSQL's `deadlock detected` (SQLSTATE `40P01`) or MySQL's error 1213. The other proceeds.

**Your code must be ready to retry:**

```python
for attempt in range(5):
    try:
        with db.transaction():
            move_money(1, 2, 100)
        break
    except DeadlockDetected:
        time.sleep(random.uniform(0, 0.05) * 2 ** attempt)    # random back-off, as in step 5
else:
    raise
```

The transaction must be **safe to retry** (idempotent as a whole, no external side effects like emails sent inside it).

**Reduce database deadlocks by:**

- **Updating rows in a consistent order** (`ORDER BY id`, or sort the ids before updating): the same lock ordering
- **Keeping transactions short** (less time holding row locks)
- **Taking all the locks you'll need up front** with `SELECT ... FOR UPDATE ORDER BY id`
- **Avoiding user think-time inside a transaction**
- **Using the right isolation level** and indexes (a missing index can make a statement lock far more rows than needed, causing surprising deadlocks)
- **Using optimistic concurrency** (version column) for low-conflict updates

### Services calling services

```
Service A (pool of 20 workers) ──sync call──▶ Service B (pool of 20 workers)
Service B ──sync call back──▶ Service A
```

Under load, all 20 of A's workers are waiting on B, and all 20 of B's workers are waiting on A. Each service has no free worker to serve the other's call: a **distributed deadlock** made of *thread pools* instead of locks. Nobody holds a mutex, but the four conditions hold: exclusive resources (a worker handles one call), hold-and-wait (a worker waits for the downstream call while still occupying itself), no pre-emption, and a circular chain. Requests time out; retries add load; the system melts.

**Cures:**

- **Don't create synchronous call cycles.** Draw the dependency graph; it should be a DAG (no loops). Move the back-call to an **event/queue** (asynchronous)
- **Separate pools** for inbound and outbound work (the bulkhead idea from the thread-pool lesson), so a flood of one can't starve the other
- **Timeouts and deadlines** on every remote call (a deadlock is turned into an error)
- **Circuit breakers:** stop calling a failing service
- **Back-pressure and limits** on concurrency (semaphores), so you fail fast instead of piling up

### Thread-pool self-deadlock

```python
pool = ThreadPoolExecutor(max_workers=2)

def parent():
    f1 = pool.submit(child)           # needs a free worker
    return f1.result()                # parent blocks, occupying a worker
pool.submit(parent); pool.submit(parent)
# both workers run parent(); both children wait in the queue for a free worker; none exists.
```

Rule: **tasks must not block waiting for other tasks in the same bounded pool.** Use a separate pool for child tasks, an unbounded/virtual-thread executor, or async composition (`await` frees the thread).

### Distributed locks

A distributed lock (Redis `SET NX PX`, ZooKeeper, etcd) has the same issues across machines: two services locking resources in opposite order; plus extras: the **holder may crash** (so locks need a **lease/TTL**), and a paused holder may **wake after its lease expired** and act on stale authority (use **fencing tokens**: a monotonically increasing number that the resource checks). Another reason to avoid them if possible.

### Diagnosing a hung process

A hung process, symptoms from step 2, is diagnosed by looking at **where every thread is stuck**:

| Runtime | Tool | What to look for |
|---|---|---|
| **Java** | `jstack <pid>` or `jcmd <pid> Thread.print` | A section "Found one Java-level deadlock" lists the cycle; or many threads `BLOCKED` on the same monitors |
| **Python** | `py-spy dump --pid <pid>`; `faulthandler.dump_traceback_later()`; `kill -SIGUSR1` with a handler | Many threads in `acquire` / `wait`; same stacks repeated |
| **Go** | `kill -SIGQUIT <pid>` (prints all goroutines), `/debug/pprof/goroutine?debug=2`, the `-race` detector | Goroutines in `sync.Mutex.Lock`, `chan receive`, `semacquire` for minutes |
| **C/C++** | `gdb -p <pid>` then `thread apply all bt` | Threads in `pthread_mutex_lock` / `futex_wait` |
| **Database** | `SELECT * FROM pg_locks ...`, `SHOW ENGINE INNODB STATUS` | Wait-for relationships; the "LATEST DETECTED DEADLOCK" section |

**Procedure:**

1. **Take two or three dumps** a few seconds apart; threads that are in the same place each time are stuck
2. **Find, for each stuck thread, which lock it waits for** and **who holds that lock**
3. **Draw the wait-for graph.** A cycle is a deadlock; no cycle with everyone waiting on a slow or dead resource (network, a lock holder doing I/O) is a different failure
4. **Read the stacks** of the threads in the cycle to see the lock order in each
5. **Fix by ordering or restructuring**, and add a regression test (with a widened window or a stress test), plus timeouts so the next one is loud

```
"worker-3" waiting to lock <0x0000a1> (Account 12), which is held by "worker-7"
"worker-7" waiting to lock <0x0000b2> (Account 7),  which is held by "worker-3"
```

That pair of lines in a Java dump is the whole diagnosis.

### Design so that only one lock is needed

The callout: *"Design so that only one lock is ever needed, and ordering becomes moot."* The strongest deadlock prevention is **not to need several locks at once**:

- **One lock per operation:** structure the code so each operation touches a single lock. A transfer could instead be two separate single-lock steps, a debit then a credit, made safe with a **ledger** (as in the Splitwise lesson) or a **saga**: debit with a pending record, credit, then confirm; compensate on failure
- **Own the data in one thread** (actor / single writer): serialise all access to accounts through one thread or queue per partition
- **Immutable data and copy-on-write** (no locks for readers)
- **Coarser lock** for rarely-used multi-object operations (accept less parallelism there)
- **Database transactions** with ordered row updates, delegating locking to the database

### Summary table of the lesson

| Step | Idea |
|---|---|
| Setup | Two locks in opposite order |
| Cycle | Each waits for the other; silent hang; wait-for graph |
| Conditions | Exclusive, hold-and-wait, no pre-emption, circular wait: break one |
| Ordering | One global order by stable id: no cycle |
| Back off | Try with timeout, release, **random** retry; avoids livelock |
| Starvation | Fairness vs throughput; priority inversion |
| In the large | Databases detect and kill; services need no cycles and bulkheads |

### The whole answer, in one minute

> "A deadlock is threads each holding a lock another needs: a transfer that locks A then B while the reverse locks B then A leaves both waiting forever, silently, with no CPU use. It needs four conditions, mutual exclusion, hold and wait, no pre-emption and circular wait, so I break one. The practical cure is a global lock order, such as by account id, so a cycle can't form. Where order isn't known I use a try-lock with a timeout, release what I hold, and retry after a random, growing delay; without the randomness two threads retry in lockstep and livelock. Starvation is a quieter failure where a thread is passed over by unfair locks or a stream of readers; fair queues and aging fix it at some cost in throughput. Databases hit the same problem and kill one transaction, so I retry, and services with synchronous call cycles exhaust each other's pools, so I avoid cycles, bulkhead the pools and set timeouts. To diagnose a hang I take thread dumps and look for the cycle. Best of all, design so only one lock is ever needed."

### Reading the diagram

The last picture again shows both threads, both locks and the `order: A before B` note. **At larger scale, replace "lock" with "database row" or "worker pool" and "thread" with "transaction" or "service"; the four arrows and the ring are unchanged.** Say which box you'd replace with a thread pool to describe two services calling each other.

### What an interviewer will push on

*"How do databases handle deadlocks?"* "They detect cycles in the wait-for graph and abort one transaction as the victim, and the application retries it. I reduce them by updating rows in a consistent order, keeping transactions short, locking up front with an ordered `SELECT FOR UPDATE`, and making sure indexes avoid over-locking."

*"Two microservices call each other synchronously and the system freezes under load. Why?"* "All workers in each service are waiting on the other, so neither has a free worker to answer: a deadlock made of thread pools. I'd remove the synchronous cycle with asynchronous messaging, give inbound and outbound calls separate pools, and put deadlines on every call."

*"How would you debug a hung production process?"* "Take several thread dumps a few seconds apart, find what each stuck thread is waiting for and who holds it, and draw the wait-for graph. A cycle is a deadlock; otherwise I look at what the holders are blocked on, such as a slow dependency."

> **New words**
> - **Deadlock detector:** a component that finds cycles in the wait-for graph.
> - **Victim:** the transaction aborted to resolve a deadlock.
> - **Distributed deadlock:** a cycle across services or machines.
> - **Bulkhead:** isolating resource pools so one can't starve another.
> - **Saga:** a sequence of local steps with compensating actions.
> - **Lease (TTL):** a time-limited claim on a lock.
> - **Fencing token:** a number a resource uses to reject stale lock holders.
> - **Thread dump:** a snapshot of every thread's stack.

### Check yourself

**1. How does a database resolve a deadlock?**
It detects the cycle and aborts one transaction, which the application must retry.

**2. Why can two services deadlock without any mutex?**
Each service's worker pool is exhausted by calls waiting on the other, so neither can answer: the same four conditions with workers as the resource.

**3. What is the strongest prevention?**
Design so that no operation needs more than one lock at a time.
