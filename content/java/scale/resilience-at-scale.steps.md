## 1
### Loop: overload amplifies

Think of a **crowded temple queue on a festival day**. The doors are slow because there are too many people. People at the back, seeing no movement, push forward and shout; some leave and rejoin the queue; others call friends to come and "hold a place". Soon the crowd is twice the size, the doors move even slower, and the line stops entirely. The delay itself manufactured the extra demand. Overloaded services behave the same way: *slowness causes retries, retries cause load, load causes more slowness*.

The caption: *"Slow responses cause retries, which cause more load."* The picture shows one box: `clients (count rejections)`.

A note on sources: this lesson draws on practices that Amazon (the Amazon Builders' Library) and Google (the SRE books) have described publicly. I explain the ideas in my own words and don't claim any internal numbers; figures here are illustrative arithmetic.

### The feedback loop

```
 demand ↑ → service saturates → latency ↑ → clients time out → clients retry → demand ↑↑ → ...
```

Concrete numbers: a backend handles 1,000 requests per second comfortably and tops out at 1,200. At 1,100 requests per second, 5% of requests time out (55 per second). If each failed request is retried twice, that's 110 extra requests per second: now 1,210 per second, *over* capacity. Failures jump to 20%: 242 failures, 484 retries, 1,584 per second... Within seconds the offered load is far above capacity and **goodput collapses toward zero**, though a modest 10% overload started it. When the original cause (a traffic burst) ends, the system *stays* broken because retries sustain the load: a **metastable failure**.

### Why this is a *scale* problem

At small scale, overload is rare and recoverable by restarting. At large scale:

1. **Many independent clients** each make rational local decisions (retry!) that are collectively disastrous
2. **Deep call chains** multiply retries: if a user request touches five layers and each retries 3 times on failure, the bottom layer can see up to 3⁵ = **243×** the original request (retry amplification across layers)
3. **Shared dependencies** (a database, a configuration service, authentication) turn one overload into a company-wide event
4. **Autoscaling is too slow**: new instances take minutes (start-up, JIT warm-up), the surge lasts seconds, and new cold instances make things worse (empty caches, cold JIT)
5. **Recovery itself is dangerous:** when the backend returns, every client's queued retries hit at once
6. **Operators can't intervene fast enough**: automatic behaviours must save the system

### What the large operators describe (the common themes)

Both companies' public writing converges on the same principles:

| Principle | Meaning |
|---|---|
| **Fail fast and cheaply** | A rejection that costs microseconds is better than a timeout that costs seconds and holds resources |
| **Bounded everything** | Bounded queues, bounded concurrency, bounded retries, bounded timeouts |
| **Reject excess early** | Shed load at the front door before expensive work begins |
| **Clients must cooperate** | A backend can't survive a hostile crowd of retrying clients; clients limit themselves |
| **Protect what matters most** | Under overload, drop low-value work first |
| **Test overload** | Load-test beyond capacity; chaos-test dependency slowness; practise recovery |
| **Prefer constant work** | Systems whose work doesn't spike during failure are more robust (e.g. a config pusher that sends the full config on a timer rather than only changes: its load is the same whether things are fine or failing) |
| **Avoid modes** | Fallback paths that run only during failure are rarely exercised and often broken; prefer designs where normal and degraded modes are the same code path |

### Counting rejections: the client's view

The picture's first box is `clients (count rejections)`: the clients are the ones who *know* how the backend is treating them. A client can count, over the last few minutes, how many requests it **attempted** and how many the backend **accepted** (as opposed to rejected with an overload error or timeout). That ratio is a signal available at *every* client with no coordination: the foundation for the next step.

```
client's local statistics (last 2 minutes):
   requests attempted: 5,000      accepted: 4,100      rejected: 900   → 18% rejection rate
```

If the backend is fine, rejections are near zero. If it's overloaded and shedding, rejections climb. A well-behaved client uses that observation to **send less**, rather than keeping pressure on a struggling service.

### Why not just add servers?

Capacity planning (the final lesson) and autoscaling are necessary but not sufficient: a bug, a bad deploy, a cold cache, a dependency failure or a flash crowd can overwhelm any fixed capacity. You can't buy your way out of the *worst case*; you must design the **behaviour at saturation**. The goal is **graceful degradation**: as demand exceeds capacity, goodput stays near capacity instead of collapsing.

```
goodput
  │        ┌────────────── good design: plateaus at capacity (excess rejected quickly)
  │      ╱
  │    ╱╲
  │  ╱   ╲___________ bad design: collapses as retries and queues take over
  └────────────────────────── offered load →
            capacity
```

### Reading the diagram

One box: `clients (count rejections)`. **Each client keeps its own tally of how many of its requests were accepted or rejected, and that private tally is the only information it needs to decide how hard to push.** Say how a retry factor of 2 turns an offered load of 1,100 requests per second into more than the backend can handle.

### What an interviewer will push on

*"Why does overload become self-sustaining?"* "Slow responses trigger timeouts and retries, retries raise load, and higher load slows responses further; with retries at several layers the amplification multiplies, so the system can stay down even after the original spike is gone, a metastable failure."

*"Why can't autoscaling alone save you?"* "New capacity arrives minutes later and cold, surges and cascades are faster, and any fixed capacity can be exceeded by a bug, flash crowd or dependency failure; the system must behave sensibly at saturation by rejecting excess quickly and protecting critical work."

> **New words**
> - **Metastable failure:** a failure state sustained by the system's own retries.
> - **Retry amplification:** retries at several layers multiplying load.
> - **Goodput:** useful work completed on time.
> - **Graceful degradation:** performance falling slowly rather than collapsing.
> - **Constant work:** designs whose load doesn't spike during failure.
> - **Fail fast:** rejecting quickly instead of waiting to time out.
> - **Offered load:** the demand arriving, accepted or not.
> - **Saturation:** a resource running at full capacity.

### Check yourself

**1. With three retry layers each retrying 3 times, how much can the bottom service's load multiply?**
By up to 27× (3³) for a request failing at every layer.

**2. Why does a backend recover slowly even after the original spike ended?**
Retries from clients keep the offered load above capacity.

## 2
### Client side: back off collectively

The caption: *"Each client limits itself from what it observes."* The picture adds `throttle (locally)` and `backend (protected)`: `clients → throttle → backend`.

### Adaptive client-side throttling

The backend can reject requests, but even rejecting costs work (parsing, authentication, network). If a million clients keep sending at full speed, the backend burns its capacity on *saying no*. Google's SRE book describes **client-side throttling**: when a client observes that the backend is rejecting a large share of its requests, **the client itself starts refusing a proportional share of new requests locally**, without sending them.

The formula (from the SRE book, in my wording): each client tracks, over a recent window (say two minutes),

- `requests`: how many requests the application *attempted* to send
- `accepts`: how many the backend *accepted* (did not reject for overload)

and drops each new request locally with probability:

```
p(reject locally) = max( 0, ( requests − K × accepts ) / ( requests + 1 ) )
```

`K` is a multiplier, e.g. 2. Reading it:

| Situation | requests | accepts | p (K = 2) | Meaning |
|---|---|---|---|---|
| Healthy | 1,000 | 1,000 | max(0, (1000 − 2000)/1001) = **0** | Send everything |
| Mild trouble | 1,000 | 600 | max(0, (1000 − 1200)/1001) = **0** | Still within the allowance |
| Overloaded | 1,000 | 300 | (1000 − 600)/1001 ≈ **0.40** | Reject 40% locally |
| Heavily overloaded | 1,000 | 100 | (1000 − 200)/1001 ≈ **0.80** | Reject 80% locally |

With `K = 2` the backend still receives about twice what it accepts (so it can see demand and recover), but the client no longer sends everything. **Clients automatically converge on sending roughly what the backend can handle.** As the backend recovers, `accepts` rises, the probability drops to zero, and traffic returns smoothly, with no central controller, no configuration push and no synchronised retries.

Smaller `K` (e.g. 1.1) reacts faster and sends less to a struggling backend; larger `K` (e.g. 2) keeps more probing traffic. A locally rejected request fails immediately inside the client (a few microseconds), so the user or caller gets a fast error and the backend's load drops by that share.

```java
class AdaptiveThrottle {
    private final double k;
    private final SlidingWindowCounter requests = new SlidingWindowCounter(Duration.ofMinutes(2));
    private final SlidingWindowCounter accepts  = new SlidingWindowCounter(Duration.ofMinutes(2));
    AdaptiveThrottle(double k) { this.k = k; }

    boolean allow() {
        double r = requests.sum(), a = accepts.sum();
        double pReject = Math.max(0.0, (r - k * a) / (r + 1));
        requests.add(1);                                       // count every attempt, even those we reject locally
        return ThreadLocalRandom.current().nextDouble() >= pReject;
    }
    void onAccepted() { accepts.add(1); }                      // call when the backend did not reject for overload
}
```

Note: count a request as an attempt *even when rejected locally*; otherwise the client would never notice recovery. And count only **overload-type** rejections (e.g. 429/503/"resource exhausted") as non-accepts; a 404 is a normal answer.

### Combine with the other protections

| Layer | Protection | Role |
|---|---|---|
| **Client** | Adaptive throttle + retry budget + backoff with jitter + deadline propagation | Self-limit from observation |
| **Network / gateway** | Rate limits, connection caps | Coarse protection |
| **Server** | Concurrency limit, bounded queue, load shedding (earlier lesson) | Reject excess cheaply |
| **Per-tenant** | Quotas, fair queuing | Stop one noisy customer taking everything |
| **Whole service** | Circuit breaker, bulkheads | Contain failure |

Amazon's Builders' Library emphasises **timeouts, retries and jittered backoff** at the client and **load shedding with the cheapest possible rejection** at the server; Google emphasises **client throttling** and **criticality** (next step). They fit together: clients reduce what they send, servers refuse what remains.

### Why client-side limits beat server-only limits

1. **They save the server's work:** the rejected request never arrives
2. **They scale with the number of clients:** each decides locally; no shared state
3. **They stop amplification** where it starts (at the caller, before retries multiply down the chain)
4. **They self-heal:** no operator action needed to restore traffic
5. **They shift the cost** to the party that benefits from the call: a failing caller sees an immediate error and can degrade gracefully (use a cache, show a message)

### Gotchas

- **Fairness:** a client that throttles locally punishes *its own* users; per-user fairness requires quotas too
- **Mixed signals:** counting timeouts as rejections may be wrong if the network, not the backend, is at fault
- **Clock windows:** short windows react fast but are noisy; long windows are smooth but slow
- **Hedging and throttling interact:** don't hedge when throttled
- **Testing:** simulate overload and verify the aggregate behaviour (traffic plateaus, then recovers); a unit test of the formula isn't enough
- **Observability:** emit metrics for locally rejected requests, so a rise appears on dashboards (that *is* a backend-health signal)

### Constant work and avoiding modes

A related Amazon idea: systems that do **the same amount of work regardless of load or failure** are inherently stable. Example: a control plane that pushes the *entire* configuration to every server every few seconds, whether or not anything changed, has a predictable load, and recovering servers get fresh state automatically. Compare "push only changes" (little load normally, but a spike of full resyncs when something goes wrong, precisely when the system is weakest). Similarly, avoid code paths that only run during failure (a rarely-tested emergency mode): if the fallback is separate code, assume it's broken until proven by regular exercise.

### Reading the diagram

Three boxes: `clients (count rejections)`, `throttle (locally)` and `backend (protected)`. **The throttle box sits inside the client: it turns the client's own rejection count into a decision to hold requests back, so the backend is protected before any request reaches it.** Say what fraction a client drops locally with 1,000 attempts, 300 accepted and K = 2.

### What an interviewer will push on

*"What is adaptive client-side throttling?"* "Each client tracks recent attempts and accepted requests; when the backend rejects much of its traffic, the client probabilistically rejects new requests locally with a probability derived from the ratio, so the aggregate load converges to what the backend accepts and returns smoothly as it recovers, with no central coordination."

*"Why not rely on server-side rate limiting only?"* "The server still pays to receive and reject each request, and millions of persistent clients can consume its capacity just by being refused; client-side limits stop the traffic at the source and prevent retry amplification."

> **New words**
> - **Client-side throttling:** the caller limiting its own request rate based on observed rejections.
> - **Accepts / requests:** the counts used to compute the throttle probability.
> - **Multiplier K:** how much more than accepted traffic a client keeps sending.
> - **Overload rejection:** a 429/503-style refusal due to capacity.
> - **Constant work:** doing the same work regardless of load or failure.
> - **Failure mode:** a separate code path used only during failure.
> - **Fair queuing:** sharing capacity fairly among clients.
> - **Probing traffic:** a small flow that detects recovery.

### Check yourself

**1. Why does the client count locally rejected requests as attempts?**
So it keeps measuring demand against accepts and notices when the backend recovers.

**2. Which direction does a smaller K push behaviour?**
Toward throttling sooner and sending less to a struggling backend.

## 3
### Priority: drop the right things

The caption: *"Batch work before user requests."* The picture's last box: `criticality (shed low first)`.

### Not all requests are equal

When a backend must refuse some work, *which* work it refuses matters enormously. Think of an emergency ward on a night when too many patients arrive: triage sends heart attacks in first and routine check-ups home. Software needs triage too:

| Request | Value if served now | Cost of rejecting |
|---|---|---|
| A customer completing a payment | Very high | Lost sale, angry customer |
| A user loading their order history | High | Annoyed user, can retry |
| A mobile app refreshing in the background | Low | Nobody notices |
| A nightly analytics export | Very low | Can run later |
| A health-check ping | Critical for the platform | Instances wrongly removed |
| A developer's ad-hoc test query against production | Low | Fine |

If the system sheds *randomly*, it will drop payments as readily as pre-fetches. If it sheds by **priority**, overload costs little that matters.

### Criticality levels

Google's SRE book describes tagging every request with a **criticality**, propagated through the whole call chain. An example four-level scheme (names illustrative of the idea):

| Level | Meaning | Examples |
|---|---|---|
| **CRITICAL_PLUS** | The most important: user-visible, immediate, revenue or safety | Payment confirmation, emergency flows |
| **CRITICAL** | Default for user-facing requests | Page loads, checkout steps |
| **SHEDDABLE_PLUS** | Partial unavailability is acceptable; retried later | Background refreshes, non-urgent sync |
| **SHEDDABLE** | Frequent, tolerates being dropped | Batch jobs, prefetching, offline analytics, experiments |

Rules that make it work:

1. **Set it at the edge and propagate it:** the request that begins as CRITICAL stays CRITICAL through every downstream call, even if an intermediate service is itself low-priority. A batch job's calls are SHEDDABLE all the way down
2. **Servers shed from the bottom first:** when overloaded, reject SHEDDABLE before SHEDDABLE_PLUS before CRITICAL (each level has its own threshold or its own slice of capacity)
3. **Throttle per criticality at the client:** the adaptive throttle statistics are kept **per criticality**, so a flood of batch rejections doesn't throttle critical traffic
4. **Make the default safe:** an unlabelled request gets a sensible default (e.g. CRITICAL for interactive endpoints, SHEDDABLE for batch pipelines), and linting/ code review checks that new batch jobs aren't mislabelled as critical (everyone wants their traffic to be important: criticality inflation)
5. **Reserve capacity:** keep headroom for the top level so it is never starved, e.g. at 80% utilisation start rejecting SHEDDABLE, at 90% SHEDDABLE_PLUS, only at 100% CRITICAL

```java
enum Criticality { CRITICAL_PLUS(3), CRITICAL(2), SHEDDABLE_PLUS(1), SHEDDABLE(0); final int rank; Criticality(int r) { rank = r; } }

class PriorityShedder {
    private final AtomicInteger inFlight = new AtomicInteger();
    private final int limit = 200;
    boolean admit(Criticality c) {
        int load = inFlight.get();
        double utilisation = (double) load / limit;
        double threshold = switch (c) { case SHEDDABLE -> 0.70; case SHEDDABLE_PLUS -> 0.85; case CRITICAL -> 0.97; case CRITICAL_PLUS -> 1.00; };
        if (utilisation >= threshold) return false;                          // shed: reject cheaply with 503 + Retry-After
        inFlight.incrementAndGet();
        return true;
    }
    void done() { inFlight.decrementAndGet(); }
}
```

At 75% utilisation, SHEDDABLE (batch) requests are already being refused while all user traffic is still admitted; at 99% only CRITICAL_PLUS gets in. Utilisation might be measured by in-flight requests, queue delay, CPU, or (best) **queueing time**: how long requests wait before a worker picks them up.

### Other ways to "drop the right thing"

| Technique | Idea |
|---|---|
| **Per-tenant quotas** | Each customer has a share; a noisy one is limited without hurting others |
| **Fair queuing / weighted queues** | Serve queues in proportion to weights, so no source starves |
| **Shed expensive requests first** | Cost-aware admission: reject the 5-second report before the 20-ms lookup |
| **LIFO under overload** | Serve the newest request first: old requests have probably already timed out (their callers gave up), so working on them is wasted effort; newer ones still have callers waiting |
| **Drop requests with expired deadlines** | Check the propagated deadline before doing work |
| **Degrade features** | Turn off expensive optional features (recommendations, high-resolution images) |
| **Separate fleets or pools** | Run batch on separate instances so it can't affect interactive traffic at all (the bulkhead lesson) |
| **Backpressure upstream** | Tell producers to slow down (queue-based systems pause consumers; HTTP returns 429) |
| **Static fallback pages** | Serve a pre-built page from a CDN when dynamic systems are saturated |

### Testing and rehearsal

You don't know your overload behaviour until you test it:

1. **Load test beyond capacity** (2–3× expected peak): does goodput plateau or collapse? Do critical requests still succeed while batch is shed?
2. **Fault injection** (the chaos approach): slow a dependency, kill instances, drop packets; verify breakers, fallbacks and shedding engage
3. **Game days:** rehearse a flash crowd or regional failure with the on-call team
4. **Recovery tests:** remove the overload and confirm traffic returns smoothly without a second spike
5. **Failure of the protection itself:** what if the throttle's statistics are wrong, or the criticality header is missing?
6. **Monitor in production:** dashboards of shed rate by criticality, local throttle rates, queue time, goodput versus offered load; alert when shedding begins (capacity or abuse issue) even if users see no impact

### Putting it all together: a layered defence

```
Client:   deadline → timeout → retry (budgeted, jittered, one layer) → adaptive throttle (per criticality)
Network:  rate limit per client/IP; connection limits
Server:   admission control by criticality; bounded queue; concurrency limit; drop expired requests; LIFO; cheap 503 + Retry-After
Service:  bulkheads per dependency; circuit breakers; fallbacks; degrade features
Fleet:    autoscale (with headroom), cell isolation, slow start for new instances
Ops:      load tests past capacity; chaos; alerts on shedding; rehearsed runbooks
```

### The whole answer, in one minute

> "Overload is self-amplifying: slow responses cause timeouts and retries, retries add load, and with retries at several layers the multiplication means the system can stay down after the original spike ends, so autoscaling alone can't save it. Large operators design behaviour at saturation. Clients cooperate: they use deadlines, budgeted jittered retries at one layer, and adaptive throttling where each client tracks its recent attempts and accepts and locally rejects a share of requests, around the requests-minus-K-times-accepts over requests, so aggregate traffic converges on what the backend accepts and returns smoothly on recovery. Servers reject excess early and cheaply with bounded queues and concurrency limits, drop requests whose deadlines expired, and shed by criticality: every request carries a propagated priority, batch work is refused before user traffic and the top level has reserved headroom, throttle statistics are kept per level, and noisy tenants are fenced by quotas. I prefer constant work and avoid failure-only modes, and I prove it all by load testing beyond capacity, fault injection and game days, with alerts on shedding."

### Reading the diagram

Four boxes: `clients (count rejections)`, `throttle (locally)`, `backend (protected)` and `criticality (shed low first)`. **The last box tells the backend which work to refuse first once it must refuse something: the labels travel with the requests, so batch jobs lose out before a customer's payment ever does.** Say which requests are turned away first at 75% utilisation in the example shedder above.

### What an interviewer will push on

*"How do you decide what to drop under overload?"* "By criticality: every request carries a propagated priority class, the server sheds the lowest classes first with reserved capacity for the top class, and clients keep throttle statistics per class. I also drop requests whose deadlines have expired, and use tenant quotas so one customer can't consume everyone's share."

*"How do you know the protections work?"* "By testing them: load tests beyond capacity to check goodput plateaus and critical requests survive, fault injection for slow or failed dependencies, recovery tests for smooth return, game days for the on-call team, and production dashboards and alerts on shed rates by criticality."

> **New words**
> - **Criticality:** a priority class attached to each request.
> - **Criticality inflation:** everyone labelling their traffic as most important.
> - **Admission control:** deciding which requests to accept.
> - **LIFO under overload:** serving the newest request first.
> - **Queue time:** how long a request waits before processing.
> - **Quota / fair queuing:** per-source shares of capacity.
> - **Game day:** a rehearsed failure exercise.
> - **Reserved headroom:** capacity held back for the highest priority.

### Check yourself

**1. Why propagate criticality through the whole call chain?**
So low-priority work stays low priority at every service, and downstream servers can shed it before critical requests.

**2. Why might serving newest requests first help under overload?**
Older requests have likely timed out, so working on them is wasted, while new ones still have waiting callers.
