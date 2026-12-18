## 1
### Budget: everything counts

Imagine renting a **small flat with a strict 1,000 sq ft limit** and then buying a sofa that takes up the entire 1,000. Where do you stand? The kitchen, the bed, the walls, the lift lobby: all count towards the limit. A container's memory limit works like that: you may set the Java **heap** to nearly the whole limit, but the JVM needs memory for *much more than the heap*, and the kernel counts all of it.

The caption: *"Heap is only part of the process."* The picture shows one box: `limit (1 GB)`.

### What a container limit really is

A container (Docker, Kubernetes pod) is a normal Linux process wrapped by **cgroups**, kernel features that cap its resources:

| Limit | Kubernetes field | Kernel behaviour when exceeded |
|---|---|---|
| **Memory** | `resources.limits.memory: 1Gi` | The kernel's **OOM killer** terminates the process instantly: exit code **137** (128 + SIGKILL 9), reason `OOMKilled`. No stack trace, no `OutOfMemoryError`, no chance to log |
| **CPU** | `limits.cpu: "2"` | The process is **throttled**: its threads are paused for part of each 100 ms period once the quota is spent |
| **Requests** | `requests.memory/cpu` | Scheduling guarantees (where the pod is placed), not hard caps |

The crucial difference: a Java `OutOfMemoryError` is a polite exception inside the JVM; an `OOMKilled` is the kernel pulling the plug, usually because the *whole process footprint*, not just the heap, exceeded the cgroup limit.

### Where the memory goes

```
Container limit: 1024 MB
 ├─ Java heap (-Xmx)                     e.g. 512–768 MB
 ├─ Metaspace (class metadata)           50–200 MB (more with Spring, Hibernate, proxies)
 ├─ Code cache (JIT output)              up to 240 MB reserved; typically 30–100 MB used
 ├─ Thread stacks                        N threads × ~1 MB (committed as used, often 100–250 KB each)
 ├─ GC data structures                   remembered sets, mark bitmaps: ~5–20% of heap for G1
 ├─ Direct / off-heap buffers            Netty, NIO, compression, memory-mapped files
 ├─ Native libraries and malloc arenas   JNI, TLS, glibc fragmentation
 └─ OS page cache charged to the cgroup  file I/O buffers (reclaimable, but counted)
```

A typical Spring Boot service with a 512 MB heap measures **700–850 MB RSS** (resident set size). Setting `-Xmx1g` in a 1 GB container is therefore a near-certain OOMKill: the heap alone fills the limit before anything else is counted.

### Sizing the heap as a percentage

Older JVMs saw the host's total RAM (a 64 GB machine) and picked a heap accordingly, ignoring the cgroup, a recipe for OOMKill. **Since JDK 10 (and backported to 8u191) the JVM is container-aware:** it reads the cgroup limit. Use percentages so the heap tracks the limit:

```
-XX:MaxRAMPercentage=70            # heap max = 70% of the container's memory limit (default is only 25%!)
-XX:InitialRAMPercentage=70        # start at the same size (like -Xms = -Xmx)
-XX:MinRAMPercentage=...           # applies to tiny (<~200 MB) heaps; rarely needed
```

| Container limit | `MaxRAMPercentage` | Heap | Left for non-heap |
|---|---|---|---|
| 512 MB | 50–60% | 256–300 MB | ~200 MB |
| 1 GB | 60–70% | 600–700 MB | 300–400 MB |
| 2 GB | 70% | 1.4 GB | 600 MB |
| 4–8 GB | 75% | 3–6 GB | 1–2 GB |
| 16 GB+ | 75–80% | 12–13 GB | 3+ GB |

The default `MaxRAMPercentage` is **25%**: a 4 GB container uses only a 1 GB heap by default, wasting memory you paid for. Set it deliberately. Prefer percentages to fixed `-Xmx` so the same image works in different pod sizes.

### Measuring the real footprint

```
jcmd <pid> VM.native_memory summary          # with -XX:NativeMemoryTracking=summary (adds ~5% overhead)
kubectl top pod <name>                       # what the kubelet sees (working set)
cat /sys/fs/cgroup/memory.max                # the limit (cgroup v2)
cat /sys/fs/cgroup/memory.current            # current usage
```

Track **container working set** versus the limit in your metrics, not only the JVM's heap gauge. A service whose heap is stable at 50% but whose working set creeps to 100% has a native-memory problem (direct buffers, thread count, malloc arenas), diagnosed with Native Memory Tracking.

