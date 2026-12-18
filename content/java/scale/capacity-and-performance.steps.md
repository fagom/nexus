## 1
### Demand: peak, not average

Think of a **wedding caterer** deciding how many cooks and stoves to bring. The guest list says 800 people. If she plans for the *average* diner arriving evenly over four hours, she'll bring a small team, and then 600 guests will turn up in the first thirty minutes after the baraat, the queue will snake around the hall, and the food will run cold. She must plan for the **rush**, not the average. Capacity planning for a Java service is the same craft: work out the busiest realistic minute, then ask what it takes to serve that minute well.

The caption: *"Plan from the busiest minute and expected growth."* The picture shows one box: `2000 rps (demand)`.

### What capacity planning is

**Capacity planning** answers: *how many instances (and how much CPU, memory, connections and database capacity) do we need so that the service meets its latency and availability targets at expected peak, including when some parts fail?* Do it too loosely and you either fall over at the first sale, or pay for machines that idle at 5%.

The steps of this lesson, using one running example: **an order service expected to receive 2,000 requests per second at peak**.

1. **Demand:** how much traffic, at the busiest time, with growth
2. **Per-request cost and Little's law:** how much concurrency and CPU that demand creates
3. **Spare:** how many instances including failure headroom

### Measure demand properly

Averages mislead. Look at the **distribution over time**:

| Pattern | Example | Implication |
|---|---|---|
| **Daily cycle** | Quiet at 3 a.m., rising to a lunchtime and an evening peak | Plan for the peak hour; autoscale down at night |
| **Weekly cycle** | Weekend ordering spikes | Compare peak day to average day |
| **Seasonal events** | Diwali sales, tax deadlines, IPL final nights, flash sales | Peaks can be 5–20× normal: plan separately, pre-scale, load-test |
| **Bursts within the minute** | A push notification sends a million users in 30 seconds | One-minute averages hide the burst: look at **per-second** peaks |
| **Growth** | +8% per month | Plan for demand at the end of the planning horizon (say 6–12 months) |
| **Marketing/launch events** | A new feature or partner | Ask product teams: capacity planning is a conversation |

