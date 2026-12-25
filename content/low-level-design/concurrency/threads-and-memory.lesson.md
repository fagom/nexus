---
title: Processes, threads and memory
level: intermediate
minutes: 13
summary: "Two flats or one shared flat? What runs at the same time, what it shares, and why a value written by one thread may stay invisible to another."
outcomes:
  - Tell processes and threads apart by what they share
  - Keep concurrent and parallel apart
  - Judge what the GIL prevents and what it doesn't
  - Explain when a write becomes visible to others
key_points:
  - Processes are separate flats. Threads live in one and share the kitchen.
  - Concurrent means several things under way. Parallel means at the same instant.
  - Operating system threads are heavy, goroutines and virtual threads light.
  - The GIL doesn't protect your data. It only protects the interpreter.
  - Without synchronisation there's no guarantee of when or whether others see a write.
references:
  - {kind: docs, title: "Python support for free threading", url: "https://docs.python.org/3/howto/free-threading-python.html", source: Python, minutes: 12, why: "The current state of Python without the GIL."}
  - {kind: docs, title: "The Go Memory Model", url: "https://go.dev/ref/mem", source: Go, minutes: 20, why: "Exact and yet readable. Its first piece of advice is, don't be clever."}
  - {kind: docs, title: "JEP 444: Virtual Threads", url: "https://openjdk.org/jeps/444", source: OpenJDK, minutes: 25, why: "Why Java got light threads and how they work."}
  - {kind: article, title: "Memory Reordering Caught in the Act", url: "https://preshing.com/20120515/memory-reordering-caught-in-the-act/", source: Jeff Preshing, minutes: 10, why: "A small program in which you can watch the processor swap two steps."}
  - {kind: paper, title: "Operating Systems: Three Easy Pieces, Concurrency: An Introduction", url: "https://pages.cs.wisc.edu/~remzi/OSTEP/threads-intro.pdf", source: Arpaci-Dusseau, minutes: 25, why: "The introductory chapter of a free and excellent textbook."}
interview:
  - q: When do you use processes rather than threads in Python?
    level: intermediate
    a: "When it's about computing in Python code. In the usual build, the GIL lets only one thread run Python at a time, so four threads don't make a calculation faster, and four processes do. The price is that data has to be copied between them. If the program mostly waits for network or disk, threads or asyncio are enough, because the GIL is released while waiting. With NumPy, it's often released during the calculation as well, so I'd measure first."
  - q: What does happens-before mean?
    level: advanced
    a: "It's a guarantee between two actions in different threads. If A happens before B, then B sees everything that was written up to A. You get it from synchronisation, for example unlocking and the next locking of the same lock, sending and receiving over a channel, or starting and joining a thread. Without such a link, the other thread may see old values, or new ones in a different order, even if on the clock it runs later."
---
An apartment building in Bengaluru. Each flat has its own kitchen and its own fridge. If there's a fire in 5A, 4B has a chance of being spared. If 4B wants milk from 5A, somebody has to ring the bell.

Those are **processes**.

Now a shared flat: one kitchen, one fridge, four people. If someone finishes the milk, everybody notices. Passing something on is easy, and so is trouble, when two reach for the last roti.

Those are **threads**.

:::compare
title: What do they share?
tabs:
  - label: Processes
    text: |
      **Own memory.** They talk to each other through pipes, sockets or files, and data is copied.

      If one crashes, the others go on living. That's why your browser has one for each tab.
  - label: Threads
    text: |
      **The same memory:** all objects, all open files. Each only has its own stack, meaning its own local variables, and its own place in the program.

      Passing on costs nothing. If one crashes badly, all of them are gone.
:::

## At the same time, or taking turns?

One cook has three pots on the stove. They stir here, salt there. **Three dishes are under way, but two hands.** That's *concurrent*.

Three cooks, a pot each. That's *parallel*.

:::slides
title: Three threads
nodes:
  t1: worker 0,0 Thread 1
  t2: worker 0,1.6 Thread 2
  t3: worker 0,3.2 Thread 3
  c1: gpu 7,0.8 Core 1
  c2: gpu 7,2.4 Core 2
frames:
  - title: "One core"
    text: "They take turns, every few milliseconds, and **you don't choose when**. The switch can come in the middle of a line."
    links: ["t1 ~> c1", "t2 ..> c1", "t3 ..> c1"]
    hot: [c1]
  - title: "Two cores"
    text: "Now two really run at the same moment. The third waits for its turn."
    links: ["t1 ~> c1", "t2 ~> c2", "t3 ..> c2"]
    hot: [c1, c2]
  - title: "Your program has to withstand both"
    text: "An error that hardly ever appears on your laptop with one busy core turns up every minute on a server with 64."
    links: ["t1 -> c1", "t2 -> c2", "t3 -> c1"]
:::

## What does a thread cost?

