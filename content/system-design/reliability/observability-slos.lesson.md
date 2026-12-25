---
title: Observability and SLOs
level: intermediate
minutes: 15
summary: Know that something's wrong before the customers ring. And agree beforehand how much may go wrong, so that nobody has to argue about it.
outcomes:
  - Say what metrics, logs and traces are each good for
  - Write a target that describes the user's experience
  - Use an error budget to decide between speed and safety
key_points:
  - Metrics say that something's wrong, traces say where, and logs say what.
  - Measure what users experience, and not how your processors are feeling.
  - 100% is the wrong target. The gap up to it is a budget that you may spend.
  - Wake people up only for what users notice and what needs a person now.
references:
  - {kind: article, title: Service level objectives, url: "https://sre.google/sre-book/service-level-objectives/", source: Google SRE Book, minutes: 25, why: "The chapter that introduced these terms to the world."}
  - {kind: article, title: Alerting on SLOs, url: "https://sre.google/workbook/alerting-on-slos/", source: Google SRE Workbook, minutes: 30, why: "How a target becomes an alarm that neither sleeps nor cries wolf. With all the calculations."}
  - {kind: docs, title: Observability primer, url: "https://opentelemetry.io/docs/concepts/observability-primer/", source: OpenTelemetry, minutes: 8, why: "The basic terms from the project whose standard nearly all tools understand today."}
interview:
  - q: What's the difference between an SLI, an SLO and an SLA?
    level: beginner
    a: The SLI is a measured value that reflects the experience of users, such as the share of requests answered correctly within 300 ms. The SLO is the target we set ourselves for it, such as 99.9% over 28 days. The SLA is a contract with customers that costs money if it's broken, so it's usually looser than the SLO. That way, we notice internally that it's getting tight before it becomes expensive.
  - q: Your team gets 40 alarms a night and has started ignoring them. What do you do?
    level: intermediate
    a: I'd go through every alarm of the last few weeks and ask whether a person had to do something at once. If not, it's deleted or becomes a note for the next working day. High CPU by itself isn't a reason to wake anybody. Then I'd replace the many alarms about causes with a few about symptoms, based on how fast the error budget is being used up. An alarm that's ignored is worse than none, because the real one gets lost among them.
---
A car has a dashboard with a few gauges, a workshop with a diagnostic computer, and a black box for after an accident.

Nobody would drive with only one of the three. And nobody would want 400 gauges on the dashboard.

With software, both are quite common.

## Three kinds of traces

:::compare
title: Which one answers which question?
tabs:
  - label: Metrics
    text: |
      Numbers over time: requests, errors, response times.

      **Is something wrong?** Cheap, because only the number is stored. But you can't see who's affected.
  - label: Traces
    text: |
      The path of a single request through all the services, with the time at each stop.

      **Where has the time gone?** Indispensable as soon as there are more than three services.
  - label: Logs
    text: |
      Individual events in detail.

      **What exactly happened?** Rich and expensive. Write them as structured fields and not as prose, or nobody will find anything.
:::

They're only strong when they're connected. If every log line contains the number of the request, one click leads from the spike on the chart to a slow request and from there to its error message.

:::order
prompt: "2 a.m., an alarm. In which order do you look?"
items:
  - "Metric: how bad is it, since when, and for whom?"
  - "Was something changed at that time?"
  - "Trace: at which stop does an affected request lose its time?"
  - "Logs of exactly this stop at exactly this time"
why: "From the overview to the detail. The second question solves more cases than all the others, because most outages begin with a change. And if it was a change, first undo it and only then investigate."
:::

## Four gauges are enough to begin with

For a service, look at **response time, traffic, errors** and **saturation**, that is, how close you are to the limit. Google calls them the four golden signals.

The word "errors" needs care. If a payment fails and the service returns `200 OK` with "sorry" in the text, your gauge is all green. Count from the point of view of the user: **did they get what they wanted?**

## Say beforehand what's good enough

"The shop must always be available." It sounds responsible, and it helps nobody. What's "available"? If it takes 8 seconds? If only the pictures are missing? And who decides whether tonight was bad?

So you write down three things.

:::diagram
title: From measured value to contract
nodes:
  i: clock 0,1.5 SLI | what we measure
  o: doc 5.2,1.5 SLO | what we want
  a: lock 10.4,1.5 SLA | what we promise
links: ["i -> o: 99.95% achieved", "o -> a: always looser"]
caption: "SLI: share of successful checkouts under 1 second. SLO: 99.9% over 28 days. SLA: 99.5%, or money back."
:::

A good SLI is a **share**: good events divided by all events. "99.9% of all searches return a result within 300 ms." That can be measured, everybody understands it, and it's closer to the user than any processor load.