Example: dashboards show an average of 600 requests per second, but the busiest *minute* last month hit 1,500 per second, the busiest *second* 1,900. With 30% growth expected before the next planning review: 1,500 × 1.3 ≈ **1,950**, and a sale event may add more. We round up and use **2,000 requests per second** as the design peak (the picture's box), and treat the sale as a separate overlay.

Express demand in the unit the service actually experiences:

- **Requests per second per endpoint** (a `POST /orders` costs 10× a `GET /health`)
- The **request mix** (70% reads, 25% writes, 5% heavy reports)
- **Payload sizes** and **data volumes** (they drive CPU, memory and I/O)
- **Concurrent users/sessions**, for services that hold state or connections (WebSockets)
- **Batch windows** and background jobs competing for the same resources

Use percentiles of traffic (p99 of per-minute rate, say) and explicit **peak-to-average ratios** (e.g. 2.5×) from your own history. For a new service with no history, estimate from comparable services and product forecasts, then verify with a load test and adjust after launch.

### Targets: the other half of "demand"

Capacity only means something against a goal. Fix:

| Target | Example |
|---|---|
| **Latency SLO** | p99 < 300 ms for `POST /orders` |
| **Availability SLO** | 99.9% (and what counts as an error) |
| **Maximum utilisation at peak** | CPU ≤ 60–70% so there is room for bursts and GC (queues explode near 100%: queueing theory) |
| **Failure tolerance** | Survive loss of one instance / one availability zone with the SLO intact |
| **Cost ceiling** | Budget per 1,000 requests |

Why not run at 95% CPU? In any system with random arrivals, **waiting time rises steeply as utilisation approaches 100%**. Intuition from a single queue (M/M/1): average time in system ≈ service time ÷ (1 − utilisation). At 50% utilisation that's 2× the bare service time; at 80%, 5×; at 90%, 10×; at 95%, 20×. So an instance that handles a request in 20 ms at idle gives p50 around 100 ms at 80% busy and 200 ms at 90%. Tail latencies (p99) are worse still. This is why the standard guidance is to plan for **60–70% utilisation at design peak**, not 100%.

### Plan the whole chain, not one service

Your service is one link. For 2,000 requests per second into the order service, count what it causes downstream:

```
2,000 rps order service
   → 2,000 × 1 call to pricing   = 2,000 rps on pricing
   → 2,000 × 3 queries to the DB = 6,000 qps on the database
   → 600 writes/s (30% are orders) → 600 outbox rows/s → Kafka 600 msg/s
   → cache hit 90%: only 200 rps reach the product service
```

The **bottleneck** is whichever resource saturates first, usually the database or a shared dependency, not the application tier you can scale easily. Always find the *scarcest* resource: database connections, CPU cores, network bandwidth, file descriptors, third-party rate limits (the payment provider allows 500 rps?), licence limits.

### Reading the diagram

One box: `2000 rps (demand)`. **That number is not the daily average; it is the busiest realistic moment with growth built in, and every sizing decision that follows is computed from it.** Say why planning from an average of 600 requests per second would fail on a day with 1,500 per second.

### What an interviewer will push on

*"How do you estimate the capacity a service needs?"* "Start from peak demand, not average: the busiest minute or second from history, multiplied by expected growth and any known events, broken down by endpoint mix. Then fix the latency and availability targets, derive per-request cost from a load test, and size for 60–70% utilisation with failure headroom, checking the downstream bottleneck such as the database."

*"Why not run instances at 90% CPU?"* "Queueing delay grows sharply near saturation, roughly service time divided by one minus utilisation, so tail latency and GC pauses push requests past their deadlines; planning for 60–70% keeps room for bursts."

> **New words**
> - **Capacity planning:** sizing resources for expected demand and targets.
> - **Peak-to-average ratio:** how much the busiest period exceeds the mean.
> - **Request mix:** the proportions of different request types.
> - **Design peak:** the demand level the system is sized for.
> - **Utilisation:** the share of a resource's capacity in use.
> - **Bottleneck:** the resource that saturates first.
> - **Planning horizon:** how far ahead the plan looks.
> - **Queueing delay:** time spent waiting for service.

### Check yourself

**1. Why is the per-second peak, not the per-minute average, relevant for bursts?**
Averages over a minute hide short spikes that can overload resources and breach latency targets.

**2. At 90% utilisation, roughly how much longer than idle is the time in system in the simple queue model?**
About 10 times (1 ÷ (1 − 0.9)).

## 2
### Little: in flight

The caption: *"Rate times duration gives the concurrency you must hold."* The picture adds `instances (N plus spare)` and `pool (small)`: `demand → instances → pool`.

### Little's law

One of the most useful formulas in systems engineering, true for any stable system (no assumptions about the shape of arrivals):

```
L = λ × W
L: average number of requests in the system (in flight)
λ: arrival rate (requests per second)
W: average time each request spends in the system (seconds)
```

A queue at a railway ticket counter: 30 passengers arrive per minute and each spends 2 minutes from joining the line to leaving; on average 30 × 2 = **60 people** are in the station hall. Double the average time (a slow clerk) and the hall holds 120 people, with no change in arrivals.

For our order service: λ = 2,000 requests per second, W = 100 ms = 0.1 s:

```
L = 2,000 × 0.1 = 200 requests in flight at design peak (on average)
```

Those 200 requests hold *something* while they run: threads (platform-thread model), database connections, memory, sockets. This is the concurrency the fleet must be able to hold at once. If the database slows down so W becomes 500 ms, then at the same 2,000 per second L = 1,000: five times the threads, connections and memory, which is exactly how a slow dependency exhausts pools (the timeouts and resilience lessons). Little's law explains cascades in one line.

### Turning it into instances: CPU

Suppose a load test shows one instance (4 vCPUs) sustains **250 requests per second** at p99 under 300 ms while CPU is at 65%. Then:

```
instances needed for demand = 2,000 / 250 = 8 instances       (this is "N")
```

Where did 250 come from? From a **load test**: ramp traffic against one instance (with realistic data, mix and dependencies) and record throughput, latency percentiles, CPU, memory, GC and pool usage at each step. Find the **knee**: the load at which latency starts to climb sharply. Your per-instance capacity is the throughput at your *utilisation target* (65%), below the knee, not the maximum the instance can briefly sustain.

CPU-bound sanity check: if each request needs 12 ms of CPU, one core handles 1/0.012 ≈ 83 requests per second; 4 cores ≈ 333 requests per second at 100% CPU; at the 65% target ≈ 217 requests per second. A CPU-time-per-request measurement (from profiling or `process_cpu_seconds ÷ requests`) gives an independent estimate that should roughly agree with the load test. If they don't, something other than CPU (a lock, a pool, a dependency) limits you.

### Pools: size small

**Thread and connection pools** apply Little's law too. The database connection pool needs roughly:

```
connections needed per instance = (requests/s per instance) × (average DB time per request, s)
= 250 × 0.015 s (15 ms of DB time, e.g. 3 queries × 5 ms) = 3.75 → about 4 busy connections on average
```

Allow headroom for variance and bursts (2–3×): a pool of **10–15** per instance, not 200. Across 8 instances that's 80–120 connections on the database, which is already substantial: PostgreSQL commonly performs best with a few hundred total connections, and each costs memory. "Small pool" in the picture is deliberate: a large pool doesn't create capacity, it only lets more queries pile onto a saturated database, raising latency for all. If you need more database throughput, add read replicas, caching, indexes or a connection pooler (PgBouncer), not more connections.

For request-handling threads (platform-thread model): in-flight L = 200 across 8 instances = 25 per instance on average; with 2–3× headroom a pool of 60–100 threads is plenty (the Tomcat default of 200 is more than needed and permits too much concurrency into a saturated backend). With **virtual threads** thread count stops being the limit, so the limit moves to explicit **semaphores/bulkheads** on scarce resources (the connection pool, downstream concurrency), sized by the same law.

```yaml
server.tomcat.threads.max: 80
spring.datasource.hikari.maximum-pool-size: 12
```

### Memory sizing from the same numbers

Memory per instance ≈ heap + non-heap (the container lesson). Heap sizing from the GC lesson: live set × 3–4. If L = 25 in-flight requests per instance and each holds ~2 MB of working objects (request, response, DTOs, parsed JSON), that's ~50 MB transient: small. The larger terms are caches, connection buffers, and thread stacks. Verify with a load test and watch GC after the run: heap after GC should be flat; allocation rate × young-generation size gives young-GC frequency.

### Multiple resources: find the true limit

Each resource gives its own instance requirement; the **largest** wins.

| Resource | Capacity per instance (measured) | Instances needed for 2,000 rps |
|---|---|---|
| CPU (65% target) | 250 rps | 8 |
| DB connections (pool 12, 15 ms DB time → ~800 rps by Little: 12 ÷ 0.015) | 800 rps | 3 |
| Outbound HTTP to pricing (concurrency limit 40, 50 ms → 800 rps) | 800 rps | 3 |
| Memory (illustrative) | 400 rps | 5 |
| Network (1 Gbps, 20 KB per response → ~6,000 rps) | 6,000 rps | 1 |

CPU requires the most (8), so CPU is the limit: **N = 8**. (Also check the *shared* resources: the single database must sustain 2,000 × 3 = 6,000 queries per second in total; it's often the real bottleneck and needs its own plan: replicas, partitioning, caching.)

### Autoscaling and its limits

Autoscaling matches instance count to demand: scale on CPU, requests per instance, queue depth or custom metrics. Its limits:

| Limit | Consequence |
|---|---|
| **Lag:** metrics delay + provisioning + JVM start-up and JIT warm-up (1–5 minutes) | A surge of seconds is over before new capacity helps: keep **headroom** and use **load shedding** |
| **Cold instances** perform worse for a while | Slow start in the load balancer; warm-up readiness gate |
| **Flapping** | Scale-in cooldowns; scale on smoothed metrics |
| **Bounded downstream** | Scaling the app tier multiplies connections on the database: cap `max replicas`, and make sure the DB can take it |
| **Cost** | Set max limits; alert on runaway scaling (a retry storm triggers scale-out that amplifies it) |

Predictable peaks (a sale at noon) are better handled by **scheduled scaling** (pre-scale before the event) than by reaction. Scale **out** early, scale **in** slowly.

### Reading the diagram

Three boxes: `2000 rps (demand)`, `instances (N plus spare)` and `pool (small)`. **Demand flows into the instance count through the per-instance capacity you measured, and into the pool through Little's law: rate times time spent using it, which yields a dozen connections, not hundreds.** Compute the average in-flight requests at 2,000 requests per second and 150 ms.

### What an interviewer will push on

*"What is Little's law and how do you use it?"* "In-flight work equals arrival rate times time in system. I use it to size concurrency: 2,000 requests per second at 100 ms means about 200 in flight, which tells me the threads, connections and memory the fleet needs, and shows that a slower dependency multiplies concurrency and exhausts pools."

*"How do you size a connection pool?"* "From Little's law on the database portion: requests per second per instance times database time per request, plus headroom of two to three times, which usually gives ten to fifteen connections; bigger pools only queue more work onto an already busy database."

> **New words**
> - **Little's law:** L = λ × W, in-flight equals rate times duration.
> - **In flight:** work started but not yet finished.
> - **Knee:** the load where latency begins to rise sharply.
> - **Load test:** controlled traffic used to measure capacity.
> - **Connection pooler:** a proxy such as PgBouncer sharing database connections.
> - **Scheduled scaling:** adding capacity ahead of a known peak.
> - **Warm-up:** the period before a new JVM performs at steady state.
> - **Utilisation target:** the planned fraction of capacity used at peak.

### Check yourself

**1. At 2,000 requests per second with W = 150 ms, what is L?**
300 requests in flight (2,000 × 0.15).

**2. Why does a slow dependency exhaust pools even if traffic is unchanged?**
Time in system W grows, so in-flight L = λ × W grows proportionally.

## 3
### Spare: lose a zone

The caption: *"The rest must carry the load."* The picture's last box: `headroom (failure)`.

### Capacity must survive failure

Eight instances can serve the design peak, but only when all eight are healthy. Failures are normal: a node dies, a deployment replaces instances, an availability zone (AZ, one data-centre building in a cloud region) loses power or networking. If the plan only works when nothing is broken, it fails exactly when you need it.

The rule: **size for N + spare**, where the spare is chosen by the failure you must tolerate.

### N + 1, N + 2, and zone loss

| Strategy | Meaning | When |
|---|---|---|
| **N + 1** | One extra instance | Small fleets tolerating a single instance failure or a rolling deploy |
| **N + 2** | Two extras | Fleets where one is under deployment/maintenance while another fails |
| **Survive loss of one AZ** | Spread across 3 AZs, size so the remaining 2 carry the full peak | Standard for critical services |
| **Survive loss of a region** | Full capacity in a second region (active-active or warm standby) | Highest availability tiers; expensive |

AZ arithmetic: with **three zones** and a requirement to survive losing one, each zone must hold 1/2 of the peak capacity (the two survivors carry everything), so total fleet = peak × 3/2 = **1.5×** the baseline N. With 8 needed:

```
3 AZs, tolerate 1 AZ loss: total = 8 × 1.5 = 12 instances → 4 per AZ
   normal: 12 instances at 2,000 rps → about 167 rps each → roughly 43% CPU (167 ÷ 250 × 65%)
   one AZ lost: 8 instances at 2,000 rps → 250 rps each → exactly the planned 65% target ✔
```

With **two zones**, surviving one means each holds *all* the peak: a 2× fleet (16). With **four zones**, losing one leaves 3/4: total = 8 × 4/3 ≈ 10.7 → 12 (3 per AZ). More zones make resilience cheaper: the overhead is 1/(zones − 1): 100% for two zones, 50% for three, 33% for four.

Also account for:

- **Rolling deployments:** `maxUnavailable: 0, maxSurge: 25%` so capacity never dips during a release (the container lesson), or the spare shrinks exactly when you deploy
- **Zonal balancing:** the load balancer must spread evenly across zones, and pods must be spread by topology constraints (`topologySpreadConstraints`), otherwise one zone holds more than 1/3
- **Cross-zone data dependencies:** if the database primary lives in the failed zone, failover takes time: capacity of the app tier doesn't help until the data tier recovers; test it
- **Thundering herd after failover:** surviving instances suddenly take 50% more traffic *and* clients retry; shedding and slow start protect them (resilience lessons)
- **Dependencies' capacity:** the database and caches must also tolerate zone loss and the doubled traffic from the failed zone's clients reconnecting

### Headroom is not waste

| Headroom kind | Purpose |
|---|---|
| **Burst** (utilisation target 60–70%, not 100%) | Absorb traffic spikes and GC pauses; keeps queues short |
| **Failure** (N + spare / zone loss) | Survive instance and zone failures |
| **Growth** (planning horizon) | Time to order and scale before demand arrives |
| **Deployment** (surge) | Release without dipping capacity |
| **Unknown unknowns** (10–20%) | Estimation error, noisy neighbours, cold caches |

Stack them honestly and the fleet may need 2–3× the bare "average demand" figure. That is the price of reliability; the real optimisation is **cost per request at the required reliability**, achieved by efficiency (profiling, caching), right-sizing, committing capacity for the base and scaling the burst on demand, and using more zones.

### Verify, don't assume

1. **Load test to the design peak** and past it (1.5–3×) to learn the breaking point and the behaviour beyond (does goodput plateau? does shedding engage?)
2. **Soak test** for hours: leaks and slow degradation (memory, threads, connections, file descriptors)
3. **Failure test:** kill an instance, then a zone's worth, under load; confirm latency and errors stay within the SLO and the system recovers when capacity returns
4. **Realism:** production-like data volumes (a query that's fast on 1,000 rows may crawl on 50 million), the real request mix, real dependencies or faithful stubs with realistic latency, warm-up before measuring, tools that avoid coordinated omission (the troubleshooting lesson)
5. **Record results** as a capacity model: "one instance = 250 rps at p99 280 ms, CPU 65%, heap live set 600 MB", which you can reuse and compare after each release (regressions in capacity per instance are performance bugs)
6. **Re-plan regularly:** quarterly, and before major events; compare forecast to reality and correct

### The capacity model, in one table (running example)

| Quantity | Value |
|---|---|
| Design peak demand | 2,000 rps (with growth) |
| Latency SLO | p99 < 300 ms |
| Measured capacity | 250 rps/instance at 65% CPU |
| Instances for demand (N) | 2,000 ÷ 250 = **8** |
| In flight (Little) | 2,000 × 0.1 s = **200** requests; 25 per instance |
| Per-instance DB pool | ≈ 12 connections (4 busy on average × 3 headroom) |
| Failure requirement | Survive one of three AZs |
| Fleet size | 8 × 1.5 = **12** instances, 4 per AZ |
| Database | 6,000 qps at peak (plan replicas/caching; confirm it also survives a zone loss) |
| Rollout | `maxUnavailable: 0`, surge 25% → temporary 15 |
| Autoscaling | Min 12 (always zone-safe); scale out above 60% CPU; scheduled pre-scale for sales; max bounded by DB connection budget (15 × 12 = 180 conns, under the DB limit) |
| Shedding | Concurrency limit at about 1.3× L per instance to protect against overload beyond the plan |

### The whole answer, in one minute

> "I plan capacity from peak, not average: the busiest realistic second or minute from history, times expected growth and known events, say 2,000 requests per second, against explicit latency and availability targets. I keep utilisation around 60 to 70 percent at that peak because queueing delay explodes near saturation. A load test on one instance, with realistic data and mix, gives its throughput at the target, say 250 requests per second, so eight instances for the demand; Little's law, in-flight equals rate times duration, gives 200 requests in flight, which sizes thread and connection pools small, about a dozen connections per instance, and shows why a slow dependency multiplies concurrency and exhausts pools. Then I add spare for failure: with three availability zones surviving the loss of one means a one-and-a-half-times fleet, twelve instances, four per zone, plus rolling-update surge, topology spread and shedding for the failover thundering herd. I check the whole chain, since the database is usually the real bottleneck, validate with load, soak and failure tests, record a capacity model, and re-plan regularly."

### Reading the diagram

Four boxes: `2000 rps (demand)`, `instances (N plus spare)`, `pool (small)` and `headroom (failure)`. **The last box is the margin that keeps the first three honest: when a zone disappears, the remaining instances take its share and must still run at a sane utilisation, which is only true if the spare was planned in advance.** Say how many instances per zone this example needs and what each survivor's load is after losing one zone.

### What an interviewer will push on

*"How many instances do you need to survive an availability-zone failure?"* "Size so the surviving zones carry the whole peak: with three zones that's the baseline N times 3/2, so with eight needed I run twelve, four per zone, and make sure load balancing and topology spread keep zones even, deployments keep surge capacity, and the data tier can also survive the loss."

*"Why not simply autoscale instead of keeping spare capacity?"* "Autoscaling lags by minutes because of metrics delay, provisioning and JVM warm-up, while failures and surges are faster; headroom and load shedding cover that gap, and scale limits must respect downstream capacity such as database connections."

> **New words**
> - **N + 1 / N + 2:** the needed count plus one / two spare.
> - **Availability zone (AZ):** an isolated data-centre location in a cloud region.
> - **Topology spread constraint:** a rule distributing pods across zones.
> - **Headroom:** capacity held in reserve.
> - **Soak test:** a long test revealing slow leaks.
> - **Capacity model:** recorded per-instance limits and sizing assumptions.
> - **Failover:** shifting load to surviving components.
> - **Right-sizing:** matching resources to measured need.

### Check yourself

**1. With 4 zones and the need to survive losing one, what multiple of the baseline N is required?**
4/3 of N (about 1.33×).

**2. Why might an application tier with spare capacity still fail during a zone loss?**
The data tier or other dependencies may not survive or fail over fast enough, or may be overwhelmed by reconnecting clients.
