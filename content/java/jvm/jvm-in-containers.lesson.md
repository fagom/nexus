---
title: The sofa in a flat of a thousand square feet
level: advanced
minutes: 11
summary: "The flat has 1,000 square feet, the sofa too. Where do you put the kitchen? In a container, the heap isn't everything the JVM needs. Plus: CPUs that aren't there, and how to close without throwing out guests."
outcomes:
  - Divide up a container's memory
  - Distinguish OOMKilled from OutOfMemoryError
  - Set CPU limits sensibly
  - Shut down cleanly
key_points:
  - The limit covers heap, metaspace, stacks, buffers, code and GC.
  - Without a setting, the heap only gets a quarter.
  - 70 to 75% for the heap is a good start.
  - OOMKilled comes from the system, without a Java error.
  - With SIGTERM, accept nothing new, finish, then go.
references:
  - {kind: docs, title: "The java command", url: "https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html", source: Oracle, minutes: 15, why: "Search for MaxRAMPercentage, ActiveProcessorCount and NativeMemoryTracking."}
  - {kind: docs, title: "Container Images", url: "https://docs.spring.io/spring-boot/reference/packaging/container-images/index.html", source: Spring, minutes: 12, why: "Layers, build packs, and the AOT cache for faster starts."}
  - {kind: article, title: "Implementing health checks", url: "https://aws.amazon.com/builders-library/implementing-health-checks/", source: AWS, minutes: 20, why: "Why a liveness check that asks the database can bring down everything."}
interview:
  - q: The pod is OOMKilled, but the heap was never full. Why?
    level: advanced
    a: "The kernel counts all the process's memory, not just the heap. Metaspace, thread stacks, direct buffers, the code cache and GC structures come on top, quickly 300 to 500 MB. If Xmx is close to the limit, it gets exceeded without a Java exception. I set the heap to about 70 to 75 percent of the limit, and with Native Memory Tracking look at who needs the rest."
  - q: What's the difference between liveness and readiness?
    level: intermediate
    a: "Liveness asks whether the process should be restarted, readiness whether it should get traffic. So the database doesn't belong in liveness: if it's gone for a minute, otherwise all copies would be restarted, and that doesn't help. For readiness too I'm careful with shared dependencies, otherwise all drop out at the same time."
---
You rent a flat with exactly 1,000 square feet, and buy a sofa of 1,000 square feet. It fits! Only: kitchen, bed, bathroom, corridor?

People do just that when they give a container 1 GB and set the heap to 1 GB.

:::bars
title: "What a typical service needs at a limit of 1,024 MB"
unit: MB
caption: "An example. Measure yours with -XX:NativeMemoryTracking=summary and jcmd <pid> VM.native_memory."
items:
  - {label: "Heap", value: 700}
  - {label: "Metaspace (classes)", value: 110}
  - {label: "Thread stacks", value: 50}
  - {label: "Machine code (JIT)", value: 50}
  - {label: "Network buffers", value: 40}
  - {label: "GC and JVM", value: 40}
:::

Adds up to 990. With `-Xmx1024m` it'd be over 1,300.

## Who throws whom out?

:::compare
title: Two kinds of "memory full"
tabs:
  - label: OutOfMemoryError
    text: |
      **From Java.** The heap's full. There's an exception, a stack trace and, if switched on, a dump.

      → Leak, or heap too small.
  - label: OOMKilled (exit code 137)
    text: |
      **From the operating system.** The container has exceeded its limit. The process is killed at once. No log, no dump, nothing.

      → Heap too large in relation to the limit, or something **outside** the heap is growing.
:::

:::quiz
questions:
  - q: "Exit code 137, no Java error in the log. You raise `-Xmx`. What happens?"
    options: ["Solved", "Nothing", "It gets slower", "It's killed even sooner: there's now even less room for the rest"]
    answer: 4
    why: "The reflex \"memory full, so more heap\" is exactly wrong here. Raise the **limit**, or lower the heap."
  - q: "You set nothing at all, limit 2 GB. How large does the heap get at most?"
    options: ["About 512 MB: a quarter by default", "2 GB", "1 GB", "Unlimited"]
    answer: 1
    why: "So you're paying for 2 GB and using half a gigabyte. The other common mistake."
:::

So: `-XX:MaxRAMPercentage=75`. Then the heap grows with the limit, without somebody having to change two numbers. With small containers (512 MB) rather 50 to 60%, since the rest takes up a more or less fixed amount.

## Fractions of a CPU

A limit of `cpu: 500m` doesn't mean "half a CPU, constantly". It means: in every 100 ms, you may calculate for 50. If they're used up after 20 ms because four threads worked at the same time, then **everything stands still** until the next 100 ms begin.

