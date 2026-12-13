## The four conditions

A deadlock requires all of: **mutual exclusion** (a resource has one holder), **hold and wait** (holders wait for more), **no preemption** (resources are not taken away) and **circular wait** (a cycle of waiting). Prevention means breaking one.

| Break | How |
|---|---|
| Mutual exclusion | Share immutable data; use lock-free structures |
| Hold and wait | Acquire everything at once, or nothing |
| No preemption | Timed try-lock and release on failure |
| Circular wait | A global acquisition order |

Ordering is the usual answer: order accounts by id, always lock the smaller first. The difficulty in large code bases is that the second lock is taken three layers down by someone who does not know about the first. That is why "no callbacks under a lock" matters.

## Deadlocks without mutexes

- Two goroutines each sending on an unbuffered channel that the other should be receiving from. Go detects the case where all goroutines sleep, not a partial deadlock.
- A fixed pool where running tasks wait for tasks still in the queue.
- Connection pool exhaustion: each request holds one connection and needs a second.
- Services A and B calling each other synchronously with limited worker threads.

The pattern is the same: a cycle of waiting for a finite resource.

## Diagnosing

A deadlocked program uses no CPU and makes no progress. Take a thread dump (`jstack`, `py-spy dump`, a goroutine profile or `SIGQUIT`). Java reports monitor deadlocks explicitly. Otherwise look for two threads each blocked at an acquire while holding the other's lock, or a great many threads blocked on one.

## Livelock and starvation

In a **livelock** threads keep acting and make no progress, like two people stepping aside in the same direction repeatedly. Random back-off cures it. **Starvation** is one thread never getting its turn while others do: unfair locks, readers that never leave a gap for a writer, or a priority queue where low priority never reaches the front. Ageing or fair queueing helps.

**Priority inversion** is a special case where a low-priority thread holds a lock needed by a high-priority one and is itself preempted by medium-priority work. Priority inheritance is the standard fix in real-time systems.

## Databases

Two transactions updating the same rows in opposite orders deadlock. The database detects the cycle and aborts one. Your code must retry, and can make it rarer by updating rows in key order and keeping transactions short.

## In an interview

When you write code that takes two locks, say the ordering rule before being asked. Then say what you would do if ordering were impossible: try-lock with timeout, release, back off with jitter, and count how often it happens.
