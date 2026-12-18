## 1
### Symptom: what changed

Imagine a **doctor** when you say "I feel unwell". A good one doesn't prescribe on the spot or order every test in the hospital. They ask: *what exactly is wrong, since when, and what changed?* Did you eat something new, travel, start a medicine? Only then do they pick the right test. A slow or failing service deserves the same discipline: define the symptom precisely, look for what changed, and let that decide which evidence to collect.

The caption: *"Deploy, traffic, data or a dependency."* The picture shows one box: `symptom (slow)`.

### Pin the symptom down

"The service is slow" is not a symptom. Make it measurable:

| Vague | Precise |
|---|---|
| Slow | p99 latency of `POST /orders` rose from 180 ms to 2.4 s at 14:05 |
| Crashing | Pods restart every ~40 minutes with exit code 137 (OOMKilled) |
| Stuck | 0 requests completed for 3 minutes; CPU at 2%; threads all `WAITING` |
| High CPU | One of four instances at 95% CPU since the 13:30 deploy; others at 30% |
| Leaking | Heap after GC climbs 40 MB per hour |
| Errors | 5xx rate 0.1% → 6% only for tenant X |

Questions that sharpen it:

1. **Since when?** (An exact time lets you line it up with events)
2. **Which requests, users, endpoints, instances?** (All, or a subset?)
3. **How bad?** (Latency percentile, error rate, throughput)
4. **Is it constant, periodic or growing?** (Periodic every 10 minutes hints at a scheduled job or GC; growing hints at a leak)
5. **Is it new?** (Or an old issue that just got noticed?)

### What changed? The four suspects

Production systems rarely break by themselves. Something changed, and it's in one of four places:

| Suspect | Examples | How to check |
|---|---|---|
| **Deploy / config** | New code, library or JDK upgrade, changed JVM flags, feature flag flip, config or secret change, infrastructure change (instance type, node pool) | Deployment history, feature-flag audit log, `git log`, config diffs |
| **Traffic** | Volume spike, a new client, a retry storm, a bot, a marketing campaign, a different request mix | Request rate by endpoint/client, load balancer metrics |
| **Data** | A table crossed a size threshold and a query plan flipped, a hot key, one tenant with 100× the data, a poisoned message, a cache that went cold | Query stats, slow query log, per-tenant metrics |
| **Dependencies** | Database, cache, downstream API, DNS, network, cloud region incident, expired certificate | Dependency dashboards, status pages, traces |

Pro habit: **write a timeline** of events (deploys, config changes, traffic shifts, alerts) against the symptom's start. "Latency rose at 14:05; deploy of v2.31 finished at 14:03" is a very strong lead (and **rollback** is the first remedy to consider: stop the bleeding, investigate later). "No deploys for three days, but a partner started sending 10× traffic at 14:00" points elsewhere.

### The USE and RED methods

Two simple checklists to find *which resource* is the problem:

**USE** (for each resource: CPU, memory, disk, network, thread pools, connection pools, file descriptors): **U**tilisation (how busy), **S**aturation (queue length, waiting), **E**rrors.

**RED** (for each service): **R**ate (requests/s), **E**rrors (failed/s), **D**uration (latency distribution).

Walk the stack top to bottom:

```
User-visible: RED on the endpoint
  → the service: CPU? memory/GC? thread pool? connection pool? 
    → dependencies: DB latency/CPU, cache hit rate, downstream RED
      → infrastructure: node CPU steal, network, disk I/O, throttling
```

### Look at the cheap evidence first

Before dumping heaps, check what you already have:

1. **Dashboards:** latency, error rate, CPU, memory, GC time, thread count, pool queues, connection pool waits, dependency latencies
2. **Logs:** error spikes, new exception types, timeouts, "pool exhausted", "Full GC"
3. **Traces:** where does a slow request spend its time (service A 30 ms, DB 1,900 ms)? A distributed trace often answers the question in one look
4. **Recent deploys and alerts**
5. **Compare instances:** one bad instance among healthy ones suggests a host-level or data problem; all bad suggests code, config or a shared dependency

### Classify by the shape of the resources

