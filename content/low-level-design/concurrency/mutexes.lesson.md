---
title: Locks and how to hold them
level: intermediate
minutes: 12
summary: "One key on a hook, one room. What a lock protects, why it must never be held while you're on the phone, and when more or cleverer locks help."
outcomes:
  - Say for each lock which data it guards
  - Keep the locked section short and free of waiting
  - Judge when a reader-writer lock is worth it
  - Reduce crowding by splitting up
key_points:
  - A lock protects data, not code. Write down which.
  - Whoever takes it must give it back, also when there's an error.
  - Never wait for a network or call someone else's code while you're holding it.
  - A free lock costs next to nothing. Crowding costs a lot.
  - Splitting data splits the crowd.
references:
  - {kind: article, title: "Locks Aren't Slow; Lock Contention Is", url: "https://preshing.com/20111118/locks-arent-slow-lock-contention-is/", source: Jeff Preshing, minutes: 8, why: "Measures what a lock costs and what crowding costs. Clears up a stubborn prejudice."}
  - {kind: paper, title: "Operating Systems: Three Easy Pieces, Locks", url: "https://pages.cs.wisc.edu/~remzi/OSTEP/threads-locks.pdf", source: Arpaci-Dusseau, minutes: 35, why: "Builds a lock step by step, from the simplest wrong one to a good one."}
  - {kind: docs, title: "JEP 491: Synchronize Virtual Threads without Pinning", url: "https://openjdk.org/jeps/491", source: OpenJDK, minutes: 15, why: "Shows what holding a lock used to mean for light threads in Java, and how that was solved."}
  - {kind: docs, title: "threading: Lock and RLock objects", url: "https://docs.python.org/3/library/threading.html", source: Python, minutes: 15, why: "Exactly what Python guarantees."}
interview:
  - q: Your service is slow, the CPU is at 20 percent, and there are many threads. What do you suspect?
    level: advanced
    a: "Crowding at a lock. The threads aren't calculating, they're waiting. I'd take a thread dump and see whether many are standing at the same place. Often somebody is calling the network or the disk inside the lock, so everyone waits for that. Then I move the slow part out. If the section's already short and there's still a crowd, I split the data, for example by a hash of the key over 16 locks."
  - q: When would you use a read-write lock?
    level: intermediate
    a: "When there's much more reading than writing, and each read holds the lock for some time, such as a search through a large table. With very short reads it's often slower than a simple lock, because it has to count the readers, and all cores fight over this counter. Often there's something even better, so an unchangeable copy that gets swapped on every write. Then readers need no lock at all."
---
A small office in Pune has one toilet and a key on a hook. The hook is empty? Somebody's in there, so wait. Whoever comes out hangs the key back.

Nobody has to stand guard. **The key is the rule.**

This is called a **mutex**, *mutual exclusion*. It works only as long as everyone sticks to it. A door without a lock that some people simply walk through isn't protected by the key.

```python
lock = threading.Lock()

with lock:                 # take the key, or wait
    balance -= 500
                           # hung back, even if there was an error
```

:::note
kind: insight
title: A lock protects data, not lines
text: "Write it down next to it: `self._lock = Lock()  # guards _balance and _history`. Everybody who touches these two takes this lock, **reading too**. If you can't finish the sentence \"this lock guards …\", you don't know whether the code is right."
:::

## What do the others do in the meantime?

:::slides
title: Three threads, one key
nodes:
  a: worker 0,0 Thread 1
  b: worker 0,1.6 Thread 2
  c: worker 0,3.2 Thread 3
  l: guardrail 6,1.6 Lock
  d: db 11.4,1.6 Data
frames:
  - title: "Free"
    text: "Thread 1 takes it. That takes about 20 nanoseconds, so practically nothing."
    links: ["a ~> l", "l ~> d"]
    hot: [a]
  - title: "Taken"
    text: "Threads 2 and 3 go to sleep. The operating system wakes them later. **Now** it gets expensive: some thousands of nanoseconds for falling asleep and waking up."
    links: ["a -> l", "b ..> l: asleep", "c ..> l: asleep", "l ~> d"]
    hot: [b, c]
  - title: "Next"
    text: "Thread 1 gives it back, one is woken. Which one? **Not necessarily the one that's been waiting for longest.**"
    links: ["b ~> l", "c ..> l: asleep", "l ~> d"]
    hot: [b]
:::

A free lock costs next to nothing. **What costs is the crowd in front of it.** Everything else in this lesson is about avoiding that crowd.

## Don't make phone calls in there

```python
def get(self, symbol):
    with self._lock:
        if symbol not in self._prices:
            self._prices[symbol] = fetch_from_exchange(symbol)   # 300 ms!
        return self._prices[symbol]
```

Somebody goes into the only toilet and makes a phone call. The price of one share takes 300 ms, and in that time **nobody** gets any price, not even those that have long been there.

Go in, take what you need, go out. Do the slow part outside:

```python
def get(self, symbol):
    with self._lock:
        if symbol in self._prices:
            return self._prices[symbol]
    price = fetch_from_exchange(symbol)          # without the lock
    with self._lock:
        return self._prices.setdefault(symbol, price)
```

