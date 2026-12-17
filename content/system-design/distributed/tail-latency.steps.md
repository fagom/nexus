## 1
### One search box, two hundred computers

You work on search for a recipe site. There are 400 million recipes, far too many for one machine, so the index is split across **200 servers**, each holding 2 million. Each piece is a **shard.**

Someone types *"paneer tikka"*. Which shard has the best recipes for that?

**Nobody knows until all of them have looked.** The best match might be on shard 3 and the second best on shard 187.

So a search works like this:

1. A coordinating server, the **root**, receives the query
2. It sends it to **all 200 shards at once**
3. Each shard searches its 2 million recipes and returns its top 10
4. The root combines the 2,000 candidates, keeps the best 10 and replies

```
                 ┌──▶ shard 1     8 ms
                 ├──▶ shard 2     9 ms
query ──▶ root ──┼──▶ shard 3   250 ms
                 ├──▶ ...
                 └──▶ shard 200   7 ms
```

This shape is called **scatter-gather**, or fan-out, and it is everywhere: search, feeds, dashboards that call many services and product pages assembled from twenty APIs.

### Now the question of the lesson

Look at the timings in that drawing. 199 shards answered in under 10 ms. Shard 3 took 250 ms, because its runtime paused for garbage collection at the wrong moment.

**How long did the user wait?**

```python
results = await asyncio.gather(
    *(shard.search(q) for shard in shards)
)
```

`gather` returns when the **last** one finishes. **The user waited 250 ms.** The work of 199 fast machines was ready and sat there.

### The arithmetic is max, and not average

This is worth making explicit, because intuition trained on averages gets it wrong.

- If tasks run **one after another**, total time is the **sum**
- If tasks run **in parallel and you need all of them**, total time is the **maximum**

The average shard took about 10 ms. The average is irrelevant. **A fan-out is as slow as its slowest member**, like a group of friends who will not order until everyone has arrived at the restaurant.

### A vocabulary for "slowest"

To talk about this we need **percentiles.** Take 1,000 requests to one shard and sort them from fastest to slowest.

| Term | Meaning | Our shard |
|---|---|---|
| **p50** (median) | Half are faster than this | 8 ms |
| **p95** | 95% are faster. The 50th worst | 15 ms |
| **p99** | 99% are faster. The 10th worst | **250 ms** |
| **average** | The sum divided by 1,000 | about 11 ms |

Read across those. **The average says 11 ms and gives no hint that one request in a hundred takes a quarter of a second.** The slow end of the distribution is called the **tail**, and tail latency is the subject of this lesson.

### "Then it's only 1% of requests"

For one shard, yes. Hold that thought, because the next step is about what 1% turns into when each user request touches 200 shards, and the answer surprises almost everybody.

### Reading the diagram

A query enters a root, which fans out to shards: 8 ms, 9 ms and one at 250 ms marked GC, with "… 200 shards" standing for the rest. Cover the slow box with your thumb and the system looks excellent. The root's own label, "deadline 80 ms · 98% is enough", is part of the solution we will reach in step 4.

### What an interviewer will push on

*"Each of our backend services has a 20 ms average, but the page takes 400 ms. Why?"* Ask how many calls the page makes, whether they are sequential or parallel and what the p99 of each is. Sequential calls add, parallel calls take the maximum and averages hide the slow calls that decide the maximum.

> **New words**
> - **Shard:** one partition of a dataset, held by one server or group of servers.
> - **Scatter-gather (fan-out):** sending a request to many servers in parallel and combining their replies.
> - **Percentile (p99):** the value below which that percentage of measurements fall.
> - **Tail latency:** the response times at the slow end of the distribution.

### Check yourself

**1. A request makes three calls in parallel taking 10 ms, 12 ms and 300 ms, and needs all three. How long does it take?**
About 300 ms: the maximum.

**2. A service's average latency is 15 ms. Can its p99 be 500 ms?**
Yes. A small share of very slow requests moves the average only a little.