| What you see | Likely story |
|---|---|
| CPU **high**, threads runnable, latency up | CPU-bound: hot code, an infinite loop, regex backtracking, GC churn, a JIT deopt storm; take a **CPU profile** |
| CPU **low**, latency up, threads `WAITING`/`BLOCKED` | Waiting: a slow dependency, a lock, an exhausted pool; take **thread dumps** |
| CPU low, request queue growing, all pool threads busy | Thread/connection pool exhaustion behind a slow dependency |
| GC time high, heap near full after GC | Memory pressure or leak; take a **heap dump** / GC log |
| Latency spikes in a regular rhythm | Scheduled job, GC cycle, cache expiry (stampede), cron on the DB |
| Only after warm-up period | JIT / cold caches / connection pool ramp-up |
| Everything slow at once with high system load | Noisy neighbour, CPU throttling in the container, disk or network saturation |
| Gradual climb over hours/days | Leak: memory, threads, file descriptors, connections |
| Sudden cliff at one moment | A threshold: heap full, pool full, disk full, certificate expiry, a limit reached |

### Form a hypothesis, not a hunch

State it so it can be proven wrong: *"p99 rose because the new endpoint opens a DB connection per item, saturating the 30-connection pool"* → predicts: pool wait time metric up, threads blocked in `getConnection`, DB active connections at 30. Each prediction is a check; if none holds, discard it and form another.

### Reading the diagram

One box: `symptom (slow)`. **The entire investigation starts from a symptom stated in numbers; the next boxes are the evidence you ask for because of it, never the other way round.** Say what you would check first if latency rose exactly two minutes after a deployment finished.

### What an interviewer will push on

*"A service got slow in production. What do you do first?"* "Define the symptom in numbers, since when, which endpoints and instances, then ask what changed in deploys, config, traffic, data or dependencies, lining events up on a timeline. If a recent deploy fits I roll back to stop the impact, then use dashboards and traces to find which resource is saturated before taking dumps."

*"What are USE and RED?"* "USE checks Utilisation, Saturation and Errors for each resource; RED checks Rate, Errors and Duration for each service. Together they guide where to look."

> **New words**
> - **Symptom:** the observable problem, ideally quantified.
> - **Timeline:** events ordered in time alongside the symptom.
> - **USE method:** utilisation, saturation, errors per resource.
> - **RED method:** rate, errors, duration per service.
> - **Saturation:** work queued because a resource is full.
> - **Distributed trace:** a request's path and timing across services.
> - **Rollback:** reverting to the previous version.
> - **Hypothesis:** a testable explanation.

### Check yourself

**1. Name the four places a change usually hides.**
Deploy/config, traffic, data, and dependencies.

**2. CPU is at 3% yet requests are slow. What does that suggest?**
The service is waiting, on a dependency, lock or exhausted pool, not computing.

## 2
### Evidence: ask the JVM

The caption: *"`jcmd`, thread dumps, heap dumps and JFR."* The picture adds `metrics (which resource)` and `dump or profile (evidence)`: `symptom → metrics → evidence`.

### The toolbox, from cheapest to heaviest

| Tool | Answers | Cost / impact |
|---|---|---|
| **Metrics** (Micrometer, Prometheus, JMX) | What resource, how bad, since when | Negligible |
| **Logs, GC logs** | Which errors, which GC events | Negligible |
| **`jcmd <pid> ...`** | Many things: flags, threads, heap summary, GC info | Light |
| **Thread dump** (`jcmd <pid> Thread.print`, `jstack`) | What every thread is doing *now*: blocked, waiting, spinning | Very light (a short safepoint) |
| **JFR** (Java Flight Recorder) | CPU hot spots, allocations, locks, GC, I/O, over minutes | Low (~1–2%): safe in production |
| **Async-profiler** | CPU, wall-clock, allocation and lock flame graphs | Low |
| **Class histogram** (`jcmd <pid> GC.class_histogram`) | Which classes use the heap | Moderate (forces a GC with `-all` omitted: live only) |
| **Heap dump** (`jcmd <pid> GC.heap_dump`) | Every object and who holds it | **Heavy**: pauses the JVM for seconds, writes a file as large as the heap |
| **Debugger / tracing agents** | Exact values at a point | Not for production |

