---
title: Latency and throughput
level: beginner
minutes: 14
summary: How long does one take, and how many can you do? Two questions that sound alike, and the queue that connects them.
outcomes:
  - Tell latency from throughput, and say which one a problem is about
  - Explain why a busy system suddenly becomes slow
  - Use percentiles and Little's law with your own numbers
key_points:
  - Latency is the time for one. Throughput is the number per second. You can improve one and make the other worse.
  - Waiting time doesn't grow evenly with load. Near full capacity it shoots up.
  - The average hides the unlucky ones. Look at the 95th and 99th percentile.
  - "Little's law: how many are inside = how many arrive per second × how long they stay."
references:
  - {kind: article, title: Latency sneaks up on you, url: "https://brooker.co.za/blog/2021/08/05/utilization.html", source: Marc Brooker, minutes: 6, why: "A short piece by an AWS engineer on why high utilisation is dangerous, with a simulation."}
  - {kind: article, title: Monitoring distributed systems, url: "https://sre.google/sre-book/monitoring-distributed-systems/", source: Google SRE Book, minutes: 25, why: "The four golden signals, and what to do about the long tail."}
  - {kind: article, title: Load balancing, url: "https://samwho.dev/load-balancing/", source: samwho, minutes: 20, why: "Interactive queues to watch. You can see how latency grows as requests pile up."}
interview:
  - q: The average response time is 80 ms and customers complain. How can that be?
    level: beginner
    a: An average can look good while a small share suffers. If 98 of 100 requests take 40 ms and two take 2 seconds, the average is about 80. I'd ask for the 95th and 99th percentile instead. A page that makes twenty calls also meets the slow ones much more often than a single call does. Then I'd look at what the slow ones have in common, such as large customers, a cold cache or one bad server.
  - q: Your service runs at 70% CPU. Finance asks why you don't run it at 95%.
    level: intermediate
    a: Because the waiting time grows out of proportion near the limit. In a simple model with one server, a job at 70% load takes about three times its own working time, and at 95% twenty times. Requests also arrive in clumps, so an average of 95% means regular overload. And if one of several servers fails, the others have to take over its share. The free 30% is what we pay for steady response times. For work that nobody waits for, I'd agree to go higher.
---
A supermarket has one checkout. Serving a customer takes one minute.

At 9 in the morning you walk straight up and are outside after a minute. At 6 in the evening, there are nine people ahead of you, and you need ten. The cashier is working just as fast. **What's changed is the queue.**

Nearly everything about the speed of systems can be understood at this checkout.

## Two different questions

**Latency** is how long *one* customer takes, from joining the queue to leaving. **Throughput** is how many customers the shop serves *per minute*.

They aren't the same, and you can improve one without the other. A second checkout doubles the throughput. It doesn't scan your shopping any faster.

:::compare
title: Same words, different wishes
tabs:
  - label: Ferry
    text: |
      Takes 400 cars at a time, but needs an hour and leaves only when it's full.

      **High throughput, high latency.** Good for a nightly report.
  - label: Motorbike courier
    text: |
      One parcel, straight away, ten minutes.

      **Low latency, low throughput.** Good for a search box, where someone's waiting.
  - label: Both
    text: |
      Many couriers at once. That works too, but you pay for all of them, even when they're standing around.
:::

If someone says "it must be faster", ask which one they mean. The remedies are different.

:::sort
prompt: What is this complaint about?
buckets: [Latency, Throughput]
items:
  - {text: "\"The search takes three seconds.\"", into: Latency, why: "One person is waiting for one answer."}
  - {text: "\"The nightly import isn't finished by the morning.\"", into: Throughput, why: "It's about the total amount. No single row is in a hurry."}
  - {text: "\"We can process 200 orders a second, and on Friday there will be 900.\"", into: Throughput, why: "Each order is quick enough. There are too many."}
  - {text: "\"Voices in the call arrive late.\"", into: Latency, why: "The amount of data is tiny. The delay is what's annoying."}
:::

## Why it tips over so suddenly

On Monday your service runs at 50% load, and everything's fine. In November it's at 80%, still fine. In December it reaches 95%, and **suddenly it takes twenty times as long**. Nobody has changed anything.