## 2
### What happens to one percent

Each shard is slow 1% of the time. That sounds like a good shard. We are going to calculate how often a **search** is slow, and it takes one line of probability.

### Build it up slowly

A search touching **one** shard is fast if that shard is fast:

> 99% fast

A search touching **two** shards is fast only if both are:

> 0.99 × 0.99 = 98% fast

**Ten** shards, all of them must be fast:

> 0.99¹⁰ = 90% fast. So **10% of searches are slow**

**One hundred** shards:

> 0.99¹⁰⁰ = 37% fast. So **63% of searches are slow**

And our **two hundred**:

> 0.99²⁰⁰ = 13% fast. So **87% of searches are slow**

Read that last line again. **Every individual machine is fast 99% of the time, and nearly nine out of ten searches are slow.** Nothing is broken. No graph for any single server looks bad. This is the central fact of the lesson.

### The table worth remembering

| Shards per request | Share of requests that hit at least one slow shard |
|---:|---:|
| 1 | 1% |
| 10 | 10% |
| 50 | 39% |
| 100 | **63%** |
| 200 | **87%** |
| 500 | 99% |

The general formula is `1 - (1 - p)^n`, and you can check it in a terminal in the time it takes to doubt it:

```python
>>> 1 - 0.99 ** 100
0.6339676587267709
```

### An intuition for it

If the arithmetic feels like a trick, try this. You are organising a dinner and each friend is late one time in a hundred. A very punctual group. **With two friends, you will almost always start on time. With two hundred wedding guests, someone is late, every time.** Nobody became less punctual. You gave lateness more chances.

### The same thing from the user's side

It also applies without any sharding. A user's session might make 100 requests over ten minutes. If 1% of requests are slow, **63% of users experience at least one slow request per session.** "Only the p99" is something most of your users personally meet.

And it is often worst for your best customers. The account with the most data triggers the most fan-out and the largest queries.

### What it does to your targets

Turn the calculation around, because this is how it shows up in design. You promise that **99% of searches finish within 100 ms**, and a search touches 100 shards. How reliable must each shard be?

> x¹⁰⁰ = 0.99, so x = 0.9999

**Each shard must answer within 100 ms 99.99% of the time.** A p99 target for the whole has become a **p99.99 target for every part.** One slow request in ten thousand.

That is extremely hard to achieve by making machines better. A garbage collection pause, a disk hiccup or a neighbour on the same host will exceed it. So the strategy has to change:

> **You cannot eliminate slow responses from a large system. You design so that a slow response from one part does not become a slow response for the user.**

It is the same move as fault tolerance, where we do not build disks that never fail, we build systems that do not care when one does. The idea is laid out in a well-known paper by Jeff Dean and Luiz Barroso, *The Tail at Scale*, which is worth citing by name.

### Three directions from here

The rest of the lesson is the three ways of doing that:

1. **Do not wait for that copy.** Ask another one. *Step 3*
2. **Do not wait for that shard at all.** Answer without it. *Step 4*
3. **Make slow responses rarer**, by removing their causes. *Step 5*

### Reading the diagram

The same picture, and now read "… 200 shards" as a number in the formula. There are 200 chances for something to look like shard 3. Ask of this diagram: on a typical search, is it more likely that there is no 250 ms box in it, or at least one?

### What an interviewer will push on

*"A request fans out to 100 backends, each with a p99 of 1 second. What does the user see?"* Roughly 63% of requests will wait at least a second, because the chance that all 100 avoid their slowest 1% is 0.99 to the power of 100. Then offer mitigations: hedged requests, a deadline with partial results and reducing the fan-out.

> **New words**
> - **Tail amplification:** the effect by which fan-out makes rare slow responses common at the level of the whole request.
> - **Straggler:** one part of a parallel operation that takes much longer than the others.

### Check yourself

**1. A dashboard loads 20 widgets in parallel and shows nothing until all have loaded. Each widget is slow 2% of the time. Roughly how often is the dashboard slow?**
1 − 0.98²⁰, which is about 33% of loads.

