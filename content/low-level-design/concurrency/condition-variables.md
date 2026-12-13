## The three parts

A condition variable is never used alone. There is **state** ("the queue is not empty"), a **lock** that guards the state, and the **condition** where threads sleep until the state may have changed.

```python
with cond:
    while not items:          # predicate
        cond.wait()           # releases the lock, sleeps, reacquires
    item = items.pop(0)
```

and on the other side:

```python
with cond:
    items.append(item)        # change the state
    cond.notify()             # then signal
```

## Why each rule exists

**Hold the lock while checking.** Otherwise the producer can add an item and notify between your check and your sleep, and you sleep through it. That is a lost wake-up, and the program may hang for ever.

**wait releases the lock atomically.** If it did not, nobody else could change the state.

**Loop on the predicate.** A woken thread only reacquires the lock later. Another consumer may have run first and emptied the queue. Some implementations also allow wake-ups with no notification at all. With `notifyAll`, many woken threads will find nothing to do.

**Change state before notifying.** A notification carries no information. It only says "look again".

## One or all

`notify` wakes one arbitrary waiter. It is correct only if every waiter waits for the same predicate and one change can satisfy only one of them. Otherwise the wrong thread may wake, find its predicate false, go back to sleep, and the right one is never signalled. `notifyAll` is the safe default; the cost is that many threads wake, contend and mostly sleep again.

## In each language

- **Java**: every object is a monitor with `synchronized`, `wait`, `notify` and `notifyAll`. `ReentrantLock.newCondition()` gives several conditions per lock, so producers and consumers can wait separately.
- **Python**: `threading.Condition`, which also offers `wait_for(predicate)` to write the loop for you.
- **Go**: `sync.Cond` exists and is used rarely. Channels usually express the same thing more clearly, and combine with `select` for timeouts and cancellation, which `sync.Cond` cannot.

## Timeouts

Production waits should end. Use the timed forms and decide what expiry means: return an error, retry, or log and continue waiting. Recompute the remaining time after each wake-up.

## When to use the ready-made thing

Blocking queues, `CountDownLatch`, `Barrier`, `Event`, `WaitGroup` and channels are all built from these pieces. In real code use them. In an interview, being able to build a bounded queue with a lock and two conditions, and explain each line, is the point.
