## Overload is a when, not an if

Every system has a capacity limit. Demand will exceed it eventually: a viral moment, a retry storm, a marketing email to 10M people, a dependency slowing down (which reduces your capacity), or a failed zone pushing its traffic onto the survivors. What separates resilient systems isn't avoiding overload but **behaving well during it**: keep serving most users with good latency, instead of serving everyone badly and then nobody.

## Why systems collapse instead of saturating

Naively, an overloaded server would just serve at maximum throughput and queue the rest. In practice, throughput **falls** as load rises past capacity (**congestion collapse**):

- Queues grow, so every request waits longer, until requests time out on the client **after** the server has spent work on them. The server does real work for answers nobody receives.
- Clients retry the timed-out requests, adding even more load.
- Memory pressure from huge queues triggers GC and swapping, reducing capacity further.
- Health checks time out, load balancers remove instances, and the remaining instances get even more load: a cascading failure.

The goal is to **fail some requests fast and cheaply** to keep **goodput** (useful completed work) at its maximum.

## Backpressure: pushing back upstream

Backpressure means a component signals "slow down" to whoever is sending it work, instead of buffering without limit:

- **Bounded queues** everywhere: thread pools, connection pools, in-memory channels, Kafka consumer buffers. When full, reject or block the producer.
- **Protocol-level flow control**: TCP windows, HTTP/2 and gRPC stream flow control, reactive streams' demand signalling.
- **Explicit signals**: `429` or `503` with `Retry-After`; clients honour them with backoff and jitter.
- **Pull-based consumers**: workers pull from a queue when ready, rather than having work pushed at them.

Unbounded queues don't add capacity; they convert overload into latency and memory exhaustion.

## Load shedding: choosing what to drop

When you must reject work, reject **early, cheaply, and wisely**:

- **Early**: at the edge or the first service, before doing expensive work. A rejected request should cost microseconds.
- **Based on real signals**: concurrency (in-flight requests) or queue time is better than CPU. Adaptive concurrency limits (inspired by TCP congestion control, e.g. Netflix's concurrency-limits library) find the limit automatically by watching latency.
- **By priority**: classify traffic. Checkout > browsing > recommendations > analytics beacons > prefetch. Shed the lowest first. Health checks and critical control traffic should never be shed.
- **Drop stale work**: if a request has waited in the queue longer than the client's timeout, drop it without processing (**CoDel-style** queue management). Serving **LIFO** under overload is another trick: the newest requests are most likely to still have a waiting client.
- **Per-tenant fairness**: one noisy customer shouldn't consume everyone's capacity; apply per-tenant quotas or weighted fair queuing.

## Graceful degradation

Rather than rejecting, **do less**:

- Serve cached or slightly stale results; turn off personalisation and fall back to popular items.
- Disable expensive features (search suggestions, high-resolution images, real-time counts) via feature flags or automated brownout controls.
- Reduce result sizes or quality (fewer items, lower model accuracy).

Prepare these modes in advance, since nobody writes a degradation path well mid-incident, and test them.

## Worked example: flash sale

- Normal peak 20k req/s; capacity 30k req/s. A flash sale brings 120k req/s for 10 minutes.
- **Edge**: a waiting room admits users into the sale at a controlled rate (e.g. 25k req/s of sale traffic); others see a queue position page served from the CDN. That's backpressure applied to humans.
- **Priority shedding** at the API gateway: checkout and payment calls are priority 1; product page views priority 2; recommendations and reviews priority 3, served from cache or dropped first.
- **Services**: adaptive concurrency limits; requests queued longer than 500 ms are dropped; the database connection pool is capped so the database stays healthy.
- **Degradation**: inventory counts shown as "in stock / low stock" from a cache refreshed every 5 s instead of exact live counts.
- Result: goodput stays near 30k req/s; checkout success remains ~99% while 60% of low-priority requests are shed or degraded.

## What interviewers probe

- **Senior:** bounded queues and 429/503 with backoff, shedding by priority, timeouts that drop stale work, and graceful degradation options.
- **Staff:** goodput vs throughput, congestion collapse dynamics, system-wide priority classes and fairness, admission control at the edge, interaction with retries and autoscaling (which is too slow for spikes), and rehearsing overload behaviour.
