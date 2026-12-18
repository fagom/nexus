## 1
### Goals: decide what matters

Imagine choosing a **vehicle for the family**. A bus carries the most people for the least fuel but starts and stops slowly; a sports car is quick off the line but cramped and thirsty; a small hatchback is cheap to run and park. Nobody says one is best: it depends on the journey. Garbage collectors are the same: each trades **pause time**, **throughput** and **memory footprint**, and you cannot maximise all three.

The caption: *"Pause time, throughput or footprint: you cannot maximise all three."* The picture shows one box: `goal (latency or throughput)`.

### The three goals

| Goal | Question | Measured by |
|---|---|---|
| **Latency (pause time)** | How long does the application freeze during GC? | Max and p99 pause (ms) |
| **Throughput** | What share of CPU time does the application get versus GC? | `100% − GC time share` (e.g. 98% = 2% spent in GC) |
| **Footprint** | How much memory (heap and native overhead) does it need? | MB used per MB of live data; remembered-set overhead |

The trade-off in intuition:

- To **pause less**, the collector must work **concurrently** with the application, which costs extra CPU (throughput) and extra bookkeeping memory (footprint), because the application changes data while the collector is tracing it
- To get **peak throughput**, do the work in one big parallel stop-the-world burst, with the simplest algorithm: but pauses grow with heap size
- To use **least memory**, use a single-threaded, compact collector: slow on big heaps

### Which goal for which service?

| Workload | Priority | Why |
|---|---|---|
| **Interactive API** with p99 targets (checkout, search) | Latency | A 500 ms pause is a visible failed request and a timeout cascade |
| **Trading, ad bidding, real-time** | Latency, extreme | Pauses of 10 ms can lose money |
| **Nightly batch, ETL, report generation** | Throughput | No one waits on a pause; finish the job sooner |
| **CLI tools, small jobs, functions** | Footprint and start-up | Short-lived, tiny heap |
| **Containers on small instances** | Footprint | Memory costs money; a few hundred MB |
| **Large in-memory data (caches, Elasticsearch, Cassandra)** | Latency at big heap sizes | Heaps of 16–256 GB make old pause times dangerous |

State the goal as a **number** before you tune: "p99 request latency under 100 ms, with GC pauses under 20 ms at the 99.9th percentile, using at most 4 GB of heap". "Make GC faster" isn't a goal.

### Stop-the-world versus concurrent

A **stop-the-world (STW) pause** freezes all application threads at a safepoint while the collector works. Pauses are simple to reason about, and they affect **every in-flight request at once**: all requests current during the pause are delayed by its full length. A 200 ms pause means p99 latency of ≥ 200 ms for the requests caught in it, and for a microservice call chain, the delay propagates upstream.

Techniques to shorten pauses:

| Technique | Idea |
|---|---|
| **Generational collection** | Collect only the small young generation most of the time |
| **Parallel GC threads** | Use many cores during the pause |
| **Concurrent marking** | Trace live objects while the application runs |
| **Incremental collection** | Collect the heap in small regions, a few at a time (G1) |
| **Concurrent compaction (barriers)** | Move objects while the application runs, using read/load barriers to fix references on the fly (ZGC, Shenandoah) |

### The cost of concurrency: barriers

While the collector copies or traces concurrently, the application mutates references. To stay correct, the JIT inserts small bits of code, **barriers**, around reads or writes of references:

- **Write barriers** (G1): record changed references (so the concurrent marker can keep up)
- **Load / read barriers** (ZGC, Shenandoah): check a pointer's colour or forwarding state on every reference load, so the application never sees a stale address

Barriers cost typically **a few percent of throughput**. That is the price of single-digit-millisecond pauses.

### Metrics to define "good"

1. **Pause time distribution**, not the average: p50, p99, max
2. **GC overhead:** percent of wall time in STW pauses (+ CPU spent by concurrent threads)
3. **Allocation rate** and **promotion rate**
4. **Live set size** after GC (the sizing baseline)
5. **Frequency** of pauses (many 5 ms pauses can hurt more than one 30 ms)
6. **Headroom:** how close to the heap limit the collector operates (a collector near 100% occupancy works harder and risks Full GC)

### Reading the diagram

