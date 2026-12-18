## 1
### Problem: nothing to take yet

Picture a small tea stall in Madurai with one stove. The tea-maker brews a batch, and customers queue for a cup. A customer arrives and the pot is empty. What should they do? One option: stand there and stare at the pot, asking "ready yet? ready yet?" every second. Another: go and sit down for exactly ten minutes whatever happens. A better arrangement: sit down and have the tea-maker **call out** the moment a fresh batch is ready.

That third arrangement is a **condition variable**. The caption states the problem it solves: *"A consumer finds the queue empty. Looping and checking burns a core; sleeping a fixed time adds delay."*

### The setup

A **producer** thread puts work items into a shared list; a **consumer** thread takes them out. A lock protects the list, so two threads never modify it together:

```python
import threading

items = []                          # shared
lock = threading.Lock()             # guards items

def consume():
    with lock:
        if items:
            return items.pop(0)
        # ...the list is empty. Now what?
```

The picture has three boxes: `consumer`, `lock` and `items`, with arrows `c>lk` (the consumer takes the lock) and `c>q` (it looks in the queue).

### Bad answer 1: busy-wait (spin)

```python
def consume():
    while True:
        with lock:
            if items:
                return items.pop(0)
        # loop immediately and check again
```

It works, but the consumer runs flat out, **using 100% of a CPU core** to discover, millions of times per second, that nothing has changed. A hundred idle consumers would eat a hundred cores. It also hammers the lock, so the producer, which needs that same lock to add an item, competes against the polling consumers.

### Bad answer 2: sleep and retry

```python
def consume():
    while True:
        with lock:
            if items:
                return items.pop(0)
        time.sleep(0.1)             # check every 100 ms
```

CPU use is low now, but you've traded it for **latency**: an item may arrive just after a check and then sit for up to 100 ms. Shrinking the sleep (to 1 ms) wastes CPU again; growing it (to 1 s) makes the system sluggish. There's no good value. And with thousands of consumers, the periodic wake-ups add up.

```
sleep(0.1): average added delay = 50 ms, worst case 100 ms, even if the item arrived 1 µs after the check
```

### What we want

> **Go to sleep with zero CPU use, and be woken up the instant the condition becomes true, no sooner and no later.**

That's the job of the **condition variable** (`threading.Condition` in Python, `Condition` in Java, `pthread_cond_t` in C, `sync.Cond` in Go). Also called a **monitor** when combined with its lock in an object (Java's `synchronized` with `wait()`/`notify()`).

### The two ingredients

A condition variable is always used **together with a lock**, and with a **shared predicate**: a yes/no fact about the shared state, such as "the queue is not empty".

- The **lock** protects the shared data (the list)
- The **predicate** is the condition you're waiting for (`len(items) > 0`)
- The **condition variable** is the waiting room where threads sleep until the predicate might have become true

### A first look at the shape

```python
cond = threading.Condition()        # bundles a lock and a waiting room

def consume():
    with cond:                      # take the lock
        while not items:            # predicate false → wait
            cond.wait()             # sleep, releasing the lock (step 2)
        return items.pop(0)

def produce(x):
    with cond:                      # take the lock
        items.append(x)             # change the state
        cond.notify()               # wake a waiter (step 3)
```

Four lines are doing the heavy lifting. The next steps go through them one by one.

### Why not a plain event or flag?

You may wonder: what about a boolean flag `ready` that the consumer polls? That's the same as busy-waiting. What about `threading.Event`? An **Event** is a great fit for a **one-shot** signal ("the config has loaded"), but **not** for "wait until the list is non-empty, take an item, and others must see the new state". Conditions on *changing shared state* are what condition variables are for.

### Real-world analogies

| Situation | Predicate | Who changes it |
|---|---|---|
| Consumer waiting for a job | Queue not empty | Producer |
| Producer waiting for space | Queue not full | Consumer |
| Thread waiting for a connection from a pool | A connection is free | A thread returning one |
| Reader waiting for a writer to finish | No writer active | The writer |
| Main thread waiting for all workers | Counter reaches 0 | Each worker |

### Reading the diagram

Three boxes: `consumer`, `lock` and `items`, linked by `c>lk` and `c>q`. **At this point the consumer holds the lock and sees an empty queue; no waiting room exists yet.** Say what the consumer's CPU is doing in the busy-wait version, and what extra delay appears in the sleep version.

### What an interviewer will push on

*"How should a consumer wait for an empty queue to fill?"* "Not by spinning, which burns a core, nor by sleeping for a fixed time, which adds latency. I'd use a condition variable with the queue's lock: the consumer waits while the queue is empty, and the producer notifies after adding an item."

*"What is a condition variable?"* "A waiting room associated with a lock and a predicate over shared state. Threads sleep on it until another thread changes the state and notifies, so waiting costs no CPU and wakes promptly."

> **New words**
> - **Condition variable:** a waiting room where threads sleep until notified.
> - **Predicate:** a yes/no fact about shared state, such as "queue not empty".
> - **Monitor:** a lock plus its condition variables bundled with the data they guard.
> - **Busy-wait (spin):** repeatedly checking without sleeping.
> - **Producer / consumer:** threads that add and remove items.
> - **Latency:** delay between an event and the reaction to it.

### Check yourself

**1. Why is sleeping a fixed time a poor answer?**
An item arriving just after the check waits up to the full sleep, and shortening the sleep wastes CPU.

