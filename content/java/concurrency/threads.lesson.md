---
title: Several cooks in one kitchen
level: intermediate
minutes: 11
summary: "A restaurant in Mumbai with one cook: everyone waits. With four it's faster, until two reach for the last tomato at the same time. What threads are, what they cost, and where exactly it goes wrong."
outcomes:
  - Say when several threads help
  - Recognise race conditions
  - End threads politely
  - Read a thread dump
key_points:
  - Threads share the memory. That's their advantage and their danger.
  - count++ is three steps. In between, others can push in.
  - Computing needs as many threads as cores. Waiting may have many more.
  - Interrupt is a request, not an off switch.
  - The best protection is not to share anything.
references:
  - {kind: docs, title: "Virtual Threads (and the basics of platform threads)", url: "https://docs.oracle.com/en/java/javase/21/core/virtual-threads.html", source: Oracle, minutes: 15, why: "The first section explains clearly what a normal thread is and why it's expensive."}
  - {kind: docs, title: "Java Concurrency in Practice", url: "https://jcip.net/", source: Brian Goetz and others, minutes: 5, why: "The page for the book that's still the standard work. Chapters 1 to 5 are the most important ones."}
  - {kind: docs, title: "Troubleshooting Guide", url: "https://docs.oracle.com/en/java/javase/21/troubleshoot/", source: Oracle, minutes: 20, why: "Thread dumps, deadlocks, hanging processes."}
interview:
  - q: What's a race condition?
    level: beginner
    a: "When the result depends on who's faster. The typical pattern is read, change, write, or check, then act, with somebody else getting in between. count++ is the smallest example. It hardly ever shows up in tests, because the window is tiny, and does so under load. What helps is not sharing, immutability, an atomic operation or a lock."
  - q: How do you stop a thread?
    level: intermediate
    a: "With interrupt, that's a request. Blocking calls such as sleep or queue.take then throw InterruptedException, and in computing loops I check Thread.interrupted. Whoever catches the exception ends, or sets the flag again with Thread.currentThread().interrupt(). Swallowing it means that the program can't be shut down. The old stop method leaves half-changed objects behind and no longer works."
---
A restaurant in Mumbai, lunchtime. **One** cook does everything: chops onions, waits eight minutes for the rice, plates up. While the rice is cooking they stand around, and 30 guests wait.

With four cooks it's faster. One waits for the rice, the others work. Then two reach for the last tomato at the same time.

A **thread** is a cook. All stand in the same kitchen (the same memory). That's the advantage: they can pass things to one another. And the danger.

```java
Thread t = new Thread(() -> System.out.println("cooking in " + Thread.currentThread().getName()), "cook-1");
t.start();
t.join();                                    // wait until they're finished
```

`start()`, not `run()`! With `run()` you'd do the cooking yourself.

## count++ is three steps

```java
class Counter { int count; void add() { count++; } }

int race() throws InterruptedException {
    var c = new Counter();
    Runnable job = () -> { for (int i = 0; i < 100_000; i++) c.add(); };
    var a = new Thread(job); var b = new Thread(job);
    a.start(); b.start(); a.join(); b.join();
    return c.count;
}
race()                                       // 200000? Rarely. For example 131072
```

:::slides
title: Where an increment gets lost
frames:
  - title: "Both read"
    text: "A reads 7. Before A writes back, B also reads 7."
    viz:
      - {type: table, title: steps, cols: [cook A, cook B, count], rows: ["1", "2"], cells: [["reads 7", "", "7"], ["", "reads 7", "7"]], tones: {"0,0": blue, "1,1": amber}}
  - title: "Both add"
    text: "Each calculates 8, in their own head."
    viz:
      - {type: table, title: steps, cols: [cook A, cook B, count], rows: ["1", "2", "3"], cells: [["reads 7", "", "7"], ["", "reads 7", "7"], ["7 + 1", "7 + 1", "7"]], tones: {"2,0": blue, "2,1": amber}}
  - title: "Both write"
    text: "8 and 8. Two increments, one counted."
    viz:
      - {type: table, title: steps, cols: [cook A, cook B, count], rows: ["1", "2", "3", "4"], cells: [["reads 7", "", "7"], ["", "reads 7", "7"], ["7 + 1", "7 + 1", "7"], ["writes 8", "writes 8", "8"]], tones: {"3,2": bad}}
:::

The nasty part: with 10 rounds instead of 100,000 it's nearly always right. Your test is green, and once a day in operation an order's missing.