### Fixing common native-memory culprits

| Cause | Fix |
|---|---|
| Too many threads (each reserves a stack) | Fewer threads; virtual threads; `-Xss512k` where safe |
| Netty/NIO direct buffers | Cap with `-XX:MaxDirectMemorySize`, tune pooled allocator |
| Metaspace growth (class loader leaks, many proxies) | Set `-XX:MaxMetaspaceSize` as a safety net; find the leak |
| glibc malloc arenas fragmenting | `MALLOC_ARENA_MAX=2` or use jemalloc/tcmalloc |
| Large code cache | `-XX:ReservedCodeCacheSize=128m` for modest apps |
| Memory-mapped files | Count them (page cache is charged) |
| JIT compiler threads' memory spikes at start-up | Headroom; limit `-XX:CICompilerCount` if tiny |

### CPU limits and the JVM

The JVM reads the CPU quota to size its default thread pools: `Runtime.availableProcessors()` returns `ceil(quota / period)`, e.g. a `limits.cpu: 1500m` gives **2**. This matters because the JVM sets, from that number:

- GC thread counts (`ParallelGCThreads`, `ConcGCThreads`)
- JIT compiler threads
- The common `ForkJoinPool` size (parallel streams, `CompletableFuture` default pool)
- Many libraries' pool defaults (Netty event loops and similar)

With less than 2 CPUs (or under ~1.8 GB of memory), the JVM concludes it isn't a "server-class machine" and silently selects the **Serial GC** and the C1-only compiler profile. For a latency-sensitive service, give it ≥ 2 CPUs or request G1 explicitly (`-XX:+UseG1GC`).

**CPU throttling** is a hidden latency source: a pod with `limits.cpu: 1` running 8 busy threads exhausts its 100 ms quota in ~12 ms and is **frozen for the remaining 88 ms** of the period, including GC threads and request threads: p99 latency jumps by ~90 ms in a pattern. Detect it via `container_cpu_cfs_throttled_periods_total` (cAdvisor). Mitigations: raise or remove CPU limits (many platform teams set requests but no CPU limits, to avoid throttling), reduce thread counts to match, or use `-XX:ActiveProcessorCount=N` to align the JVM's view.

### Start-up and the image

- Use a **JRE/jlink-trimmed runtime** or a distroless base image (smaller, fewer CVEs); build layered jars (Spring Boot layertools) for fast, cacheable pulls
- Run as **non-root**, read-only root filesystem, a writable `/tmp` volume
- Use **AppCDS** (class data sharing archive) to cut start-up by 20–40%
- Put **`-XX:+ExitOnOutOfMemoryError`** (or `-XX:+CrashOnOutOfMemoryError`) so an OOM kills the process instead of leaving a zombie half-working JVM; the orchestrator restarts it cleanly
- Set `-XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=/dumps/` with a **persistent volume** (otherwise the dump vanishes with the pod) and enough disk, as the dump is as large as the heap
- Pass flags through **`JAVA_TOOL_OPTIONS`** (picked up by any JVM start, logged at launch)

```
ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=70 -XX:InitialRAMPercentage=70 -XX:+ExitOnOutOfMemoryError -XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=/dumps -Xlog:gc*:stdout:time,uptime"
```

Log GC to **stdout** in containers so the platform's log collection captures it with the pod.

### A sizing worked example

A service with a measured live set of 350 MB, 150 threads, Spring + Hibernate:

```
heap needed: live set × 3–4        → ~1.2 GB
metaspace + code cache             → ~250 MB
threads: 150 × ~0.3 MB             → ~50 MB
direct buffers + GC structures     → ~150 MB
JVM/native overhead + safety       → ~200 MB
total                              → ~1.85 GB   →  request/limit 2 GiB, MaxRAMPercentage=65 (heap ≈ 1.3 GB)
```

Then verify under load: working set stays below ~80% of the limit at peak.

### Reading the diagram

One box: `limit (1 GB)`. **The limit is the whole box: the heap, plus everything the next boxes list, must fit inside it, and the kernel kills the process the moment the total crosses the line.** Say what exit code a pod shows when the kernel kills it for exceeding its memory limit.

### What an interviewer will push on