**2. What two things must a condition variable be used with?**
A lock protecting the shared state, and a predicate describing what the waiter needs.

## 2
### Wait: release and sleep, atomically

The heart of the idea is a single operation, `wait`. The caption: *"wait gives up the lock and parks in one step, so no notification can slip between checking and sleeping."*

### Why wait must release the lock

The consumer holds the lock while it checks the queue. If it simply went to sleep *holding the lock*, the producer could never acquire the lock to add an item: **deadlock**, each waiting for the other. So `wait` must **release the lock** before sleeping.

```python
with cond:               # lock held
    while not items:
        cond.wait()      # releases the lock, sleeps; later returns holding the lock again
```

The picture adds a `waiting room` box with arrows `c>cv:wait` (the consumer waits there) and later `cv>c:wake`.

### Why "atomically" matters: the lost wake-up

Suppose we tried to build `wait` ourselves from two steps: *release the lock*, then *go to sleep*:

```python
# BROKEN pseudo-wait
lock.release()          # (1)
sleep_until_notified()  # (2)
lock.acquire()
```

Look at the gap between (1) and (2):

```
Consumer:  checks queue → empty
Consumer:  (1) release lock
Producer:  take lock, add item, NOTIFY (nobody is sleeping yet, so the notification is lost)
Producer:  release lock
Consumer:  (2) go to sleep …  and sleeps FOREVER, though an item is waiting
```

The producer's notification arrived **between** the consumer's check and its sleep, so nobody heard it. This is the **lost wake-up** problem, and the reason condition variables exist as a primitive: **`wait` releases the lock and enters the waiting room as one indivisible step.** The producer can only notify while holding the same lock, and the lock is only released once the consumer is already *registered* as a waiter. So any notification after that point will find it.

```
Consumer: holds lock, queue empty
Consumer: cond.wait()  ── atomically: [join waiting room] + [release lock] ──
Producer: take lock, add item, notify → finds the consumer in the waiting room → wakes it
```

There's no moment in which the consumer has released the lock but isn't yet waiting.

### Step by step: what wait does

1. **Precondition:** the calling thread holds the condition's lock (otherwise: an error, `RuntimeError: cannot wait on un-acquired lock` in Python, `IllegalMonitorStateException` in Java)
2. **Atomically**: add this thread to the condition's waiting list **and** release the lock
3. **Sleep** (no CPU use) until notified (or timed out)
4. **Re-acquire the lock** (step 4 covers this), then return

### Trace

```
t0  Consumer: with cond: items empty
t1  Consumer: cond.wait()  → registered as waiter, lock released, asleep
t2  Producer: with cond: (lock is free, acquired)
t3  Producer: items.append("job1")
t4  Producer: cond.notify() → moves Consumer from "waiting" to "ready to run"
t5  Producer: leaves the with-block → releases the lock
t6  Consumer: wakes, reacquires the lock, returns from wait()
t7  Consumer: checks while not items → items non-empty → exits loop → pops "job1"
```

Between t1 and t6 the consumer used **no CPU**.

### Timed waits

Waiting forever is risky; `wait` can have a timeout:

```python
with cond:
    ok = cond.wait_for(lambda: items, timeout=2.0)    # returns False if still empty after 2 s
    if not ok:
        return None                                    # give up gracefully
    return items.pop(0)
```

`wait_for(predicate, timeout)` (Python) wraps the correct `while` loop for you (see step 5), including recalculating the remaining time after each wake-up. Java: `await(timeout, unit)`. Go: `sync.Cond` has no timeout; use channels with `select` for that.

### A comparison of the three waiting methods

| Method | CPU while waiting | Added delay | Lost-wake-up risk |
|---|---|---|---|
| Busy-wait | 100% of a core | None | None |
| Sleep and retry | ~0% | Up to the sleep interval | None |
| **Condition `wait`** | ~0% | ~microseconds (wake-up time) | **None**, thanks to atomic release-and-sleep |

### The lock belongs to the condition

A condition variable is created **with** a specific lock (Python: `Condition(lock)` or its own default; Java: `lock.newCondition()`; C: `pthread_cond_wait(&cond, &mutex)` takes the mutex as an argument). `wait` releases **that** lock, and every thread using the condition must use the same lock. In Python, `with cond:` takes the condition's lock.

### Java's flavour: wait/notify on any object

```java
synchronized (queue) {              // monitor lock of the object
    while (queue.isEmpty()) {
        queue.wait();               // releases the monitor, sleeps
    }
    return queue.remove();
}
// producer
synchronized (queue) {
    queue.add(item);
    queue.notify();
}
```

Every Java object is a monitor with one built-in waiting room. For more than one condition per lock (next steps), use `ReentrantLock` with several `Condition` objects.

### Reading the diagram

A `waiting room` box joins, with `c>cv:wait` taking the consumer into it, `cv>c:wake` bringing it out, and `c>q` showing it then reading the queue. **The consumer's lock arrow (`c>lk`) is still there: it holds the lock, hands it back on waiting, and takes it again on waking.** Say what the producer would do at the arrow where the lost wake-up would have happened.

### What an interviewer will push on

*"What does `wait` do, and why must it release the lock?"* "It atomically puts the thread into the condition's waiting room and releases the lock, then sleeps until notified. It must release the lock or the producer could never change the state; it must be atomic or a notification arriving between the check and the sleep would be lost and the thread would sleep forever."

