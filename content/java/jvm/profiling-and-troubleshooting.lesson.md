---
title: "Doctor: since when, and what changed?"
level: advanced
minutes: 11
summary: "A good doctor doesn't prescribe anything at the door. They ask, measure, and then choose the examination. How to find out in the same way why a Java service is slow, hanging or falling over, with tools that you've already got."
outcomes:
  - Go from the symptom to the right tool
  - Read a flame graph
  - Use Flight Recorder in production
  - Prove that a repair works
key_points:
  - Since when, for whom, what changed? First ask, then measure.
  - High CPU, waiting or memory are three different illnesses.
  - Three thread dumps say more than one.
  - Flight Recorder may run along in production.
  - A repair without a before-and-after measurement is a guess.
references:
  - {kind: docs, title: "Troubleshooting Guide", url: "https://docs.oracle.com/en/java/javase/21/troubleshoot/", source: Oracle, minutes: 30, why: "Sorted by symptom. Good to have as a bookmark before you need it."}
  - {kind: article, title: "Flame Graphs", url: "https://www.brendangregg.com/flamegraphs.html", source: Brendan Gregg, minutes: 15, why: "From the inventor, with an explanation of how to read them."}
  - {kind: code, title: "async-profiler", url: "https://github.com/async-profiler/async-profiler", source: async-profiler, minutes: 10, why: "The profiler that also sees native code and allocations, with little overhead."}
interview:
  - q: A service has 100 percent CPU. What do you do?
    level: intermediate
    a: "Don't restart first. top -H shows which threads need the CPU, their number converted to hex finds them in the thread dump. If they're GC threads, it's memory. If it's my code, I take a profile of 60 seconds with Flight Recorder or async-profiler and look at the widest place in the flame graph. At the same time: what was changed last, and if it was a deployment, roll back and analyse on the recording."
  - q: What does a CPU profile not show?
    level: advanced
    a: "Waiting. If a request takes 2 seconds and 1.9 of them are waiting for the database or a lock, there's hardly anything in the CPU profile. For that I need a wall-clock profile, the lock and socket events in Flight Recorder, or traces. So first decide whether it's computing or waiting, the CPU load tells me."
---
"Doctor, I don't feel well." A bad doctor prescribes something at once. A good one asks: *What exactly? Since when? Constantly, or only sometimes? What have you changed?* And only then sends you for an X-ray, or doesn't.

With a sick service it's the same.

:::order
prompt: "In which order do you ask?"
items:
  - "What exactly is slow or broken, in numbers?"
  - "Since when?"
  - "What changed at that time? (deployment, settings, traffic, data)"
  - "All or only some? (one copy, one customer, one path)"
  - "Computing, waiting or memory?"
  - "Now the tool that fits"
why: "Question 3 solves more than half of all cases. If it was the deployment 20 minutes ago: roll back first, then examine in peace."
:::

## Three illnesses

:::diagram
title: The first fork
nodes:
  s: client 0,2 Slow
  c: server 4.8,0 CPU high | computing
  w: clock 4.8,2 CPU low | waiting
  m: panel 4.8,4 Memory full | constantly cleaning
  t1: tool 10.4,0 CPU profile
  t2: tool 10.4,2 Thread dumps, traces
  t3: tool 10.4,4 GC log, heap dump
links: ["s -> c", "s -> w", "s -> m", "c -> t1", "w -> t2", "m -> t3"]
hot: [w]
caption: "With web services, it's mostly the middle one."
:::

:::sort
prompt: Which illness?
buckets: [Computing, Waiting, Memory]
items:
  - {text: "CPU 8%, requests take 5 s", into: Waiting, why: "For the database, a lock or a foreign service."}
  - {text: "CPU 100%, thread `http-12` RUNNABLE in `Pattern.matcher`", into: Computing, why: "A regular expression that explodes."}
  - {text: "CPU 100%, the busiest threads are called `GC Thread#0` …", into: Memory, why: "Looks like computing, is housekeeping. Look at the base line."}
  - {text: "All 200 threads WAITING in `HikariPool.getConnection`", into: Waiting, why: "The connection pool is empty. Who's holding the connections for so long?"}
:::

## The tools, all on board

:::cards
title: jcmd, the Swiss army knife
items:
  - {front: "`jcmd`", back: "Lists all running JVMs."}
  - {front: "`jcmd <pid> Thread.print`", back: "What is every thread doing right now?"}
  - {front: "`jcmd <pid> GC.class_histogram`", back: "Which class has how many objects? Quick, without a dump."}
  - {front: "`jcmd <pid> GC.heap_dump f.hprof`", back: "The whole memory in a file. Stops the JVM briefly, contains customer data."}
  - {front: "`jcmd <pid> JFR.start duration=60s filename=r.jfr`", back: "One minute of recording with Flight Recorder."}
:::

**Flight Recorder** is the black box of the JVM: methods, locks, files, network, GC, exceptions. Overhead normally about 1%, so it can run along **all the time**: `-XX:StartFlightRecording=maxage=1h,maxsize=200m`. When something happens you've got the last hour, rather than waiting for it to occur again. Open the file with JDK Mission Control.

