---
title: The monitor next to the hospital bed
level: advanced
minutes: 11
summary: "Pulse, blood pressure, oxygen: three curves tell the nurse whether it's serious. The chart tells the doctor why. For services it's metrics, traces and logs. What to measure, when to wake somebody, and which label ruins your bill."
outcomes:
  - Tell metrics, traces and logs apart and connect them
  - Choose the right numbers
  - Build alarms that mean something
  - Avoid too many labels
key_points:
  - Metrics say that something's wrong, traces where, logs why.
  - Rate, errors, duration for each service.
  - Percentiles, never the average.
  - Alarm on what users feel, not on CPU.
  - Never user IDs as a label on a metric.
  - The trace ID belongs in every log line.
references:
  - {kind: article, title: "Monitoring Distributed Systems", url: "https://sre.google/sre-book/monitoring-distributed-systems/", source: Google, minutes: 25, why: "The four golden signals, and when an alarm may wake a person."}
  - {kind: docs, title: "Observability", url: "https://docs.spring.io/spring-boot/reference/actuator/observability.html", source: Spring Boot, minutes: 10, why: "What Spring Boot delivers with practically no code."}
  - {kind: docs, title: "Micrometer", url: "https://docs.micrometer.io/micrometer/reference/", source: Micrometer, minutes: 20, why: "Counters, timers and naming rules in the Java world."}
  - {kind: article, title: "Instrumenting distributed systems for operational visibility", url: "https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/", source: AWS, minutes: 25, why: "What Amazon writes down with each request, and why."}
interview:
  - q: Metrics, logs, traces. What do you use when?
    level: intermediate
    a: "Metrics are numbers over time, cheap, for dashboards and alarms. They tell me that the error rate rose at 14:10. Traces follow one request through all services and show where the time went. Logs have the details of the individual case. I go from the alarm to an example trace and with the trace ID to the logs. For this to work, the ID has to be in each log line."
  - q: What's high cardinality and why is it a problem?
    level: advanced
    a: "Each combination of label values is a time series of its own. Path times method times status is a few hundred. If I add the user ID, it's millions, and the metrics system runs out of memory or gets very expensive. Such things belong in traces and logs. A classic mistake is the raw path with the ID in it instead of the template."
---
Next to a hospital bed there's a monitor: pulse, blood pressure, oxygen. **Three** curves, not three hundred. If one goes over the limit, it beeps, and somebody comes. Then they look at the **chart** to find out why.

A service needs the same:

:::cards
title: Three kinds of traces
items:
  - {front: "Metrics: the curves", back: "Numbers over time. Cheap, kept for months. *\"Since 14:10, 4% errors.\"* That there's something."}
  - {front: "Traces: the path", back: "One request through all services, with times. *\"1.8 of 2 s were in the tax service.\"* Where it is."}
  - {front: "Logs: the diary", back: "Single events with details. *\"Certificate expired yesterday.\"* Why."}
:::

:::slides
title: From the beep to the cause
nodes:
  m: panel 0,1.4 Metric | that
  t: stream 4.8,1.4 Trace | where
  l: doc 9.6,1.4 Log | why
  p: user 13.6,1.4 You
frames:
  - title: "14:12, alarm"
    text: "\"4% of payments have been failing for 2 minutes.\" On the dashboard you click on one of the errors."
    links: ["m ~> p"]
    hot: [m]
  - title: "The trace"
    text: "The request with ID `4bf92f`. Gateway 5 ms, shop 20 ms, tax service: red, 2,000 ms."
    links: ["m ~> t: example"]
    hot: [t]
  - title: "The logs for this ID"
    text: "`traceId=4bf92f PKIX path validation failed: certificate expired`. 14:15, cause found."
    links: ["m -> t", "t ~> l: 4bf92f"]
    hot: [l]
:::

The three only work together if the **trace ID** is in every log line and is passed on with each call (header `traceparent`, message headers in Kafka). Spring Boot does both, if a tracing library is included.

## Which three curves?

For every service: **R**ate (requests per second), **E**rrors, **D**uration. For every resource (CPU, pool, queue) in addition: how full, how long is the queue?

```java
import io.micrometer.core.instrument.*; import io.micrometer.core.instrument.simple.*;
import java.time.Duration; import io.micrometer.core.instrument.Timer;
var registry = new SimpleMeterRegistry();
var timer = Timer.builder("payments").tag("result", "ok").publishPercentiles(0.5, 0.99).register(registry);
for (int i = 0; i < 98; i++) timer.record(Duration.ofMillis(50));
timer.record(Duration.ofMillis(3000)); timer.record(Duration.ofMillis(3000));
Math.round(timer.mean(java.util.concurrent.TimeUnit.MILLISECONDS))      // 109
```

:::bars
title: "98 payments of 50 ms, 2 of 3,000 ms"
unit: ms
caption: "The average describes nobody: not a single request took 109 ms."
items:
  - {label: "Average", value: 109}
  - {label: "50th percentile", value: 50}
  - {label: "99th percentile", value: 3000}
