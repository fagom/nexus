---
title: Bus, sports car or hatchback?
level: advanced
minutes: 10
summary: "Which car's the best? For whom? With garbage collectors there are the same three wishes: transport a lot, brake briefly, need little space. You get two of them. Which collector for what, and how to set it without superstition."
outcomes:
  - Choose between Serial, Parallel, G1 and ZGC
  - Read a GC log
  - Set the heap size sensibly
  - Tune in small, checked steps
key_points:
  - Throughput, pause, memory. You can't have all three.
  - G1 is the default and mostly right.
  - ZGC for short pauses, at the cost of some memory and CPU.
  - In small containers Java silently takes Serial.
  - The heap size does more than all the other switches together.
references:
  - {kind: docs, title: "HotSpot GC Tuning Guide", url: "https://docs.oracle.com/en/java/javase/21/gctuning/", source: Oracle, minutes: 40, why: "Including its own chapter on how to choose, two pages long."}
  - {kind: docs, title: "JEP 439: Generational ZGC", url: "https://openjdk.org/jeps/439", source: OpenJDK, minutes: 20, why: "How ZGC works, and what the generations brought it."}
  - {kind: article, title: "Bending pause times to your will with Generational ZGC", url: "https://inside.java/2024/03/06/generational-zgc-netflix", source: "Netflix, inside.java", minutes: 10, why: "Real numbers from a large changeover, with the surprises."}
interview:
  - q: G1 or ZGC?
    level: advanced
    a: "G1 as long as nothing speaks against it, it's the default and balanced. ZGC if pauses count, so if the 99.9th percentile is important or the heap's very large, its pauses are under a millisecond regardless of heap size. In return it needs reserve memory and somewhat more CPU, because it works alongside the application. Before switching, I check whether the pauses really are the cause of the slow requests."
  - q: What do you look at first when somebody says GC is the problem?
    level: intermediate
    a: "At the numbers: what share of the time is GC, how long's the longest pause, how high's the heap after a collection. If the base line's close to the maximum, the heap's too small or there's a leak, no collector helps with that. If the pauses are short and rare, it isn't GC. Then I look for the actual cause."
---
Buying a car. The bus transports the most, but brakes slowly. The sports car's nimble, thirsty and small. The hatchback parks anywhere, and doesn't carry much. Nobody asks "which is the best?". You ask: **where to?**

For garbage collectors there are three wishes:

- **Throughput:** as much of the time as possible for your work.
- **Short pauses:** no request should wait for housekeeping.
- **Little memory.**

Whoever wants all three at once is disappointed.

## Four cars