*"Your pod keeps getting OOMKilled but the heap looks fine. Why?"* "The kernel counts the whole process, not just the heap: metaspace, code cache, thread stacks, direct buffers, GC structures and malloc arenas. I check the container working set against the limit, enable Native Memory Tracking to find the growing region, and set `MaxRAMPercentage` to leave headroom, around 60 to 75 percent."

*"How does the JVM behave with CPU limits?"* "It sizes thread pools and picks defaults from the quota-derived processor count; with under two CPUs it may choose Serial GC, and a hard CPU limit causes throttling that freezes all threads for part of each period, adding latency spikes. I check throttling metrics and avoid tight limits."

> **New words**
> - **cgroup:** the Linux kernel feature limiting a process's resources.
> - **OOMKilled / exit 137:** the kernel killed the process for exceeding memory.
> - **RSS / working set:** the memory a process actually occupies.
> - **`MaxRAMPercentage`:** heap size as a share of the container limit.
> - **CPU throttling:** pausing a container that used its quota.
> - **Native Memory Tracking:** JVM accounting of non-heap memory.
> - **AppCDS:** application class data sharing archive.
> - **Distroless image:** a minimal image without a shell or package manager.

### Check yourself

**1. What is the default `MaxRAMPercentage`, and why change it?**
25%; a container's heap would then use only a quarter of its memory, so set about 60–75% deliberately.

**2. Why doesn't an OOMKill produce a Java stack trace?**
The kernel kills the process with SIGKILL, so the JVM never gets to throw or log anything.

## 2
### Signals: drain on SIGTERM

Containers come and go: deploys, autoscaling, node maintenance. The caption: *"Stop accepting, finish, then exit."* The picture adds `heap (percentage)` and `non-heap (metaspace, stacks)`: `limit → heap` and `limit → non-heap`, the memory side of a well-behaved container, whose shutdown we now cover.

### What happens when a pod is stopped

Kubernetes' termination sequence:

```
1. Pod marked Terminating; removed from Service endpoints (the load balancer stops sending NEW requests... eventually)
2. preStop hook runs (if configured)
3. SIGTERM sent to PID 1 in the container            ← your chance to shut down gracefully
4. Wait up to terminationGracePeriodSeconds (default 30 s)
5. SIGKILL: immediate, uncatchable termination        ← anything still running dies mid-request
```

Two traps hide here:

1. **Is your JVM PID 1 and does it get the signal?** If the container starts via `sh -c "java -jar app.jar"`, the shell is PID 1 and may **not forward SIGTERM** to Java: the JVM never hears it, and after 30 s it's SIGKILLed. Use `exec java ...` in scripts, the exec form `ENTRYPOINT ["java", "-jar", "app.jar"]`, or a tiny init (`tini`, Docker `--init`)
2. **Endpoint removal races with SIGTERM.** The load balancer, kube-proxy and ingress take a second or several to stop routing to the pod. If the app closes its listener the instant SIGTERM arrives, requests still on the way get connection errors. A `preStop: sleep 5` (or app-level delay) lets the routing tables catch up

### The graceful shutdown sequence

On SIGTERM the JVM runs **shutdown hooks** (`Runtime.addShutdownHook`) and then exits. Frameworks wire the sequence for you:

```yaml
# Spring Boot
server.shutdown: graceful
spring.lifecycle.timeout-per-shutdown-phase: 25s
```

What a correct drain looks like:

1. **Fail readiness** at once (the probe returns 503), so the platform stops routing new traffic
2. **Wait a few seconds** for load balancers to notice
3. **Stop accepting** new connections / new work (stop consuming from queues, pause schedulers)
4. **Finish in-flight requests** and tasks, up to a deadline (e.g. 20–25 s)
5. **Flush and close**: thread pools (`shutdown` + `awaitTermination`), HTTP clients, Kafka producers (`flush`), DB connection pools, caches, metrics and log appenders
6. **Exit with code 0** before the grace period ends

```java
@PreDestroy void stop() {
    consumer.pause();                                          // stop pulling new messages
    pool.shutdown();
    if (!pool.awaitTermination(20, SECONDS)) pool.shutdownNow();
    producer.flush(); producer.close(Duration.ofSeconds(5));
}
```

The deadline arithmetic: `terminationGracePeriodSeconds` (e.g. 40) > `preStop` sleep (5) + framework drain timeout (25) + margin (10). If your longest legitimate request takes 60 seconds, 30 s isn't enough: raise the grace period, or make those jobs resumable.