:::

"109 ms" sounds healthy. But 2 out of 100 customers wait for three seconds. So always the 50th, 95th and 99th.

:::quiz
questions:
  - q: "Ten copies each report their 99th percentile. You take the average of the ten. What have you got?"
    options: ["The 99th percentile of the whole", "The median", "The maximum", "A number without a meaning. Percentiles can't be averaged"]
    answer: 4
    why: "Send **histograms** (how many under 50, 100, 200 ms …), they can be added up, and the percentile's calculated at the end."
  - q: "`counter(\"requests\", \"user\", userId)`, 2 million users. What happens?"
    options: ["Good insight", "2 million time series. The metrics system collapses, or the bill does", "Nothing", "It's compressed"]
    answer: 2
    why: "Labels only with few possible values. The user belongs in the trace and the log. The same goes for paths: `/orders/{id}`, not `/orders/7731`."
:::

## When may it beep?

If the monitor beeps every time the patient turns over, nobody looks any more after a day.

:::sort
prompt: "At 3 at night: wake somebody?"
buckets: [Wake somebody, Ticket for tomorrow, No alarm]
items:
  - {text: "5% of payments are failing", into: Wake somebody, why: "Users feel it, and something can be done."}
  - {text: "CPU at 85%, everything fast", into: No alarm, why: "Good use of the machine. Only a curve."}
  - {text: "Disk full in 4 days", into: Ticket for tomorrow, why: "Important, not urgent."}
  - {text: "One copy has restarted", into: No alarm, why: "That's what Kubernetes is there for. If it happens every 5 minutes: ticket."}
:::

Good alarms start from a promise: "99.9% of payments succeed". That leaves a **budget** of 0.1% errors per month. If it's being used up so fast that it'd be gone in a few hours: beep. If slowly: ticket.

:::note
kind: tip
title: Every alarm has a page
text: "\"What does it mean, what do I look at first, what may I do, whom do I ring?\" Five lines are enough. Whoever's woken at 3 can't think well. And after each alarm the question: was it necessary to wake somebody? If not, change the alarm."
:::

## Logs you can use

:::compare
title: The same line
tabs:
  - label: Prose
    text: |
      `Error while processing payment for user 7!!`

      Find all payments over ₹10,000 that failed at the tax service. Good luck.
  - label: Structured
    text: |
      `{"level":"ERROR","msg":"payment failed","orderId":"o7","amount":12000,"dependency":"tax","traceId":"4bf92f"}`

      Can be filtered and counted. In Spring Boot, `logging.structured.format.console=ecs` is enough.
  - label: Not in there
    text: |
      Passwords, tokens, card numbers, complete requests. Logs are read by many, and copied often.
:::

One good line at the **end** of each request (who, what, result, duration, number of queries) is worth more than twenty in between.

:::order
prompt: "Set up a new service"
items:
  - "Rate, errors, duration for each endpoint"
  - "The same for every call outwards"
  - "Pools and queues: how full, how long is the wait?"
  - "Trace ID in the logs"
  - "One dashboard with 6 to 8 curves"
  - "Two or three alarms on what users feel"
why: "With Spring Boot Actuator, Micrometer and OpenTelemetry, the first four are nearly only configuration. The thinking begins with 5 and 6."
:::

:::video
youtube_id: 6_Y41z7OIv8
title: "Spring Boot 4 OpenTelemetry Guide: One Dependency for Complete Observability"
channel: Dan Vega
minutes: 23
why: "Metrics, traces and logs with one dependency, up to the finished dashboard."
:::

:::think
prompt: |
  All dashboards are green: CPU, memory, error rate 0%. But since yesterday 30% fewer orders have been coming in. Nobody was woken, a customer reported it. What was missing? Give an example of the cause.
answer: |
  The system measured **itself**, not what it's **there for**. From the perspective of the servers everything's fine: the requests that arrive are answered correctly. Only fewer arrive.

  Possible causes, all without a single error on the server:

  - A JavaScript error: the "Pay" button does nothing on older iPhones.
  - The SMS with the code doesn't arrive (the provider says "sent").
  - A new cookie banner covers the button.
  - Google no longer shows the page.
  - A validation rule rejects +91 numbers, with a correct 400. "Not an error".

  What was missing: a **business number as a metric**. Orders per minute, compared with the same time last week. If it's 20% below for 30 minutes: alarm. That's the most valuable curve of all, since it also catches causes nobody's thought of.

  In addition:

  1. Errors in the browser are reported too (frontend monitoring).
  2. A robot that does a test purchase every five minutes, from outside.
  3. The ratio of steps: basket → address → payment → done. If one step drops, you know where to look.
  4. And 400s are counted too. Suddenly ten times as many is a sign, usually that *we* changed something.

  Like in hospital: all the values are perfect, and the patient says "I don't feel well". The patient's right.
:::
