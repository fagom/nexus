## 1
### 3:42 am

Checkout on your company's app begins failing for one customer in five. **How does anybody find out?**

Without monitoring: at 7:15, when someone in support opens a queue with 900 angry messages in it. With it: **at 3:45, a phone rings beside an engineer's bed, saying which service, which error and since when.** The difference is three and a half hours of lost orders.

The system that makes the phone ring is what we are designing. Prometheus, Datadog and Grafana's stack are versions of it.

### What a metric is

Start from the data, because its shape decides the design. A **metric** is a number, measured repeatedly, with a name and some labels:

```
http_requests_total{service="checkout", status="500", region="mumbai"}

  03:41:00   12
  03:41:15   13
  03:41:30   13
  03:41:45   61      ← something happened
  03:42:00  240
```

Three parts:

- **The name**: what is being measured
- **The labels**: key-value pairs saying *of what*
- **The points**: a timestamp and a value, every 15 seconds or so

One name with one exact combination of labels is a **time series.** Change any label, `region="chennai"`, and it is a different series. That definition seems pedantic now and becomes the centre of step 7.

### Scale

```
hosts and containers          200,000
series from each              ~750
active series                 150 million
scrape interval               15 seconds

points per second
  150,000,000 / 15            = 10 million
```

**Ten million points a second**, every second, day and night. A raw point is a timestamp and a float, 16 bytes, so:

> 10M × 16 bytes = 160 MB/s ≈ **14 TB a day**, before indexes or replicas

### The unusual shape of the workload

This is worth laying out, because it is why a normal database is the wrong tool:

| Property | Consequence |
|---|---|
| **Writes massively outnumber reads** | Optimise ingestion first |
| **Data arrives in time order** and is never updated | Append-only structures. No random updates |
| Consecutive values are very similar | **It compresses extraordinarily well** |
| Nearly all queries are about **the last few hours** | Keep recent data in memory |
| Old data is queried coarsely, *"traffic last year"* | **Downsample it** |
| Losing one point is harmless. **Losing the last five minutes during an incident is terrible** | Freshness and availability over perfection |

Each row becomes a design decision in a later step. Producing this table early is a strong move.

### Requirements

1. **Collect** metrics from all services and hosts
2. **Query** them, for dashboards, in a second or two
3. **Alert** on rules, within about a minute of a problem
4. **Stay up when everything else is failing**

Dwell on the fourth. **This system is needed most at the exact moment that the rest of the company's infrastructure is on fire.** If it shares a database, a network path or a deployment with the things it watches, it will be down when it is wanted. That requirement is unusual and it shapes steps 6 and 8.

Out of scope unless asked: logs and traces, which are the other two pillars of observability and have different storage needs.

### Push or pull?

A classic early question. How do the numbers get from a service to us?

| | **Pull** (Prometheus) | **Push** (Datadog, OTLP) |
|---|---|---|
| Who initiates | We fetch `/metrics` from each service every 15 s | Services send to us |
| We must know what exists | **Yes**, service discovery | No |
| "Is it alive?" | **Free**: a failed scrape is a signal | Silence is ambiguous |
| Short-lived jobs | Awkward: may finish between scrapes | **Natural** |
| Across firewalls | Harder | **Easier** |

Either is defensible. This design takes a push to a gateway, which scales simply and gives us **one front door at which to enforce limits.** That will matter a great deal.

### Reading the diagram

Two boxes: **services + hosts**, and an **ingest gateway** with a curious label, **cardinality limits.** You will not fully appreciate that label until step 7. For now, note that the very first component is already defending itself against its users.

### What an interviewer will push on

*"Design a system like Datadog."* Describe the data as labelled time series, estimate points per second and characterise the workload: append-only, write-heavy, highly compressible and queried mostly for recent data. Then say that the monitoring system must not depend on what it monitors.

> **New words**
> - **Metric:** a named numerical measurement recorded over time.
> - **Label:** a key-value pair attached to a metric to identify what it describes.
> - **Time series:** the sequence of points for one metric name and one exact set of label values.

### Check yourself

**1. 3 million active series are sampled every 30 seconds. How many points a second is that?**
100,000.

**2. How many time series is `requests{status}` if `status` takes 5 values and the service runs in 4 regions, with `region` also as a label?**
20. One for each combination of values.

## 2
### The worst moment to be slow

Think about **when** the most metrics arrive.

On a quiet afternoon, a steady 10 million points a second. Then a bad deploy goes out. Every service that calls checkout starts logging errors, **new error-labelled series appear**, autoscalers start hundreds of new containers, each with its own metrics, and crashing processes restart and report again.

**In two minutes, ingestion doubles or triples**, precisely because something is wrong. So the ingestion path has to be at its most reliable during a surge that is caused by an incident.

### What happens with a direct connection

