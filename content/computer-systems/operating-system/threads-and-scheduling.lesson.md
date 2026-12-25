---
title: Who gets the processor?
level: intermediate
minutes: 13
summary: Eight cores and a thousand threads that all want to run. The kernel shares out small slices, and you'll know why more threads often don't mean more speed.
outcomes:
  - Tell processes, threads and coroutines apart
  - Explain what a context switch costs
  - Choose a sensible number of threads
key_points:
  - Most threads are asleep and waiting. Only those that are ready compete.
  - Linux gives everyone a fair share. Whoever's had little gets a turn sooner.
  - For computing, as many threads as cores. For waiting, many more, or an event loop.
  - Load counts who wants to run, not how much is being used.
references:
  - {kind: paper, title: "OSTEP: CPU Scheduling", url: "https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched.pdf", source: Remzi and Andrea Arpaci-Dusseau, minutes: 13, why: "Scheduling from the ground up, with examples you can follow by hand."}
  - {kind: docs, title: EEVDF Scheduler, url: "https://docs.kernel.org/scheduler/sched-eevdf.html", source: Linux kernel documentation, minutes: 1, why: "How Linux has been doing it since 6.6, in brief."}
  - {kind: video, title: "How Linux CPU Scheduling Really Works: Unmasking CFS & EEVDF", url: "https://www.youtube.com/watch?v=hLzhYW6TvU4", source: The Kernel Log, minutes: 8, why: "The old way and the new one, drawn."}
interview:
  - q: How many threads should a service have?
    level: intermediate
    a: That depends on what they do. For pure computing, about as many as there are cores, since more only take turns. If they mostly wait, for a database say, the rule of thumb is cores × (1 + waiting time ÷ computing time). Then I measure, and look at what's behind them, because a hundred threads are no use with ten database connections.
  - q: What does a load average of 16 on a computer with 8 cores mean?
    level: intermediate
    a: On average, 16 tasks were either running, waiting for a core or in an uninterruptible sleep, usually waiting for a disk. That may be too little CPU, or a slow disk with idle processors. So I look at vmstat, whether the r column is above the number of cores, or whether it's b and wa.
---
A chef with four rings and thirty orders. They stir here, turn something over there, and in between check whether the water's boiling. The guests have the impression that everybody's being cooked for at the same time.

But if the chef changes pans every second, they only ever pick up spoons. That's the whole subject of this lesson.

## Process, thread, coroutine

:::compare
tabs:
  - label: Process
    text: |
      Its own memory. If one crashes, the others go on.

      Talking to each other is laborious (pipes, sockets). Costs megabytes.
  - label: Thread
    text: |
      Several in one process, with **shared** memory. Quick to talk to each other, and just as quick to trip each other up.

      Each has its own stack. The kernel decides who runs. Starting one took 91 µs in my measurement, in Python.
  - label: Coroutine
    text: |
      Lives entirely in the program. The kernel knows nothing about it. It costs a few kilobytes, and switching costs hardly anything.

      It has to **give way voluntarily** (with `await`). In Go, the language's own scheduler does that, and it can interrupt too.
:::

## Fair shares

A thread is in one of three states: **running**, **ready** or **asleep**. Most sleep nearly all the time, since they're waiting for the network, a disk or a lock. On your computer there are thousands right now, and it's bored.

:::slides
title: Two that want to run, one core
frames:
  - title: Both have had nothing
    text: "The kernel notes how much each has had. The video encoder starts."
    viz:
      - type: table
        cols: [who, had so far, state]
        cells: [[Encoder, 0 ms, running], [Editor, 0 ms, asleep]]
        tones: {"0,2": active}
  - title: Its slice is up
    text: "After a few milliseconds a clock interrupts. Nobody else is ready, so the encoder carries on."
    viz:
      - type: table
        cols: [who, had so far, state]
        cells: [[Encoder, 40 ms, running], [Editor, 0 ms, asleep]]
        tones: {"0,2": active}
  - title: You press a key
    text: "The editor wakes up. It's had much less than its share, so it gets its turn almost at once."
    viz:
      - type: table
        cols: [who, had so far, state]
        cells: [[Encoder, 41 ms, ready], [Editor, 0 ms, running]]
        tones: {"0,2": amber, "1,2": active}
  - title: And back to sleep
    text: "One millisecond, the letter's on the screen, and the encoder goes on. That's why typing feels smooth, though one core's fully loaded."
    viz:
      - type: table
        cols: [who, had so far, state]
        cells: [[Encoder, 41 ms, running], [Editor, 1 ms, asleep]]
        tones: {"0,2": active}
:::

