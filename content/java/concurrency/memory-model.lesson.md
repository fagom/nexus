---
title: Two clerks with their own notepads
level: advanced
minutes: 11
summary: "Two bank clerks each have a notepad and only write in the big ledger now and then. What one's noted, the other doesn't see. That's how processor cores work, and the Java memory model says when they have to compare notes."
outcomes:
  - Explain why one thread doesn't see another's change
  - Use happens-before for reasoning
  - Apply volatile correctly
  - Publish objects safely
key_points:
  - Without synchronisation, a thread may never see a change.
  - Compilers and processors reorder. Within one thread you don't notice.
  - Happens-before is the only guarantee.
  - volatile makes visible, but not atomic.
  - final fields are safe to share.
references:
  - {kind: article, title: "Close Encounters of The Java Memory Model Kind", url: "https://shipilev.net/blog/2016/close-encounters-of-jmm-kind/", source: Aleksey Shipilëv, minutes: 40, why: "Clears up common misunderstandings, each with an experiment. For after this lesson."}
  - {kind: article, title: "Java Memory Model Pragmatics", url: "https://shipilev.net/blog/2014/jmm-pragmatics/", source: Aleksey Shipilëv, minutes: 60, why: "The transcript of a talk, the most thorough understandable explanation."}
  - {kind: code, title: "jcstress", url: "https://github.com/openjdk/jcstress", source: OpenJDK, minutes: 10, why: "The tool for provoking such effects. Its examples are a textbook."}
interview:
  - q: What does volatile do, and what doesn't it?
    level: intermediate
    a: "A write is visible to every thread that reads the variable afterwards, and everything the writer did before it as well. So it's right for a stop flag or for swapping an immutable configuration. It doesn't make count++ atomic, that remains read, change, write. For that I take an AtomicInteger or LongAdder."
  - q: What does happens-before mean?
    level: advanced
    a: "A guarantee between two actions, if A happens-before B, then B sees everything that A wrote. It arises through unlocking and then locking the same lock, writing and then reading the same volatile, start and join of a thread, putting into and taking out of a concurrent queue. And it's transitive. If there's no such chain between a write and a read, that's a data race, and then all bets are off, regardless of what the clock says."
---
Two clerks in a bank. Each has a small **notepad** in front of them, since walking to the big **ledger** at the end of the hall takes time. They note things down, and every now and then carry them over.

Clerk A notes: "Account 7: blocked." Clerk B looks in their own notepad: nothing. So they pay out.

Nobody has lied, and nobody was slow. They simply had different notepads.

Processor cores have caches and buffers like these. And the compiler keeps values in registers for as long as it wants. Hence this program can **run for ever**:

```java
class Worker {
    boolean stop = false;                    // without volatile!
    void run() { while (!stop) { } System.out.println("stopped"); }
}
```

One thread calls `run()`, the other sets `stop = true`. The JIT sees: "In this loop nobody changes `stop`, so I'll read it once." It makes `if (!stop) while (true) {}` out of it. It's allowed to.

:::slides
title: Who sees what?
nodes:
  a: worker 0,0 Thread A
  na: note 4.4,0 Notepad A | stop = true
  m: db 8.8,1.4 Ledger | stop = false
  nb: note 4.4,2.8 Notepad B | stop = false
  b: worker 0,2.8 Thread B
frames:
  - title: "Without an agreement"
    text: "A writes on its notepad. When does it reach the ledger? When does B look there? Not specified. Perhaps never."
    links: ["a ~> na", "na ..> m", "nb -> b"]
    hot: [nb]
  - title: "With volatile"
    text: "`volatile boolean stop`: writing goes to where everyone can see it, reading looks there. B stops."
    links: ["a ~> na", "na ~> m", "m ~> nb", "nb ~> b"]
    hot: [m]
:::

(The picture of the notepads is a simplification. Real caches are kept consistent by the hardware. The actual culprits are mostly the compiler and the write buffers. The effect for you is the same.)

## It gets odder: the order

```text
Thread A:            Thread B:
data = 42;           if (ready)
ready = true;            print(data);
```

Can B print **0**? Yes! For A alone it makes no difference in which order it writes, so compiler and processor may swap them. B then sees `ready = true`, before `data` is there.

## The only thing you can rely on

It's called **happens-before**: if there's such a connection between X and Y, Y sees everything that happened up to X.