:::quiz
questions:
  - q: "`if (stock > 0) stock--;`, two threads, stock = 1. What can happen?"
    options: ["Both see 1, both sell. Stock: -1 (or 0, with two sold)", "Always 0", "An exception", "Nothing"]
    answer: 1
    why: "\"Check, then act\". The gap between the two halves of the sentence is the bug."
  - q: "You've got 8 cores and pure computing work. How many threads?"
    options: ["1", "200", "As many as possible", "About 8. More only take turns and get in each other's way"]
    answer: 4
    why: "The ninth cook has no stove. With work that mostly **waits** (network, database), it's different: then many more are worthwhile."
:::

## Three ways of avoiding trouble

:::compare
title: In this order
tabs:
  - label: 1. Don't share
    text: |
      Each cook has their own cutting board. Local variables belong to one thread alone. Let each count on its own and add up at the end.
  - label: 2. Don't change
    text: |
      A recipe on the wall can be read by everybody at the same time. Records, `List.copyOf`, strings.
  - label: 3. Protect
    text: |
      If it really must be shared **and** changed: `AtomicInteger`, `ConcurrentHashMap`, a lock. That's the next lessons.
:::

## Stop, politely

You don't pull a cook away from the stove by the collar. You say: "Please finish up."

```java
var worker = new Thread(() -> {
    try {
        while (true) { Thread.sleep(1000); }           // or queue.take()
    } catch (InterruptedException e) {
        System.out.println("tidying up, bye");
    }
});
worker.start();
worker.interrupt();
worker.join();                                          // tidying up, bye
```

:::note
kind: warning
title: Never swallow InterruptedException
text: "`catch (InterruptedException e) {}` means: heard the request, ignored it. The program then can't be shut down any more, and after 30 seconds Kubernetes switches it off the hard way. Either end, or pass it on: `Thread.currentThread().interrupt();`."
:::

## What are they all doing?

If a service hangs: `jcmd <pid> Thread.print`. It shows, for each thread, where it is right now.

:::sort
prompt: "What do you read from the state?"
buckets: [Working, Waiting for a lock, Waiting for something else]
items:
  - {text: "RUNNABLE, in `PriceCalculator.sum`", into: Working, why: "Take three dumps: if it's in the same place each time, that's where the time goes."}
  - {text: "BLOCKED on `<0x…>` held by \"http-7\"", into: Waiting for a lock, why: "What's http-7 doing? Next line."}
  - {text: "WAITING in `LinkedBlockingQueue.take`", into: Waiting for something else, why: "A bored worker. Quite normal."}
  - {text: "RUNNABLE, in `SocketInputStream.read`", into: Waiting for something else, why: "Tricky: it says RUNNABLE, but it's waiting for the network."}
:::

Hence: give your threads **names**. "payment-3" helps, "Thread-47" doesn't.

:::order
prompt: "A service hangs. What do you do?"
items:
  - "Take a thread dump, and two more, 5 seconds apart"
  - "Which threads are in the same place in all three?"
  - "What are they waiting for? A lock, the database, a foreign service?"
  - "Who's holding it, and what's that one doing?"
  - "Only then restart"
why: "Restarting first deletes the evidence. Tomorrow it'll hang again."
:::

A normal Java thread's a thread of the operating system: about a millisecond or less to create, and up to 1 MB reserved for its stack. A few thousand are possible, a million aren't. For that, there are virtual threads, at the end of this module. In real programs you hardly ever write `new Thread` yourself, you give work to a pool.

:::video
youtube_id: 7eV4nib3Cm8
title: "#89 Race Condition in Java"
channel: Telusko
minutes: 13
why: "Shows the counter that counts wrongly, live."
:::

:::think
prompt: |
  In a Spring service somebody has written: `private Order current;` as a field in a controller. First it's set, then three methods read it. In testing everything's fine. On sale day, Asha sees Ravi's order. Why, and what's the smallest repair?
answer: |
  Spring creates the controller **once** for everybody. 200 requests run at the same time in 200 threads, and all share this one field.

  1. Asha's request sets `current = Asha's order`.
  2. Ravi's request sets `current = Ravi's order`.
  3. Asha's request reads `current`, and shows Ravi's order.

  When testing there was only one user, so never two threads at the same time.

  This isn't only a bug but a **data leak**: name, address, perhaps more. It has to be reported, and in many countries that's a legal duty.

  The smallest repair: no field. `Order current = …;` as a **local variable**, and pass it on to the methods as a parameter. Local variables belong to one thread, there's nothing to protect.

  Not a repair: `synchronized` on the methods. Then all users would queue one behind the other. And a `ThreadLocal` would work but hides what should simply be a parameter.

  A rule for services, controllers, repositories: only `final` fields, and only those that hold other services or settings. **Whatever belongs to a request is never in a field.** That can even be checked by a tool in the build.
:::