### Don't lose work

| Work type | Safe stop |
|---|---|
| **HTTP request in flight** | Finish it (drain) or let the client retry (idempotent) |
| **Message consumer** | Stop polling, finish the current batch, **commit offsets / ack** only for finished messages; unacked ones are redelivered |
| **Scheduled/batch job** | Checkpoint progress; be restartable and idempotent; use locks/leases so a restarted instance can resume |
| **In-memory buffers** (batched writes, metrics) | Flush on shutdown; accept that a SIGKILL loses them, so keep them small or durable |
| **Long-running transaction** | Roll back cleanly; the client retries |

Design every instance to be **disposable**: assume it may be killed at any time (node failure sends no SIGTERM at all), so graceful shutdown is an optimisation for clean deploys, while idempotency, retries and durable state are what protect correctness.

### Exit codes and what they tell you

| Exit code | Meaning |
|---|---|
| 0 | Clean exit |
| 1 | Application error / uncaught exception in main |
| **137** | SIGKILL: OOMKilled or grace period exceeded |
| **143** | SIGTERM (128 + 15): terminated by signal; JVMs report 143 when exiting from SIGTERM without custom handling |
| 134 | SIGABRT: JVM crash (check `hs_err_pid.log`) |
| 255 / 139 | Fatal errors / segfault |

`kubectl describe pod` shows `Last State: Terminated, Reason: OOMKilled, Exit Code: 137`, and `kubectl logs --previous` shows the prior container's final output.

### Restart behaviour and crash loops

If the process exits, Kubernetes restarts it with exponential back-off (10 s, 20 s, 40 s… up to 5 min): `CrashLoopBackOff`. Common JVM reasons: bad configuration at start-up, missing secret, port conflict, `OutOfMemoryError` with `ExitOnOutOfMemoryError`, failing liveness probe because start-up is slow (next step).

### Reading the diagram

Four boxes: `limit (1 GB)`, `heap (percentage)`, `non-heap (metaspace, stacks)` and `SIGTERM (drain)`. **The first three describe how the 1 GB is divided while running; the last box is how the same container leaves: asked politely first, and only killed after the grace period.** Say what happens if the JVM isn't PID 1 and the shell doesn't forward SIGTERM.

### What an interviewer will push on

*"How do you do zero-downtime deploys with a JVM in Kubernetes?"* "On SIGTERM: fail readiness immediately, wait a few seconds for routing to drain, stop accepting new work, finish in-flight requests within a deadline, flush and close pools and clients, then exit 0, with the grace period longer than all of that. I make sure the JVM actually receives SIGTERM (exec form or an init) and that work is idempotent in case of SIGKILL."

*"What does exit code 137 mean?"* "SIGKILL: either the kernel OOM-killed the container for exceeding its memory limit, or Kubernetes killed it after the grace period expired during shutdown."

> **New words**
> - **SIGTERM / SIGKILL:** polite / forced termination signals.
> - **Grace period:** time allowed for shutdown before SIGKILL.
> - **`preStop` hook:** a command run before SIGTERM.
> - **PID 1:** the container's first process, which receives signals.
> - **Draining:** stopping new work while finishing existing work.
> - **Shutdown hook:** code the JVM runs on exit.
> - **CrashLoopBackOff:** repeated restarts with growing delays.
> - **Idempotent:** safe to repeat.

### Check yourself

**1. Why add a short `preStop` sleep?**
Routing (load balancer, endpoints) takes time to stop sending requests, so closing immediately would drop in-flight traffic.

**2. What is the right order: stop accepting work or fail readiness?**
Fail readiness first so no new traffic arrives, then stop accepting and drain.

## 3
### Probes: alive is not ready

The caption: *"Ready means able to serve now."* The picture's last box: `SIGTERM (drain)`, where the story from step 2 meets the probes that start and end it.

### Three probes, three questions

Kubernetes asks the container questions periodically, and **acts differently** on each answer:

| Probe | Question | If it fails | Typical endpoint |
|---|---|---|---|
| **Startup** | "Has the app finished starting?" | Keep waiting; kill and restart if it never succeeds within the allowed time | `/actuator/health/liveness` (with generous failureThreshold) |
| **Liveness** | "Is the process stuck beyond repair?" | **Restart the container** | `/actuator/health/liveness` |
| **Readiness** | "Can it serve traffic right now?" | **Remove from the load balancer** (no restart); put back when it passes | `/actuator/health/readiness` |