**2. Why doesn't adding more shards, to make each shard's work smaller, necessarily reduce p99 for the user?**
More shards mean more chances for one of them to be slow. Past a point, the added fan-out costs more in the tail than the smaller work saves.

## 3
### If it is taking too long, ask someone else

You are in a restaurant and your waiter took your drinks order and vanished. After a reasonable wait, **you catch a different waiter's eye.** Whichever drink arrives first, you are happy.

That is the first technique, and it is called a **hedged request.**

### Why it can work

It relies on two facts about our system.

**There is more than one copy.** Each shard is replicated for reliability, so shard 3 exists on, say, three machines. Any of them can answer.

**Slowness is usually local and temporary.** Shard 3 was slow because *that process, on that machine* paused for garbage collection *at that moment*. **The other copies of shard 3 are almost certainly not pausing right now.**

### Follow one request

Normal answers from a shard take 8 ms, and 95% arrive within 15 ms.

```
t = 0 ms    root ──▶ shard 3, copy A
t = 15 ms   no answer yet. This is already unusual
t = 15 ms   root ──▶ shard 3, copy B      (the hedge)
t = 23 ms   copy B answers  ✓   use this
t = 23 ms   root ──▶ copy A: cancel
```

Without the hedge, the search would have waited **250 ms** for copy A. With it, **23 ms.**

### When to send the second request

This is the design decision, and it has a lovely answer.

- **Hedge immediately**, always send to two: every query costs double. You would need twice the machines
- **Hedge after the p95**, here 15 ms: **by definition, only about 5% of requests are still waiting at that point.** So you send roughly 5% more requests

**About 5% extra load, in exchange for removing most of the tail.** The paper mentioned in the previous step reports an example from Google where hedging cut the 99.9th percentile of a fan-out read from 1,800 ms to 74 ms, with 2% more requests.

### The code is short

```python
async def hedged(shard, q, after=0.015):
    first = asyncio.create_task(shard.a.search(q))
    done, _ = await asyncio.wait({first}, timeout=after)
    if done:
        return first.result()

    second = asyncio.create_task(shard.b.search(q))
    done, pending = await asyncio.wait(
        {first, second},
        return_when=asyncio.FIRST_COMPLETED,
    )
    for t in pending:
        t.cancel()
    return done.pop().result()
```

*Ask A. If it answers within 15 ms, done. Otherwise ask B too, take whichever comes first and cancel the other.* (Production code also handles the case where the first to finish has failed.)

### Do the probability

It is satisfying to see why it is so effective. A request is now slow only if **both** copies are slow. If each is slow 1% of the time, independently:

> 0.01 × 0.01 = **0.0001**

The per-shard chance of a slow answer fell from 1 in 100 to **1 in 10,000.** And that is exactly the p99.99 that the previous step said we needed for a 100-way fan-out.

### The two rules in the callout

This technique can hurt you in two specific ways, and both are on the step.

**Only hedge requests that are safe to repeat.** Searching twice is harmless. **Charging a card twice because the first charge was slow is not.** Hedging belongs on reads, or on writes that are properly idempotent.

**Stop hedging when the system is overloaded.** Play it through. The cluster is saturated, so *everything* is slow, so *every* request passes its 15 ms mark, so *every* request is hedged. **Load doubles at the exact moment there is no capacity**, everything gets slower and you have built a retry storm with good intentions.

The guard is a budget:

```python
if hedges_in_last_10s > 0.05 * requests_in_last_10s:
    return await first        # no hedge: just wait
```

At most 5% extra load, ever. In normal times it is never reached, and in an overload it switches hedging off.

### A related trick

A variant worth knowing by name: **tied requests.** Send to two copies at once, each tagged with the other's address, and whichever *starts working* first tells the other to drop it from its queue. It avoids waiting for the 15 ms and avoids doing the work twice, at the cost of more coordination.