Start with `jcmd` (it replaces most old tools: `jps`, `jstack`, `jmap`, `jinfo`):

```
jcmd                                   # list running JVMs and their pids
jcmd <pid> VM.flags                    # the effective JVM flags
jcmd <pid> VM.uptime
jcmd <pid> Thread.print                # thread dump
jcmd <pid> GC.heap_info                # heap summary
jcmd <pid> GC.class_histogram | head -20
jcmd <pid> VM.native_memory summary    # native memory (needs -XX:NativeMemoryTracking=summary)
jcmd <pid> JFR.start duration=60s filename=/tmp/app.jfr settings=profile
```

### Thread dumps: for "slow but idle" and "stuck"

```
jcmd <pid> Thread.print > dump1.txt; sleep 5; jcmd <pid> Thread.print > dump2.txt; sleep 5; jcmd <pid> Thread.print > dump3.txt
```

Take **three dumps** a few seconds apart: a thread in the same place in all three is stuck or the bottleneck; threads in different places are just busy. What to look for in each dump:

```
"http-nio-8080-exec-17" #62 prio=5 tid=... nid=... waiting for monitor entry
   java.lang.Thread.State: BLOCKED (on object monitor)
        at shop.cache.PriceCache.get(PriceCache.java:48)
        - waiting to lock <0x000000076b8f1230> (a shop.cache.PriceCache)
        - locked by "http-nio-8080-exec-3"
```

| Pattern | Meaning |
|---|---|
| Dozens of threads `BLOCKED` on **one** lock | Lock contention; look at the thread that holds it |
| Many threads `WAITING` in `HikariPool.getConnection` | Connection pool exhausted: the database is slow, or connections leak |
| Many threads in `SocketInputStream.read` / `HttpClient.send` | Waiting on a slow downstream call |
| Threads `RUNNABLE` in the same method repeatedly | A CPU hot spot (or an infinite loop) |
| "Found one Java-level deadlock" | Deadlock; the dump names the cycle |
| Worker pool threads all idle but requests queue upstream | Dispatcher/other bottleneck |
| Thousands of threads | Thread leak or a thread-per-request storm |

Group threads by their top stack frames to see the dominant activity. Tools: fastThread.io, IDE analysers, or a quick `grep -A3 "RUNNABLE" | sort | uniq -c`.

For **virtual threads**: `jcmd <pid> Thread.dump_to_file -format=json out.json`.

### CPU profiling with JFR and flame graphs

When CPU is high, a profile shows *which methods* consume it, sampled across all threads:

```
jcmd <pid> JFR.start name=cpu duration=60s settings=profile filename=/tmp/cpu.jfr
# or at start-up: -XX:StartFlightRecording=duration=120s,filename=/tmp/startup.jfr
jfr print --events jdk.ExecutionSample /tmp/cpu.jfr | head
# open in JDK Mission Control, or convert to a flame graph
```

A **flame graph** stacks call chains; width means share of samples. A wide plateau at the top is the hot method:

```
|---------------- handleRequest 100% -------------------|
|--- parseJson 15% ---|------ priceItems 70% ------------|--- render 10% --|
                      |-- regex.matcher 55% --|-- db 10% |
```

Here a single regex consumes 55% of the CPU. Typical findings: regex catastrophic backtracking, JSON serialisation of huge objects, `String.format` in hot paths, N+1 queries' mapping overhead, logging at DEBUG, boxing, accidental O(n²) in a loop, or just GC (visible in the GC threads' share).

**Wall-clock profiling** (async-profiler `-e wall`) shows where threads *spend time including waiting*, which is the right view when CPU is low but latency is high; CPU profiles hide blocked time.

### Allocation profiling

If GC is busy, find the **allocation hot spots**: JFR's `jdk.ObjectAllocationSample`, async-profiler `-e alloc`. A frequent discovery: a tiny method allocating 400 MB/s (a temporary list per call, a `String.format`, a stream pipeline in a tight loop, a per-request `ObjectMapper`).

### Heap dumps: for memory leaks