:::cards
title: What creates the connection
items:
  - {front: "Unlock → lock", back: "Whoever leaves a `synchronized` block hands over everything to the next one who enters by **the same** lock."}
  - {front: "volatile write → read", back: "Whoever reads the new value also sees everything the writer did beforehand."}
  - {front: "`start()` and `join()`", back: "The new thread sees everything from before start. After join you see everything it did."}
  - {front: "Queue: `put` → `take`", back: "All the classes in `java.util.concurrent` promise this. That's why handing over through a queue is so convenient."}
  - {front: "`final` fields", back: "Whoever gets hold of the finished object sees its final fields correctly, without any lock."}
:::

:::diagram
title: The swap repaired
nodes:
  d: note 0,0 data = 42
  r: lock 5,0 ready = true | volatile
  s: lock 5,2.8 reads ready
  p: note 10,2.8 prints data
links: ["d -> r: before", "r ~> s: visible", "s -> p: before"]
hot: [r, s]
caption: "`ready` is volatile, `data` isn't. All the same, B certainly sees 42, since the chain holds all the way through."
:::

:::quiz
questions:
  - q: "`volatile int count; count++;` from two threads. Safe?"
    options: ["Yes", "No: every read sees the newest value, but between reading and writing somebody else can still get in", "Only on one core", "Yes, from Java 9"]
    answer: 2
    why: "Visible isn't indivisible. `AtomicInteger.incrementAndGet()`."
  - q: "A HashMap is filled in thread A and stored in an ordinary field. Thread B reads it. What can happen?"
    options: ["Nothing, it's only being read", "A compile error", "B sees null, or a half-built map. The handing over wasn't safe", "A slow access"]
    answer: 3
    why: "Swap it for a `volatile` field with `Map.copyOf(…)`, then handing over is safe and nobody can change it any more."
:::

## What do you do with this in everyday life?

Mostly: don't think in notepads but use classes that take care of it.

:::sort
prompt: What's enough?
buckets: [volatile, Atomic or concurrent class, Lock, Nothing needed]
items:
  - {text: "A stop flag", into: volatile, why: "One writes, others read."}
  - {text: "Swapping the whole configuration", into: volatile, why: "An immutable object, exchanged in one go."}
  - {text: "Counting requests", into: Atomic or concurrent class, why: "`LongAdder`"}
  - {text: "Two fields that have to match", into: Lock, why: "Or pack both into one record and exchange this via volatile."}
  - {text: "A record with final fields that's been handed over through a queue", into: Nothing needed, why: "Safe twice over."}
:::

:::note
kind: warning
title: "\"It has always worked\" proves nothing"
text: "On Intel processors you see fewer reorderings than on ARM. Many services have moved to ARM (AWS Graviton, Apple), and there errors appeared that had been asleep for years. A data race is a bug even if you've never seen it."
:::

:::order
prompt: "Review a class that several threads use"
items:
  - "Which fields are changed after construction?"
  - "Who reads them, who writes them?"
  - "What connection exists between the write and the read?"
  - "None? Then: make it final, volatile, or protect it"
  - "Is a decision based on several fields? Then one lock for all"
why: "Always the same question: **why** does the reader see it? If you can't name the connection, there is none."
:::

:::video
youtube_id: Z4hMFBvCDV4
title: "Java Memory Model in 10 minutes"
channel: Defog Tech
minutes: 11
why: "Draws cores, caches and happens-before, step by step."
:::

:::think
prompt: |
  A well-known piece of code for "create only once":

  `if (instance == null) { synchronized (lock) { if (instance == null) instance = new Config(); } } return instance;`

  Without `volatile` on `instance`, it's broken. Nobody can find the mistake at first glance. Where is it, and what do you write instead?
answer: |
  The first `if` reads `instance` **without** a lock. So there's no connection to the thread that created it.

  `instance = new Config()` consists of: reserve memory, run the constructor, write the address into `instance`. The last two may be swapped. Then thread B sees an address that isn't null, skips the block, and uses a `Config` whose fields **aren't filled yet**.

  With `volatile` on `instance` it's right. But nobody should have to think it through each time. Simpler:

  ```java
  class Config {
      private Config() { System.out.println("created"); }
      private static class Holder { static final Config INSTANCE = new Config(); }
      static Config get() { return Holder.INSTANCE; }
  }
  Config.get() == Config.get()               // created → true
  ```

  The JVM loads `Holder` only at the first access, and guarantees that this happens exactly once and is visible to all. Lazy, safe, without a lock.

  Even simpler: `private static final Config INSTANCE = new Config();`, if it's allowed to be created at once. Or let Spring create it once and pass it in.

  What you take from this isn't the trick but the attitude: with concurrency, the clever version isn't better than the boring one. It's only wrong more quietly.
:::