One box: `goal (latency or throughput)`. **Everything downstream follows from the label in this box: change it from latency to throughput and the right collector, heap size and settings change with it.** Say which goal you would choose for a nightly settlement batch and which for a checkout API.

### What an interviewer will push on

*"Why can't a GC have low pauses, high throughput and low memory all at once?"* "Concurrent collection reduces pauses but needs extra CPU, barriers on reference access and bookkeeping memory; maximum throughput uses a simple parallel stop-the-world approach whose pauses grow with the heap; the smallest footprint uses a single-threaded compact collector that is slow on large heaps. Each collector picks a different point on that triangle."

*"How do you decide which collector to use?"* "I first write down the service's objective as numbers, such as p99 latency, throughput or memory budget, and choose the collector designed for it, then verify with GC logs and load tests."

> **New words**
> - **Pause time:** how long application threads are frozen for GC.
> - **Throughput (GC):** the fraction of time not spent collecting.
> - **Footprint:** memory consumed by the heap and collector structures.
> - **Concurrent collector:** one working alongside the application.
> - **Barrier:** code run on reference reads or writes to keep concurrent GC correct.
> - **Safepoint:** a point where threads can be paused.
> - **p99:** the 99th-percentile value.
> - **SLO:** a measurable service-level objective.

### Check yourself

**1. What price do low-pause collectors pay?**
Extra CPU, memory overhead and barriers that reduce raw throughput by a few percent.

**2. Which goal matters most for an overnight batch job?**
Throughput.

## 2
### Collectors: pick one

The caption: *"Serial for tiny, Parallel for batch, G1 by default, ZGC for short pauses."* The picture adds `collector (G1 or ZGC)` and `measure (pauses)`: `goal → collector → measure`.

### The collectors

| Collector | Flag | Design | Typical pauses | Best for |
|---|---|---|---|---|
| **Serial** | `-XX:+UseSerialGC` | Single thread, STW, generational, compacting | Tens to hundreds of ms on small heaps | Tiny heaps (< ~100–200 MB), 1 CPU, small containers, CLI tools |
| **Parallel** | `-XX:+UseParallelGC` | Multi-thread STW young and old | 100 ms to seconds on big heaps | **Throughput**: batch, analytics; no latency target |
| **G1** (Garbage First) | `-XX:+UseG1GC` (**default since Java 9**) | Heap split into ~2,048 equal regions; mostly concurrent marking; incremental STW evacuation | 10–200 ms, tunable target | General purpose, heaps of a few to ~64 GB |
| **ZGC** | `-XX:+UseZGC` (`-XX:+ZGenerational` in 21; generational is default in 23+) | Concurrent, region-based, coloured pointers, load barriers | **< 1 ms** (sub-millisecond) regardless of heap size, even terabytes | Strict latency, big heaps |
| **Shenandoah** | `-XX:+UseShenandoahGC` (OpenJDK builds) | Concurrent compaction with Brooks pointers / load barriers | Low ms, size-independent | Similar goals to ZGC |
| **Epsilon** | `-XX:+UseEpsilonGC` | **No-op**: allocates, never collects | n/a | Tests, short-lived jobs, benchmarking allocation |

The JVM's **default** collector depends on the machine: with ≥ 2 CPUs and ≥ 1792 MB it picks G1, else Serial ("server-class machine" detection). In a small container (1 CPU, 1 GB) you silently get Serial unless you specify.

### G1: the default

G1 divides the heap into equal **regions** (1–32 MB each) assigned dynamically as Eden, Survivor or Old (and **Humongous** for objects larger than half a region):

```
[E][E][S][O][O][E][H][H][O][E][S][O] ...   each cell = one region
```

How it works:

1. **Young collections:** STW; copy live objects from Eden/Survivor regions to new regions (evacuation)
2. **Concurrent marking:** when old occupancy passes the **IHOP** (initiating heap occupancy, default 45%, adaptive), mark live data in the whole heap concurrently
3. **Mixed collections:** young regions *plus* the old regions with the **most garbage** (hence "Garbage First"), in small steps so each pause stays near the target
4. **Pause target:** `-XX:MaxGCPauseMillis=200` (default 200 ms): G1 sizes the work per pause to meet it on a best-effort basis