*"What is a lost wake-up?"* "A notification sent when nobody is yet waiting, because the waiter checked the predicate, released the lock and hadn't yet slept. Atomic release-and-wait removes that window."

> **New words**
> - **Wait:** release the lock and sleep until notified, atomically.
> - **Waiting room (wait set):** the threads sleeping on a condition.
> - **Lost wake-up:** a notification that nobody receives because the waiter wasn't registered yet.
> - **Timed wait:** a wait that gives up after a timeout.
> - **Monitor lock:** the lock built into every Java object.

### Check yourself

**1. Why would sleeping while holding the lock deadlock?**
The producer needs the same lock to add an item, so neither could proceed.

**2. What does atomic release-and-sleep prevent?**
A notification arriving after the check but before the thread is waiting, which would be lost.

## 3
### Signal: change, then notify

The other half of the dance belongs to the producer. The caption: *"The producer takes the lock, adds an item and notifies the condition."* The `changes` line says `+ notify after changing state`. The picture now adds a `producer` box with arrows `p>lk` (takes the lock), `p>q` (adds to the queue) and `p>cv:notify` (notifies the waiting room).

### The producer's code

```python
def produce(x):
    with cond:                   # 1. take the lock
        items.append(x)          # 2. change the shared state
        cond.notify()            # 3. wake one waiter
                                 # 4. leaving the block releases the lock
```

The order matters: **change first, notify second.** Notifying *before* the state change would wake the consumer to find nothing to take (and it would go back to sleep, as the loop in step 5 makes it do).

### Why the producer must hold the lock

`notify` is meant to be called **while holding the condition's lock**. Why?

1. **Correctness with the predicate:** the state change and the notification are one logical event. Holding the lock ensures a consumer can't check the predicate *between* the change and the notify and reach a wrong conclusion
2. **Avoiding the lost wake-up:** a consumer that has just checked "empty" and is about to wait holds the lock until `wait` registers it. The producer can't change state or notify during that window, because it can't get the lock
3. **Language rules:** Python and Java **require** it (an error otherwise); POSIX allows notifying without the lock but it's discouraged except as a deliberate optimisation

```
Consumer: lock ✓, queue empty, wait() → registers, releases lock, sleeps
Producer: lock ✓, append, notify → consumer moved to "ready", unlock
```

### What notify does (and doesn't)

`notify()` doesn't give the lock to anyone or run the consumer. It **moves a sleeping thread from the waiting room to the "runnable, waiting for the lock" state.** The producer still holds the lock until it leaves the `with` block. Only then can the woken consumer proceed (step 4). Think of it as ringing a bell: the sleeper wakes up, but the door is still locked until you step out.

### notify versus notify_all

| | Wakes | Use when |
|---|---|---|
| `notify()` | **One** waiting thread | Any single waiter can use the change (one item added: one consumer needed) |
| `notify_all()` (`signalAll`, `Broadcast`) | **All** waiting threads | The change could help several waiters, or waiters have different predicates |

Step 6 discusses the trade-off. For now: one item added, one consumer woken is the natural pairing.

### A producer that adds many items

```python
def produce_many(batch):
    with cond:
        items.extend(batch)
        cond.notify(len(batch))      # Python: wake up to n waiters
```

Or `notify_all()` and let each consumer check the predicate. Either works with the `while` loop of step 5.

### What if nobody is waiting?

A notification with an **empty waiting room is simply lost**, and that's *fine*, because condition variables hold **no memory** of past signals. A future waiter doesn't need the old signal: it will check the predicate first (`while not items`), see the item already there, and not wait at all. **The predicate, not the signal, is the truth.** This is the most important design idea in the whole topic:

> The shared state is the source of truth. The condition variable is only a **hint** that "the state may have changed, go look".

That's why a **semaphore** (counts permits and *remembers*) and a **condition variable** (remembers nothing) differ: with a condition variable, always check the state yourself.

### Mistake: modify without notifying

```python
def produce(x):
    with cond:
        items.append(x)         # forgot cond.notify()
```

Consumers sleep forever despite items sitting in the list (until some later `notify`). A frequent bug: add a **second code path** that changes the state (a `close()` method, a `cancel`, an `add_front`) and forget to notify there. Put the "change + notify" together in a small method so every change path includes it.

### Mistake: notify outside the lock

```python
def produce(x):
    with cond:
        items.append(x)
    cond.notify()                # lock already released: Python raises RuntimeError
```

In languages that allow it, notifying after unlocking can be a deliberate optimisation (the woken thread can take the lock immediately, avoiding "hurry up and wait"), but it needs care, and it's rarely worth it.

### Conditions beyond queues

The same recipe fits any shared predicate:

```python
# A thread waits until a service is ready
with cond:
    while not state.ready:
        cond.wait()

# The initialiser flips it
with cond:
    state.ready = True
    cond.notify_all()            # several threads may be waiting
```

### Reading the diagram

A `producer` box joins with `p>lk`, `p>q` and `p>cv:notify`, and the consumer's wake arrow `cv>c:wake` follows. **The producer's three arrows go in order: lock, change, notify, matching the three lines of code.** Say what would happen to a consumer waiting in the room if the producer's notify arrow were missing.

### What an interviewer will push on

*"What must a producer do after adding an item?"* "Hold the lock while it changes the shared state, then notify the condition so a waiting consumer wakes. Change first, then notify, and every code path that changes the predicate must notify."

