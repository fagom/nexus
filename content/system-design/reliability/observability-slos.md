## Two questions

Operating a system means answering two questions continuously: **are users hurting right now?** and, when they are, **why?** Observability is the set of signals that answer them. SLOs turn the first question into a precise, agreed number that guides decisions.

## The three signal types

**Metrics** are numeric time series: request rate, error rate, latency histograms, queue depth, CPU. They're cheap to store and query over long periods, ideal for dashboards and alerts. The standard starting sets are **RED** for request-driven services (Rate, Errors, Duration) and **USE** for resources (Utilisation, Saturation, Errors). Beware **high cardinality**: a label like `user_id` multiplies series into the millions and breaks most metric systems.

**Logs** are timestamped records of discrete events. Write them as **structured** JSON (`{"level":"error","order_id":"9f2","err":"card_declined","trace_id":"…"}`), not free text, so they can be filtered and aggregated. They're expensive at volume, so sample routine success logs, keep all errors, and set retention by value.

**Traces** follow one request across services. Each hop records a **span** (service, operation, start, duration, attributes), linked by a trace id propagated in headers (W3C `traceparent`; OpenTelemetry is the standard instrumentation). A trace shows that a slow checkout spent 1.8 s waiting on a single fraud-check call, which metrics alone can't tell you. Sample traces (e.g. 1% of all requests, but 100% of errors and slow requests) to control cost.

The signals work together: an **alert** on a metric, then **traces** from the bad period to find which hop is slow, then **logs** for that span to see the exact error.

## SLIs, SLOs and SLAs

- An **SLI** (service level indicator) is a measurement of user experience, usually a ratio of good events to total events. "Proportion of checkout requests that succeed within 500 ms."
- An **SLO** (objective) is the target for an SLI over a window: **99.9% over 30 days**.
- An **SLA** (agreement) is a contractual promise with penalties, deliberately looser than the internal SLO (e.g. 99.5%).

Good SLIs measure what users feel, as close to them as possible: at the load balancer or in the client, not the CPU of one box. Pick a few per user journey (availability, latency, freshness for data pipelines, correctness where measurable).

## Error budgets

A 99.9% SLO means **0.1% of requests may fail**. That's the error budget. Over 30 days with 100 million requests, you may fail 100,000.

The budget turns reliability into a shared, objective decision:

- **Budget left?** Ship features, run experiments, do risky migrations.
- **Budget spent?** Freeze risky changes and spend engineering time on reliability until the window recovers.

It also stops over-engineering. Aiming for 100% is infinitely expensive, and users can't tell 99.99% from 99.999% when their own Wi-Fi is worse than both.

## Alerting on burn rate

Don't page on every spike, or on CPU. Page on how fast the error budget is being consumed. With a 30-day budget:

- **Fast burn**: errors at 14.4× the budgeted rate for 1 hour would consume 2% of the monthly budget in that hour. **Page someone now.**
- **Slow burn**: 3× the rate sustained over 6 hours. **Open a ticket** to fix during working hours.

Multi-window burn-rate alerts (e.g. a long window confirmed by a short one, 1 h and 5 min) catch real incidents quickly and ignore brief blips, which keeps on-call humane.

## Worked example: checkout

- SLI: successful checkout API responses completing within 1 s ÷ all checkout requests, measured at the load balancer.
- SLO: 99.9% over 30 days. With 3M checkouts a month, the budget is **3,000** bad requests.
- A deploy causes 2% errors on 30% of traffic for 20 minutes. At ~70 checkouts/min that's 1,400 requests × 30% × 2% ≈ 8 bad requests, so 0.3% of the budget. That's annoying but not an emergency.
- A database failover fails all checkouts for 10 minutes: ~700 bad requests, **23% of the monthly budget**. The fast-burn alert pages within minutes, and the postmortem's action items take priority over features.

## What interviewers probe

- **Mid level:** which metrics to collect (RED), structured logs, and why averages hide problems.
- **Senior:** define SLIs and SLOs for a design, distributed tracing with context propagation, burn-rate alerts, and sampling and cardinality costs.
- **Staff:** error-budget policy that engineering and product agree on, SLOs for dependencies and platforms, observability cost governance, and using SLOs to decide between reliability investments.