### When hedging will not help

If the slowness is **not independent**, a second copy is no faster: a query that is intrinsically expensive, such as a search for "the", is slow on every replica. Or all copies share the same overloaded disk. Hedging fixes bad luck. It does not fix bad queries.

### Reading the diagram

A new box beside shard 3: **replica of 3, labelled "hedge at p95".** Narrate the 250 ms incident again with it present, with times. How long does the search take now?

### What an interviewer will push on

*"How do you reduce the p99 of a read that fans out to many replicated shards?"* Hedged requests: after the p95 delay, send to a second replica and take the first response. Then state the two guards yourself, idempotent reads only and a cap on the hedge rate so it cannot amplify an overload.

> **New words**
> - **Hedged request:** a duplicate request sent to another replica when the first has not answered within a threshold.
> - **Hedge budget:** a cap on the share of traffic that may be hedged.
> - **Tied requests:** requests sent to two replicas that cancel each other once one begins processing.

### Check yourself

**1. You hedge at the p90 and not the p95. What changes?**
More requests are hedged, about 10% extra load, and slow ones are rescued a little earlier.

**2. Why must hedging be disabled or capped during an overload?**
When everything is slow, everything gets hedged, which adds load to a system that is slow because it has too much load.

## 4
### Do you need all of them?

Hedging got shard 3's answer from somewhere else. The second technique asks a more radical question: **what if we simply did not wait for shard 3?**

### Think about the product

A search for *paneer tikka* returns the best 10 recipes out of 400 million. Suppose one shard of the 200 never answers. **What has the user lost?**

That shard holds half a percent of the recipes. Perhaps one of the ten results would have come from it, and is replaced by the eleventh best.

Now put the two options to a person:

- **A:** perfect results in 250 ms
- **B:** results that are almost certainly identical, in 80 ms

**It is not close.** Nobody can tell that a recipe was missing. Everybody can feel 250 ms.

### Give the request a deadline

So the root decides in advance how long it is prepared to wait, and returns what it has when the time is up:

```python
async def search(q):
    tasks = [asyncio.create_task(s.search(q))
             for s in shards]
    done, pending = await asyncio.wait(
        tasks, timeout=0.080)

    for t in pending:
        t.cancel()

    hits = [t.result() for t in done if not t.exception()]
    return {
        "results": top10(hits),
        "coverage": len(hits) / len(shards),
    }
```

Replay the incident:

```
t = 0     ask 200 shards
t = 12    197 have answered
t = 40    199 have answered
t = 80    deadline. Shard 3 still silent
t = 80    reply with results from 199 shards (99.5%)
```

**The worst case is now 80 ms, by construction.** It no longer matters whether shard 3 takes 250 ms, 25 seconds or for ever.

### Set a floor

There must be a limit to this. Results from 199 shards are fine. **Results from 40 shards are misleading**, and returning them as if they were a search would be worse than an error. So the root has a minimum coverage, which is the other half of the label in the diagram, *98% is enough*:

| Shards that answered in time | Response |
|---|---|
| 200 | Full results |
| 196 to 199, at least 98% | **Return them**, marked partial |
| Fewer than 196 | Wait a little longer, or return an error. Something is wrong |

### Say that it is partial

The `coverage` field matters:

- **The UI** can show a quiet "some results may be missing", where that is appropriate
- **The cache must not store it.** Otherwise a half-second hiccup becomes an hour of worse results for everyone who searches the same words
- **Monitoring** should track the share of partial responses. If it goes from 0.5% to 15%, you have an incident that the latency graph, which still looks wonderful, will not show you

That last point is a good one to volunteer: **a deadline can hide a failing system by converting slowness into silent incompleteness.**

### Pass the deadline down

A refinement that separates good designs. When the root gives up at 80 ms, **what are the shards doing?** Still searching, for an answer nobody will read, using CPU that other queries need.

So the deadline travels with the request:

```python
await shard.search(q, deadline=now + 0.075)
```