*"What happens if no one is waiting when you notify?"* "The signal is lost, which is fine: condition variables have no memory. A later consumer checks the predicate itself and finds the item, so the state, not the signal, is the truth."

> **New words**
> - **Notify (signal):** wake a thread waiting on the condition.
> - **notify_all (broadcast):** wake every waiting thread.
> - **Predicate as truth:** the shared state decides, the signal only hints.
> - **Hurry up and wait:** waking a thread that immediately blocks on the lock.
> - **Memoryless:** doesn't remember earlier signals.

### Check yourself

**1. Why change the state before notifying?**
A woken consumer should find the change already made, otherwise it would see the old state and sleep again.

**2. What happens to a notification sent when no thread is waiting?**
It is lost, which is harmless because waiters check the predicate before sleeping.

## 4
### Wake: reacquire before returning

What exactly happens when a consumer is woken? The caption: *"The woken consumer competes for the lock again and returns from wait holding it."* This detail explains the rule in the next step.

### The wake-up sequence

When `wait` returns, the thread is **holding the lock again**. That's essential: the code after `wait` reads and changes the shared queue, so it must be inside the critical section. Here's what happens, in order:

1. The producer calls `notify()`: the sleeping consumer is **moved from the waiting room to the lock's queue**. It's *awake*, but it can't run yet, because the producer holds the lock
2. The producer finishes and **releases the lock**
3. The consumer **competes** to acquire the lock. It might win at once or lose to another thread
4. When it gets the lock, `wait()` **returns**, and the consumer continues with the lock held

```
state of the consumer:   WAITING ──notify──▶ BLOCKED (wants the lock) ──lock free & won──▶ RUNNING (holding lock)
```

The picture keeps the same boxes: the arrow `cv>c:wake` goes back to the consumer, which then reads the queue (`c>q`) as the last arrow.

### Why not hand the lock straight over?

Some textbook designs describe two styles:

- **Hoare monitors:** the signaller **gives** the lock to the woken thread immediately, so the condition is still true when it runs. Elegant, but hard and expensive to implement
- **Mesa monitors:** the signaller keeps the lock; the woken thread **competes later**. Simple and fast. **Nearly every real system uses Mesa semantics:** Java, Python, C#, POSIX, Go

The consequence of Mesa semantics is the whole point of the next step: **by the time the woken thread runs, the condition may no longer be true.** Someone else may have slipped in.

### A trace where someone slips in

Queue has no items. Consumers C1 and C2 are both waiting. The producer adds **one** item and calls `notify()` (waking C1), and then releases the lock. Before C1 gets the lock, a **third** consumer C3, who was not waiting but just arrived, takes the lock first:

```
t0  C1, C2 wait.   items = []
t1  P: lock, items = [job], notify → C1 now wants the lock, unlock
t2  C3 (new arrival): lock ✓, `while not items` → items has job → skips wait → pops job   items = []
t3  C1: acquires lock, returns from wait()  → items is EMPTY again
```

If C1 had written `if not items: wait()` and then blindly popped, it would crash on an empty list (`IndexError`) or take nothing. The wake-up promised "something *may* be available", not "something is".

### What waking does and doesn't promise

| Does promise | Does not promise |
|---|---|
| The thread holds the lock when `wait` returns | That the predicate is true |
| It was notified (or timed out, or was spuriously woken) | That *you* are the one entitled to the item |
| Other threads aren't inside the critical section | That nothing changed while you were queued for the lock |

### Cost: two context switches per hand-off

A notify-and-wake involves: the producer releases the lock → the consumer is scheduled → the consumer acquires the lock. That's a context switch or two, **typically 5–20 microseconds**. It's much cheaper than polling, but if your hand-off rate is a million per second, look at lock-free queues, batching or `notify` outside the lock. Mention it only if asked about performance.

### Timeouts and the lock

If `wait(timeout)` expires, it **still re-acquires the lock before returning** (it may have to queue for it), and returns an indication that it timed out. So even on the timeout path the code after `wait` is inside the critical section; check the predicate there as well.

### Interrupts and cancellation

If a thread is interrupted while waiting (Java's `InterruptedException`, Python's `KeyboardInterrupt` in the main thread), the lock is **re-acquired before the exception is thrown**, so your `finally` or `with` exit can release it properly. This is why `with cond:` keeps working even if `wait` raises.

### Reentrant lock depth

With a reentrant lock held at depth 2, `wait` releases **all** holds and restores the depth on return (Java and Python do this). The invariant-in-flux warning from the reentrancy step applies: don't wait in the middle of an operation that has temporarily broken the invariant, because other threads get the lock while you sleep and will see that broken state.

```python
with cond:
    self._balance -= 10          # invariant broken here...
    cond.wait()                  # ...and now other threads can enter and see it
```

Rule: **before `wait`, restore the invariant**, because `wait` is a point where others may enter.

### Reading the diagram

The diagram is unchanged from the last step; focus on the `cv>c:wake` arrow followed by the consumer reading the queue (`c>q`). **The wake arrow ends at the consumer, but the consumer still needs the lock arrow (`c>lk`) to be satisfied before it can read.** Say what the consumer must do after waking before trusting that an item is there.

### What an interviewer will push on

*"What state is the thread in when `wait` returns?"* "It holds the lock again. After a notify it first moves to competing for the lock, and wait returns only once it has acquired it, so the code after wait runs inside the critical section."

