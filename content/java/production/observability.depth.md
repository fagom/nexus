## Going deeper

Use histograms so percentiles can be computed across instances; percentiles already computed per instance cannot be averaged. Propagate context with the W3C `traceparent` header, across message queues too. Put the trace id in the logging context so every line carries it, and clear it after the request. Health, metrics and management endpoints belong on a protected port.

## Harder questions, answered

**What would you alert on for an order service?** Success rate and latency of placing orders against an objective, age of the oldest unprocessed event and saturation of the connection pool, not CPU alone.

**How do you cut logging cost?** Sample successful requests, keep errors, drop noisy debug output and set retention by value.

## A worked example

```java
Timer timer = Timer.builder("checkout.duration")
        .tag("method", method)          // card, upi: a few values
        .publishPercentileHistogram()
        .register(registry);

Receipt receipt = timer.record(() -> gateway.charge(key, cents));

log.info("payment completed orderId={} amountCents={} durationMs={}", id, cents, ms);
```

The metric answers “how often and how slow”, the log answers “what happened to this order”, and the trace shows where the time went. Histograms let percentiles be computed across all instances; averaging per-instance percentiles is wrong.

Set a target such as 99.9% of checkouts succeeding over 30 days. That allows about 43 minutes of total failure a month. Alert when the budget is being spent fast enough to run out early.

## Common mistakes

- High-cardinality labels such as IDs or full URLs.
- Averages instead of percentiles.
- Unstructured logs that cannot be searched by field.
- Logging passwords, tokens or card numbers.
- Losing the trace ID when work moves to another thread or a queue.
- Dashboards nobody reads in place of alerts.

## What interviewers probe

Know the signals to watch for a service: rate, errors and duration; and for a resource: utilisation, saturation and errors. Explain an SLI (what is measured), an SLO (the target) and an error budget (the failure you can afford), and how the budget decides whether to ship features or fix reliability. A scenario question will ask how you find a slow request: from the latency alert to a trace exemplar, to the logs for that trace ID.

## Check yourself

**Why sample traces?** Recording every request is costly. Keep a fraction, plus all errors and slow ones if the system can decide after the request finishes.

## Practice

Instrument one endpoint with a timer, a counter for errors by kind and a log line carrying a trace ID. Generate load, then make one request in a hundred slow. Find those requests starting from the graph alone, without looking at the code. If you cannot, note which signal was missing and add it.

Then write one alert for it, including the threshold, how long it must hold and the first thing the person woken up should check. Test that it fires. An alert that has never fired is a guess, and one that fires every night will be muted within a week.

Keep dashboards to what answers “are users all right” first and “why not” second.

## In one minute

Metrics say that something is wrong, traces show where the time went and logs say what happened. Keep labels low in cardinality, carry one trace ID everywhere, use percentiles rather than averages, set targets users would recognise and page only when those targets are at risk. Review alerts after incidents, and delete the ones nobody acts on. Each signal answers a different question.

## One more question

**What belongs in every log line?** Time, level, service, version, trace ID and the business identifiers involved, as separate fields, so that a search is exact and fast during an incident.
