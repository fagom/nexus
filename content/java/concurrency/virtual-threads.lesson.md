---
title: The call centre where nobody waits on hold
level: advanced
minutes: 11
summary: "In a call centre, most of the time is spent on hold. If an agent could do something else meanwhile, ten would be enough for a thousand calls. Virtual threads do precisely that, and you may write simple code again."
outcomes:
  - Explain how virtual threads work
  - Use them for the right work
  - Limit what's behind them
  - Know the state in Java 21, 24 and 25
key_points:
  - Virtual threads are cheap. A million is possible.
  - When waiting, they release the real thread.
  - They don't make anything faster. They make more possible at the same time.
  - Don't pool them. One per task.
  - The bottleneck moves to the database. Limit it with a semaphore or its pool.
references:
  - {kind: docs, title: "JEP 444: Virtual Threads", url: "https://openjdk.org/jeps/444", source: OpenJDK, minutes: 30, why: "Goals, limits and the thoughts behind it. Very readable."}
  - {kind: docs, title: "JEP 491: Synchronize Virtual Threads without Pinning", url: "https://openjdk.org/jeps/491", source: OpenJDK, minutes: 12, why: "What changed in Java 24, and which cases of pinning remain."}
  - {kind: docs, title: "Virtual Threads", url: "https://docs.oracle.com/en/java/javase/21/core/virtual-threads.html", source: Oracle, minutes: 15, why: "The adoption guide with clear dos and don'ts."}
  - {kind: docs, title: "JEP 506: Scoped Values", url: "https://openjdk.org/jeps/506", source: OpenJDK, minutes: 12, why: "The replacement for many ThreadLocals, final in Java 25."}
interview:
  - q: What problem do virtual threads solve?
    level: intermediate
    a: "Platform threads are expensive, so with one thread per request there's an upper limit of a few hundred to a few thousand simultaneous requests, although they nearly all only wait. Virtual threads are managed by the JVM, when blocking they're unmounted from the carrier thread. So the simple blocking style scales, without reactive code. The throughput rises, the latency of a single request doesn't fall."
  - q: What do you have to look out for when switching?
    level: advanced
    a: "The thread pool was a limit nobody was aware of. If it's gone, thousands hit the database or a partner at once, so I need explicit limits there. Large caches in ThreadLocals multiply. Up to Java 23, synchronized with blocking inside pins the carrier, solved since 24. And computing work belongs in a normal pool, the scheduler doesn't take the CPU away from a virtual thread."
---
A call centre. Asha phones: "Where's my parcel?" The agent asks the warehouse, and hears hold music for 50 seconds. They've got the receiver at their ear and do **nothing**.

With 200 agents, 200 calls are possible. Caller 201 hears "all lines are busy", although nearly all of them only listen to music.

The better system: while the warehouse is searching, the agent puts the call **on a shelf** and takes the next one. When the warehouse answers, any free agent picks it up again. Ten agents, a thousand calls.

- The agents are real threads: **carriers**, about as many as cores.
- The calls are **virtual threads**.

:::slides
title: What happens when waiting
nodes:
  v: note 0,0 Request A | virtual
  v2: note 0,2.8 Request B | virtual
  c: worker 5,1.4 Carrier | real thread
  d: db 10,1.4 Database
frames:
  - title: "A runs"
    text: "The virtual thread sits on a carrier and calculates."
    links: ["v ~> c"]
    hot: [v]
  - title: "A asks the database"
    text: "The code blocks quite normally. The JVM puts A aside (a few hundred bytes up to a few KB). The carrier's **free**."
    links: ["v ..> d: waiting", "v2 ~> c"]
    hot: [v2]
  - title: "The answer's here"
    text: "A goes on, on any free carrier. In your code you see nothing of it."
    links: ["d ~> v", "v ~> c"]
    hot: [v]
:::

## In code: nothing new

```java
import java.util.concurrent.*;
long tenThousand() throws Exception {
    long start = System.nanoTime();
    try (var ex = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int i = 0; i < 10_000; i++) ex.submit(() -> { Thread.sleep(1000); return 1; });
    }                                             // waits for all of them
    return (System.nanoTime() - start) / 1_000_000;
}
tenThousand() < 5000                              // true: about 1 second, not 10,000
```

With a pool of 200 platform threads it'd be 10,000 / 200 × 1 s = **50 seconds**.

:::bars
title: 10,000 tasks that each wait 1 second
unit: seconds
caption: "Pool: calculated. Virtual: measured with JDK 21 in a small container, rounded."
items:
  - {label: "Pool with 200 threads", value: 50}
  - {label: "Virtual threads", value: 1.2}
:::

In Spring Boot, one line is enough: `spring.threads.virtual.enabled=true`. Then each request gets its own.