:::slides
title: Throttled
frames:
  - title: "One thread, limit 500m"
    text: "50 ms work, 50 ms break. Predictable."
    viz:
      - {type: array, title: "100 ms, each box 10 ms", values: [x, x, x, x, x, "–", "–", "–", "–", "–"], tones: {0: active, 1: active, 2: active, 3: active, 4: active, 5: dim, 6: dim, 7: dim, 8: dim, 9: dim}}
  - title: "Five threads at the same time (GC!)"
    text: "The 50 ms are used up after 10. Then 90 ms standstill. A GC pause of 10 ms becomes 100."
    viz:
      - {type: array, title: "100 ms, each box 10 ms", values: ["5x", "–", "–", "–", "–", "–", "–", "–", "–", "–"], tones: {0: bad, 1: dim, 2: dim, 3: dim, 4: dim, 5: dim, 6: dim, 7: dim, 8: dim, 9: dim}}
:::

In addition the JVM derives from the number of CPUs how many threads GC, JIT and pools get. At `500m` it sees **one** CPU, and takes the Serial collector.

What works well: for Java services at least 1, better 2 CPUs as a **request**, and the limit clearly higher or none at all. And watch the metric for throttling (`container_cpu_cfs_throttled_periods_total`).

## Closing without throwing anybody out

With every deployment, Kubernetes sends `SIGTERM` to the old copy, waits 30 seconds, and then kills it.

:::order
prompt: "A clean farewell"
items:
  - "SIGTERM comes"
  - "Report \"not ready\", so that no new ones come"
  - "Wait a few seconds until the load balancer knows"
  - "Finish running requests"
  - "Close connections, give back messages"
  - "End, before the 30 seconds are up"
why: "Without step 3, requests still arrive for a moment at a shop that's already closed: a handful of errors with every deployment. A short pause in the `preStop` hook is enough."
:::

In Spring Boot, finishing (`server.shutdown=graceful`) has been the default since version 3.4. The time limit for it is in `spring.lifecycle.timeout-per-shutdown-phase`.

:::note
kind: warning
title: Does the signal even arrive?
text: "`CMD java -jar app.jar` in the Dockerfile starts a shell, and it doesn't pass on SIGTERM. Then Java learns nothing of it, and gets killed after 30 seconds. Right: `CMD [\"java\", \"-jar\", \"app.jar\"]`, or `exec java …` in the start script."
:::

:::sort
prompt: "Which check?"
buckets: [Liveness, Readiness, Neither]
items:
  - {text: "Is the process reacting at all?", into: Liveness, why: "If not: restart."}
  - {text: "Is the cache warmed up?", into: Readiness, why: "It's alive, but should get no guests yet."}
  - {text: "Is the database reachable?", into: Neither, why: "In liveness: all copies restart, for nothing. In readiness: all drop out at once. Better an alarm, and good error messages."}
  - {text: "SIGTERM received", into: Readiness, why: "\"Please send no more.\""}
:::

:::cards
title: A good image
items:
  - {front: "JRE instead of JDK", back: "Smaller. But consider how you get at `jcmd` in an emergency."}
  - {front: "Layers", back: "Libraries (large, rarely changing) separate from your code (small, constantly). Then a deployment transfers 2 MB instead of 90."}
  - {front: "Not as root", back: "`USER 1000`. Costs one line."}
  - {front: "Base image up to date", back: "Most of the security warnings are about the operating system in it, not about your code."}
:::

:::video
youtube_id: f74bJBgPqZY
title: "Java vs. Kubernetes: Why Your Memory Limits Are Wrong"
channel: TheCodeAlchemist
minutes: 21
why: "Goes through the memory areas using a container that gets killed."
:::

:::think
prompt: |
  A service: limit 1 GB, `-Xmx900m`, 400 threads, killed about once a day. The heap after collections is at 350 MB, stable. How do you set it up, and why isn't "a limit of 2 GB" your first answer?
answer: |
  First understand it. The heap **needs** 350 MB, but may take 900. And the JVM takes what it may: why clean when there's still room? So over the day it grows towards 900. In addition 400 threads (with a stack of up to 1 MB each, really used perhaps 50 to 100 KB: 20 to 40 MB, under load more), metaspace 110, code 50, buffers. 900 + 250 > 1,024. **Killed.**

  It isn't a leak. It's simply added up wrongly.

  My setting: limit 1 GB, `MaxRAMPercentage=65` → heap 665 MB. That's nearly twice what's alive, a bit tight, but enough. For the rest that leaves 359 MB.

  Then measure: how much time goes on GC? Under 3%: fine. More: raise the **limit** to 1.5 GB, and the heap goes along by itself to 975.

  Why not straight to 2 GB? Because `-Xmx900m` would then leave 1.1 GB for the rest, it'd work, and nobody would know why. With 30 copies, those are 30 GB paid for and not understood. And if it *is* a leak outside the heap, 2 GB only push it from one day to four.

  Also: do you need 400 threads? With virtual threads, or after a look at how many are really working at the same time (Little's law), it's probably 50.
:::