Strengths: balanced, auto-adapting, good for most services; works with heaps from 1 GB to ~100 GB. Weaknesses: pauses scale with live data and remembered sets; very large heaps and big live sets can still produce 100–500 ms pauses; humongous allocations are awkward; a fallback Full GC (single-threaded in older versions, parallel since Java 10) is painful.

### ZGC (and Shenandoah): short pauses at any size

ZGC keeps **almost all work concurrent**: marking, relocation and reference updating happen while the application runs. STW pauses cover only root scanning and are independent of heap and live-set size, typically **100–500 µs**, measured on multi-terabyte heaps.

Trade-offs:

- ~5–15% lower peak throughput than Parallel/G1 on some workloads (load barriers and concurrent CPU use); **generational ZGC** (Java 21+) greatly improves this by collecting young objects separately, adding better throughput and lower memory
- **Needs headroom:** concurrent collection runs while the application allocates, so give it spare heap (e.g. live set ≤ 50–60% of the heap); if allocation outpaces collection it **stalls** allocating threads ("allocation stall") and pauses extend
- Uses more native memory (multi-mapped views), and slightly more CPU

When ZGC is worth it: p99/p99.9 SLOs under 10–50 ms with heaps above ~8–16 GB, services with large caches, and workloads where G1 pauses spiked into hundreds of ms.

### Choosing quickly

```
Is this a tiny heap (< 200 MB) or 1 CPU?   → Serial
Is latency irrelevant, only job time?       → Parallel
Do you need max pauses well under ~50 ms,
   or have a heap of many GB with strict SLO? → ZGC (generational) or Shenandoah
Otherwise (most services)                    → G1 (the default). Start there.
```

Do not switch collector on a hunch: **G1 is good enough for a majority of services**, and measuring beats opinion.

### Practical settings that matter more than collector choice

| Setting | Notes |
|---|---|
| `-Xms` = `-Xmx` | Fix the heap size so it doesn't resize during load and pages are committed predictably (`-XX:+AlwaysPreTouch` for latency-critical) |
| `-XX:MaxRAMPercentage=75` | In containers, size the heap as a percentage of the limit (the container lesson) |
| `-XX:MaxGCPauseMillis` | G1's target; too low (e.g. 20 ms) makes G1 do many tiny collections and lose throughput |
| `-XX:ParallelGCThreads`, `-XX:ConcGCThreads` | Defaults follow CPU count; relevant when CPU-limited in containers |
| `-XX:+UseStringDeduplication` | G1/ZGC option that deduplicates identical strings in the background |
| `-XX:+UseTransparentHugePages` / `-XX:+UseLargePages` | Reduce TLB misses on large heaps |
| `-XX:+DisableExplicitGC` | Prevent libraries calling `System.gc()` (but beware NIO direct-buffer cleanup relying on it) |

### Reading the diagram

Three boxes: `goal (latency or throughput)`, `collector (G1 or ZGC)` and `measure (pauses)`. **The chain runs goal → choice → evidence: the measurement box is how you find out whether the collector in the middle met the goal on the left.** Say which collector you start with by default, and which you move to if p99 pauses are too long on a 32 GB heap.

### What an interviewer will push on

*"G1 versus ZGC?"* "G1 is the balanced default: regions, concurrent marking, incremental evacuation with a pause target, pauses of tens to a couple of hundred milliseconds. ZGC does nearly everything concurrently, with sub-millisecond pauses independent of heap size, in exchange for read barriers, more CPU and the need for headroom. I use ZGC when strict tail latency or very large heaps demand it."

*"When would you use the Parallel collector?"* "For throughput-oriented batch jobs where pauses don't matter: it uses all cores for stop-the-world collection, has the least overhead per unit of work, and finishes the job fastest."

> **New words**
> - **G1 (Garbage First):** the default region-based collector.
> - **Region:** a fixed-size chunk of heap in G1/ZGC.
> - **Humongous object:** one larger than half a G1 region.
> - **Mixed collection:** young plus selected old regions.
> - **ZGC / Shenandoah:** concurrent low-pause collectors.
> - **Allocation stall:** application threads delayed because GC can't keep up.
> - **IHOP:** the occupancy that triggers concurrent marking in G1.
> - **Epsilon GC:** a collector that never reclaims memory.

### Check yourself

**1. Which collector is the default on a typical multi-core server JVM?**
G1.