:::quiz
questions:
  - q: "A single request needs 300 ms, of which 280 are waiting for the database. You switch to virtual threads. How long does it take now?"
    options: ["20 ms", "300 ms. But many more of them can run at the same time", "150 ms", "0 ms"]
    answer: 2
    why: "The caller still waits just as long for the warehouse. More **throughput**, not less waiting."
  - q: "You want to shrink 1,000 images. Virtual threads?"
    options: ["Yes, always", "Only at night", "Yes, 1,000 times faster", "No advantage: that's computing. 8 cores remain 8 cores"]
    answer: 4
    why: "Nobody's waiting here, so there's nothing to put on the shelf. A normal pool as large as the cores."
:::

## The hidden limit is gone

A pool with 200 threads was also a **brake**: never more than 200 at once at the database. Without it, 10,000 come.

```java
class Partner {
    private final Semaphore slots = new Semaphore(20);          // at most 20 at the same time
    String call(Callable<String> request) throws Exception {
        slots.acquire();
        try { return request.call(); } finally { slots.release(); }
    }
}
new Partner().call(() -> "ok")                    // "ok"
```

With databases, the connection pool does that: 20 connections, all others wait. Waiting's cheap now, but it still needs a time limit.

## Old habits, new rules

:::compare
title: Old habits, new rules
tabs:
  - label: Pooling
    text: |
      **Don't.** A pool exists for expensive things. A virtual thread is like a paper cup: use one, throw it away.
  - label: ThreadLocal
    text: |
      Works, but with 100,000 threads, 100,000 copies. Don't use it as a cache for expensive objects. For passing on the user or trace ID: `ScopedValue` (final since Java 25).
  - label: synchronized
    text: |
      **Java 21 to 23:** if you block inside `synchronized`, the carrier's stuck (*pinning*). Many libraries were therefore rebuilt to `ReentrantLock`.

      **Since Java 24:** solved, except for rare cases such as native code.
  - label: Reactive code
    text: |
      Whoever chose WebFlux only for the many connections doesn't need it for that any more. It still has its place for real data streams with back pressure.
:::

:::sort
prompt: Does it fit?
buckets: [Virtual threads, A pool as large as the cores]
items:
  - {text: "A web service that asks three others", into: Virtual threads, why: "Waiting, nearly the whole time."}
  - {text: "Calculating password hashes", into: A pool as large as the cores, why: "Deliberately CPU-heavy. A few hundred at once would block all carriers."}
  - {text: "Reading 5,000 web pages", into: Virtual threads, why: "With a semaphore, so that you don't run anyone over."}
  - {text: "Training a model", into: A pool as large as the cores, why: "Computing. (Or rather a GPU.)"}
:::

:::note
kind: insight
title: "Why computing is a problem here"
text: "The operating system takes the CPU away from a platform thread after a few milliseconds. The JVM doesn't do that with a virtual one: it only gives it up when it waits. Eight that calculate for ten seconds on eight cores bring all the others to a standstill."
:::

:::order
prompt: "Switch an existing service over"
items:
  - "Java 21 at least, better 25"
  - "Bring libraries up to date (database driver, HTTP client)"
  - "Where was the thread pool the only limit? Put in semaphores"
  - "A load test with the old and the new setting"
  - "Switch on for a small part of the traffic, observe"
why: "Step 3 is the one that's left out, and then the partner rings up and asks why you're sending 5,000 requests at the same time."
:::

:::video
youtube_id: 0NtIcbSsjBc
title: "Java Threads vs Virtual Threads: How They Work & When to Use Them"
channel: ByteMonk
minutes: 8
why: "Mounting and unmounting as an animation."
:::

:::think
prompt: |
  After the switch: throughput in the load test 5× higher, everybody's happy. In operation the first evening: many errors "Connection is not available, request timed out after 30000ms" from the database pool (20 connections). Before, there were none. What happened, and is a pool of 500 connections the solution?
answer: |
  Before, there were at most 200 requests in the building. For 20 connections, 180 were queuing at worst, with 10 ms per query that's 90 ms. Nobody noticed.

  Now 5,000 come in at once. 5,000 × 10 ms / 20 = 2.5 seconds in the queue, if each needs **one** query. With slower queries or several per request, 30 seconds come about quickly. The waiting was always there, but the thread pool kept it out at the door.

  **500 connections?** No. A database with 16 cores doesn't work faster with 500 than with 30, it only keeps switching to and fro, and each connection costs memory. Then the database falls over, for everybody.

  Better:

  1. **How long is a connection held?** Often it's opened at the beginning of the request, and in between a foreign service is called for 400 ms. Move that out: hold it only for the query. This often brings a factor of ten.
  2. **Limit at the door**: at most, say, 400 requests at once, the rest get a quick 503.
  3. **Shorten the waiting time** for a connection from 30 to 1 or 2 seconds. After 30 seconds nobody's sitting there any more.
  4. Then check whether 30 connections are better than 20, by measuring.

  A lesson that goes beyond threads: whoever removes a bottleneck hasn't removed *the* bottleneck but found the next one. Ask beforehand which it'll be.
:::