And a shard that picks a request off its queue after the deadline has passed **drops it without doing the work.** gRPC supports this as standard. In a chain of services, each hop passes on the time that remains.

### When partial is not acceptable

The technique is only as good as the product's tolerance for it. Go through some cases:

| Request | Answer without a straggler? |
|---|---|
| Recipe search | **Yes** |
| A social feed assembled from many sources | **Yes** |
| A product page where the reviews are slow | **Yes.** Render without reviews |
| "Total balance across your five accounts" | **No.** A total missing one account is a wrong number |
| Checking a passenger against a no-fly list on many shards | **Absolutely not** |
| Permission checks | **No.** Fail closed |

The test: **is an incomplete answer a slightly worse answer, or a wrong one?**

### It composes with hedging

These are not alternatives. A production search does both, in one timeline: ask all shards at 0, **hedge** any shard still silent at 15 ms and **give up** on anything still silent at 80 ms. Hedging rescues most stragglers, and the deadline bounds the few it cannot.

### Reading the diagram

The root's label has had the answer on it since step 1: **deadline 80 ms · 98% is enough.** Two numbers, one for time and one for completeness. Decide what this root returns in each case: 199 shards by 80 ms. 120 shards by 80 ms. All 200 by 35 ms.

### What an interviewer will push on

*"One of your 50 backends for the home feed is down. What does the user see?"* The feed, without that source. Set a deadline, return what has arrived above a minimum coverage, mark the response partial and do not cache it. Alert on the partial rate so that the outage is still noticed.

> **New words**
> - **Deadline:** the point in time by which a response must be produced, after which the work is abandoned.
> - **Partial results:** a response assembled from only those sources that answered in time.
> - **Deadline propagation:** passing the remaining time to downstream calls so they can stop when it expires.

### Check yourself

**1. A search returned partial results because two shards were slow. Should the response go into the query cache?**
No. It would serve the degraded result to everyone else long after the shards have recovered.

**2. Would you use "answer without the stragglers" for computing a customer's invoice total?**
No. A total with missing parts is incorrect. Wait, retry or fail.

## 5
### Where do the slow ones come from?

The first two techniques work around slow responses. The third is to have fewer of them, and for that you need to know what they are. It is a surprisingly short list.

### The usual suspects

| Cause | What happens | Typical signature | Common fix |
|---|---|---|---|
| **Garbage collection** | The runtime pauses every thread to reclaim memory | Sharp spikes of 50 ms to 1 s, on one instance at a time | Tune or change the collector, allocate less, smaller heaps |
| **Compaction and background jobs** | The database merges files or a cron job starts | Slow periods aligned with disk activity or the clock | Rate-limit them, stagger them across replicas |
| **Noisy neighbours** | Something else on the same machine uses the CPU, disk or network | One host slow, its peers fine | CPU reservations, isolation, move the workload |
| **Cold caches** | A new instance or an evicted entry goes to disk | Slow straight after a deploy | Warm up before taking traffic |
| **Hot keys and big requests** | One shard gets far more work, or one customer has far more data | Always the same shard or tenant | Split the key, cap or paginate the query |
| **Queueing** | The request is fast and waits its turn behind others | Slowness that tracks traffic | **Headroom** |

The last row is the biggest and the least intuitive, so it gets a section.

### Why 90% busy is not "10% spare"

A supermarket checkout can serve one customer a minute. Customers arrive at random, on average one every two minutes, so the till is **50% busy.** You will usually wait a little or not at all.

Now they arrive on average every 1.1 minutes. The till is **90% busy.** It sounds as if it is coping with room to spare. **The queue is long and often very long**, because arrivals are random: whenever three people happen to come together, there is almost no idle time in which to catch up.

For a simple queue, the expected wait grows with `ρ / (1 − ρ)`, where ρ is utilisation. With requests that take 10 ms:

| Utilisation | Average time spent waiting | Total average latency |
|---:|---:|---:|
| 50% | 10 ms | 20 ms |
| 70% | 23 ms | 33 ms |
| 80% | 40 ms | 50 ms |
| 90% | **90 ms** | 100 ms |
| 95% | **190 ms** | 200 ms |
| 99% | **990 ms** | 1 second |

Read the jump from 80 to 95. **Fifteen points more utilisation made latency four times worse.** And these are averages: the tail is worse still.

This is why a service that is comfortable on Tuesday falls apart on Friday with 15% more traffic, and why the callout says to keep utilisation moderate. **Spare capacity is what you are paying for low p99 with.** A target of 50 to 70% at peak is common for latency-sensitive services.

### Find yours with a trace

In a real incident, do not reason from the table of suspects. **Look at a slow request.** Distributed tracing shows where its time went:

```
search  total 312 ms
├─ parse query            2 ms
├─ fan-out              304 ms
│   ├─ shard 1            9 ms
│   ├─ shard 2           11 ms
│   └─ shard 3          303 ms
│       ├─ queue wait   271 ms   ◀── here
│       └─ execute       32 ms
└─ merge                  6 ms
```

This one is not a slow query. It waited 271 ms to start. The fix is capacity or load balancing, and an afternoon spent optimising the search algorithm would have changed nothing. **Separating time spent waiting from time spent working is often the whole diagnosis.**

### Measure it properly

The second callout: quote percentiles. A few habits go with it.

- **Track p50, p95 and p99**, and p99.9 where fan-out is large
- **Never average percentiles.** The p99 of 10 servers is not the average of their 10 p99s. Aggregate the histograms and compute it
- **Measure where the user is.** A server that reports 40 ms may have left the request in a queue for 300 ms before it started its stopwatch
- **Break it down** by endpoint and by large customer. A good global p99 can hide one tenant for whom the product is unusable

### And reduce the fan-out itself

The last lever comes straight from the formula in step 2: **make n smaller.** Route a query only to the shards that could contain the answer, for example by partitioning recipes by cuisine. Precompute the home page and not assemble it from 30 calls. Cache the most common searches. A request that touches 10 shards and not 200 has a completely different tail.

### The answer in thirty seconds

> "With 200-way fan-out, a 1% per-shard tail hits 87% of queries, so I'd design for stragglers. Hedged reads to a second replica after p95, capped at 5% extra traffic. A propagated 80 ms deadline with partial results above 98% coverage, not cached and alerted on. And I'd keep shards around 60% utilised, because queueing delay climbs steeply past that. I'd track p99 end to end and use traces to see whether slow requests are waiting or working."

### Reading the diagram

The complete picture, with all three ideas in it: a hedge beside shard 3, a deadline on the root and a GC pause as the cause. For each of the three, say what it does about the 250 ms and what it costs.

### What an interviewer will push on

*"CPU is at 92% and p99 has tripled, but we're not at 100% yet. What is going on?"* Queueing. With random arrivals, waiting time rises with ρ/(1−ρ), so it is already around ten times the service time at 90%. Add capacity or shed load, and set the autoscaling target well below that.

> **New words**
> - **Garbage collection pause:** a period in which a runtime stops application threads to reclaim memory.
> - **Utilisation:** the fraction of time a resource is busy.
> - **Headroom:** capacity deliberately left unused to absorb bursts and failures.
> - **Distributed trace:** a record of the timed steps of one request across components.

### Check yourself

**1. A service takes 20 ms per request. At 50% utilisation it averages 40 ms including waiting. Using ρ/(1−ρ), what does it average at 90%?**
Waiting is 0.9 / 0.1 = 9 times the service time, so 180 ms of waiting and about 200 ms in total.

**2. Why is averaging the p99 values from ten servers wrong?**
A percentile is a property of the whole distribution. A few very slow requests on one server can decide the combined p99. Merge the histograms first.

**3. Name one way to reduce tail latency without making any single server faster.**
Any of: hedge to a replica, set a deadline and return partial results, reduce the fan-out or add headroom.