Suppose the gateway writes straight into the database that stores series.

- The surge arrives and **the database slows**
- The gateway's requests to it take longer, so **its memory fills with points waiting to be written**
- The gateway starts timing out, so **every agent on 200,000 hosts retries**
- The retries double the load again
- **The dashboards go blank at 3:43**, one minute into the incident, and no alert fires because no data is arriving

We have built a monitoring system that fails when something happens. 

### Put a log in the middle

Between receiving and storing, place a **durable, partitioned log**, such as Kafka.

```
agents ──▶  gateway  ──▶  log  ──▶  ingesters
            (validate,    (hours     (store and serve)
             append,       of data)
             ack)
```

The gateway's job shrinks to something that stays fast under any load: **check the request, append it to the log and acknowledge.** An append to a log is a sequential write. It does not care whether the storage layer behind is healthy.

Now rerun 3:42. Points triple. **The log absorbs them.** The ingesters fall behind by ninety seconds, then catch up over the next ten minutes. If an ingester crashes entirely, its replacement **resumes from its position in the log** and nothing is lost.

It is a water tank between a river and a treatment plant. A flood raises the level in the tank, and the plant keeps running at its own speed.

### Partition by series

Kafka preserves order within a partition, and we would like all points of one series to reach the same ingester, in order. So the partition key is a hash of the series identity:

```python
def partition(tenant, name, labels, n):
    key = tenant + name + "".join(
        f"{k}={v};" for k, v in sorted(labels.items())
    )
    return stable_hash(key) % n
```

Note the `sorted`. `{region, status}` and `{status, region}` are the same series and must produce the same key.

### The other job: saying no

The gateway has a second responsibility, and it belongs here **because this is the last point at which refusing is cheap.** Once data is in the log, every downstream component must deal with it.

So, before appending:

- **Authenticate**, and attribute the data to a team
- **Rate limit per team.** One team's runaway script must not consume everyone's capacity
- **Reject points with absurd timestamps**, such as next year
- **Enforce a limit on the number of distinct series per team.** This is the *cardinality limit* on the gateway's label, and step 7 shows why it may be the most important line in the system

And when refusing, **say why, in the response and on a dashboard for that team.** Silently dropping metrics produces an engineer who believes their service is fine.

### Batch and compress on the way in

One practical note on efficiency. Agents do not send a request per point. **They collect for a few seconds and send one compressed batch** of thousands. Ten million points a second become perhaps a hundred thousand requests a second, which is an ordinary number.

### What about lag?

The log introduces one new risk, and it is worth naming yourself. **If the ingesters fall far behind, alerts are evaluated on stale data**, so a problem at 3:42 might alert at 3:52.

So consumer lag is a first-class metric of this system, with its own alert: **"the newest data we can query is more than 60 seconds old."** And alerting data can be given a priority path, or its own partitions, so that a flood of debug metrics from one team does not delay checkout's error rate.

### Reading the diagram

A new box between the gateway and whatever comes next: **durable log.** Draw two clocks next to the diagram: one for how fast data can arrive and one for how fast it can be stored. The box exists so that those clocks do not have to agree.

### What an interviewer will push on

*"Ingestion traffic triples during an incident. How does the system cope?"* A thin gateway validates and appends to a partitioned durable log, which absorbs the burst while ingesters consume at their own pace. Per-team limits stop one source from taking all capacity, and consumer lag is alerted on.

> **New words**
> - **Durable log:** an append-only, persistent queue from which consumers read at their own pace.
> - **Consumer lag:** how far behind the newest data a consumer is.

### Check yourself

**1. An ingester crashes and is replaced three minutes later. What happens to the points that arrived in between?**
They are in the log. The new ingester resumes from the last processed position and catches up.

**2. Why enforce per-team limits at the gateway and not at the storage layer?**
It is the cheapest place to refuse. After data is accepted into the log, every downstream component has to carry and process it.

## 3
### Where do the last two hours live?

Look at what people actually ask this system, at 3:45, with their heart racing:

- *Error rate on checkout, **last 30 minutes***
- *CPU of the payment pods, **last hour***
- *Did the deploy at 3:38 cause this? **Last two hours***

And what the alert rules ask, every 15 seconds: *is the error rate over 5%, **over the last five minutes**?*

**The overwhelming majority of reads are for very recent data.** That is convenient, because it suggests keeping recent data in the fastest place there is.

### Ingesters

The components that read from the log are called **ingesters**, and each one owns a set of series. For each series it owns, it keeps **the last couple of hours of points in memory.**

```python
memory = {
  'http_requests_total{service="checkout",status="500"}': [
      (1797478920, 12),
      (1797478935, 13),
      (1797478950, 13),
      (1797478965, 61),
      (1797478980, 240),
  ],
  # ... hundreds of thousands more series
}

def ingest(series, ts, value):
    memory.setdefault(series, Chunk()).append(ts, value)

def query(series, start, end):
    return memory[series].between(start, end)
```