*"Can the condition be false when wait returns?"* "Yes. With Mesa-style monitors, which almost every system uses, another thread can take the item between the notify and the waiter reacquiring the lock, so the waiter must recheck the predicate."

> **New words**
> - **Mesa semantics:** the signaller keeps the lock; the woken thread competes for it later.
> - **Hoare semantics:** the signaller hands the lock directly to the woken thread.
> - **Competing for the lock:** queueing to acquire it after being woken.
> - **Reacquire:** take the lock again before returning from wait.
> - **Interrupt:** a request to stop a waiting thread.

### Check yourself

**1. What does Mesa semantics mean for the woken thread?**
It must compete for the lock, so the condition may have changed by the time it runs.

**2. Why restore invariants before calling `wait`?**
Other threads can enter the critical section while you sleep and would see a broken state.

## 5
### Loop: do not trust the wake-up

The rule that most often separates correct from incorrect condition-variable code fits in one sentence. The callout: *"if not ready: wait() is a bug. It must be while."*

### The two forms

```python
# WRONG
with cond:
    if not items:
        cond.wait()
    return items.pop(0)          # may crash: nothing guarantees items is non-empty now

# RIGHT
with cond:
    while not items:
        cond.wait()
    return items.pop(0)          # the loop exits only when the predicate is true, under the lock
```

With `while`, after every return from `wait`, the thread **re-tests the predicate**; if it's still false, it waits again. Only when the predicate is true (while holding the lock) does it proceed.

### Reason 1: someone else got there first

The previous step traced it: two consumers, one item. The first to reacquire the lock takes the item; the second wakes to an empty list. With `if` the second proceeds and breaks. With `while` it correctly goes back to sleep.

```
Items added: 1.   Consumers notified (notify_all): 2.
C1 wakes → items=[job] → pops it.
C2 wakes → items=[]    → while loop sees empty → waits again.   ✓
```

### Reason 2: spurious wake-ups

*"Some platforms wake threads for no reason."* A **spurious wake-up** is when `wait` returns although nobody notified. It's permitted by POSIX and the Java specification (and does happen in practice, often because of how the OS implements signal handling or multiprocessor wake-ups). A `while` loop makes spurious wake-ups harmless: the predicate is still false, so wait again. With `if`, the thread would run on a false assumption.

### Reason 3: the notification was for a different reason

A condition variable shared among several predicates may wake you for a change that doesn't concern *you*:

```python
with cond:
    while not (items or closed):       # multiple reasons to proceed
        cond.wait()
    if items:
        return items.pop(0)
    raise Closed()
```

Re-evaluating the whole predicate after each wake handles both "an item came" and "the queue was closed".

### Reason 4: a timeout expired

After `wait(timeout)` returns, either you were notified or time ran out. In both cases, check the predicate: perhaps the item arrived at the last moment. `wait_for(predicate, timeout)` does it for you.

### The universal pattern

Memorise this shape. In every language:

```
lock
while not predicate:
    wait
(act on the state while still holding the lock)
unlock
```

Python's built-in shortcut: `cond.wait_for(lambda: predicate)` is exactly `while not predicate(): wait()`. Java's `Condition.await()` and `Object.wait()` need the explicit loop; so does Go's `sync.Cond`:

```go
c.L.Lock()
for len(queue) == 0 {       // for, not if
    c.Wait()
}
item := queue[0]
queue = queue[1:]
c.L.Unlock()
```

### The proof by example: a `while`-less bug

Here is real bug-hunting. A bounded buffer used `if`:

```python
def put(self, x):
    with self._cond:
        if len(self._buf) == self._cap:
            self._cond.wait()
        self._buf.append(x)         # can push the buffer over capacity
        self._cond.notify()
```

Two producers wait on a full buffer. A consumer removes one item and does `notify_all`. Both producers wake, one after the other: the first appends (buffer full again), the second **also** appends: the buffer holds `cap + 1` items. Under test with one producer it never happens; in production it corrupts the invariant. Replacing `if` with `while` fixes it.

### How to think about the predicate

Treat the predicate as an **invariant you re-establish**:

- Define it as a small function or property: `self._not_empty()`
- **Write it down** (comment) next to the condition: `# cond: signalled when len(items) > 0`
- Check it **only while holding the lock**; checking outside is a race
- After `wait`, assume **nothing** about the world except that you hold the lock

```python
def _not_empty(self): return len(self._items) > 0
...
with self._cond:
    self._cond.wait_for(self._not_empty)
    return self._items.pop(0)
```

### A summary table of the rule

| Code | Safe? | Failure |
|---|---|---|
| `if not ready: wait()` | **No** | Races with other consumers; spurious wake-up; stale predicate |
| `while not ready: wait()` | **Yes** | None of the above |
| `wait()` without checking anything | **No** | Wakes with nothing to do; lost wake-up if the condition was already true |
| Check predicate outside the lock | **No** | Race between check and wait |

### Testing for it

A test that finds `if` bugs: **many consumers, few items**, plus `notify_all`; assert no consumer ever sees an empty queue. Tools: stress with `threading` and random sleeps, or tools such as Java's `jcstress`.