In the meantime somebody else may have fetched the same price. That's why there's `setdefault` at the end: whoever comes first wins. (If fetching twice is too expensive: "one load for everyone" from the cache lesson.)

:::sort
prompt: May it be inside the lock?
buckets: [Inside is fine, Better outside]
items:
  - {text: "Change two numbers that belong together", into: Inside is fine, why: "That's what it's there for."}
  - {text: "Database query", into: Better outside, why: "Milliseconds, or seconds if the database is struggling."}
  - {text: "Append an entry to a list", into: Inside is fine, why: "Nanoseconds."}
  - {text: "Call a function passed in by the caller", into: Better outside, why: "You don't know what it does. It may be slow, or want the same lock."}
  - {text: "Write to the log", into: Better outside, why: "Usually fast, sometimes not. Remember what you want to say and say it outside."}
:::

## Taking the same key twice

```python
def withdraw(self, amount):
    with self._lock:
        ...
        self.record(amount)         # also takes self._lock
```

You're standing **in** the room with the key in your pocket and waiting for it to be on the hook. That can take a while.

A *reentrant* lock (`RLock` in Python, `synchronized` in Java) notices: "That's you again", and lets you in. Go deliberately doesn't have one, because it's usually a sign that it isn't clear who's responsible for the locking. The cleaner solution: public methods lock and call private ones, `_record_locked`, that rely on it.

## Many readers

Reading doesn't disturb reading. Why should readers exclude each other?

:::compare
title: If there's mostly reading
tabs:
  - label: Simple lock
    text: |
      Everyone one after another. **With short sections usually the fastest**, because it does the least.
  - label: Reader-writer lock
    text: |
      Any number of readers **or** one writer.

      It has to count the readers, and this counter is itself a bottleneck. Only worth it if reading takes long. And watch out that writers get a turn at all.
  - label: Swap a copy
    text: |
      ```python
      new = dict(self._config); new["x"] = 1
      self._config = new              # swap the reference
      ```
      Readers take what's there right now, without any lock. The writer builds the new version on the side.

      Ideal for configuration and lists that rarely change.
:::

## Split up the crowd

A cache with one lock and 32 threads. Thread 1 wants "apple", thread 2 "mango". They have nothing to do with each other and still wait for each other.

So 16 caches with 16 locks, and the hash of the key decides. The probability that two threads want the same lock falls to a sixteenth. Java's `ConcurrentHashMap` works on this principle.

The price: "how many entries are there overall?" now needs all 16 locks. And if you ever hold **two** of them at the same time, you need a fixed order. The lesson on deadlocks tells you why.

:::quiz
questions:
  - q: "A profile says: 60% of the time in `lock.acquire`. What does that mean?"
    options: ["Locks are slow, so remove them", "The CPU is too weak", "There's a crowd. Look at what's being done while it's held", "There are too few threads"]
    answer: 3
    why: "The time is spent waiting and not on the taking itself. More threads would make it worse."
  - q: "Two methods change `_balance`. One takes the lock, the other 'only does something small' and doesn't. Is `_balance` protected?"
    options: ["No, a lock only works if everyone uses it", "Yes, mostly", "Yes, if the small one is fast enough", "Only in Java"]
    answer: 1
    why: "The key protects nothing if there's a second door."
:::

:::order
prompt: "The lock is a bottleneck. In what order do you try things?"
items:
  - "Measure where the waiting really happens"
  - "Move slow work out of the locked section"
  - "Check whether the data has to be shared at all"
  - "Split the data over several locks"
  - "Consider special locks or lock-free structures"
why: "The second step solves most cases. The last one hardly ever needs to be taken, and it's the hardest to get right."
:::

:::video
youtube_id: 1tZhmTnk-vc
title: "how does a Mutex even work? (atoms in the computer??)"
channel: Low Level
minutes: 4
why: "What's behind a lock in the processor, briefly explained."
:::

:::think
prompt: |
  A class `Inventory` has one lock. `reserve(item)` checks the stock, reduces it and then calls all registered listeners, still inside the lock. One of the listeners calls `inventory.count(item)`. What happens? And how do you rebuild it?
answer: |
  **What happens:** `reserve` holds the lock and calls the listener. That calls `count`, which wants the same lock. With an ordinary lock the thread waits for itself, forever. And all others along with it, because the lock is never given back.

  With a reentrant lock it would work, so it's tempting. But the deeper mistake remains: **someone else's code is running inside my lock.** The next listener sends an email, and everyone waits for the mail server. Or it starts a thread that calls `count` and waits for it, and then even the RLock is stuck.

  **Rebuild:** change under the lock, and announce outside.

  ```python
  def reserve(self, item):
      with self._lock:
          if self._stock[item] == 0:
              raise SoldOut(item)
          self._stock[item] -= 1
          listeners = list(self._listeners)
      for fn in listeners:
          fn(item)
  ```

  What changes: when a listener runs, the stock may already have changed again. So it should get the facts passed in ("reserved, 4 left") instead of asking again. That's better for it anyway.
:::
