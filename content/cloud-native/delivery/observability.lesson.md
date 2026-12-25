---
title: Seeing what's going on
level: advanced
minutes: 13
summary: Metrics say that something's wrong, traces say where, and logs say why. And the alarm should ring when users suffer, not when a processor is busy.
outcomes:
  - Use metrics, logs and traces for what each does best
  - Define an SLO and work out its error budget
  - Turn a noisy alarm into a useful one
key_points:
  - Rate, errors and duration describe any service.
  - An average hides suffering. Look at percentiles.
  - An SLO is a promise you measure. The error budget is what's left over for risk.
  - Alarm on symptoms and not on causes, and only if somebody has to act now.
references:
  - {kind: article, title: Monitoring distributed systems, url: "https://sre.google/sre-book/monitoring-distributed-systems/", source: Google SRE Book, minutes: 20, why: "The four golden signals, and the philosophy of alarms that deserve to wake somebody."}
  - {kind: article, title: Alerting on SLOs, url: "https://sre.google/workbook/alerting-on-slos/", source: Google SRE Workbook, minutes: 21, why: "From a simple threshold to the burn rate over several windows, step by step."}
  - {kind: docs, title: "What is OpenTelemetry?", url: "https://opentelemetry.io/docs/what-is-opentelemetry/", source: OpenTelemetry, minutes: 9, why: "The common standard for all three signals."}
  - {kind: video, title: SLO vs SLI vs SLA vs Error Budget | Google SRE in Plain English, url: "https://www.youtube.com/watch?v=Akri1BlGp10", source: Tech Tutorials with Piyush, minutes: 19, why: "The four terms with one example all the way through."}
interview:
  - q: How do you choose an SLO for a new service?
    level: advanced
    a: "I start from what the user does, such as placing an order, and take as an indicator the share of requests that are successful and fast enough, measured as near to the user as possible. Then I look at what we've achieved in recent weeks and set the target near that, slightly below the point at which users complain. 100 percent is never the goal, since each further nine costs ten times as much and leaves no room for changes."
  - q: Users say it's slow, and all the dashboards are green. What do you do?
    level: advanced
    a: I look at percentiles instead of averages, and split by region, customer, endpoint and version, since a small group vanishes in the total. Then I take a trace of a slow request. If there's nothing to be seen on the server, I measure in the browser. Afterwards I add the indicator that would've shown it.
---
You go to the doctor. The thermometer says 39 degrees: **something's** wrong. The X-ray shows **where**. And the conversation reveals **why**: "Yes, well, I was swimming on Sunday, in the lake." In December.

Three instruments, and none replaces the others.

## Three signals

:::compare
tabs:
  - label: Metrics
    text: |
      **That something's wrong.** Numbers over time: requests per second, share of errors. Cheap to store, quick to query, ideal for alarms. But they only know totals. "Which customer?" they can't say.
  - label: Traces
    text: |
      **Where it's stuck.** The way of a single request through all the services, with times. "2.1 seconds, of which 1.9 in the search service, waiting for the database."
  - label: Logs
    text: |
      **Why.** What the program says itself. As structured data (JSON) and not as prose, so that you can filter by it. And with the trace's ID, so that you can jump from one to the other.
:::

:::slides
title: From alarm to cause
nodes:
  m: stream 0,1.5 Metric | errors 4 percent
  e: note 3.8,1.5 Example | trace 8f3a
  t: search 7.6,1.5 Trace | payment is slow
  l: doc 11.4,1.5 Log | pool empty
frames:
  - title: That
    text: "At 14:03 the share of errors rises to 4 percent. An alarm goes off."
    hot: [m]
  - title: One of them
    text: "The metric carries examples with it: the IDs of a few affected requests. You click on one."
    links: ["m ~> e"]
  - title: Where
    text: "The trace shows ten services in a row. Nine take a few milliseconds. In the payment service it's 5 seconds, then it's broken off."
    links: ["m -> e", "e ~> t"]
  - title: Why
    text: "The payment service's log for this ID: connection pool exhausted. Four minutes from the alarm to the cause."
    links: ["m -> e", "e -> t", "t ~> l"]
    hot: [l]
:::

**OpenTelemetry** is the common standard for this. You build it into your program once, and choose freely where the data goes. For most frameworks it works without changing code.

## What do you measure?

For every service, three figures are enough to begin with: **rate** (how much is going on?), **errors** (how much goes wrong?) and **duration** (how long does it take?). RED for short. For machines and pools it's use, queueing and errors.