Since version 6.6, Linux has been using a method called **EEVDF**. Everyone gets a fair share, and whoever asks for shorter slices gets their turn sooner, which helps with sound and games. With `nice` you change the weights: `nice -n 19 make` is a courteous build that gives way to everyone else.

## The price of switching

Switching threads takes the kernel a microsecond or a few. The larger part you don't see: the new thread finds **cold caches**. Everything it needs has to be fetched from slow memory again.

Two processes passing one byte back and forth through a pipe took 42 µs per round for me (in Python, in a VM), and that was practically all waking and switching. A few thousand switches per second are normal. If `vmstat` shows hundreds of thousands under `cs`, they're spending their time picking up spoons.

## How many threads?

:::bars
title: Counting up in Python, seconds
unit: " s"
caption: "The same loop once, and then in four threads at the same time. Four times the work takes four times as long, because in ordinary Python only one thread may compute at any time (the GIL). In Go or Java the second bar would be hardly longer than the first."
items:
  - {label: "1 thread, 1 job", value: 0.09}
  - {label: "4 threads, 4 jobs", value: 0.36}
:::

- **Computing** (encoding, compressing, models): one thread per core. More only take turns.
- **Waiting** (databases, APIs): cores × (1 + waiting ÷ computing). With 8 cores, 45 ms of waiting and 5 ms of computing, that's 8 × 10 = 80.
- **Waiting a great deal** (ten thousand chat connections): an event loop or lightweight threads.

And with Python: for computing use several **processes**, or libraries that release the lock (NumPy). Since 3.14, the variant without a GIL has been officially supported, but it's still a separate build.

:::sort
prompt: What helps here?
buckets: [As many threads as cores, Many threads or an event loop, Neither]
items:
  - {text: "Shrinking 10,000 pictures", into: As many threads as cores, why: "Pure computing."}
  - {text: "Querying 500 web pages", into: Many threads or an event loop, why: "Nearly all of it is waiting."}
  - {text: "Every request waits for the same lock", into: Neither, why: "More threads only make the queue longer. The lock has to be held for a shorter time, or be split up."}
:::

## Reading the load

`uptime` shows three numbers, for example `7.8 3.1 1.2`: the average over 1, 5 and 15 minutes. So here it's just rising. On Linux it counts everyone who's running **or** waiting for a core **or** stuck waiting for a disk. With 8 cores, 8 is a full house, and 16 is a queue.

It's better to look at the **pressure** directly: `/proc/pressure/cpu` says for what share of the time somebody was waiting for a core. That's the question you really have.

:::note
kind: insight
title: Inside containers
text: |
  `os.cpu_count()` in a container often returns the **host's** cores. With a limit of 2 on a computer with 64, a program starts 64 threads, uses up its allowance in a few milliseconds and is then paused. Go has taken the limit into account since 1.25, and Java for a long time. For everything else: set the number yourself.
:::

:::quiz
questions:
  - q: "A service spends 90 percent of its time waiting for the database. It has 4 cores. Which number of threads is a good start?"
    options: ["4", "About 40", "1", "4,000"]
    answer: 2
    why: 4 × (1 + 9) = 40. Then measure, and check whether the connection pool goes along with it.
  - q: "Load 20 with 8 cores, but the CPU's 80 percent idle. What's likely?"
    options: ["The reading's wrong", "Too many coroutines", "The scheduler has crashed", "Many are waiting for a disk"]
    answer: 4
    why: On Linux, uninterruptible waiting counts too. Look at iostat.
  - q: "Why does typing stay smooth while a core's fully loaded with a build?"
    options: ["The editor's used little of its share, so it gets its turn at once", "The editor has its own core", "The build pauses when it sees the keyboard", "The keyboard bypasses the kernel"]
    answer: 1
    why: Whoever sleeps a lot is owed something. When they wake up, they're quickly served.
:::

:::video
youtube_id: hLzhYW6TvU4
title: "How Linux CPU Scheduling Really Works: Unmasking CFS & EEVDF"
channel: The Kernel Log
minutes: 8
why: "How the old method worked, and what the new one does better."
:::

:::think
prompt: |
  A service has 200 threads and answers 1,000 requests per second. Somebody raises it to 800 threads to cope with more. Now it manages 700. How can that be?
answer: |
  The extra threads didn't bring more of what was missing. If the CPU was already full, 800 now take turns on the same cores, with more switches and colder caches. If the database was the bottleneck, there are now 800 queries jostling there instead of 200, and it gets slower too, through locks and memory. On top of that, each thread needs memory, and longer queues mean more timeouts, which are then **repeated**. The way to go: find out what's scarce, and limit how much is let in at the same time. A smaller number with a short queue in front is often faster than a large one.
:::