A write is **an append to the end of an array.** A query for the last 30 minutes is **a read of the tail of that array.** No disk in either path.

### Does it fit?

Check, because "keep it in memory" is a claim that needs arithmetic.

```
150 million series
× 2 hours at 15-second resolution   = 480 points each
× ~1.5 bytes per point, compressed  
                                    ≈ 110 GB

× 3 replicas                        ≈ 330 GB
spread over 100 ingesters           ≈ 3.3 GB of points each
```

Plus per-series overhead for labels and indexes, which is often larger than the points. Call it a few tens of gigabytes per ingester. **Entirely feasible.** (The 1.5 bytes per point is step 4.)

### But memory forgets

An ingester restarts, for a deploy or a crash, and **its two hours are gone.** Two protections, and they do different jobs.

**A write-ahead log.** Before a point goes into memory, it is appended to a file on the ingester's disk. On restart, **the file is replayed** and memory is rebuilt.

```python
def ingest(series, ts, value):
    wal.append(series, ts, value)     # 1. survive a crash
    memory[series].append(ts, value)  # 2. serve queries
```

**Replication.** Replay takes minutes, and during those minutes the series on that ingester would be unqueryable, **possibly including checkout's error rate, during the incident.** So each series is held by **three ingesters, in different zones.**

```
checkout errors  →  ingester 12 (zone a)
                    ingester 47 (zone b)
                    ingester 88 (zone c)
```

Any one can die, restart or be in the middle of a deploy, and queries and alerts carry on from the other two.

Put together:

| Failure | Saved by |
|---|---|
| The process crashes and restarts | **The write-ahead log** |
| The machine is destroyed, disk and all | **The other two replicas** |
| A zone loses power | Replicas in **other zones** |
| All three lost at once | Replay from the durable log in step 2 |

### Reading from three

With three copies, a query asks all three and **merges the answers, deduplicating points by timestamp.** If one replica missed a few seconds while restarting, the others fill the gap. There is no need for careful consensus here: the points are immutable facts, and the union of what the replicas saw is the best available answer.

### Finding the right series

One more structure lives in the ingester, and interviewers sometimes ask. A dashboard does not name series exactly. It says *all series where `service="checkout"` and `status="500"`*, which might be 400 of them.

So the ingester keeps an **inverted index from label to series ids**, the same structure as a search engine:

```
service=checkout  →  {3, 9, 14, 88, 102, …}
status=500        →  {9, 14, 77, 102, …}

both              →  {9, 14, 102}      intersect the two sets
```

### Reading the diagram

A new box: **ingesters, memory + WAL**, fed by the durable log. The two words in the label protect against two different things. Say which. Then kill one ingester at 3:44 and describe what the on-call engineer's dashboard does. (Nothing at all.)

### What an interviewer will push on

*"How do you serve queries on recent data quickly?"* Ingesters keep the last hour or two of each series in memory, with a write-ahead log for restarts and three-way replication across zones for machine loss. Queries select series through an inverted index on labels and merge replica results.

> **New words**
> - **Ingester:** a component that receives points, holds recent series in memory and later persists them.
> - **Write-ahead log (WAL):** an append-only file recording changes before they are applied in memory, used for recovery.

### Check yourself

**1. Why have both a write-ahead log and replication?**
The log restores an ingester's data after a restart. Replication keeps the data available during the restart and survives the loss of the machine itself.

**2. A query asks for all series with `region="mumbai"` and `status="500"`. How are they found without scanning every series?**
By intersecting the posting lists for those two labels in an inverted index.

## 4
### Fourteen terabytes a day

Memory holds two hours. Engineers would like to keep a year, because one day someone will ask *"was checkout this slow last Diwali?"*

At 16 bytes a point, 10 million points a second, a year is **5 petabytes.** This step makes it roughly a hundred times smaller, with two ideas that are a pleasure to understand.

### Idea 1: the data is extremely repetitive

Look at what one series actually contains, over a minute:

```
timestamp     value
1797478920    4821
1797478935    4821
1797478950    4823
1797478965    4823
1797478980    4824
```

Sixteen bytes per row, and it is almost all redundant. Take the two columns separately.

**Timestamps.** They go up by 15, every time. So do not store them. Store the first one, the gap and then **how much the gap changed**:

```
raw        1797478920  1797478935  1797478950  1797478965  1797478980
gaps                +15         +15         +15         +15
change in gap                     0           0           0
```

A run of zeros. **Each can be stored in a single bit**, meaning "same as last time". This is **delta-of-delta** encoding.

