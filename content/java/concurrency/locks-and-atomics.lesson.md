---
title: The joint account
level: advanced
minutes: 12
summary: "Two people, one account, two cards, one moment. A lock makes sure that checking and withdrawing belong together. How to choose locks, how two of them block each other for ever, and when you can do without."
outcomes:
  - Protect with synchronized and ReentrantLock
  - Avoid deadlocks
  - Use atomics and ConcurrentHashMap
  - Keep locks short
key_points:
  - The lock belongs around the whole rule, not around single lines.
  - All use the same lock, readers too.
  - Take several locks always in the same order.
  - Never network or database while holding a lock.
  - For a single value there are atomics.
  - A lock in Java only applies within one JVM.
references:
  - {kind: docs, title: "Java Concurrency in Practice", url: "https://jcip.net/", source: Brian Goetz and others, minutes: 5, why: "Chapters 2, 4 and 10 are about precisely this."}
  - {kind: docs, title: "JEP 491: Synchronize Virtual Threads without Pinning", url: "https://openjdk.org/jeps/491", source: OpenJDK, minutes: 12, why: "Why synchronized is fine again since Java 24, also with virtual threads."}
  - {kind: article, title: "Java Memory Model Pragmatics", url: "https://shipilev.net/blog/2014/jmm-pragmatics/", source: Aleksey Shipilëv, minutes: 60, why: "What a lock does besides keeping others out: it makes things visible."}
interview:
  - q: How does a deadlock come about, and how do you prevent it?
    level: intermediate
    a: "Two threads each hold one lock and wait for the other's. The usual example is a transfer from A to B and at the same time from B to A. I always take locks in the same global order, for example by account number. Or only one lock, or tryLock with a time limit. A thread dump shows Java-level deadlocks directly."
  - q: "synchronized or ReentrantLock?"
    level: intermediate
    a: "synchronized first, it's shorter and releases itself, even with exceptions. ReentrantLock if I need tryLock with a timeout, interruptible waiting, several conditions or fairness, then with unlock in the finally. The argument that synchronized pins virtual threads was valid up to Java 23, since 24 it's practically solved."
---
Meena and Ravi share an account with ₹10,000. At the same moment, both stand at different cash machines and want ₹8,000.

Machine 1 checks: 10,000 ≥ 8,000, fine. Machine 2 checks: also fine. Both pay out. Account: **-6,000**.

What's needed is a door with a key: whoever checks and withdraws holds the key. The other waits outside. *Checking and withdrawing are one step.*

```java
class Account {
    private long balance;
    Account(long b) { balance = b; }
    synchronized boolean withdraw(long amount) {
        if (balance < amount) return false;
        balance -= amount;
        return true;
    }
    synchronized long balance() { return balance; }       // reading too!
}

long atOnce() throws InterruptedException {
    var acc = new Account(10_000);
    Runnable job = () -> { for (int i = 0; i < 1000; i++) acc.withdraw(8); };
    var a = new Thread(job); var b = new Thread(job);
    a.start(); b.start(); a.join(); b.join();
    return acc.balance();
}
atOnce()                                                  // 0, every time
```

Each object has a lock built in. `synchronized` means: take this object's lock, and give it back at the end, also in case of an exception.

:::quiz
questions:
  - q: "Why must `balance()` be synchronized too? It's only reading."
    options: ["It needn't", "Without the lock there's no guarantee that it sees the newest value (previous lesson)", "For speed", "Because of the style"]
    answer: 2
    why: "A lock does two things: it keeps others out, and it passes on what's been changed. Whoever doesn't use the lock gets neither."
  - q: "`synchronized void check() {…}` and `synchronized void take() {…}`. The caller: `if (a.check()) a.take();`. Safe?"
    options: ["Yes, both are synchronized", "Only with final", "Yes, with one core", "No: between the two calls the lock's free. The rule must be within ONE method"]
    answer: 4
    why: "Two safe halves don't make a safe whole. The same goes for `ConcurrentHashMap`: `if (!map.containsKey(k)) map.put(k, v)` is a gap, `putIfAbsent` isn't."
:::

## The deadly embrace

A transfer needs **two** accounts, so two locks. Ravi sends money to Meena, and at the same moment Meena to Ravi:

:::slides
title: Deadlock
nodes:
  t1: worker 0,0 Thread 1 | Ravi → Meena
  t2: worker 0,3 Thread 2 | Meena → Ravi
  r: lock 6,0 Lock Ravi
  m: lock 6,3 Lock Meena
frames:
  - title: "Each takes the first one"
    text: "Thread 1 holds Ravi, thread 2 holds Meena."
    links: ["t1 -> r: holds", "t2 -> m: holds"]
    hot: [r, m]
  - title: "Each wants the second"
    text: "1 waits for Meena, 2 waits for Ravi. Nobody lets go. **For ever.**"
    links: ["t1 -> r: holds", "t2 -> m: holds", "t1 ~> m: waits", "t2 ~> r"]
    hot: [t1, t2]
  - title: "The same order for all"
    text: "Always the smaller account number first. Then both want the lock on Ravi first, one waits, the other gets both."
    links: ["t1 -> r: 1st", "t1 -> m: 2nd", "t2 ..> r"]
    hot: [t1]