:::compare
title: The four
tabs:
  - label: Serial
    text: |
      **The hatchback.** One thread cleans, everything else stands still. For small programs up to some 100 MB and one CPU.

      `-XX:+UseSerialGC`
  - label: Parallel
    text: |
      **The bus.** All cores clean at the same time, everything stands still. The best throughput, pauses up to seconds. For nightly calculations.

      `-XX:+UseParallelGC`
  - label: G1
    text: |
      **The estate car.** Divides the heap into many small regions, and cleans first where the most rubbish is. Tries to keep to a target (200 ms by default). **The default** from 2 CPUs and about 2 GB.
  - label: ZGC
    text: |
      **The sports car.** Works alongside your program. Pauses under 1 ms, whether 8 GB or 8 TB. Needs a reserve in memory and somewhat more CPU.

      `-XX:+UseZGC` (with Java 21, additionally `-XX:+ZGenerational`, from 23 on that's the default)
:::

:::note
kind: warning
title: The silent hatchback
text: "If the JVM sees fewer than 2 CPUs or less than about 1,800 MB, it takes **Serial** by itself. In many small containers that's the case without anybody knowing it. `java -XX:+PrintFlagsFinal -version | grep Use.*GC` shows what you're really driving. Set it explicitly."
:::

:::sort
prompt: Which one fits?
buckets: [G1, ZGC, Parallel, Serial]
items:
  - {text: "An ordinary web service, 4 GB", into: G1, why: "Start here. Mostly also: stay here."}
  - {text: "Trading platform, 32 GB, 99.9% under 20 ms", into: ZGC, why: "Pauses are the point."}
  - {text: "Nightly report over 200 million rows", into: Parallel, why: "Nobody's waiting for a single answer. Being finished sooner counts."}
  - {text: "A command-line tool with 64 MB", into: Serial, why: "Least overhead."}
:::

## Read before you turn anything

Always switch on: `-Xlog:gc*:file=gc.log:time,uptime:filecount=5,filesize=20m`. It costs practically nothing. One line of it:

```text
[2026-01-05T14:02:11][812.4s] GC(214) Pause Young (Normal) (G1 Evacuation Pause) 1840M->410M(3072M) 11.2ms
```

:::slides
title: What it says
frames:
  - title: "1840M->410M"
    text: "Before 1,840 MB, afterwards 410. **410 is what counts:** that's how much is really alive."
    viz:
      - {type: map, title: "GC(214)", entries: [[before, "1840M"], [after, "410M"], [heap, "3072M"], [pause, "11.2ms"]], tones: {after: found}}
  - title: "11.2ms"
    text: "Everything stood still for that long. Compare it with your target for a request."
    viz:
      - {type: map, title: "GC(214)", entries: [[before, "1840M"], [after, "410M"], [heap, "3072M"], [pause, "11.2ms"]], tones: {pause: active}}
  - title: "Alarm signals"
    text: "`Pause Full`: G1 couldn't keep up. `To-space exhausted`: no room to copy to. And \"after\" close to the heap size: too small, or a leak."
    viz:
      - {type: map, title: "GC(971)", entries: [[before, "3050M"], [after, "2980M"], [heap, "3072M"], [pause, "2400ms"]], tones: {after: bad, pause: bad}}
:::

:::quiz
questions:
  - q: "Heap after collection: 2,980 of 3,072 MB, one Full GC after the other. Would ZGC help?"
    options: ["Yes, shorter pauses", "Yes, with more threads", "No. There's hardly any rubbish to clear away: heap too small or a leak", "Parallel would help"]
    answer: 3
    why: "Housekeeping can only clear empty rooms. If all are occupied, a faster trolley won't help."
  - q: "GC pauses: 15 ms, four times a minute. The slowest requests take 3 s. What's the cause?"
    options: ["GC", "Not GC: 15 ms don't explain 3 s. Look at the database, locks, foreign services", "The heap", "G1"]
    answer: 2
    why: "The most common wrong suspect in the Java world. Do the sum first."
:::

## Setting it, without superstition

On the internet there are lists with 25 switches. Most of them are from Java 6, and were right for one program on one machine.

:::order
prompt: "Tuning in an orderly fashion"
items:
  - "Write down the target: \"99% under 200 ms, GC pauses under 50 ms\""
  - "Measure for a day, with the GC log"
  - "Is it even GC?"
  - "Heap size: about three to four times what lives after a collection"
  - "Look for the greatest producer of rubbish in the code"
  - "One change, measure again under the same load"
  - "Only then: a different collector"
why: "Step 4 solves most cases. 410 MB alive → around 1.5 GB of heap. With 512 MB it'd be cleaning constantly."
:::

:::bars
title: "Same program, 400 MB alive: share of the time spent on GC"
unit: "%"
caption: "An example with a typical course. More heap means collecting less often, and each young collection costs about the same."
items:
  - {label: "512 MB heap", value: 32}
  - {label: "1 GB", value: 9}
  - {label: "1.5 GB", value: 4}
  - {label: "4 GB", value: 1.5}
:::

With G1 there's one more important dial: `-XX:MaxGCPauseMillis`. It's a **wish**. Set it to 10 and G1 makes the young area tiny, cleans constantly, and the throughput drops. With ZGC there's almost nothing to turn, apart from the heap size: that's its charm.

Useful to know: since Java 25, compact object headers are available (`-XX:+UseCompactObjectHeaders`). Every object gets 4 bytes smaller or so, which noticeably saves memory with many small ones. Newer Java versions often bring more than any switch.

:::video
youtube_id: qmVtSGUrQ04
title: "All 7 Java Garbage Collectors Explained | Serial, Parallel, G1, ZGC, Shenandoah & More"
channel: CyberJAR
minutes: 7
why: "All of them one after the other in seven minutes, including the ones left out here."
:::

:::think
prompt: |
  Service A: 8 GB heap, G1, pauses of 150 ms every 20 seconds, 1,000 requests per second. What share of the requests does a pause hit? Does the average show it? Would you switch to ZGC?
answer: |
  In 20 seconds, 20,000 requests come. Hit are those that arrive **during** the 150 ms (150 of them), and those that were already running (at 50 ms each, about 50 more). So some 200 of 20,000 = **1%**.

  They're delayed by up to 150 ms. In the average: 1% × ~75 ms = less than 1 ms. **Invisible.** At the 99th percentile you just see it, at the 99.9th, very clearly.

  Would I switch? It depends on what these requests are:

  - An internal admin page: no. Nobody notices.
  - A service that's asked 20 times per page view: 0.99²⁰, so one page in five would be hit. Then yes, try it.

  And before switching, check:

  - **Memory:** ZGC needs a reserve, because during the clean-up the program carries on creating. If the heap's already 80% full after a collection, it gets out of breath and makes threads wait (*allocation stall*). Then more heap first.
  - **CPU:** it works alongside. If the machine is at 90%, ZGC makes things worse.
  - Try it on **one** copy of the service, side by side with the others, same traffic, one day. Compare: 99.9%, CPU, memory.

  That's the whole art of tuning: a clear target, one change, a fair comparison.
:::
