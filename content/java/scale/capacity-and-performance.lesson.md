---
title: How many cooks for 800 guests?
level: advanced
minutes: 11
summary: "The caterer doesn't plan for the average of the evening but for the half hour after the baraat. How to get from expected traffic to a number of instances, with one formula, a load test and a reserve, so that you can defend it in the meeting."
outcomes:
  - Calculate from users to requests at peak
  - Apply Little's law
  - Find the smallest bottleneck
  - Plan a reserve for the failure of a zone
key_points:
  - Plan for the peak, not for the average.
  - In progress = rate × duration. This one formula sizes pools, threads, instances.
  - The narrowest place determines the capacity of the whole.
  - Beyond 70 to 80% load, waiting times shoot up.
  - The rest must be able to carry the load if a zone drops out.
references:
  - {kind: article, title: "Little's Law", url: "https://brooker.co.za/blog/2018/06/20/littles-law.html", source: Marc Brooker, minutes: 7, why: "Why this formula is so useful in operation, from an AWS engineer."}
  - {kind: docs, title: "About Pool Sizing", url: "https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing", source: HikariCP, minutes: 10, why: "Why smaller connection pools are often faster."}
  - {kind: article, title: "Addressing Cascading Failures", url: "https://sre.google/sre-book/addressing-cascading-failures/", source: Google, minutes: 30, why: "What happens if the reserve's missing, and how to test it."}
  - {kind: code, title: "HdrHistogram", url: "https://github.com/HdrHistogram/HdrHistogram", source: Gil Tene, minutes: 8, why: "Recording latencies correctly, including the correction for \"coordinated omission\"."}
interview:
  - q: How many instances do you need for 2,000 requests per second?
    level: advanced
    a: "First: is that the peak? Then a load test on one instance, up to the point where the 99th percentile crosses my target, say 400 per second. Of that I use 70 percent, so 280. 2,000 through 280 is 8. For the failure of one of three zones, the other two must carry it alone, so 4 per zone, 12 altogether. And then I check what's behind it: 12 instances times pool size must fit the database."
  - q: What's coordinated omission?
    level: advanced
    a: "A load generator that waits for each answer before it sends the next stops measuring precisely when the system hangs. With a pause of 10 seconds, it records one slow request instead of the thousands that would've come in this time. The percentiles look much too good. So I use tools with a fixed arrival rate, such as wrk2, k6 with constant-arrival-rate or Gatling's open model."
---
A caterer, a wedding, 800 guests, four hours. On average that's 200 plates an hour. Three cooks would be enough.

Then the baraat arrives, and **600 guests want to eat within 30 minutes**. That's 1,200 plates an hour. Six times the average. With three cooks, there's hungry family standing at the buffet, and *that's* what people will talk about for ten years.

They plan for these 30 minutes. For services it's the same.

## Step 1: The peak

:::order
prompt: "From users to requests"
items:
  - "2 million users per day"
  - "× 20 requests each = 40 million per day"
  - "÷ 86,400 seconds = 463 per second on average"
  - "× 4 for the evening peak = about 1,850"
  - "+ reserve for growth: 2,000 per second"
why: "The factor for the peak comes from your curves. No curves? 3 to 5 is a usable assumption for apps in one time zone. For sales and cricket: ask."
:::

## Step 2: One formula

> **in progress = arrival rate × duration**

In a shop, 2 customers come in per minute, and each stays for 10. So on average there are 20 in the shop. Always true, regardless of the order in which they come. That's **Little's law**.

```java
double inFlight(double perSecond, double seconds) { return perSecond * seconds; }
inFlight(2000, 0.05)                       // 100.0 requests at the same time in the whole system
inFlight(2000, 0.005)                      // 10.0 database connections busy, at 5 ms per query
inFlight(2000, 0.5)                        // 1000.0  if the requests suddenly take 500 ms
```

The third line is the dangerous one. The traffic is the **same**, but if a dependency gets slower, ten times as many pile up. That's why services fall over without a single extra user.

:::quiz
questions:
  - q: "20 connections, each query occupies one for 10 ms. How many queries per second are possible at most?"
    options: ["200", "20", "20,000", "2,000: 20 / 0.01"]
    answer: 4
    why: "The formula turned round: rate = in progress / duration. And if a transaction holds the connection for 100 ms because of a call in the middle, it's only 200."
  - q: "One instance manages 400 per second, with a CPU at 100% and a 99th percentile of 3 s. With which number do you plan?"
    options: ["400", "3", "The number at which the percentile is still within the target, minus a reserve. Perhaps 250", "800"]
    answer: 3
    why: "The maximum isn't a working point. A car isn't driven at the red line either."
:::

## Step 3: Why not to 100%

The fuller, the longer the queue. And not evenly, but suddenly:

:::bars
title: "Average duration of a request that takes 10 ms by itself"
unit: ms
caption: "Simplest queueing model (M/M/1): duration = 10 / (1 − load). Real systems with several cores are kinder, the shape's the same."
items:
  - {label: "50% load", value: 20}
  - {label: "70%", value: 33}
  - {label: "80%", value: 50}
  - {label: "90%", value: 100}
  - {label: "95%", value: 200}
