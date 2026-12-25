---
title: "Design: metrics and alarms"
level: advanced
minutes: 16
summary: Ten million measured values every few seconds, and somebody has to be woken when something's wrong. The most dangerous thing in it is a harmless-looking word on a label.
outcomes:
  - Explain how time series are stored so compactly
  - Recognise and prevent too many series
  - Build alarms that still work when everything else is broken
key_points:
  - One series is a name plus labels. Each new combination is a new series and costs permanently.
  - Never put a user ID on a label. That's the commonest way of destroying such a system.
  - Neighbouring values are similar. That's why 16 bytes become around one and a half.
  - The system that reports failures mustn't depend on what's failing.
references:
  - {kind: docs, title: Prometheus overview, url: "https://prometheus.io/docs/introduction/overview/", source: Prometheus, minutes: 10, why: "The standard tool. One page explains the design, and why it collects rather than having things sent."}
  - {kind: paper, title: "Gorilla: a fast, scalable, in-memory time series database", url: "https://www.vldb.org/pvldb/vol8/p1816-teller.pdf", source: Facebook, minutes: 35, why: "The origin of the compression that nearly all use today. Section 4 is a small masterpiece."}
  - {kind: docs, title: Grafana Mimir architecture, url: "https://grafana.com/docs/mimir/latest/get-started/about-grafana-mimir-architecture/", source: Grafana, minutes: 15, why: "How it looks when one machine is no longer enough."}
interview:
  - q: The monitoring crashes regularly because it runs out of memory. What do you look for first?
    level: advanced
    a: A label with too many values. I have the metrics with the most series shown to me, and as a rule there's one whose label contains a user ID, a full URL or an error text. Each value creates its own series, and each costs memory, even if it was only there for a minute. I remove the label or combine the values, for example the route pattern instead of the address. Then I set a limit per team, so that one person's mistake doesn't take everybody's monitoring with it.
  - q: Should services send their metrics, or should the monitoring collect them?
    level: advanced
    a: Both work. With collecting, the monitoring knows whom it expects, and notices immediately when somebody no longer answers. It also controls the pace itself and can't be flooded. With sending, short-lived jobs and devices behind a firewall are easier, because they wouldn't be there when someone comes to collect. I take collecting for servers and sending for the rest. What matters is that "no data" is itself an alarm and not a quiet zero.
---
In a hospital, the monitor doesn't hang above the bed to show pretty curves. It hangs there so that someone comes when the curve goes flat.

And one more thing: it has **its own battery**. If the power fails, it has to be the last to go out.

You're now going to build this monitor, for 10,000 servers.

## What's a time series?

`http_requests{service="checkout", status="500", zone="a"}`

A name, a few labels, and behind it a chain of points: at 12:00:00, 41. At 12:00:15, 43. At 12:00:30, 47. **Each different combination of labels is a series of its own.**

The job: 10,000 servers with 1,000 series each, that's 10 million series. One value every 15 seconds:

- 10 million ÷ 15 ≈ **670,000 values a second**. Continuously, day and night.
- At 16 bytes each (time and value) that would be nearly a terabyte a day.
- People read it rarely: a few hundred dashboards and a few thousand alarms.

Writing dominates by far. And hardly any of what's written is ever looked at. That determines the design.

:::slides
title: The path of a value
nodes:
  s: server 0,1.5 Services
  c: worker 3.8,1.5 Collectors
  m: cache 7.6,1.5 Last 2 hours | in memory
  o: blob 11.4,0 Older blocks
  a: service 11.4,3 Alarms
  p: user 14.2,3 On call
frames:
  - title: "Collect"
    text: Every 15 seconds, the collector visits each service and reads off its counters. If nobody answers, that's already a piece of news.
    links: ["c ~> s: /metrics"]
  - title: "Into memory"
    text: New values are kept in memory, tightly packed, plus a log on the disk in case of a crash. Nearly all questions concern the last few minutes.
    links: ["c ~> m"]
  - title: "To the archive"
    text: Every two hours, a finished block is created that's never changed again. It goes into cheap object storage.
    links: ["m ~> o: 2 h block"]
  - title: "Constantly checking"
    text: "The alarms ask every 30 seconds: \"is the share of errors above 1%?\" If yes for long enough, someone is woken."
    links: ["a ~> m", "a ~> p"]
    hot: [p]
:::

## Sixteen bytes become one and a half

This is the most elegant trick in this design. Look at a series: 12:00:00, 12:00:15, 12:00:30, 12:00:45.

The intervals are always 15. So don't save the time, and not even the interval, but the **change in the interval**: 0, 0, 0. A zero needs one bit.

With the values it's similar. 41.2, 41.2, 41.3: consecutive numbers are nearly the same, so save only the bits in which they differ. Facebook described this in 2015, and got from 16 bytes down to **1.37 on average**. The terabyte a day has become less than 100 gigabytes.