**2. Why does ZGC need spare heap headroom?**
It collects concurrently while the application allocates, so too little headroom causes allocation stalls.

## 3
### Tune: evidence first

The caption: *"Read the GC log before changing anything."* The picture's last box: `heap (right size)`.

### The tuning discipline

Most "GC tuning" folklore (long flag lists copied from a blog) makes things worse. A reliable process:

1. **Define the goal** as numbers (p99 pause, throughput, footprint)
2. **Measure the baseline** under realistic load
3. **Read the GC log** and find what is actually wrong
4. **Change one thing**, ideally the *heap size* or the *code's allocation*, not twenty flags
5. **Measure again** and compare; keep the change only if the numbers moved
6. **Write down** why each non-default flag is there

### Turn on GC logging (always, in production)

```
java -Xlog:gc*,safepoint:file=/var/log/app/gc.log:time,uptime,level,tags:filecount=5,filesize=20M ...
```

Cheap (<1% overhead), invaluable when something goes wrong at 3 a.m. Reading G1 lines:

```
[41.512s][info][gc] GC(87) Pause Young (Normal) (G1 Evacuation Pause) 3411M->312M(4096M) 14.7ms
[42.003s][info][gc] GC(88) Concurrent Mark Cycle
[43.114s][info][gc] GC(89) Pause Young (Mixed) (G1 Evacuation Pause) 3590M->1980M(4096M) 38.2ms
[55.870s][info][gc] GC(97) Pause Full (G1 Compaction Pause) 3990M->3720M(4096M) 2840.6ms     ← the red flag
```

What to look at:

| Observation | Meaning | First response |
|---|---|---|
| Young pauses 10–30 ms, steady | Healthy | Leave it |
| Young pauses growing with time | Survivor or promotion build-up | Look at live set; larger young gen; allocation reduction |
| **"Pause Full"** in steady state | The collector couldn't keep up, or fragmentation | Increase heap, lower IHOP, find the leak or the humongous allocations |
| "To-space exhausted" / "Evacuation Failure" | Not enough free regions to copy into | More heap or lower IHOP |
| Many "Humongous" allocations | Objects > half a region | Larger region size (`-XX:G1HeapRegionSize`), or avoid giant arrays |
| Heap after GC rising over time | Memory leak | Heap dump |
| Pauses fine, but latency spikes | GC isn't the cause | Check safepoint logs, thread pools, dependencies, CPU throttling |
| GC CPU share > 10% | Too small a heap or too high an allocation rate | Bigger heap, reduce garbage |
| Long `Pause Remark`/`Cleanup` | Many weak refs, huge remembered sets | Investigate class loading, references |

Tools to chew the logs: **GCeasy**, **GCViewer**, JDK Mission Control (JFR), and your metrics (Prometheus `jvm_gc_pause_seconds`, `jvm_memory_used_bytes`).

### Heap sizing: the highest-impact knob

Rule: **the heap should be 3–4× the live set** (the amount in use after a full collection), so the collector has room to work.

```
live set after GC = 1.2 GB
heap = 4 GB  (~3.3 ×)  → concurrent collectors have headroom, young gen is big enough for short-lived data to die
heap = 1.5 GB (1.25 ×) → constant collections, high GC share, Full GC risk
```

Too small a heap: frequent GCs, high CPU in GC, premature promotion, Full GCs. Too big: longer worst-case pauses for some collectors, higher cost, less memory for the OS page cache and native needs, and in containers a risk of OOMKill (the next lesson). Set `-Xms = -Xmx` for stability.

Young generation sizing in G1 is automatic (5–60% of heap, adaptive); avoid fixing `-Xmn` or `-XX:NewSize` unless you've measured, since that disables adaptation toward the pause target.

### Reduce the cause: allocation and retention

Often the best "tuning" is code:

- **Cut allocation rate:** avoid creating giant intermediate collections, avoid `String` concatenation in hot loops (use `StringBuilder`), avoid boxing in tight numeric code, reuse large buffers, stream instead of loading entire results
- **Shorten object lifetimes:** don't hold request data while waiting on slow calls; don't cache what's cheap to recompute
- **Bound caches:** size- and time-limited (Caffeine)
- **Right-size data structures:** `ArrayList` with expected capacity, avoid `HashMap<Long, Long>` of millions (use primitive maps)
- **Avoid humongous arrays:** chunk large byte arrays
- **Fix leaks:** the only real fix for a rising live set