An operating system thread reserves about a megabyte of address space for its stack, and each switch goes through the operating system. A few hundred are no problem, and with tens of thousands a machine starts to groan.

But a server with 10,000 open connections mainly **waits**. That's why there are light threads: Go's *goroutines* and Java's *virtual threads*. They start with a few kilobytes, and thousands of them share a few real ones. When one waits, another takes its place.

:::bars
title: Memory for 10,000 waiting tasks
unit: MB
caption: "Rough sizes, 1 MB per thread stack (reserved, not all really used) and about 4 KB per goroutine."
items:
  - {label: "Operating system threads", value: 10000}
  - {label: "Goroutines", value: 40}
:::

## Python and its lock

The usual Python has a big lock, the **GIL**: only one thread at a time may execute Python code.

:::sort
prompt: Do four threads help here (with the GIL)?
buckets: [Helps, Doesn't help]
items:
  - {text: "Fetch 200 web pages", into: Helps, why: "While waiting for the network, the lock is released."}
  - {text: "Find prime numbers in a Python loop", into: Doesn't help, why: "Only one ever calculates. The switching even makes it a little slower."}
  - {text: "Compress large files with zlib", into: Helps, why: "The work is done in C, and the lock is released while it is."}
  - {text: "Put together 10 million strings in Python", into: Doesn't help, why: "Pure Python work. Take processes."}
:::

Since Python 3.13 there's a second build **without a GIL**, officially supported since 3.14. You have to choose it, a single thread runs a bit more slowly in it, and not every library is ready for it.

:::note
kind: warning
title: The most common misunderstanding
text: "\"I have the GIL, so I don't need any locks.\" **Wrong.** The GIL makes sure that the interpreter doesn't break. But it can change hands between reading and writing, so `count += 1` still loses updates. The next lesson is about this."
:::

## Invisible writes

Something stranger. Two threads, two variables:

```text
Thread 1:  data = 42          Thread 2:  while not ready: pass
           ready = true                  print(data)
```

What's printed? 42, of course. **Not necessarily.** In languages like Go, Java or C++, it could be 0, or thread 2 could wait forever.

Why? Your compiler and your processor reorder things and keep values in fast intermediate memory. For **one** thread the result is always the same, that's what they guarantee. They promise nothing about what **another** one sees.

:::order
prompt: So how does 42 reach thread 2 for certain?
items:
  - "Thread 1 takes the lock"
  - "Thread 1 writes data and ready"
  - "Thread 1 gives the lock back"
  - "Thread 2 takes the same lock"
  - "Thread 2 reads, and sees everything that was written before it was given back"
why: "Giving back and then taking the **same** lock creates a guarantee, called *happens-before*. So a lock does two things. It keeps the others out, **and** it makes writes visible."
:::

Channels give the same guarantee, just like queues, `join()` on a thread, and in Java `volatile`. What gives **none**: a short `sleep`, or "but it worked in the test".

:::quiz
questions:
  - q: "One thread only writes, another only reads. Do you need synchronisation?"
    options: ["No, there's only one that writes", "Yes, otherwise there's no guarantee of when or in what order the other sees the writes", "Only with more than two threads", "Only in Python"]
    answer: 2
    why: "\"Only one writes\" protects against lost updates, not against stale or half-finished views."
  - q: "What's the difference between concurrent and parallel?"
    options: ["None", "Parallel is always faster", "Concurrent means several things are under way, and parallel means they run at the same instant", "Concurrent needs several computers"]
    answer: 3
    why: "One core can be concurrent but not parallel."
:::

:::video
youtube_id: 4rLW7zg21gI
title: "FANG Interview Question | Process vs Thread"
channel: ByteByteGo
minutes: 3
why: "The difference in under four minutes, with good animations."
:::

:::think
prompt: |
  A web service in Python makes thumbnails: load a picture (network, 300 ms), shrink it (computing, 200 ms), store it (network, 100 ms). The server has 8 cores. With one after another, that's 600 ms per picture. How do you build it so as to get the most out of it, and what's the upper limit?
answer: |
  **Look at what takes time:** 400 ms waiting, 200 ms computing.

  **Upper limit:** the computing. 8 cores × 1,000 ms ÷ 200 ms = **40 pictures a second**. No amount of concurrency gets you above that.

  **For waiting:** lots of threads or asyncio. For 40 pictures a second at 400 ms each, around 40 × 0.4 = **16** are waiting at any time. That's nothing.

  **For computing:** if the image library releases the GIL (Pillow does for many operations), threads are enough, about 8 at a time. If it's pure Python code, you need 8 processes.

  **So:** loading and storing with asyncio or a pool of 30 threads, and in between a pool of 8 for computing. Not one pool for everything: otherwise the 8 cores sit around because all the threads are waiting for the network, or 30 fight over 8 cores.

  And first **measure** whether the 200 ms are correct and whether the GIL is released. That decides between threads and processes.
:::