**Values.** They barely move, and often do not move at all. So store each value as **its difference from the previous one**, using an XOR of the bits. An unchanged value XORs to zero, **one bit again.** A small change produces a few meaningful bits.

These two tricks together are the scheme Facebook published for their **Gorilla** time series database. Their reported result: **about 1.37 bytes per point, down from 16.** It is why this lesson says about 1.5 bytes.

```
a year, raw           ≈ 5 PB
a year, compressed    ≈ 450 TB
```

### Where compressed data goes

Every couple of hours, each ingester takes the data it has held in memory, **compresses it into an immutable file called a block** and uploads it to object storage. Then it frees the memory.

```
object storage
  blocks/2026-12-17/00-02/  chunks + label index   
  blocks/2026-12-17/02-04/  chunks + label index
  blocks/2026-12-17/04-06/  chunks + label index
```

Object storage suits this perfectly: **the data never changes**, it is read in large pieces, it is cheap and it is extremely durable. A query for last Tuesday opens only the blocks whose time range overlaps last Tuesday.

A background **compactor** merges small blocks into larger ones and removes the duplicate copies that three replicas produced.

### Idea 2: nobody needs old data at full resolution

Now ask the Diwali question properly. *Checkout latency, last 12 months*, on a graph that is **1,500 pixels wide.**

At 15-second resolution, a year of one series is **2.1 million points.** There are 1,500 pixels to draw them in. **We would read, transfer and process 1,400 points for every pixel on the screen.**

So as data ages, store summaries of it. This is **downsampling.**

| Age | Resolution kept | Points per series per day |
|---|---|---:|
| Up to 2 weeks | 15 seconds | 5,760 |
| 2 weeks to 6 months | **5 minutes** | 288 |
| 6 months to 2 years | **1 hour** | **24** |

A further factor of twenty to a few hundred on old data, and **year-long graphs become fast**, which matters as much as the storage.

### What you must keep when you summarise

There is a trap here and it is a good one to know. Suppose we downsample to 5 minutes by **taking the average.** At 03:42, latency spiked to 9 seconds for 20 seconds. **Average that into five minutes and it disappears.** Six months later, the incident is invisible.

So each downsampled point keeps several aggregates:

```python
def downsample(points):
    values = [v for _, v in points]
    return {
        "min":   min(values),
        "max":   max(values),
        "sum":   sum(values),
        "count": len(values),
    }
```

`max` preserves the spike, and `sum` with `count` gives a correct average later. For the same reason, **never store a p99 and average it afterwards**: the average of percentiles is not a percentile. Latency is stored as **histograms**, counts of requests per bucket, which can be added together and then queried for any percentile.

### Retention is a product decision

Finally, deletion is easy, because blocks are organised by time: **dropping data older than two years is deleting files.** How long to keep what, and at which resolution, is a conversation about cost with the people who use it. Offering it as a per-team setting, with the price shown, works well.

### Reading the diagram

A new box: **blocks, compressed · downsampled**, after the ingesters. Each word in its label is one of the two ideas. Follow a single point from 03:42 today: where it is in one minute, in three hours and in eight months, and what it looks like each time.

### What an interviewer will push on

*"How do you store years of metrics affordably?"* Compress with delta-of-delta timestamps and XORed values to about 1.5 bytes a point, write immutable blocks to object storage and downsample with age, keeping min, max, sum and count. Mention that percentiles need histograms.

> **New words**
> - **Delta-of-delta encoding:** storing the change in the interval between timestamps, which is usually zero.
> - **Block:** an immutable file containing compressed data for a range of time.
> - **Downsampling:** replacing fine-grained points with summaries over longer intervals.

### Check yourself

**1. Why do timestamps sampled at a fixed interval compress so well?**
The gap between them is constant, so the change in the gap is zero and can be stored in about one bit.

**2. A team downsamples by storing only the hourly average of CPU usage. What will they be unable to see later?**
Short spikes to high usage, which the average smooths away. Keeping the maximum preserves them.

## 5
### One graph, two places

At 3:47 the on-call engineer opens a dashboard and asks for: **checkout error rate, last 6 hours.**

Look at where the answer is. **The last two hours are in the ingesters' memory. The four hours before that are in blocks in object storage.** Neither place has the whole graph.

The engineer should not need to know that. So there is a component whose job is to hide it: the **query service.**

### What it does with that request

```
query: rate(http_errors{service="checkout"}[6h]),  21:47 → 03:47

1. split the time range
     21:47 ─────────── 01:47   old    →  blocks in object storage
     01:47 ─────────── 03:47   recent →  ingesters

2. fetch both, in parallel

3. merge the series, deduplicate where the two overlap

4. compute rate() over the joined points

5. reduce to about one point per pixel, and return
```

In code, the skeleton is short:

```python
async def query(expr, start, end, step):
    split = now() - INGESTER_WINDOW
    parts = []
    if end > split:
        parts.append(ingesters.select(
            expr.selector, max(start, split), end))
    if start < split:
        parts.append(blocks.select(
            expr.selector, start, min(end, split),
            resolution=choose_resolution(step)))

    series = merge(await asyncio.gather(*parts))
    return evaluate(expr, series, step)
```

Note `choose_resolution(step)`. A request for a year, drawn at one point every six hours, **reads the 1-hour downsampled data** and never touches the raw points.

### Why dashboards are harder than they look

A single graph is easy. The load comes from how dashboards are used.

A team's dashboard has **30 panels.** It refreshes every **15 seconds.** It is displayed on a TV in the office and open in **40 engineers' browsers**, and during an incident all 40 are staring at it.

> 40 viewers × 30 panels ÷ 15 s = **80 queries a second, from one dashboard**, and they are all the same 30 queries

Three measures take care of most of it:

- **Cache results.** The identical query with the identical time step has the same answer for everybody. One execution serves 40 viewers
- **Cache the past.** For a 6-hour graph refreshing every 15 seconds, **5 hours 59 minutes of it has not changed.** Cache the old part and compute only the newest slice
- **Precompute expensive expressions.** If a panel aggregates 20,000 series into one line, run that aggregation continuously as a **recording rule** and store the result as a new, single series. The dashboard reads one series in place of 20,000

### Protect it from one bad query

And then someone types this into the explore box, at 3:52, a little panicked:

```
sum(http_requests_total) over the last 2 years, at 15s resolution
```

**It asks to read every request series for every service for two years at full resolution.** Unchecked, it will consume the query service's memory and take down everybody's dashboards, including the ones being used to fix the incident.

So every query has limits:

| Limit | Example |
|---|---|
| Series touched | 100,000 |
| Points returned | 2 million |
| **Time to run** | 30 seconds |
| Concurrent queries per user | 10 |

A query over the limit fails with a message that says **which** limit and how to narrow it. And per-team fairness, so that one team's dashboards cannot starve another's.

### Keep alerts out of this path

One architectural point to plant before the next step. **Alert rules should not be served by the same query path as humans' dashboards.** If they are, then the expensive query above can delay the evaluation of *"is checkout down?"* The diagram already shows it: alerting will get its own arrow, from the ingesters.

### When part of the answer is missing

During a bad incident, object storage might be slow. The query service should then **return the recent part, with a visible warning that older data is unavailable**, and not fail the whole graph. At 3:47, the last two hours are what matters.

What it must never do is **return partial data that looks complete.** A graph that silently drops half the hosts shows traffic falling by 50%, and sends an engineer hunting for a problem that does not exist.

### Reading the diagram

Two new boxes: **query service** and **dashboards.** The query service has **two arrows coming into it**, one from the ingesters and one from the blocks. That pair of arrows is the step. Ask for a 6-hour graph and say what travels along each.

### What an interviewer will push on

*"A dashboard shows the last 24 hours. Walk me through the query."* The query service splits the range, reads recent data from ingesters and older data from blocks at a suitable resolution, merges and deduplicates and evaluates the expression. Add result caching for shared dashboards and limits on query cost.

> **New words**
> - **Query service:** the component that answers queries by combining recent in-memory data with historical stored data.
> - **Recording rule:** a query evaluated continuously whose result is stored as a new series for fast reading.

### Check yourself

**1. Why split a 6-hour query into a recent part and an older part?**
They live in different places: recent points in ingester memory and older points in blocks in object storage.

**2. A dashboard panel aggregates 50,000 series and is viewed constantly. What would you do?**
Create a recording rule that computes the aggregate continuously, so the panel reads a single precomputed series.

## 6
### Nobody was looking at the dashboard

It was beautiful. It showed checkout's error rate climbing from 0.2% to 20% at 3:42. **Everyone was asleep.**

Dashboards are for when you already know something is wrong. **Alerting is what tells you**, and it is the part of the system on which the company actually depends.

### A rule

An alert is a query, a condition and a patience:

```yaml
alert: CheckoutErrorsHigh
expr: |
  rate(http_requests_total{service="checkout",status=~"5.."}[5m])
  /
  rate(http_requests_total{service="checkout"}[5m])
  > 0.05
for: 3m
labels:
  severity: page
  team: payments
annotations:
  summary: "Checkout is failing {{ $value | humanizePercentage }} of requests"
  runbook: "https://wiki.internal/runbooks/checkout-errors"
```

Read it aloud. *If more than 5% of checkout requests are failing, and that has been true for 3 minutes, wake up someone on the payments team, and hand them the instructions.*

Each line is a decision:

- **A ratio, and not a count.** 500 errors is a disaster at 4 am and nothing during a sale
- **`for: 3m`.** A 20-second blip during a deploy should not wake a human
- **`team`** decides who
- **The runbook link**, because at 3:45 nobody thinks well