The distinction is crucial: **alive** means the process is fine and restarting wouldn't help or would be a last resort; **ready** means it can usefully take requests this second. A pod that is alive but not ready is simply left out of rotation until it recovers. Restarting a pod that is merely busy or waiting for a database makes things worse.

### What belongs in each

**Liveness (keep it tiny and local):** answers only "is this process in an unrecoverable state?": a deadlocked main loop, an internal fatal flag. It must **not** check dependencies. If liveness calls the database and the database blips, *every* pod fails liveness simultaneously and Kubernetes restarts the whole fleet: a self-inflicted outage, with a thundering herd of cold JVMs reconnecting.

**Readiness:** can this instance serve requests *now*?

- Application context is up, caches loaded, warm-up done
- Critical dependencies reachable *in a way it can't work without* (carefully: if the database is down for all pods, failing readiness everywhere means zero capacity; sometimes serving degraded responses is better; decide per service)
- Not overloaded (thread pool queue full, shutting down)
- During graceful shutdown: **fails immediately**

**Startup probe:** covers slow JVM start-up so liveness doesn't kill a pod that's still loading 20,000 classes and warming up.

```yaml
startupProbe:
  httpGet: { path: /actuator/health/liveness, port: 8080 }
  periodSeconds: 5
  failureThreshold: 30                  # up to 150 s to start
livenessProbe:
  httpGet: { path: /actuator/health/liveness, port: 8080 }
  periodSeconds: 10
  timeoutSeconds: 2
  failureThreshold: 3                   # ~30 s of failure before restart
readinessProbe:
  httpGet: { path: /actuator/health/readiness, port: 8080 }
  periodSeconds: 5
  timeoutSeconds: 2
  failureThreshold: 2
```

Spring Boot exposes `LivenessState` and `ReadinessState` (`management.endpoint.health.probes.enabled=true`) and flips readiness to `REFUSING_TRAFFIC` during graceful shutdown automatically.

### Classic probe mistakes

| Mistake | Consequence |
|---|---|
| **No startup allowance:** liveness `initialDelaySeconds: 10` for an app taking 60 s | CrashLoopBackOff: the pod is killed before it ever finishes starting |
| **Liveness checks the database** | A DB blip restarts every pod at once |
| **Liveness and readiness are the same endpoint** | Can't distinguish "busy" from "dead" |
| **Probe endpoint runs on the busy request pool** | Under load the probe times out, Kubernetes restarts a healthy-but-busy pod, reducing capacity further: a death spiral. Serve actuator probes on a separate port/thread pool |
| **Probes too aggressive** (period 1 s, timeout 1 s, threshold 1) | A single GC pause or CPU throttling event causes a restart |
| **Readiness never fails during shutdown** | Traffic reaches a draining pod |
| **Probe hits a heavy endpoint** | Probes themselves add load |
| **Ready before warm** | The first requests hit a cold JIT and cold caches: latency spike |

### Warm-up and rollout

A new JVM is slow for its first minute (JIT warm-up, lazy class loading, empty caches, connection pools filling). Technique:

1. **Readiness gate:** don't report ready until warm-up work has run (hit key code paths, preload caches, open pool connections: `spring.datasource.hikari.minimum-idle`, a `CommandLineRunner` that exercises hot endpoints)
2. **Gradual traffic ramp:** a service-mesh or load-balancer *slow start* (e.g. 60 s) increasing the new pod's share
3. **Rolling update settings:** `maxUnavailable: 0`, `maxSurge: 25%` so capacity never dips; `minReadySeconds: 10` to avoid declaring success too early
4. **PodDisruptionBudget:** limit how many replicas can be down during node drains
5. **Canary / progressive delivery** (Argo Rollouts, Flagger): promote only if error rate and latency are fine

### Resource requests, limits and autoscaling

- **Requests** = what the scheduler reserves; **limits** = hard caps. Memory: set request = limit (avoids surprise eviction and gives predictable behaviour). CPU: set a realistic request; consider a generous or no limit to avoid throttling
- **HPA** (horizontal pod autoscaler) scales on CPU, memory or custom metrics (queue lag, request rate, in-flight requests). JVM warm-up means scale-out is slow to help: scale **earlier** (lower thresholds) and keep a minimum replica count
- **Don't scale on memory** for a JVM: heap usage stays high by design (it fills to the heap size before collecting), so memory-based autoscaling misfires
- **Right-size with data:** VPA recommendations, working-set metrics, load tests