```
jcmd <pid> GC.heap_dump /dumps/heap.hprof              # on demand (heavy)
-XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=/dumps    # automatically at OOM (set this in production!)
```

Open in **Eclipse MAT**, **VisualVM** or IntelliJ and use:

1. **Dominator tree:** which objects keep the most memory alive (retained size)
2. **Histogram:** counts and sizes by class (50 million `char[]`/`byte[]`? millions of `HashMap$Node`?)
3. **Path to GC roots:** *why* an object is still reachable: the chain `static Registry.SESSIONS → HashMap → ... → Session` is the leak
4. **Leak suspects report:** an automated first guess

A heap dump contains **everything**: tokens, personal data, passwords in memory. Protect it like a database backup: restricted access, encrypted storage, deletion after use, and note regulatory (DPDP/GDPR) implications. Dumping a 16 GB heap pauses the JVM for tens of seconds and needs equal disk: remove the instance from the load balancer first, or dump from a replica showing the same symptom.

Cheaper first look: the **class histogram** twice, 10 minutes apart: classes whose instance counts keep growing point at the leak.

### Native and off-heap memory

If the heap is stable but process memory (RSS) grows and the container is OOMKilled: it's **native** memory: direct buffers, thread stacks, Metaspace, JNI libraries, malloc fragmentation (glibc arenas: `MALLOC_ARENA_MAX=2`; or use jemalloc). Enable **Native Memory Tracking** (`-XX:NativeMemoryTracking=summary`, then `jcmd <pid> VM.native_memory summary`) and compare snapshots with `summary.diff`.

### Tracing and logs

- **Distributed tracing** (OpenTelemetry) shows time per hop: the fastest way to find *which service* in a chain is slow
- **Slow query log / `pg_stat_statements`** shows which SQL is expensive
- **Structured logs with a correlation id** reconstruct one failing request
- **Metrics with percentiles and exemplars** link a slow bucket to a trace

### Safe practice in production

1. Prefer **low-overhead, read-only** tools first (metrics, thread dumps, JFR)
2. **Don't attach a debugger** or enable heavy tracing on live traffic
3. Take evidence from **one affected instance**, removed from rotation if the tool is heavy
4. **Capture before you restart**: a restart clears the evidence (take thread dumps, a JFR, a heap dump first, then restart to restore service)
5. Time-box and **log what you did** (commands, times) for the incident record
6. Have tools **ready in the image** (a JDK, not just a JRE; `jcmd` available; or an ephemeral debug container sharing the PID namespace)

### Reading the diagram

Three boxes: `symptom (slow)`, `metrics (which resource)` and `dump or profile (evidence)`. **The middle box decides the third: CPU high calls for a CPU profile, CPU low with a long queue calls for thread dumps, and memory climbing calls for a heap dump.** Say which tool you would reach for when CPU is at 5% but latency is 3 seconds.

### What an interviewer will push on

*"CPU is low but requests are slow: how do you diagnose it?"* "The threads are waiting, so I take three thread dumps a few seconds apart and group by stack: many threads blocked on one lock, waiting for a connection pool, or reading from a slow downstream socket show the bottleneck. A wall-clock profile or a distributed trace confirms it."

*"How do you find a memory leak?"* "Confirm the heap after GC trends upward, compare class histograms over time, then take a heap dump and open it in MAT: the dominator tree and path-to-GC-roots show which object graph, say a static map, retains the memory. I set `HeapDumpOnOutOfMemoryError` in production and treat dumps as sensitive data."

> **New words**
> - **`jcmd`:** the command-line tool for diagnosing a running JVM.
> - **Thread dump:** a snapshot of all threads' states and stacks.
> - **JFR (Java Flight Recorder):** low-overhead built-in profiler.
> - **Flame graph:** a visualisation of sampled call stacks.
> - **Heap dump:** a file of every object on the heap.
> - **Dominator tree:** objects ranked by memory they keep alive.
> - **Native Memory Tracking:** JVM accounting for non-heap memory.
> - **Wall-clock profiling:** sampling time including waiting.

### Check yourself