### The life of an alert

A rule evaluator runs every rule every 15 seconds or so, and each alert is a small state machine:

```
             condition true           still true after 3m
  inactive ─────────────────▶ pending ────────────────────▶ firing ──▶ page
      ▲                          │                             │
      └──────────────────────────┘                             │
           condition false again                               │
      ◀────────────────────────────────────────────────────────┘
                              resolved
```

### The path it runs on

This is the architectural point of the step. **Alert rules read from the ingesters, directly.**

Think about what would otherwise be in the path: the query service that dashboards share, its cache, object storage. Every one of those is a way for *"is checkout down?"* to go unanswered. Nearly all alert rules look at the last few minutes, **and the last few minutes are already in ingester memory, replicated three times.**

> **The path from a problem to a page should have as few components in it as possible.**

The same thinking says: the evaluator has its own capacity, separate from dashboards, and it is replicated.

### From firing to a phone

A firing alert does not go straight to a pager. Imagine the database for checkout fails. **Within a minute, 400 alerts fire**: every service that calls it, every pod of each, latency and errors for both. Sending 400 pages at 3:45 is its own disaster.

So a router sits between, and does four things:

| It | Example |
|---|---|
| **Groups** | 400 alerts about one outage become **one page**: "checkout-db: 400 alerts firing" |
| **Deduplicates** | Three replicated evaluators all fire the same alert. **One notification** |
| **Inhibits** | If "database down" is firing, **suppress** "checkout latency high" |
| **Silences** | During planned maintenance, stay quiet, **until a stated end time** |

Then it delivers to whoever is on call for `team: payments`, and **if they do not acknowledge in 5 minutes, it escalates** to the next person.

### Alert on what users feel

A point of judgement that distinguishes experienced answers. There are thousands of things that *could* have a threshold: CPU over 80%, a disk at 70%, a pod restart. **A system that pages on all of them trains its engineers to ignore it**, and the real alert at 3:42 is the ninth of the night.

So pages are reserved for **symptoms**: requests failing, requests slow, payments not completing. Causes, such as high CPU, go on dashboards for the person who has been woken up. The sharper version is alerting on **how fast the error budget is being spent**, from the SLO lesson.

A useful test for any rule that pages: **is there something a human must do about it now?** If not, it is a ticket or a graph.

### Who monitors the monitoring?

The callout, raised here and finished in step 8. Suppose the rule evaluator crashed at 2 am. At 3:42 checkout fails, **and nothing happens at all.** No alert looks exactly like no problem. So two things exist outside all of this: **a small independent system** that watches the monitoring stack, and **a dead man's switch** that pages if this stack stops reporting that it is alive.

### Reading the diagram

Two new boxes: **alert rules** and **on-call**, with an arrow labelled *page.* Look carefully at where the arrow into alert rules comes from: **the ingesters, and not the query service.** Explain that choice, and you have explained the step.

### What an interviewer will push on

*"Design the alerting part."* Rules are evaluated every few seconds against recent data in the ingesters, with a duration before firing. Firing alerts go to a router that groups, deduplicates and inhibits them and pages the owning team with escalation. Alert on user-facing symptoms, and monitor the alerting itself from outside.

> **New words**
> - **Alert rule:** a condition on metrics that, if true for a set time, raises an alert.
> - **Inhibition:** suppressing an alert because a more fundamental related alert is already firing.
> - **Alert fatigue:** engineers ignoring alerts because too many are unimportant.

### Check yourself

**1. A rule has `for: 5m`. The condition is true for 3 minutes and then false. Is anyone paged?**
No. The alert was pending and returns to inactive without firing.

**2. A network switch fails and 600 alerts fire in a minute. Which component keeps the on-call engineer from receiving 600 pages?**
The alert router, through grouping and inhibition.

## 7
### One innocent line of code

On a Wednesday afternoon, a developer wants to debug why some customers see slow checkouts. They add a label to an existing metric:

```diff
  REQUEST_TIME.labels(
      service="checkout",
      endpoint=endpoint,
      status=status,
+     user_id=request.user.id,
  ).observe(duration)
```

It passes review. It deploys at 4:10. **At 4:31, monitoring for the entire company goes down.**

### Do the multiplication

Recall the definition from step 1: **every distinct combination of label values is a separate time series.**

Before the change:

```
endpoint   20 values
status      5 values
pods       50

20 × 5 × 50                  =      5,000 series
```

After it, with two million customers:

```
endpoint   20
status      5
pods       50
user_id     2,000,000

20 × 5 × 50 × 2,000,000      = up to 10,000,000,000 series
```

Not every combination will occur. **In the first twenty minutes, about 40 million did**, on top of a system sized for 150 million across the whole company, and the number was still climbing.