A 30% cut in allocation rate usually gives a 30% reduction in young-GC frequency, with no flag changes.

### Tuning G1 specifically

| Symptom | Adjustment |
|---|---|
| Pauses above target | Reduce `-XX:MaxGCPauseMillis` modestly (e.g. 200→100); give more heap |
| Throughput low, many pauses | Raise the pause target, enlarge the heap |
| Full GCs from "to-space exhausted" | Lower `-XX:InitiatingHeapOccupancyPercent` (start concurrent marking earlier), add heap, `-XX:G1ReservePercent` up |
| Humongous allocations | `-XX:G1HeapRegionSize=16m` or restructure |
| Evacuation pauses spend time in "Object Copy" | Fewer survivors; check your retention |

### When to switch collectors

Only when logs show the *design* of G1 is the limit: for example G1 pauses of 300 ms at a 24 GB heap against a 30 ms SLO even after right-sizing. Then trial **generational ZGC** (or Shenandoah) in a staging load test, compare p99.9 latency, CPU and memory, and roll out as a canary. Remember ZGC needs more headroom and may use a bit more CPU.

### The "it's not the GC" check

Before blaming GC for latency spikes, verify:

1. **GC pause timeline overlaps the spike?** If not, look elsewhere
2. **Safepoint pauses from other causes** (`-Xlog:safepoint`): biased locking revocation (old JVMs), deoptimisation storms, large thread counts
3. **CPU throttling in containers:** a CPU limit (cgroup quota) pausing *all* threads, including GC threads, looks like a pause
4. **Swap or memory pressure** on the host
5. **Dependency slowness, lock contention, thread-pool exhaustion**
6. **Noisy neighbours / VM steal time**

### The whole answer, in one minute

> "Collector choice follows the objective: Serial for tiny heaps, Parallel for throughput-only batch work, G1, the default, as the balanced general-purpose choice with region-based incremental collection and a pause target, and ZGC or Shenandoah when strict tail latency or very large heaps demand concurrent, sub-millisecond pauses at the cost of barriers, CPU and headroom. I tune with evidence: enable GC logging, define the SLO as numbers, read the log for Full GCs, evacuation failures, humongous allocations and a rising live set, size the heap to about 3 to 4 times the live set with equal min and max, and often get more from reducing allocation, bounding caches and fixing leaks than from flags. I change one thing at a time, re-measure, and rule out non-GC causes such as container CPU throttling before blaming the collector."

### Reading the diagram

Four boxes: `goal (latency or throughput)`, `collector (G1 or ZGC)`, `measure (pauses)` and `heap (right size)`. **The last box is the cheapest, most effective knob: before swapping collectors, check that the heap has enough room around the live set.** Say how you compute a sensible heap size from the "after GC" figure in the log.

### What an interviewer will push on

*"How do you tune GC?"* "Set a numeric goal, enable GC logging, measure under realistic load, and look for the specific problem: Full GCs, evacuation failures, humongous allocations, a growing live set or high GC share. Then adjust one thing, usually heap size or allocation behaviour rather than many flags, re-measure, and document why."

*"What heap size would you choose?"* "Around three to four times the live set measured after a full collection, with min equal to max, within the container's memory limit leaving room for non-heap memory; then validate with the GC log."

> **New words**
> - **Unified logging (`-Xlog`):** the JVM's logging framework since Java 9.
> - **Live set:** memory still in use after a collection.
> - **Evacuation failure:** no room to copy survivors.
> - **Initiating heap occupancy:** the trigger for concurrent marking.
> - **GCeasy / GCViewer:** GC log analysis tools.
> - **Safepoint log:** records pauses unrelated to GC.
> - **CPU throttling:** cgroup limits pausing a container's threads.
> - **Canary:** a limited rollout to compare behaviour.

### Check yourself

**1. What is the first thing to look for in a GC log of a slow service?**
Full GC pauses, GC time share, and whether pauses coincide with the latency spikes.

**2. Why avoid copying a long list of JVM flags from a blog?**
They were tuned for another workload, can disable adaptive sizing, and often make things worse without measurement.