## Reading a flame graph

:::slides
title: Width is time
frames:
  - title: "Bottom to top: who calls whom"
    text: "At the bottom `handle`, above it what `handle` calls. The **width** says how often the profiler came across the method. The order from left to right means nothing."
    viz:
      - {type: grid, title: "one character = 10% of the CPU time", cells: [["", "", "", R, R, R, R, R, "", ""], [P, P, P, J, J, J, J, J, J, ""], [h, h, h, h, h, h, h, h, h, h]]}
  - title: "Look for the wide plateau"
    text: "`J` (JSON) is 6 wide, above it `R` (regular expression) 5. So half the time goes on one regex when reading JSON."
    viz:
      - {type: grid, title: "one character = 10% of the CPU time", cells: [["", "", "", R, R, R, R, R, "", ""], [P, P, P, J, J, J, J, J, J, ""], [h, h, h, h, h, h, h, h, h, h]], tones: {"0,3": bad, "0,4": bad, "0,5": bad, "0,6": bad, "0,7": bad}}
  - title: "How much is there to gain?"
    text: "If `P` (price, 30%) becomes twice as fast: 15% gained. If `R` disappears: 50%. Start with the widest."
    viz:
      - {type: grid, title: "one character = 10% of the CPU time", cells: [["", "", "", R, R, R, R, R, "", ""], [P, P, P, J, J, J, J, J, J, ""], [h, h, h, h, h, h, h, h, h, h]], tones: {"0,3": bad, "0,4": bad, "0,5": bad, "0,6": bad, "0,7": bad, "1,0": amber, "1,1": amber, "1,2": amber}}
:::

:::quiz
questions:
  - q: "A request takes 2 s. The CPU profile shows: 50 ms in your code, and nothing else. What does it mean?"
    options: ["The profiler's broken", "Everything's fine", "The JIT", "1.95 s are waiting. A CPU profile doesn't see that. Take a wall-clock profile or a trace"]
    answer: 4
    why: "The most common misinterpretation. `asprof -e wall` or the socket and lock events in Flight Recorder show it."
  - q: "You have one single thread dump: 30 threads are in `OrderService.save`. Is that the culprit?"
    options: ["Yes", "No", "Perhaps chance. Take three at intervals of 5 s: whoever's in the same place in all three is stuck", "Restart"]
    answer: 3
    why: "One photo doesn't show whether a car is moving or parked. Three do."
:::

:::compare
title: Three cases, briefly
tabs:
  - label: Everything hangs, CPU 0%
    text: |
      Thread dump: 200 × WAITING at the connection pool. One holds a connection and waits for a foreign service without a time limit. → Time limit, and no foreign call while holding a connection.
  - label: Dies every night at 3
    text: |
      `OOMKilled` in Kubernetes, no Java error. So not the heap but the whole: the container's limit was exceeded. → Next lesson.
  - label: Slow only for one customer
    text: |
      Trace: 4,000 queries for one page. They've got 4,000 addresses, everybody else has three. → N+1, see the lesson on JPA.
:::

:::note
kind: tip
title: Leave a way in beforehand
text: "In a slim container there's often no `jcmd`, no shell, and no writable disk. At 3 at night that's a nasty surprise. Try out *today* how you'd get a thread dump and a recording from production, and write it down for the others."
:::

## Prove it

"It feels faster" isn't a result. Write it down before the change: 99th percentile 2.1 s, CPU 80%, 400 requests per second. The same load after it. If the number hasn't moved: **take the change out again**. Otherwise after a year there are twenty measures in the code nobody dares to touch.

:::video
youtube_id: bUnhIa2xuiE
title: "Java Flight Recorder Tutorial: Low-Overhead Profiling and Diagnostics"
channel: CyberJAR
minutes: 13
why: "Take a recording and evaluate it in Mission Control."
:::

:::think
prompt: |
  Tuesday, 14:10: response times climb from 100 ms to 4 s. CPU at 20%, memory normal, no deployment today. In the thread dump: 180 of 200 threads wait for a database connection. The database's at 15% load. What do you think, and what do you look at next?
answer: |
  180 are waiting for a connection, but the database has nothing to do. So the connections are **held without being used**. The question isn't "why's the database slow?" but: what are the threads doing that have one?

  Look at the few that are **not** waiting for the pool. With a pool of 20 there are 20. Suppose 19 of them are in `SocketInputStream.read`, below that `TaxClient.fetchRate`. There we have it: within a transaction, a foreign tax service is called, and it's been slow since 14:10. Not our deployment, but perhaps theirs.

  Check: trace or metric for this service. 100 ms → 3.8 s. Fits.

  **At once:** switch off the tax service (circuit breaker, last known rate), or set a time limit of 300 ms. The connections get free, all's well.

  **Properly:** move the call out of the transaction. First fetch the rate, then open the transaction, write, close.

  **For the next time:** an alarm on "threads waiting for a connection > 5 for a minute". That would've told you at 14:11 where to look.

  Pay attention to the way: symptom (slow) → not CPU → waiting → for what → who's holding it → why. Five questions, four minutes, not a single line of code guessed.
:::