:::bars
title: One day of 670,000 values a second
unit: GB
caption: "Calculated. 58 billion values × 16 bytes, or × 1.37 bytes."
items:
  - {label: "Raw", value: 926}
  - {label: "Compressed", value: 79}
:::

## The harmless word

A developer would like to know which customer sees errors. They add a label: `user_id`. It's one line. The review waves it through.

:::quiz
questions:
  - q: "The metric had 5 services × 4 status codes × 3 zones. Now there are 1 million users as well. How many series are there?"
    options: ["60 become up to 60 million", "1 million more", "61", "4 million"]
    answer: 1
    why: "Labels **multiply**. 60 × 1,000,000. The number of users alone doesn't sound bad, but it's multiplied by everything else."
:::

The monitoring falls over, and with it that of all the other teams. This is called a **cardinality explosion**, and it's by far the commonest cause of such failures.

:::sort
prompt: Is this allowed on a label?
buckets: ["Yes", "No"]
items:
  - {text: "Status code", into: "Yes", why: "A few dozen values, and never more."}
  - {text: "Email address", into: "No", why: "Unlimited, and private as well."}
  - {text: "Route pattern, such as /orders/:id", into: "Yes", why: "As many as you have routes."}
  - {text: "Full address, such as /orders/88213", into: "No", why: "Infinitely many."}
  - {text: "Version of the program", into: "Yes", why: "A few at a time. But old ones remain as dead series for a while."}
  - {text: "Text of the error message", into: "No", why: "It contains numbers and names. A short error type is all right."}
:::

The rule: if you can't list the values on a sheet of paper, they don't belong there. "Which customer?" is a question for logs or traces, not for metrics.

And because people forget this, the system needs a **limit per team**. Whoever exceeds it loses *their* new series and not everybody's old ones.

## Getting coarser

In a year's time, nobody will ask how the CPU was at 14:03:15. So combine:

:::compare
title: How exactly for how long?
tabs:
  - label: 15 days
    text: |
      Every 15 seconds. For looking for faults.
  - label: 3 months
    text: |
      One point per 5 minutes. For comparing with last week.
  - label: 2 years
    text: |
      One point per hour. For growth and planning.

      **Not only save the average**, but also the minimum, maximum, sum and count. An average of an hour will hide any peak.
:::

## Waking people

An alarm costs somebody their sleep. So it should be worth it.

Three rules. **Wake people for symptoms and not for causes:** "customers can't pay" and not "CPU at 90%". **It has to last:** a single spike isn't a reason, five minutes are. **And combine:** if a zone fails, one message is enough, "zone B is down, 340 services affected". Not 340 messages.

:::cards
title: What's wrong with this alarm?
items:
  - {front: "\"Errors > 100 per minute\"", back: "At night with little traffic, 100 is everything, and at noon nothing. Take the **share** of errors."}
  - {front: "The alarm is quiet. Everything's fine?", back: "Or the service no longer supplies any data. \"No values for 5 minutes\" has to be an alarm of its own."}
  - {front: "It has gone off every Tuesday at 3:00 for months, and everybody clicks it away.", back: "Repair it or delete it. An ignored alarm teaches people to ignore alarms."}
  - {front: "\"Disk 80% full\"", back: "Is that bad? Better: \"at this rate, full in 4 hours\"."}
:::

## Who guards the guards?

:::note
kind: warning
title: The monitor needs its own battery
text: "In several large outages, engineers were blind, because the monitoring was running on the same network, using the same login and the same storage as what had failed. So let it run separately, in a different region, with an access of its own. And have a tiny, stupid counterpart outside: it expects a sign of life from the alarm system every minute. **If that doesn't come, it calls.** That's known as a dead man's switch."
:::

:::order
prompt: You're starting with nothing. What do you build first?
items:
  - "One probe from outside: does the start page work?"
  - "For each service: traffic, share of errors, duration"
  - "One alarm on what customers feel"
  - Dashboards for searching for the cause
  - Long-term storage and planning
why: "The first line takes ten minutes and finds half of all the outages. Many teams begin with the fourth and have 60 dashboards and no alarm."
:::

:::think
prompt: |
  Your monitoring costs more than the servers it monitors. 40 million series, growing by 10% a month. What do you do?
answer: |
  First look at who's reading any of it. Have the queries of the last 30 days and all the dashboards and alarms evaluated, and compare that with what's stored. In nearly every company, a small part of the series is used, and most have never been looked at by anyone. They come from libraries that report hundreds of things by default.

  Then take the ten metrics with the most series. There you'll find old acquaintances: a label with container names that change with each release. A histogram with 40 steps, for which 10 would be enough. A customer ID. Removing or combining these often brings half in one week.

  What isn't used by any dashboard or alarm is no longer stored, but it can be switched on again in minutes. That takes away people's fear. And the interval: do test environments really need a value every 15 seconds? 60 is enough.

  So that it lasts, every team sees its own number of series and what it costs, and has a budget. New metrics with a dangerous label are already refused in the review by a small check. Without this last step, you'll be in the same place again in seven months, because at 10% growth it doubles in just that time.
:::