The reason is that customers don't arrive evenly. Sometimes three come at once, then nobody for a while. As long as there's enough free time in between, a small queue disappears again. When there's hardly any free time left, it never does.

:::bars
title: Total time for a job that needs 10 ms of work
unit: ms
caption: "Simplest queueing model (one server, random arrivals): work ÷ (1 − load). Real systems differ, but the shape is the same."
items:
  - {label: "50% load", value: 20}
  - {label: "80% load", value: 50}
  - {label: "90% load", value: 100}
  - {label: "95% load", value: 200}
  - {label: "99% load", value: 1000}
:::

From 50 to 80 percent costs you 30 milliseconds. From 95 to 99 costs you 800. That's why experienced teams leave **free capacity** and don't think of it as waste.

:::quiz
questions:
  - q: "In this model, a job needs 20 ms of work and the server is 90% busy. How long does it take on average, waiting included?"
    options: ["22 ms", "38 ms", "2,000 ms", "200 ms"]
    answer: 4
    why: "20 ÷ (1 − 0.9) = 200. Nine tenths of that is spent standing in line."
  - q: "Which change reduces the waiting time at 95% load the most?"
    options: ["A second server that takes half of the work", "A longer queue", "A faster network", "Better monitoring"]
    answer: 1
    why: "The load on each falls to about 48%, and the queue nearly disappears. A longer queue only makes room for more people to wait."
:::

## The average lies

Ten requests: nine take 50 ms and one takes 3 seconds. The average is 345 ms. **Not a single user experienced 345 ms.**

So people line up all requests from fast to slow and look at certain places. **p50** is the middle one: half were faster. **p99** is the place that only one in a hundred exceeds.

"One in a hundred" sounds rare. But a page often makes many calls, and the slowest one decides when it's finished.

:::note
kind: example
title: Rare becomes normal
text: "A page makes 50 calls. Each is slow in 1% of cases. The chance that *all* of them are fast is 0.99 to the power of 50, which is about 60%. So **four in ten page views** meet at least one slow call."
:::

Heavy users have more calls, more data and more history. They're often your best customers, and they live at p99.

## A formula for the back of an envelope

A bar has 60 guests an hour, and each stays for half an hour. How many are there at any moment? Thirty. You've just used **Little's law**:

> inside at the same time = arrivals per second × time inside

It holds nearly everywhere, and it answers a question that always comes up: how many threads, connections or places do I need?

:::slides
title: The same service on a good and a bad day
nodes:
  u: client 0,1.5 Users
  s: server 5.4,1.5 Service | 150 places
  d: db 10.8,1.5 Database
frames:
  - title: "Normal"
    text: "500 requests a second, 0.2 seconds each. 500 × 0.2 = 100 at the same time. 150 places are enough."
    links: ["u ~> s: 500 per second", "s ~> d: 0.2 s"]
  - title: "The database becomes slow"
    text: "The same 500 requests, now 2 seconds each. 500 × 2 = 1,000 at the same time. There are 150 places."
    links: ["u ~> s: 500 per second", "s ~> d: 2 s"]
    hot: [d]
  - title: "The service is the one that looks broken"
    text: "850 are waiting outside and give up. The service has done nothing wrong. It's full of requests that are waiting."
    links: ["u -> s: timeout", "s ..> d: waiting"]
    hot: [s]
:::

:::think
prompt: |
  Your service calls a payment provider. That takes 400 ms. At the peak you expect 250 payments per second. Your connection pool holds 50 connections. Is that enough? What happens at the peak?
answer: |
  250 × 0.4 = 100 connections would be in use at the same time, so 50 aren't enough. With 50 you manage at most 50 ÷ 0.4 = 125 payments a second. The other half waits, the queue grows with every second, and soon everybody's payment takes too long, including those that would have gone through.

  You need well over 100, say 150, so that small waves don't fill the pool at once. Ask the provider first how many connections they allow. And set a limit for waiting: it's better to say "please try again in a moment" after a second than to let everybody hang for thirty.
:::

## Measure honestly

Measure where the user is, and not only inside your service. Your server doesn't know how long a request waited *before* it was accepted.

And be careful with load tests. Many tools send the next request only when the last one has been answered. If your system gets stuck, the tool politely waits too, and records only one slow request instead of a thousand. Use a test that sends **at a fixed rate**, whatever happens. Real users don't wait for each other either.