:::sort
prompt: Is this a good SLI?
buckets: [Good, Not suitable]
items:
  - {text: "Share of orders completed without an error", into: Good, why: "That's exactly what the user has come for."}
  - {text: "CPU below 80%", into: Not suitable, why: "Users can't feel the processor. It can be at 95% and everything's fine, or at 10% and everything's down."}
  - {text: "Share of videos that start within 2 seconds", into: Good, why: "Measured at the device, it's the experience itself."}
  - {text: "Average response time", into: Not suitable, why: "It conceals the unlucky ones. Use a share or a percentile."}
:::

## The budget

If your target is 99.9%, then **0.1% may go wrong**. That's not a defeat but a budget. With 10 million requests a month, it's 10,000 failed ones. You may spend them: on risky new features, on experiments, on maintenance.

:::slides
title: How a number ends an old quarrel
nodes:
  p: user 0,0 Product | "faster!"
  o: user 0,3 Operations | "safer!"
  b: doc 5.4,1.5 Error budget
  r: service 10.8,1.5 Next release
frames:
  - title: "Without a budget"
    text: Some want to release something every day and the others don't want to change anything. The louder one wins.
    links: ["p -> r: go!", "o -> r: stop!"]
  - title: "Plenty left"
    text: "8,000 of 10,000 are still there. So we may take risks. Operations doesn't have to be afraid."
    links: ["p -> b", "o -> b", "b ~> r: go ahead"]
  - title: "Used up"
    text: A bad day has cost 9,500. By agreement, stability comes first until the budget has recovered. Nobody has to argue about it.
    links: ["b -> r: repairs only"]
    hot: [b]
:::

:::quiz
questions:
  - q: "Your team has used only 2% of its error budget over a whole year. What does that suggest?"
    options: ["Perfect, carry on like this", "The measurement must be wrong", "Raise the target to 100%", "Perhaps you're being too cautious, or the target is too low for what you're achieving"]
    answer: 4
    why: "Unused budget is missed opportunity: you could have released faster. Or users have got used to the better level, and the target should show that."
  - q: "Why isn't 100% a sensible target?"
    options: ["It can't be measured", "Every further nine costs much more, and users can't notice it, because their Wi-Fi fails more often than you do", "It's forbidden", "It is one"]
    answer: 2
    why: "Moreover, at 100% you could never change anything again, because every change carries a risk."
:::

## Waking somebody up

An alarm at three in the morning has to pass two tests: **are users noticing it?** And **does a person have to do something right now?** Otherwise it can wait until the morning, or it doesn't belong in the alarm at all.

A clever trigger is the speed at which the budget is being used up. If the month's budget would be gone in two days at the current rate, ring. If it's being used a little faster than planned, a ticket is enough. One single rule replaces dozens of "CPU over 90%".

:::cards
title: Ring or not?
items:
  - {front: "A server out of 40 has crashed and is restarting by itself.", back: "**Don't.** That's what the other 39 are for."}
  - {front: "5% of checkouts have been failing for ten minutes.", back: "**Ring.** Customers are noticing it, and at that rate a target of 99.9% is being exceeded fifty times over."}
  - {front: "The disk will be full in 6 days.", back: "**Ticket.** Important, but not at night."}
  - {front: "The certificate expires in 20 days and hasn't been renewed.", back: "**Ticket today.** On the day it expires, it'd be the most expensive ring of the year."}
:::

:::note
kind: warning
title: Observing costs money too
text: "Collecting everything becomes surprisingly expensive, in some companies one of the largest items on the bill. A typical culprit is metrics with a label for each user, because each combination becomes its own series of numbers. Such details belong in traces and logs. Of the traces, keep all the failed and slow ones and only a sample of the rest."
:::

:::video
youtube_id: tEylFyxbDLE
title: "SLIs, SLOs, SLAs, oh my!"
channel: Google Cloud Tech
minutes: 8
why: "Two people from Google explain the three abbreviations with examples. From the series on SRE."
:::

:::think
prompt: |
  You're taking over a food-delivery app without any targets. Suggest two SLOs, and say how you'd find the numbers.
answer: |
  Start with what the user came for: ordering, and knowing where the food is. For example:

  **Ordering:** 99.9% of all attempts to order succeed within 3 seconds, measured in the app over 28 days. An attempt that's rejected because of a wrong card doesn't count as a failure, because that's not our fault. Such borderline cases should be written down right away.

  **Tracking:** in 99% of views, the courier's position isn't more than 30 seconds old. That's much looser on purpose. Nobody loses money because of an old position.

  You don't make up the numbers but look at the last few weeks first. If ordering is currently at 99.7%, then 99.99% is a dream and 99.8% is a good start. Then compare with complaints: at which values did customers start to complain? The target belongs somewhat above that. And ask those responsible for the product whether they'd really stop new features if the budget is used up. If not, it's just a number on a wall.
:::