**1. Why take three thread dumps instead of one?**
Threads that appear in the same place across all three are stuck or the bottleneck; a single dump can't tell busy from stuck.

**2. What does "path to GC roots" tell you in a heap dump?**
Why an object is still reachable, revealing the reference chain that causes the leak.

## 3
### Verify: measure again

The step that separates engineers from guessers. The caption: *"A fix is a hypothesis until the numbers move."* The picture's last box: `fix (and verify)`.

### A fix you haven't measured is a guess

A common pattern: someone sees a plausible cause (a slow-looking query), ships a change, and declares victory because the next hour was quiet. Maybe traffic dropped; maybe the issue is periodic; maybe the change did nothing. **Verification** compares the symptom's numbers before and after, under comparable conditions.

The loop:

```
observe → hypothesise → predict → test/change → measure → (confirm | discard)
```

A good hypothesis predicts a measurable effect: *"Adding an index on `orders(customer_id)` will cut the query from 1.8 s to under 20 ms, and p99 of `/orders` from 2.4 s to under 300 ms."* After the change, check **both** numbers. If the query is fast but p99 is unchanged, the query wasn't the (only) cause.

### Before and after: do it properly

| Practice | Why |
|---|---|
| **Record the baseline** before changing anything (the dashboards, a profile, key numbers) | You can't prove improvement without it |
| **Change one variable at a time** | Otherwise you can't tell which change helped (or hurt) |
| **Compare like with like:** same time of day, similar traffic, same instance type | Daily and weekly cycles distort comparisons |
| **Use percentiles and distributions,** not averages | A mean can hide a terrible tail (average 100 ms, p99 4 s) |
| **Reproduce under load** in staging with a load-testing tool (k6, Gatling, JMeter, wrk2) | Test the fix without risking production |
| **Warm up** first | Cold JIT and caches mislead (the JIT lesson) |
| **Repeat** (3+ runs) and look at the spread | A single run is noise |
| **Check side effects:** error rate, memory, CPU, downstream load | A fix that moves the bottleneck or breaks something else isn't a fix |
| **Roll out gradually** (canary: 5% → 25% → 100%) with automatic rollback on regression | Real traffic is the final test |

**Coordinated omission**: many load generators wait for a slow response before sending the next request, hiding the queueing that real users would experience and under-reporting latency. Use tools that send at a fixed rate (wrk2, k6 with constant-arrival-rate, Gatling open model).

### Benchmarks in code: JMH

For micro-level questions ("is approach A faster than B?"), a hand-written timing loop lies: dead-code elimination, JIT warm-up, constant folding, GC noise. **JMH** handles this:

```java
@State(Scope.Thread)
@BenchmarkMode(Mode.AverageTime) @OutputTimeUnit(TimeUnit.NANOSECONDS)
@Warmup(iterations = 5, time = 1) @Measurement(iterations = 10, time = 1) @Fork(2)
public class JoinBenchmark {
    List<String> words = IntStream.range(0, 100).mapToObj(Integer::toString).toList();

    @Benchmark public String stringBuilder(Blackhole bh) { var sb = new StringBuilder(); for (var w : words) sb.append(w).append(','); return sb.toString(); }
    @Benchmark public String streamJoin() { return String.join(",", words); }
}
```

Use micro-benchmarks to choose between implementations in a **proven hot spot**, never to guess where the hot spot is (a profiler does that), and remember that real behaviour (cache effects, contention, GC) may differ from the isolated benchmark.

### Common fix categories and how to verify each

| Root cause | Typical fix | Verify with |
|---|---|---|
| Slow SQL / missing index | Index, rewrite query, batch | Query time in `EXPLAIN ANALYZE`, DB CPU, endpoint p99 |
| N+1 queries | Fetch join / batch fetch / one query | Query count per request (should drop from N+1 to 1–2) |
| Connection pool exhaustion | Fix leaks, shorten transactions, size pool, add timeouts | Pool wait time, active connections, thread dumps free of `getConnection` waits |
| Lock contention | Smaller critical sections, atomics, striping | Blocked-thread count, throughput scaling with threads |
| GC pressure | Reduce allocation, right-size heap, change collector | GC time share, pause p99, allocation rate |
| Memory leak | Remove the reference, bound the cache | Live set after GC is flat over a day |
| Slow dependency | Timeout, cache, circuit breaker, bulkhead, fallback | Latency with the dependency degraded (chaos test) |
| Hot CPU code | Algorithmic change, cache, remove regex backtracking | Flame graph share of that method, CPU %, throughput |
| Cold start | Warm-up, AppCDS, readiness gating | First-minute latency curve |
| Retry storm | Backoff with jitter, retry budgets, load shedding | Request rate vs. error rate during an induced failure |