```python
def test_no_consumer_sees_empty_queue():
    q = BlockingBox()
    results = []
    consumers = [threading.Thread(target=lambda: results.append(q.take())) for _ in range(20)]
    [t.start() for t in consumers]
    for i in range(20):
        q.put(i)
    [t.join(timeout=5) for t in consumers]
    assert sorted(results) == list(range(20))
```

### Reading the diagram

The same boxes: `consumer`, `producer`, `lock`, `items` and `waiting room`. **The wake arrow `cv>c:wake` doesn't lead straight to the queue; in correct code there's a loop back to the waiting room if the queue is still empty.** Say which two causes (besides another consumer) could make a woken consumer find the predicate false.

### What an interviewer will push on

*"Why `while` and not `if` around wait?"* "Because a woken thread can't assume the condition holds: another thread may have consumed the item first, the platform may wake threads spuriously, or the notification may concern a different predicate. The loop re-checks the predicate, under the lock, after every wake-up."

*"What is a spurious wake-up?"* "A return from wait with no corresponding notify, which the specifications allow. The while loop absorbs it."

> **New words**
> - **Spurious wake-up:** a wake from wait with no notification.
> - **Guarded wait loop:** `while not predicate: wait()`.
> - **`wait_for`:** Python's helper that implements the loop.
> - **Bounded buffer:** a queue with a maximum size.
> - **Stale predicate:** a condition checked earlier that may no longer hold.

### Check yourself

**1. Give two reasons a woken thread may find the predicate false.**
Another thread consumed the item first, or the wake-up was spurious (also: it was notified for a different predicate).

**2. Where must the predicate be checked?**
While holding the lock, so it can't change between the check and the action.

## 6
### Broadcast: one or all

When the state changes, whom do you wake? The caption: *"Waking all is safe and can cause a stampede. Waking one is efficient and can wake the wrong kind of waiter."*

### notify_all: always safe, sometimes wasteful

`notify_all()` wakes **every** waiting thread. Each reacquires the lock in turn, rechecks its predicate (the `while` loop makes this safe), and either proceeds or goes back to sleep.

```
10 consumers waiting. 1 item added, notify_all():
  all 10 wake up → 10 context switches, 10 lock acquisitions
  1 takes the item; 9 find it empty and sleep again
```

That's the **thundering herd** (or stampede): nine pointless wake-ups. For a handful of waiters it doesn't matter; with 1,000 waiters, the cost is significant, and it also makes every wake-up a lock contention event.

### notify (one): efficient, with a catch

`notify()` wakes just **one** waiter, which is exactly right when *one item serves one consumer* and *all waiters are interchangeable*. But two classic problems appear:

**Problem 1: the wrong kind of waiter is woken.** Suppose one condition variable serves both consumers (waiting for "not empty") and producers (waiting for "not full") of a buffer with capacity 1, and every change uses `notify()`:

```
t0  buffer empty.  C1 and C2 (consumers) are waiting in the room.
t1  P1 puts x → buffer full → notify() wakes C1.  C1 is awake but must wait for the lock.
t2  P2 arrives, sees the buffer full → waits.  The room now holds C2 and P2.
t3  C1 gets the lock, takes x → buffer empty → notify() wakes ONE waiter. It picks C2.
t4  C2 wakes, sees the buffer empty → waits again.
Result: P2 is asleep although the buffer has space, C2 is asleep because it is empty,
        and nobody is left to notify anyone. The system hangs.
```

The single notification at t3 was meant for the producer P2 and was spent on the wrong kind of waiter. This is a lost wake-up of a different flavour: with one waiting room for two different predicates, `notify()` cannot target the thread that can actually use the change.

### The cure: separate conditions, one per predicate

The callout in step 7 says it: *"Separate conditions for not-full and not-empty avoid waking threads that cannot proceed."* One lock, **two** waiting rooms:

```python
class BoundedBuffer:
    def __init__(self, cap):
        self._lock = threading.Lock()
        self._not_empty = threading.Condition(self._lock)    # consumers wait here
        self._not_full  = threading.Condition(self._lock)    # producers wait here
        self._items, self._cap = [], cap

    def put(self, x):
        with self._lock:
            while len(self._items) == self._cap:
                self._not_full.wait()
            self._items.append(x)
            self._not_empty.notify()          # an item appeared: wake ONE consumer

    def take(self):
        with self._lock:
            while not self._items:
                self._not_empty.wait()
            x = self._items.pop(0)
            self._not_full.notify()           # space appeared: wake ONE producer
            return x
```

Now `notify()` on `_not_empty` can only wake a **consumer**, and `_not_full` a **producer**. Each notification reaches a thread that can use it. This is the textbook solution, and it's why Java's `Condition` objects (`lock.newCondition()`) exist: a `synchronized` object has just **one** waiting room, so with it you generally must use `notifyAll()`.

### When to choose which

| Situation | Use |
|---|---|
| Waiters are **interchangeable** and one change serves **exactly one** | `notify()` on a dedicated condition |
| **Different kinds** of waiters share a condition | **Separate conditions**, or `notify_all()` |
| A change **may** unblock **several** waiters (e.g. `close()`, "ready", capacity freed for many) | `notify_all()` |
| You're unsure | `notify_all()`: safe, only slower |
| High waiter counts, hot path | Separate conditions with `notify()`, measured |

A safe default: **use `notify_all()` unless you can argue that `notify()` is enough**, because the guarded `while` loop guarantees correctness, and the cost is only performance. The reverse (a wrongly chosen `notify()`) can **hang** the program.