And with duration, never look at the average:

:::bars
title: "100 requests: 95 take 100 ms, 5 take 4 seconds"
unit: " ms"
caption: "The average describes nobody. Neither the 95 who are satisfied nor the 5 who've gone. Percentiles show both. And someone who opens a page with 20 requests hits at least one of the slow ones with a probability of 64 percent."
items:
  - {label: Average, value: 295}
  - {label: Median (p50), value: 100}
  - {label: p99, value: 4000}
:::

## A promise that you measure

:::cards
title: Three abbreviations
items:
  - {front: "SLI, the indicator", back: "What do I measure? \"The share of orders that succeed within 1 second.\""}
  - {front: "SLO, the objective", back: "How good should it be? \"99.9 percent over 30 days.\" Decided internally."}
  - {front: "SLA, the contract", back: "What happens if not? \"10 percent off the bill.\" Always looser than the SLO, so that you notice first."}
:::

From 99.9 percent follows an **error budget**: 0.1 percent may go wrong. In 30 days, that's **43 minutes** of complete outage, or, with ten million requests, ten thousand errors.

That changes the conversation. "May we deliver on Friday?" is no longer a matter of courage. Is there budget left? Then go ahead. Is it used up? Then this week goes to reliability. Nobody has to have a row.

:::note
kind: insight
title: Why not 100 percent?
text: |
  Your users' own mobile connection fails more often than 0.1 percent of the time. They'd never notice the difference between 99.99 and 100. But you'd pay for it with a standstill, because every change is a risk.
:::

## Alarms that you believe

:::sort
prompt: Wake someone up, or is a ticket enough?
buckets: [Wake up, Ticket, Delete]
items:
  - {text: "5 percent of orders have been failing for five minutes", into: Wake up, why: "Users are suffering, and somebody has to act now."}
  - {text: "The disk will be full in 6 days", into: Ticket, why: "Important, but not at three in the morning."}
  - {text: "CPU at 85 percent for a minute", into: Delete, why: "So what? If users notice, the first alarm rings."}
  - {text: "A pod was restarted", into: Delete, why: "Kubernetes has done its job. If it adds up, that's a ticket."}
  - {text: "The certificate expires in 14 days", into: Ticket, why: "And if it's still there after 7, a louder one."}
:::

Alarm on the **symptom**, not on every possible cause. There are a hundred causes, and only a few symptoms. The best form is the **burn rate**: "At this speed, the monthly budget will be used up in two days." It responds quickly to big fires, and slowly to small ones, but doesn't miss them.

Every alarm needs a link to what's to be done. If nobody can say what they'd do when it rings, it's not an alarm.

## Before the bill comes

Observation can become more expensive than what's being observed. The usual culprit is **cardinality**: a metric with the label `user_id` creates one time series per user. Labels need few possible values. Who exactly it was belongs in the trace or the log. For traces, keep a sample: all those with errors, all the slow ones, and one percent of the rest.

And no personal data, passwords or tokens in logs. Logs are read by many people, and kept for a long time.

:::quiz
questions:
  - q: "SLO 99.9 percent over 30 days. How much complete outage is within budget?"
    options: ["About 4 minutes", "About 43 minutes", "About 7 hours", "None"]
    answer: 2
    why: 30 days are 43,200 minutes, and a thousandth of that is 43.
  - q: "A metric gets the label order_id. What happens?"
    options: ["It gets more precise, and nothing else", "Alarms get faster", "Nothing, labels are free", "Millions of time series come into being, and storage and costs explode"]
    answer: 4
    why: Each new value of a label is a new series. The number of an order belongs in the trace and log.
:::

:::read
title: Monitoring distributed systems
url: https://sre.google/sre-book/monitoring-distributed-systems/
source: Google SRE Book
minutes: 20
why: "The chapter that shaped how the industry thinks about alarms. Look for the list of questions you should ask before each new one."
:::

:::think
prompt: |
  Your team gets 60 alarms a week. Three of them were real. A new colleague asks which ones to take seriously. How do you get out of this?
answer: |
  The question is the finding: if you have to know which ones are real, **none** of them work any more. Take one week, and for each alarm write down: did somebody have to do something? Anything answered twice with "no" gets deleted or turned into a ticket. That feels dangerous. But an alarm that everyone ignores protects nobody. At the same time, define two or three SLOs for what users really do, and alarm on those. After that, one rule: every alarm at night is discussed the next day, and either the cause or the alarm is put right.
:::