### After the fire: make it stay fixed

1. **Add a regression guard:** an alert on the symptom's metric, a load test or a JMH benchmark in CI with a threshold, an ArchUnit/lint rule against the dangerous pattern
2. **Add the missing observability:** the metric or log line you wished you had during the incident (pool wait time, per-dependency latency, GC pause histogram)
3. **Write a blameless post-mortem:** timeline, impact, root cause, what detected it, what slowed the diagnosis, action items with owners and dates
4. **Fix the class of problem,** not only the instance: if one missing timeout caused it, audit every outbound call
5. **Document the runbook:** "if p99 rises and pool waits are high, take these three dumps; here's what to look for"
6. **Practice:** game days and chaos experiments (kill a dependency, add latency) to test your fixes and your tools before the real incident

### Don't optimise without a target

Performance work has diminishing returns. Decide *how good is good enough* (an SLO: p99 < 300 ms, 99.9% availability), measure against it, and stop when met. Premature optimisation (Knuth: "the root of all evil", in the context of the 97% of code that isn't the critical 3%) wastes time and complicates code. The profile tells you the 3%.

### The whole answer, in one minute

> "I start by stating the symptom in numbers, what's slow, for whom, since when, and ask what changed across deploys, traffic, data and dependencies, rolling back first if a deploy fits. Then I use dashboards and traces, with USE and RED, to find which resource is saturated, and collect the matching evidence with low-overhead tools: thread dumps, three apart, when CPU is low and threads are waiting; a JFR or async-profiler flame graph when CPU is high; GC logs and class histograms then a heap dump analysed in MAT for leaks; native memory tracking when the container is OOMKilled but the heap is fine. I capture evidence before restarting, and treat heap dumps as sensitive. A fix is only a hypothesis until the numbers move, so I record a baseline, change one thing, compare percentiles under comparable load with warm-up, roll out as a canary, and then add alerts, regression tests and a post-mortem so it stays fixed."

### Reading the diagram

Four boxes: `symptom (slow)`, `metrics (which resource)`, `dump or profile (evidence)` and `fix (and verify)`. **The last box carries an "and verify": the loop only closes when the first box's number, the p99 that started it all, has actually improved.** Say which two numbers you would compare after adding an index to prove it helped.

### What an interviewer will push on

*"How do you know a performance fix worked?"* "I record a baseline of the specific metrics, change one variable, then compare percentiles under comparable load with warm-up, ideally in a canary, and check side effects like error rate and downstream load. If the targeted metric doesn't move, the hypothesis was wrong."

*"Why not just use a hand-written loop to benchmark?"* "The JIT can eliminate dead code, hasn't warmed up, and GC adds noise, so naive timing misleads. JMH handles warm-up, forking, blackholes and statistics, and I use it only on code a profiler has shown to be hot."

> **New words**
> - **Baseline:** measurements before a change.
> - **Canary:** gradual rollout to a small share of traffic.
> - **Coordinated omission:** load tools under-reporting latency by waiting on slow replies.
> - **JMH:** the Java Microbenchmark Harness.
> - **Regression guard:** a test or alert preventing recurrence.
> - **Post-mortem:** a blameless written review of an incident.
> - **Runbook:** documented steps for handling a known problem.
> - **Chaos experiment:** deliberately injecting failure to test resilience.

### Check yourself

**1. Why use percentiles rather than averages to verify a latency fix?**
Averages hide the slow tail that users actually feel.

**2. What should you do before restarting a misbehaving instance?**
Capture evidence (thread dumps, JFR, perhaps a heap dump) so the cause isn't lost.