### Other uses of broadcast

Always use broadcast for **state changes that matter to everyone**:

```python
def close(self):
    with self._lock:
        self._closed = True
        self._not_empty.notify_all()      # every blocked consumer must wake up and see "closed"
        self._not_full.notify_all()
```

If `close` used `notify()`, one consumer would wake and exit while the rest slept forever.

### Reducing herds

If broadcasts are too costly:

- **Per-waiter conditions or semaphores** (each waiter has its own, woken individually)
- **Queue the waiters** explicitly and wake the head (fairness and efficiency; e.g. a ticket lock)
- **Use a library queue**, which solved this already

### Fairness

`notify()` wakes **some** waiter, typically the longest-waiting (Java's `ReentrantLock` conditions wake FIFO), but it's not guaranteed by the specifications. If order matters, build it (a queue of tickets) or use a fair library primitive.

### A table of failure modes

| Mistake | Symptom |
|---|---|
| `notify()` with mixed waiters on one condition | Occasional hang; consumers asleep next to a non-empty buffer |
| `notify()` where several waiters could proceed | Reduced throughput; some waiters sleep needlessly |
| `notify_all()` on a big waiter set, frequently | CPU spikes from wake-ups; lock contention |
| Forgetting to notify on `close()` | Shutdown hangs |
| Notifying before changing state | Waiter wakes, sees old state, sleeps (with `while` it's merely wasteful) |

### Reading the diagram

The diagram still shows one `waiting room`. **Splitting it into two rooms, one for consumers and one for producers, is the fix described here**: each notify arrow would then point at the room whose waiters can use it. Say which room the producer's `p>cv:notify` should reach in a bounded buffer.

### What an interviewer will push on

*"notify or notify_all?"* "`notify_all` is always correct with a guarded while loop but wakes everyone, which can be wasteful. `notify` is efficient when waiters are interchangeable and one change serves one waiter, but with different kinds of waiters on one condition it can wake the wrong one and hang. I'd use separate conditions for not-full and not-empty, or default to notify_all."

*"How would you shut down a blocked consumer pool?"* "Set a closed flag under the lock and notify_all on every condition, so every waiter wakes, re-checks the predicate including the closed flag, and exits."

> **New words**
> - **Thundering herd:** many waiters woken for one item.
> - **Broadcast (`notify_all`):** wake all waiters.
> - **Separate conditions:** distinct waiting rooms for distinct predicates.
> - **Interchangeable waiters:** any of them can use the change.
> - **Ticket lock:** serving waiters in arrival order.

### Check yourself

**1. Why can `notify()` hang a bounded buffer with a single condition?**
It may wake a producer when only a consumer can proceed (or the reverse), so the useful waiter keeps sleeping.

**2. Which call should `close()` use, and why?**
`notify_all`, so every blocked thread wakes and sees the closed flag.

## 7
### Higher level: prefer the ready-made

You now know how condition variables work, and the many ways to misuse them. The caption's advice: *"Blocking queues, latches, barriers and Go channels are built on this and are harder to misuse."* In application code, you should rarely write `wait`/`notify` yourself.

### Why prefer the ready-made tools

A condition variable is a **low-level primitive**: a building block like a transistor. Misusing it gives bugs that are rare, silent and very hard to reproduce: a missing `while`, a missing notify, the wrong notify, a forgotten `closed` case. Library authors have already handled these, tested them heavily and optimised them.

| You need | Use, in Python | Java | Go |
|---|---|---|---|
| A queue between producers and consumers | `queue.Queue` | `BlockingQueue` (`ArrayBlockingQueue`, `LinkedBlockingQueue`) | a buffered **channel** |
| Wait for N workers to finish | `Thread.join`, `concurrent.futures.wait` | `CountDownLatch`, `ExecutorService.invokeAll` | `sync.WaitGroup` |
| All threads meet at a point | `threading.Barrier` | `CyclicBarrier`, `Phaser` | `sync.WaitGroup` rounds or channels |
| One-time "ready" signal | `threading.Event` | `CountDownLatch(1)`, `CompletableFuture` | `close(ch)` on a channel |
| Limit concurrency | `threading.Semaphore` | `Semaphore` | buffered channel as tokens |
| Result of a task, awaited later | `concurrent.futures.Future` | `Future`, `CompletableFuture` | channel or `errgroup` |

### The bounded buffer, the ready-made way

Compare the earlier hand-built version with:

```python
import queue
q = queue.Queue(maxsize=100)       # blocks put() when full, get() when empty

def producer():
    for job in jobs:
        q.put(job)                 # waits if full
def consumer():
    while True:
        job = q.get()              # waits if empty
        handle(job)
        q.task_done()

q.join()                           # wait until every item has been processed
```

`queue.Queue` is built on a lock and **two conditions** (`not_empty`, `not_full`), exactly as in step 6, plus a third (`all_tasks_done`). In Go:

```go
jobs := make(chan Job, 100)        // buffered channel = bounded queue
go func() { for j := range jobs { handle(j) } }()
jobs <- job                        // blocks when full
close(jobs)                        // tells receivers: no more (they exit the range loop)
```

Notice what vanished: no explicit lock, no `while`, no notify, and **shutdown is built in** (`close`, or a sentinel).

### The callout: separate conditions

*"Separate conditions for not-full and not-empty avoid waking threads that cannot proceed."* If you do write your own bounded buffer, the previous step showed why each predicate gets its own condition. It's a good interview answer to *"implement a blocking queue"*:

```python
class BlockingQueue:
    def __init__(self, cap):
        self._cap, self._items = cap, collections.deque()
        self._lock = threading.Lock()
        self._not_empty = threading.Condition(self._lock)
        self._not_full  = threading.Condition(self._lock)

    def put(self, x, timeout=None):
        with self._not_full:                          # same lock; acquires it
            if not self._not_full.wait_for(lambda: len(self._items) < self._cap, timeout):
                raise queue.Full
            self._items.append(x)
            self._not_empty.notify()

    def get(self, timeout=None):
        with self._not_empty:
            if not self._not_empty.wait_for(lambda: self._items, timeout):
                raise queue.Empty
            x = self._items.popleft()
            self._not_full.notify()
            return x
```

Both methods follow the universal pattern: lock → `wait_for` predicate → act → notify the *other* side.

### Built on conditions, behind the scenes

| Tool | What it is, underneath |
|---|---|
| `threading.Event` | A flag plus a condition: `wait()` blocks until `set()`; `notify_all` on set |
| `queue.Queue` | A deque, a lock and three conditions |
| `threading.Semaphore` | A counter and a condition |
| `threading.Barrier` | A counter, a generation number and a condition |
| `CountDownLatch` / `WaitGroup` | A counter and a condition that fires at zero |
| Java `BlockingQueue` | `ReentrantLock` with `notEmpty` and `notFull` conditions |
| Go channel | A queue with a lock and wait lists of blocked senders and receivers in the runtime |

Learning condition variables is therefore learning **how all of these work**, which also helps when you debug a hang: *threads parked in `wait` with a false predicate and nobody who will ever notify.*

### Debugging a stuck condition

When a program hangs, look at stacks of the threads (`py-spy dump`, `jstack`, a Go goroutine dump). Typical findings:

- **Everyone is in `wait`, nobody notifies:** a missing notify (a code path changed the predicate without notifying) or a notify to the wrong condition
- **A waiter keeps waking and sleeping:** wrong predicate, or a hot `notify_all` loop
- **A thread is waiting on the lock, not the condition:** another thread is holding the lock too long
- **Shutdown hangs:** `close()` didn't notify_all

Add logging **of state, not just events**: "waiting: len=0 closed=False".

### Alternatives to waiting on a lock

- **Futures and async/await:** you wait for a *result*, not a lock. `await queue.get()` in `asyncio` is a coroutine parked by the event loop (the async lesson)
- **Actor / message passing:** each owner has a mailbox; no shared state, so no condition variables in your code
- **Reactive streams, event loops:** callbacks run when data arrives

These shift the waiting out of your code and into a framework, usually the right call for application logic.

### The whole answer, in one minute

> "When a thread must wait for shared state to change, such as a consumer on an empty queue, busy-waiting burns a core and sleeping adds latency, so I use a condition variable with the state's lock and a predicate. `wait` atomically releases the lock and sleeps, so no notification can slip between my check and my sleep; the producer takes the lock, changes the state, and notifies; the woken thread competes for the lock and returns from `wait` holding it. Because another thread may have taken the item, and wake-ups can be spurious, I always wait in a `while` loop that rechecks the predicate. `notify` wakes one waiter and is fine when waiters are interchangeable, `notify_all` is safer but can stampede, and separate conditions for not-full and not-empty avoid waking threads that can't proceed. In application code I'd rather use a blocking queue, latch, barrier or channel, which are built on this and harder to misuse."

### Reading the diagram

The diagram shows the full cooperation: `consumer`, `producer`, `lock`, `items` and `waiting room` with arrows for wait, notify and wake. **Behind a `queue.Queue` or a Go channel, exactly these boxes exist, hidden inside the library.** Say which two predicates a bounded queue needs separate waiting rooms for.

### What an interviewer will push on

*"Implement a blocking queue."* "A deque with a capacity, one lock and two conditions on that lock: not-empty and not-full. `put` waits in a while loop until there's space, appends, and notifies not-empty; `get` waits until there's an item, removes it and notifies not-full. Optionally timeouts via `wait_for`, and a closed flag with `notify_all` for shutdown."

*"Why not use condition variables directly in application code?"* "They're easy to misuse, with a missing loop, a missing notify or the wrong waiter woken, and the failures are rare and hard to reproduce. Queues, latches, barriers, futures and channels package the correct patterns."

> **New words**
> - **Blocking queue:** a queue whose put and get wait when full or empty.
> - **Latch (`CountDownLatch`):** a one-shot gate opened when a count reaches zero.
> - **Barrier:** a meeting point where threads wait for each other.
> - **Channel (Go):** a typed conduit between goroutines.
> - **Sentinel:** a special item meaning "no more work".
> - **`task_done` / `join`:** `queue.Queue` bookkeeping to wait for processed items.

### Check yourself

**1. Which two conditions does a bounded blocking queue need?**
Not-empty (for consumers) and not-full (for producers), both on the same lock.

**2. Name two ready-made tools that replace hand-written wait/notify.**
For example `queue.Queue` / `BlockingQueue`, `threading.Event`, `CountDownLatch` / `WaitGroup`, or a Go channel.

**3. What does a hung program with every thread in `wait` usually mean?**
A missing or misdirected notify: some code path changed the predicate without notifying the right condition.