### Why series hurt more than points

This is the insight to be able to explain. The system handles 10 million points a second happily. **Why should new series be so much worse?**

Because a point for an existing series costs **about 1.5 bytes appended to an array.** A **new series** costs:

- An entry in the ingester's memory map, with all its label strings: **hundreds of bytes to a few kilobytes**
- **Entries in the inverted index**, for every label
- Its own compression state, its own chunk
- And it is **replicated three times**, and later written into every block's index

So 40 million new series is on the order of **100 GB of new memory, demanded from the ingesters in twenty minutes.** They run out of memory and are killed. They restart and **replay their write-ahead logs, which contain the same 40 million series**, and are killed again. It is a crash loop that does not end by itself.

And every team's metrics lived on those ingesters. **So nobody has dashboards, and no alerts fire**, for anything.

### The word for this

The number of distinct series is called **cardinality**, and this failure is a **cardinality explosion.** The callout says it plainly: *this is the most common way monitoring breaks.* Naming it unprompted is one of the clearest signs of having operated such a system.

The labels that cause it have a recognisable smell. **Anything whose set of values is unbounded**:

| Safe as a label | **Never a label** |
|---|---|
| `status`, `method` | **`user_id`** |
| `region`, `zone` | **`request_id`**, `trace_id` |
| `endpoint`, as a route template: `/orders/{id}` | **The raw URL**: `/orders/8812` |
| `plan`: free, pro | **`email`**, `ip_address` |
| `error_type`: timeout, refused | **The error message text** |

The test: *could I write down all the values this will ever take, on one page?*

### Limit at the door

The defence belongs in the **gateway**, which is why that box has carried the label *cardinality limits* since the first step. It keeps an approximate count of active series per team and per metric, and **refuses new series beyond a limit, while continuing to accept points for existing ones.**

```python
def admit(team, series):
    if active.contains(team, series):
        return True                       # existing: always fine

    if active.count(team) >= limit[team]:
        reject_metric.inc(team=team, metric=series.name)
        return False                      # new, and over budget

    active.add(team, series)
    return True
```

Replay Wednesday with that in place. At 4:11, the checkout team's new series hit their limit of 500,000. **Their new `user_id` series are refused. Their existing metrics keep flowing, their alerts keep working and every other team notices nothing.** At 4:12 the team receives: *"Your service is creating series with label `user_id`. New series are being dropped."* They revert the line.

The blast has shrunk from a company-wide outage to one team's afternoon. (The count can be kept cheaply with a HyperLogLog, a structure for estimating distinct counts in a few kilobytes.)

### And give them the right tool

The developer's question was legitimate: *which customers see slow checkouts?* **It is simply not a metrics question.**

- **Metrics** answer *how many, how fast, what share.* Bounded labels
- **Logs** answer *what happened to this request.* A user id in a log line is completely fine
- **Traces** answer *where did this request spend its time*

A good platform answer pairs the limit with that guidance, and with **exemplars**: a few sample trace ids attached to a histogram bucket, so that one can click from "p99 is 4 seconds" to an actual slow request.

### Reading the diagram

No new boxes. Go back to the label that has been on the gateway since step 1: **cardinality limits.** Now run the Wednesday deploy through the diagram twice, once without that label and once with it, and say which boxes are down in each.

### What an interviewer will push on

*"A team adds `user_id` as a label. What happens?"* A cardinality explosion: every user becomes a new series, each with memory and index cost, and the ingesters can run out of memory and crash-loop. Enforce per-team series limits at the gateway, keep unbounded identifiers out of labels and put them in logs or traces.

> **New words**
> - **Cardinality:** the number of distinct time series, determined by the combinations of label values.
> - **HyperLogLog:** a small probabilistic data structure that estimates the number of distinct items.
> - **Exemplar:** a reference to a specific trace attached to an aggregated metric.

### Check yourself

**1. A metric has labels with 10, 4 and 25 possible values. What is its maximum cardinality?**
1,000 series.

**2. When a team hits its series limit, why keep accepting points for its existing series?**
Those are what its current dashboards and alerts depend on. Refusing only new series contains the problem without blinding the team.

## 8
### A quiet night

It is 9 am. The on-call engineer says: *"Lovely. Not a single page all night."*

Checkout was down from 1:50 to 6:30. **The monitoring system's alert evaluator had crashed at 1:12.**

This is the last problem, and it is a philosophical one with practical answers. **For a system whose output is usually silence, broken and healthy look identical.**

### Failure 1: the monitor shares a fate with what it watches

Look at how the outage could have been built in. Suppose the monitoring stack:

- runs on **the same Kubernetes cluster** as checkout. The cluster fails, and takes the alerting with it
- uses **the company's internal DNS.** DNS fails, and the evaluator cannot resolve the pager
- authenticates through **the company's login service.** It fails, and nobody can open a dashboard
- is deployed by **the same pipeline.** A bad base image goes to both at once