:::

From 80 to 95% is only a little more traffic, but four times the waiting time. So plan for 60 to 70%.

## Step 4: Find the narrowest place

:::slides
title: Capacity of the chain
nodes:
  l: lb 0,1.4 Load balancer | 50,000/s
  a: server 4.6,1.4 8 instances | 2,240/s
  p: lock 9.2,1.4 Connections | 1,600/s
  d: db 13.8,1.4 Database | 6,000/s
frames:
  - title: "How much does it manage?"
    text: "Not the average, not the sum. **1,600**, the smallest number on the way."
    links: ["l -> a", "a -> p", "p -> d"]
    hot: [p]
  - title: "More instances?"
    text: "16 instead of 8: still 1,600. Paid for twice as much, gained nothing."
    links: ["l -> a", "a -> p", "p -> d"]
    hot: [a]
  - title: "Widen the narrowest"
    text: "Hold connections for a shorter time, or some more of them. Then the next-narrowest place is: the instances, at 2,240. It never ends, it only moves."
    links: ["l -> a", "a -> p", "p ~> d"]
    hot: [p]
:::

## Step 5: One zone drops out

```java
int instances(double peak, double perInstance, double load, int zones) {
    int needed = (int) Math.ceil(peak / (perInstance * load));       // enough for the peak
    int perZone = (int) Math.ceil(needed / (double) (zones - 1));    // the others carry it alone
    return perZone * zones;
}
instances(2000, 400, 0.7, 3)               // 12
instances(2000, 400, 0.7, 2)               // 16
```

8 would be enough if nothing ever happened. With three zones it's 12, with two 16: each half has to be able to do everything. More zones make the reserve cheaper.

"Doesn't autoscaling do that?" It needs a few minutes: notice, start, warm up. For the evening peak, fine. For the failure of a zone or the minute after the final, no.

:::sort
prompt: "Autoscaling or have it ready?"
buckets: [Autoscaling, Have it ready]
items:
  - {text: "More traffic every evening, slowly over two hours", into: Autoscaling, why: "Enough time."}
  - {text: "Failure of a zone", into: Have it ready, why: "The load's there within a second, and everybody else wants new machines then too."}
  - {text: "Push notification to 5 million phones", into: Have it ready, why: "You know about it beforehand. Scale up beforehand. (And send it spread over 20 minutes.)"}
  - {text: "Less going on at night", into: Autoscaling, why: "Saves money."}
:::

## Measure, instead of believing

:::compare
title: What makes a load test honest
tabs:
  - label: Fixed arrival rate
    text: |
      The generator sends 500 per second, **whether or not answers come**. If it waits for each answer, it stops asking precisely when the system hangs, and the result looks splendid (*coordinated omission*).
  - label: Real mixture
    text: |
      Not only the home page. 60% looking, 30% searching, 10% buying, with different products, otherwise you're only measuring the cache.
  - label: Long enough
    text: |
      Warm up first, then 30 minutes. Leaks and full queues don't show themselves in 2 minutes.
  - label: Real data
    text: |
      A database with 1,000 rows is always fast.
:::

:::note
kind: tip
title: Write it on one page
text: "Peak 2,000/s (measured on 12.12., +20%) · one instance 280/s at p99 < 200 ms (load test of …) · 3 zones, one may drop out → 12 instances · 12 × 10 connections = 120, database allows 300 · next bottleneck: tax service at 2,500/s. If somebody asks why 12 and not 8, that's the answer. And next year you only change the numbers."
:::

:::video
youtube_id: aVFF2hWy1-Y
title: "Little's Law Simple Form"
channel: Shrinivas Gondhalekar
minutes: 7
why: "The formula explained with everyday queues."
:::

:::think
prompt: |
  12 instances, each with a pool of 50 connections. Your database (16 cores) allows 500. In the evening peak it's slow, and somebody wants to double the instances to 24. What happens? Do the maths, and suggest something better.
answer: |
  24 × 50 = **1,200** connections. The database allows 500. Half of the instances don't get any, or the start fails. Even today it's 600 at most, so it only worked because the pools were never full. And precisely in the peak they are.

  How many are really needed? Little: 2,000 requests per second, each with 3 queries of 4 ms: 2,000 × 0.012 = **24 connections**. Not 600.

  If they're nevertheless full, they're being **held for too long**. Look for:

  - a call to a foreign service within a transaction,
  - `open-in-view`, which holds the connection until the JSON has been written,
  - one slow query without an index.

  And the database: 16 cores can really calculate on 16 queries at the same time. As a rule of thumb, some 2 × cores plus a bit for the disk, so 35 to 40 active ones. With 500 active, it's mostly switching to and fro, and *each one* gets slower. More connections → slower queries → connections held for longer → more connections. The circle from the previous lesson.

  My suggestion:

  1. Pool from 50 to **5** per instance: 60 in total. Sounds crazy, and is usually faster.
  2. Waiting time for a connection 1 s instead of 30, and an alarm on it.
  3. Find and shorten the long transactions.
  4. Only then, with new numbers, think about more instances.

  Before you make something larger, ask which place is the narrowest. If it's the database, more application servers aren't help but more guests at the same buffet.
:::