:::

Like in a narrow lane: if it's agreed who drives first, nobody gets stuck.

```java
record Acc(long id, long[] money) {}
void transfer(Acc from, Acc to, long amount) {
    Acc first = from.id() < to.id() ? from : to, second = first == from ? to : from;
    synchronized (first) { synchronized (second) {
        if (from.money()[0] < amount) throw new IllegalStateException("not enough");
        from.money()[0] -= amount; to.money()[0] += amount;
    } }
}
```

## Without a lock

For a **single** value there are finished parts:

```java
import java.util.concurrent.*; import java.util.concurrent.atomic.*;
var counter = new AtomicInteger();
counter.incrementAndGet()                                 // 1, indivisible
var hits = new LongAdder(); hits.increment();             // for counters that very many write to
var perCity = new ConcurrentHashMap<String, Integer>();
perCity.merge("Pune", 1, Integer::sum)                    // 1, per key indivisible
```

Behind this there's an instruction of the processor: *"Write 8, but only if it still says 7."* If it doesn't, try again. **Compare and swap**.

:::sort
prompt: What do you take?
buckets: [Atomic / LongAdder, ConcurrentHashMap, Lock, The database]
items:
  - {text: "The number of requests since the start", into: Atomic / LongAdder, why: "One value."}
  - {text: "Visits per page", into: ConcurrentHashMap, why: "`merge`"}
  - {text: "Balance and list of bookings, both must match", into: Lock, why: "Two things, one rule."}
  - {text: "Stock of a product, five copies of the service running", into: The database, why: "A Java lock only applies within one JVM! `UPDATE … SET stock = stock - 1 WHERE id = ? AND stock > 0`."}
:::

The last one's the most important in everyday life. In web services the state's in the database, and several copies are running. There `synchronized` protects **nothing**.

## Short, short, short

:::compare
title: What's inside the lock?
tabs:
  - label: Too much
    text: |
      `synchronized` around: calculate the price, call the payment provider (800 ms), save. All the others wait 800 ms. With 100 requests that makes 80 seconds.
  - label: Just right
    text: |
      Calculate and call outside. Inside only: check the state and change it. Microseconds.
  - label: ReentrantLock
    text: |
      ```java
      var lock = new java.util.concurrent.locks.ReentrantLock();
      if (lock.tryLock(50, TimeUnit.MILLISECONDS)) {
          try { /* work */ } finally { lock.unlock(); }
      } else { /* tell the caller: try again later */ }
      ```
      If you'd rather give up than wait for ever. `unlock` always in the `finally`.
:::

:::note
kind: tip
title: "On which object?"
text: "Take `private final Object lock = new Object();`. With `synchronized(this)`, outsiders could take the same lock and block you. And never on a `String` or an `Integer`: these may be shared throughout the entire program."
:::

:::order
prompt: "Something's shared and changed. What do you try, in this order?"
items:
  - "Can I do without sharing?"
  - "Can it be immutable and exchanged as a whole?"
  - "Is an atomic or a ConcurrentHashMap enough?"
  - "One lock, as short as possible"
  - "Several locks, in a fixed order"
why: "Each step further down is harder to understand and test. Most tasks are solved in the first three."
:::

:::video
youtube_id: ahBC69_iyk4
title: "Java ReentrantLock - fairness, tryLock and more"
channel: Defog Tech
minutes: 13
why: "What ReentrantLock can do beyond synchronized, with pictures of the queue."
:::

:::think
prompt: |
  A cache in your service: `synchronized Product get(long id)`. If it isn't in there, it's loaded from the database (50 ms) and put in. Under load, all 200 threads hang at this method, although 95% of the requests are in the cache. Why, and how do you do it better?
answer: |
  One lock for **everything**. If one thread loads product 7, all the others wait 50 ms, even if they want product 8, which is there already. With 5% misses and 1,000 requests per second, that'd be 50 × 50 ms = 2.5 seconds of locking per second. It can't work out.

  Better:

  ```java
  var cache = new ConcurrentHashMap<Long, String>();
  String load(long id) { System.out.println("loading " + id); return "product " + id; }
  String get(long id) { return cache.computeIfAbsent(id, k -> load(k)); }
  get(7); get(7)                             // loading 7 (only once)
  ```

  - Whoever hits doesn't wait.
  - If two want the same missing product, **one** loads, the other waits for the result. So the database isn't asked twice.
  - Different products (nearly) don't get in each other's way.

  Two catches. `computeIfAbsent` holds a lock on part of the map while loading, and now and then another key is affected by it. Loading for 50 ms in it is bearable, 5 seconds aren't. And this cache never forgets: neither old prices nor rarely used products.

  For both there's a finished library: **Caffeine**, with an upper limit, expiry and loading per key. If you find yourself building the third extension to a cache of your own, it's the right moment to throw it away.
:::