Each is an ordinary, sensible reuse of infrastructure, and each means that **the outage and the loss of visibility arrive together.** There are famous public examples of engineers unable to diagnose an outage because their internal tools depended on the thing that was out.

So the first answer in the callout: **run it apart from what it watches.**

| Dependency | Ordinary service | **Monitoring** |
|---|---|---|
| Cluster | The shared one | **Its own** |
| Region | Same as the product | **A different one** |
| DNS and auth | Internal | **As few as possible, with a break-glass login** |
| Deploys | Together with everything | **Staggered, separately** |
| Path to the pager | Via internal services | **Direct** |

### Failure 2: nothing arrives, and nothing is wrong

Now a subtler one. The alert is:

```
error_rate{service="checkout"} > 0.05
```

Checkout crashes completely. **It is not running, so it reports no metrics at all.** What is `error_rate`?

It is not 100%. **It is nothing.** There are no points. And "no data" is not greater than 0.05, **so the condition is false, and the alert does not fire.** The worse the outage, the quieter the alert.

The second callout: **missing data must alert, and not look healthy.** So pair the rule with one about absence:

```yaml
- alert: CheckoutMetricsMissing
  expr: absent(http_requests_total{service="checkout"})
  for: 5m
  labels: { severity: page }

- alert: CheckoutNoTraffic
  expr: rate(http_requests_total{service="checkout"}[10m]) == 0
  for: 10m
  labels: { severity: page }
```

*Page if checkout has stopped reporting. Page if checkout is reporting and nobody is checking out.* The second catches the case where the service is fine and a broken button means that no requests reach it.

### Failure 3: the alerting itself is dead

The 1:12 crash. No rule can catch this, **because the thing that evaluates rules is what stopped.**

The answer is an old idea from railways, the **dead man's switch**: a control that triggers when the driver *stops* doing something.

1. Create an alert that is **always firing**, on purpose
2. Route it to a small service **outside** the company's infrastructure, which expects to hear from it every minute
3. **If that service hears nothing for five minutes, it pages a human**

```
our monitoring  ── "I'm alive" every 60 s ──▶  external watcher
                                                     │
                                            silent for 5 min?
                                                     │
                                                     ▼
                                        page: "Monitoring is down.
                                               You are blind."
```

Because the heartbeat travels through the evaluator, the router and the outbound path, **its arrival proves that the whole chain works.** If any link breaks, the heartbeat stops and someone is told. At 1:17 that night, a phone would have rung.

### Failure 4: the page does not reach the person

The last link. The alert fired, the router sent it **and the engineer's phone was on Do Not Disturb.** So: escalate to a second person if it is not acknowledged in five minutes, then a third. And **test the whole path on a schedule**, with a real test page every week, since an integration token that expired in March will otherwise be discovered in December at 3 am.

### The principle

It is worth extracting, because it applies to backups, to cron jobs and to the reconciliation job in the payments lesson:

> **For anything whose job is to speak up when there is a problem, alert on its silence.**

### The whole answer, in one minute

> "Services push batched metrics to a gateway that authenticates and enforces per-team cardinality limits, then appends to a durable log that absorbs incident-time bursts. Ingesters hold the last couple of hours in memory with a WAL and three replicas, and flush compressed blocks to object storage, downsampled with age. A query service merges both for dashboards. Alert rules read directly from the ingesters and page through a router that groups and deduplicates. The stack runs apart from what it watches, missing data alerts and an external dead man's switch pages if the alerting stops."

### Reading the diagram

The complete system. Choose any box and imagine it silently dead for six hours. **Who finds out, and how?** Do it for the gateway, an ingester and the alert rules. If for any box the answer is "nobody", you have found the next alert to write.

### What an interviewer will push on

*"Who monitors the monitoring system?"* A small independent system outside it, plus a dead man's switch: an always-firing alert sent to an external service that pages if it stops arriving. Also run the stack in separate failure domains, and alert on absent data, since a dead service emits nothing.

> **New words**
> - **Dead man's switch:** a mechanism that raises an alarm when an expected regular signal stops.
> - **Shared fate:** two systems depending on the same component, so that they fail together.

### Check yourself

**1. A rule pages when a service's error rate exceeds 5%. The service crashes entirely. Why might nobody be paged?**
A crashed service emits no data, and the condition on missing data is not true. A separate rule for absent metrics is needed.

**2. How does an always-firing alert help detect failures?**
It exercises the whole alerting path continuously. An external watcher pages when it stops arriving, which means some part of the path has broken.

**3. Why should the monitoring stack not run on the same cluster as the services it watches?**
A cluster failure would take out the services and the means of noticing and diagnosing the failure at the same time.