### Observability for containers

Expose and alert on:

| Metric | Why |
|---|---|
| Container working set vs limit | OOMKill early warning |
| CPU throttled periods | Hidden latency |
| JVM heap used after GC, GC pause, allocation rate | Memory health |
| Thread counts, pool queue sizes, connection pool waits | Saturation |
| Restarts, `OOMKilled` reasons | Stability |
| Readiness flaps | Probe tuning problems |
| Start-up time (pod scheduled → ready) | Deploy speed and scale-out latency |

Ship JSON logs to stdout; add the pod name and a trace id to every line.

### Checklist for a JVM container

1. Java ≥ 17 (container-aware), ideally 21
2. `MaxRAMPercentage` ~60–75%, `InitialRAMPercentage` equal; limit sized with non-heap headroom
3. ≥ 2 CPUs (or explicit GC choice), watch throttling
4. `ExitOnOutOfMemoryError`, heap dump to a persistent volume
5. Exec-form entrypoint (or `tini`) so SIGTERM reaches the JVM
6. Graceful shutdown: readiness off → delay → drain → flush → exit within the grace period
7. Separate liveness (local, tiny), readiness (can serve), startup (slow start) probes on a protected port
8. Warm-up before readiness, rolling update with `maxUnavailable: 0`
9. Non-root, minimal image, AppCDS for start-up
10. GC and JSON logs to stdout; metrics on working set, throttling, pools

### The whole answer, in one minute

> "In a container the memory limit covers the whole process, not just the heap: metaspace, code cache, thread stacks, direct buffers and GC structures all count, and exceeding it gets the process OOMKilled with exit code 137 and no Java exception. So I set `MaxRAMPercentage` to about 60 to 75 percent, size the limit from the measured live set plus non-heap overhead, give it at least two CPUs to avoid the Serial GC and watch CPU throttling. Containers are disposable: on SIGTERM, which must actually reach the JVM, I fail readiness, wait for routing to drain, stop accepting work, finish in-flight requests, flush and close resources, and exit within the grace period, while idempotency covers the SIGKILL case. Probes answer different questions: startup allows slow starts, liveness is tiny and local and restarts a stuck process, readiness decides whether to receive traffic and never checks things that would restart or empty the whole fleet at once. Warm up before ready, roll out with no unavailable capacity, and alert on working set, throttling and restarts."

### Reading the diagram

Four boxes: `limit (1 GB)`, `heap (percentage)`, `non-heap (metaspace, stacks)` and `SIGTERM (drain)`. **Memory is divided among the first three while the container runs, and the fourth is the exit door: the probes decide who gets traffic on the way in, and SIGTERM with a drain decides how cleanly it leaves.** Say which probe should flip first when SIGTERM arrives, and which probe must never call the database.

### What an interviewer will push on

*"Liveness versus readiness?"* "Liveness asks whether the process is irrecoverably stuck, and a failure restarts the container, so it must be cheap and purely local. Readiness asks whether the instance can serve traffic now, and a failure removes it from the load balancer without a restart; it also fails during shutdown and warm-up."

*"Why can a liveness probe that checks the database cause an outage?"* "If the database blips, every pod fails liveness at once and Kubernetes restarts the whole fleet, creating a thundering herd of cold JVMs and turning a short dependency problem into a full outage."

> **New words**
> - **Liveness / readiness / startup probe:** restart / route / slow-start checks.
> - **Rolling update:** replacing pods gradually.
> - **`maxUnavailable` / `maxSurge`:** limits for capacity during a rollout.
> - **PodDisruptionBudget:** limits simultaneous voluntary downtime.
> - **HPA:** the horizontal pod autoscaler.
> - **Slow start:** gradually increasing traffic to a new instance.
> - **Warm-up:** exercising code paths before taking real traffic.
> - **Thundering herd:** many clients acting at the same moment.

### Check yourself

**1. What does a failing readiness probe do?**
Removes the pod from load balancing without restarting it.

**2. Why shouldn't HPA scale a JVM on memory use?**
JVM heap usage stays high by design until a collection, so memory metrics don't reflect load.
