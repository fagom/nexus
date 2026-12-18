## 1
### Measure: numbers over time

Think of a **hospital's patient monitor**. It doesn't tell the doctor *why* a patient is unwell; it shows a few numbers continuously (heart rate, blood pressure, oxygen), with a line graph of the last hour, and sounds an alarm when one goes wrong. The doctor then investigates the cause with more detailed tests. **Metrics** are your service's patient monitor: a small number of cheap, always-on numbers sampled over time that tell you *that* something is wrong and roughly *where*, before you dig for *why*.

The caption: *"Counters, gauges and timers."* The picture shows one box: `request (trace id)`.

### Observability, defined

**Monitoring** asks questions you thought of in advance ("is CPU above 80%?"). **Observability** is the ability to ask *new* questions about a running system from the outside, using the data it emits, without shipping new code: "why are requests from tenant X slow only on Android 14 after 14:05?". Three kinds of telemetry (the "three pillars") cooperate:

| Pillar | What it is | Strength | Weakness |
|---|---|---|---|
| **Metrics** | Numeric time series (counts, rates, distributions) | Cheap, aggregated, great for dashboards and alerts | Can't explain a single request; limited detail |
| **Logs** | Timestamped event records | Rich detail for one event | Expensive at scale; hard to aggregate unless structured |
| **Traces** | A request's path across services as timed spans | Shows where time went and which hop failed | Sampling needed; setup effort |

A fourth, increasingly standard: **profiles** (continuous profiling), **events**, and **exemplars** linking a metric bucket to a representative trace.

### Metric types

| Type | Meaning | Example | Query style |
|---|---|---|---|
| **Counter** | Only goes up (resets on restart) | `http_server_requests_total`, `orders_placed_total`, `errors_total` | Use the **rate**: `rate(x[5m])` |
| **Gauge** | A value that goes up and down | In-flight requests, queue depth, heap used, pool active connections, cache size | Read directly, or `max`/`avg` |
| **Histogram / timer** | Distribution of observations in buckets | Request duration, payload size | Percentiles: `histogram_quantile(0.99, ...)` |
| **Summary** | Client-side quantiles | Rarely preferred (can't aggregate across instances) | |

**Never average latency.** An average of 100 ms can hide 5% of requests taking 3 s. Use **percentiles (p50, p95, p99)** from histograms, which aggregate correctly across instances, and look at the distribution. Beware of "average of percentiles" (meaningless).

### Micrometer: the Java facade

**Micrometer** is to metrics what SLF4J is to logging: write once, export to Prometheus, Datadog, CloudWatch, etc. Spring Boot Actuator wires it automatically:

```java
@Service
class OrderService {
    private final Counter placed;
    private final Timer paymentTimer;
    OrderService(MeterRegistry registry, Queue<Order> backlog) {
        this.placed = Counter.builder("orders.placed").description("Orders accepted").tag("channel", "web").register(registry);
        this.paymentTimer = Timer.builder("payment.duration").publishPercentileHistogram().register(registry);
        Gauge.builder("orders.backlog", backlog, Queue::size).register(registry);
    }
    Receipt place(Order o) {
        Receipt r = paymentTimer.record(() -> gateway.charge(o));         // timer around the call
        placed.increment();
        return r;
    }
}
```

```yaml
management.endpoints.web.exposure.include: health,prometheus
management.metrics.distribution.percentiles-histogram.http.server.requests: true
management.metrics.tags.application: shop-orders
```

Out of the box you get: `http.server.requests` (count, duration, status, URI template), JVM memory/GC/threads, CPU, HikariCP pool, Tomcat threads, Kafka client metrics, cache stats (when enabled), logback event counts.

### Which numbers matter: RED, USE and the four golden signals

| Method | For | Signals |
|---|---|---|
| **RED** | Request-driven services | **R**ate, **E**rrors, **D**uration |
| **USE** | Resources (CPU, memory, disk, pools, queues) | **U**tilisation, **S**aturation, **E**rrors |
| **Google's Four Golden Signals** | Any user-facing system | **Latency**, **traffic**, **errors**, **saturation** |

Start every service with these, then add **business metrics** (orders per minute, payment success rate, signups, items in carts): they tell you about the *product*, not just the plumbing. A payment service with healthy CPU but a collapsing success rate is broken in the way that matters.

### Cardinality: the cost trap

Every unique combination of tag values creates a new time series. Tags should be **low-cardinality** (tens or hundreds of values): `status`, `method`, `route template` (`/orders/{id}`), `region`, `outcome`. Never tag with **user id, order id, email, full URL, request id or exception message**: a million values means a million series, an exploding bill, a slow or crashed metrics backend. Put unbounded identifiers in **logs and traces**, not metrics.

```
good: http.server.requests{method="GET", uri="/orders/{id}", status="200"}        → a few dozen series
bad : http.server.requests{uri="/orders/812"} ... {uri="/orders/813"} ...          → one per order
```

### Service level indicators and objectives (SLIs/SLOs)

Choose a few numbers that represent user happiness and set targets:

```
SLI: fraction of checkout requests that succeed in < 800 ms
SLO: 99.5% over 30 days
Error budget: 0.5% → 216 minutes of "bad" per 30 days
```

The **error budget** guides decisions: while plenty remains, ship features; when it's spent, prioritise reliability. Alert on **burn rate** (how fast the budget is being consumed) rather than raw thresholds.

### Reading the diagram

One box: `request (trace id)`. **Every request carries a trace id from the moment it enters, and the metrics counted about it, the logs written for it and the spans timed for it can all be tied back to that one request.** Say which metric type you'd use for "orders in the backlog right now" and which for "orders placed so far".

### What an interviewer will push on

*"Metrics, logs and traces: when do you use each?"* "Metrics are cheap aggregated numbers for dashboards and alerts that tell me something is wrong and where; traces show how one request travelled across services and where the time went; logs give the detailed events to explain a specific failure. I start from metrics, narrow down with traces, and confirm in logs."

*"What's wrong with average latency?"* "Averages hide the slow tail that real users feel and can't be aggregated meaningfully. I use histograms and percentiles such as p95 and p99, aggregated across instances."

> **New words**
> - **Observability:** inferring internal state from emitted telemetry.
> - **Counter / gauge / histogram:** cumulative count / current value / distribution.
> - **Micrometer:** Java's vendor-neutral metrics facade.
> - **Percentile (p99):** the value below which 99% of observations fall.
> - **RED / USE / golden signals:** checklists of what to measure.
> - **Cardinality:** the number of distinct series a metric produces.
> - **SLI / SLO:** indicator / target for service quality.
> - **Error budget:** the allowed amount of failure.

### Check yourself

**1. Why must you not put a user id in a metric tag?**
It creates a time series per user (high cardinality), overwhelming the metrics system; ids belong in logs and traces.

**2. Which type suits "requests currently in flight"?**
A gauge.

## 2
### Correlate: one id everywhere

The caption: *"A trace id links logs across services."* The picture adds `service A (log and time)` and `service B (same id)`: `request → service A → service B`.

### The problem metrics can't solve

The dashboard says p99 latency of `POST /checkout` jumped from 400 ms to 3 s at 14:05. Which service is responsible? The request passed through the gateway, `checkout`, `pricing`, `inventory`, `payment` and the database. Each service has its own logs, on different machines. Without a link between them, you grep five systems by timestamp and guess.

The fix: give each incoming request a **trace id** at the edge, **pass it along every hop**, and **stamp it on every log line and span**.

### Distributed tracing

A **trace** is the whole journey of one request; it consists of **spans**, each a timed operation with a start, duration, name, attributes and a **parent span**:

```
trace 4bf92f35...  POST /checkout   total 3,120 ms
 ├─ gateway                          12 ms
 └─ checkout-service                3,095 ms
     ├─ pricing-service  GET /price      85 ms
     ├─ inventory-service POST /reserve  140 ms
     └─ payment-service  POST /charge   2,780 ms   ◀ the culprit
          └─ db: INSERT payment          2,710 ms   ◀ the actual slow thing: a lock wait
```

One picture shows *where* the time went, which hop failed, and what ran in parallel versus sequence. This is why traces answer "which service?" in seconds.

### Context propagation

For spans from different services to join into one trace, each outgoing call carries the context in headers. The standard is **W3C Trace Context**:

```
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
              ver  trace-id (16 bytes)              parent span id  flags (sampled)
```

The receiving service reads it, creates a child span under that parent, and passes it on. **Baggage** carries small key-values (tenant id) along. For messaging, the same context travels in **message headers**, so an asynchronous Kafka hop continues the trace.

### OpenTelemetry

**OpenTelemetry (OTel)** is the vendor-neutral standard for traces, metrics and logs (APIs, SDKs, the Collector, protocol OTLP). In Java:

- **Auto-instrumentation:** attach the **Java agent** (`-javaagent:opentelemetry-javaagent.jar`) and it instruments Spring MVC, `RestClient`/`WebClient`, JDBC, Kafka, Redis, gRPC and more, with no code changes
- **Spring Boot 3:** Micrometer Tracing with an OTel or Brave bridge (`management.tracing.sampling.probability`, `management.otlp.tracing.endpoint`)
- **Manual spans** for business operations:

```java
Span span = tracer.spanBuilder("price-order").setAttribute("order.items", items.size()).startSpan();
try (Scope s = span.makeCurrent()) {
    return pricing.price(order);
} catch (Exception e) {
    span.recordException(e); span.setStatus(StatusCode.ERROR); throw e;
} finally { span.end(); }
```

- Export to the **OTel Collector** (batching, filtering, redaction) and on to Jaeger, Tempo, Zipkin, Datadog, Honeycomb, etc.

Threads: context is held in thread-locals/`Context`; when you hand work to another thread pool, wrap executors (`Context.taskWrapping(executor)`) or the trace breaks. Virtual threads and `ScopedValue` carry it more naturally, but async hand-offs still need care.

### Sampling

Tracing every request is expensive at scale. Strategies:

| Strategy | How | Trade-off |
|---|---|---|
| **Head sampling** | Decide at the start: keep 1–10% | Cheap; may miss the rare slow/failed requests |
| **Tail sampling** | The Collector sees the whole trace, then keeps all errors and slow traces plus a sample of the rest | Keeps what matters; needs buffering and stateful Collectors |
| **Always-on for errors** | Force-sample failing requests | Great for debugging |
| **Per-route rates** | 100% for rare critical endpoints, 1% for chatty ones | Tunable |

### Logs that correlate

Logs are far more useful when **structured** (JSON) and **stamped with the trace id**. With Micrometer Tracing, the id is placed in the **MDC** (mapped diagnostic context, a per-thread map that the log pattern can read):

```
logging.pattern.level: "%5p [${spring.application.name},%X{traceId},%X{spanId}]"
```

```json
{"ts":"2026-12-18T14:05:03.412Z","level":"ERROR","service":"payment","traceId":"4bf92f3577b34da6a3ce929d0e0e4736","spanId":"00f067aa0ba902b7","msg":"charge failed","orderId":812,"provider":"razorpay","error":"timeout after 2000ms"}
```

Then: paste the trace id from the slow trace into the log search and see every line from every service for that exact request. Return the **trace id in error responses** (the validation lesson) so a customer's "reference 4bf92f…" leads you straight to the evidence.

Logging practices:

| Do | Don't |
|---|---|
| Structured JSON with consistent field names | Free-text strings that need regexes |
| Include ids (order, tenant) as **fields** | Concatenate everything into the message |
| Log **one line per significant event** with outcome and duration | Log in tight loops; log whole payloads |
| Use levels meaningfully (ERROR = needs human attention; WARN = unexpected but handled; INFO = business events; DEBUG = off in prod) | Log the same exception at every layer |
| **Log an exception once**, at the boundary that handles it | `catch (e) { log; throw e; }` repeated up the stack |
| **Mask** secrets and personal data (cards, tokens, passwords, national ids) | Log `Authorization` headers or request bodies blindly |
| Sample very high-volume debug logs | Pay to store terabytes nobody reads |
| Parameterised logging `log.info("order {} paid", id)` (no string building when disabled) | `log.debug("x " + expensive())` |

Asynchronous appenders keep logging off the request path; remember log volume costs money (ingest and storage), so budget it.

### Exemplars: from a metric to a trace

A histogram bucket can carry an **exemplar**: a sample trace id for an observation in that bucket. On the latency graph's p99 spike you click the dot and jump straight to a representative slow trace. This closes the loop between pillars: *metric → trace → logs.*

### Context in asynchronous systems

Messages and background jobs should carry the originating trace id (as a link or parent) so you can see "this email was sent because of that order". Use **span links** for fan-in/batch processing where one consumer span relates to many producers.

### Reading the diagram

Three boxes: `request (trace id)`, `service A (log and time)` and `service B (same id)`. **Service A writes a log line and records a timed span stamped with the id, then passes the same id along to service B; because both used one id, the two services' records can be laid end to end as one story.** Say which header carries the id between two HTTP services under the W3C standard.

### What an interviewer will push on

*"How do you trace a request across microservices?"* "A trace id is created at the edge and propagated in headers (W3C `traceparent`, or message headers for queues); each service creates child spans, usually through OpenTelemetry auto-instrumentation, and puts the trace id in its logs through MDC, so I can view the whole timed path in a trace backend and pull every related log line by the id."

*"Head versus tail sampling?"* "Head sampling decides at the start and is cheap but may miss rare errors; tail sampling decides after the trace completes in a Collector, keeping all errors and slow traces plus a fraction of normal ones, at the cost of buffering and complexity."

> **New words**
> - **Trace / span:** a request's whole journey / one timed operation in it.
> - **Context propagation:** passing trace context between services.
> - **`traceparent`:** the W3C Trace Context header.
> - **OpenTelemetry:** the vendor-neutral telemetry standard.
> - **MDC:** per-thread logging context.
> - **Sampling (head / tail):** deciding which traces to keep.
> - **Baggage:** small key-values propagated with the trace.
> - **Exemplar:** a trace id attached to a metric observation.

### Check yourself

**1. What links log lines from different services for one request?**
The shared trace id, stamped on every line through propagation and MDC.

**2. Why might traces break when work moves to another thread pool?**
The context is thread-bound, so it must be explicitly propagated, for example by wrapping the executor.

## 3
### Act: alert on symptoms

The caption: *"Page on user pain, not on every cause."* The picture's last box: `telemetry (query)`.

### The alerting trap

A team sets alerts on everything they can measure: CPU > 70%, heap > 80%, GC pause > 200 ms, disk > 75%, queue depth > 100, a single 500 error. The on-call phone buzzes forty times a night. Most alerts need no action; people mute the channel; then the real outage arrives as the 41st alert and is missed. **Alert fatigue** is a reliability problem, not an annoyance.

The principle (from Google's SRE practice): **page a human only for symptoms that matter to users and need action now.** Causes belong on dashboards, to be queried *after* the page.

| | Symptom | Cause |
|---|---|---|
| Definition | What users experience | Why it happens |
| Examples | Error ratio of checkout > 2%; p99 > 2 s; orders not processed for 10 minutes; "nothing arriving from Kafka" | CPU 90%; a pod restarted; GC pause; replica lag; disk 85% |
| Alert? | **Yes** (page if urgent) | Rarely: ticket/dashboard, unless it predicts imminent user pain |
| Why | Always actionable, resistant to causes you didn't imagine | Many causes are harmless; many incidents have causes you didn't list |

A high CPU that harms nobody isn't an incident. A broken checkout with all CPU graphs flat *is*, and a cause-based alert set would miss it entirely.

### Good alert properties

1. **Actionable:** someone must *do* something; if the right response is "wait", it isn't a page
2. **Urgent:** needs attention now (page) versus within a day (ticket/Slack)
3. **Specific:** the alert says what, where, since when, with a link to the dashboard and runbook
4. **Reliable:** low false-positive rate; flapping alerts are fixed or removed
5. **Owned:** routed to the team that can fix it
6. **Tested:** you know it fires (run a game day or inject a fault)

Multi-window, **burn-rate alerts** on SLOs:

```
SLO 99.5% success over 30 days → error budget 0.5%
page: error ratio > 14.4× budget rate over 1 h AND over 5 min   (will exhaust the budget in ~2 days if it continues)
ticket: > 3× over 6 h AND 30 min                                  (slower burn, still threatening)
```

The pairing of a long and a short window means: it's been bad for a while *and* is still bad now, so alerts fire quickly for big outages, hold off for blips, and clear promptly once fixed.

Example Prometheus rule:

```yaml
- alert: CheckoutErrorBudgetBurn
  expr: |
    (sum(rate(http_server_requests_seconds_count{uri="/checkout",status=~"5.."}[5m]))
     / sum(rate(http_server_requests_seconds_count{uri="/checkout"}[5m]))) > 0.02
    and
    (sum(rate(http_server_requests_seconds_count{uri="/checkout",status=~"5.."}[1h]))
     / sum(rate(http_server_requests_seconds_count{uri="/checkout"}[1h]))) > 0.02
  for: 2m
  labels: { severity: page }
  annotations:
    summary: "Checkout failing for {{ $value | humanizePercentage }} of requests"
    runbook: https://runbooks.example/checkout-errors
```

Add **"absence" alerts**: no orders at all for 10 minutes during business hours (a quiet system can be a dead one: nothing errors because nothing arrives), and **heartbeat/dead-man's-switch** alerts that fire if the *monitoring itself* stops reporting.

### Dashboards: from symptom to cause

When paged, you want a path that narrows quickly:

```
1. Service overview: RED for the service (rate, errors, duration) + SLO burn
2. Breakdown: by route, status, tenant, version, region, instance → which slice is affected?
3. Dependencies: latency and errors per downstream call; breaker states; pool waits
4. Resources: CPU, memory/GC, threads, connection pools, queue lag
5. Change markers: deployments, config changes, feature flags overlaid on the graphs
6. Jump to traces and logs for the failing slice (exemplars, trace search, log search by traceId)
```

Keep one **golden dashboard** per service with the handful of panels used in every incident, and link it from every alert. Overlay **deploy markers**: "what changed?" is the first question (the troubleshooting lesson), and most incidents follow a change.

### Incident basics

| Phase | Practice |
|---|---|
| **Detect** | Symptom alerts; synthetic probes (a scripted checkout every minute from outside) |
| **Triage** | Severity, who's incident commander, a single channel and status updates |
| **Mitigate first** | Roll back, fail over, shed load, toggle a feature flag: stop the bleeding **before** finding the root cause |
| **Diagnose** | Use telemetry: metrics → traces → logs → dumps/profiles |
| **Communicate** | Status page, customer support, regular updates |
| **Resolve and verify** | Confirm the SLI recovers, not just that the alert cleared |
| **Learn** | **Blameless post-mortem**: timeline, contributing factors (not "who"), what detection and diagnosis were slow, concrete action items with owners |

Track **MTTD** (time to detect), **MTTA** (to acknowledge), **MTTR** (to restore). Fast detection and mitigation (rollback, flags) beat heroic debugging.

### Costs, privacy and hygiene

- **Telemetry costs real money:** control log volume, metric cardinality and trace sampling; set retention tiers (hot 7 days, warm 30, cold archive)
- **Privacy:** scrub personal data and secrets in logs, span attributes and metric tags (the Collector can redact); it's a regulatory exposure (DPDP, GDPR) as much as a security one
- **Secure the endpoints:** `/actuator/prometheus`, `/env`, `/heapdump` must not be public
- **Standardise:** common libraries/starters, naming (`service`, `env`, `version` tags), log formats and dashboards so every service looks the same at 3 a.m.
- **Add the signal you missed** after each incident: each post-mortem should leave the system more observable

### Putting it together on the example service

Checkout latency alert fires. You open the golden dashboard: error ratio fine, p99 up, only `region=ap-south-1`, starting 14:05, same minute as a deploy marker for `payment v2.31`. A trace from the exemplar shows `payment-service /charge` taking 2.8 s inside `db INSERT`; its logs for that trace id show "lock wait timeout". Mitigation: roll back `payment` v2.31 (the deploy added an index build that locks the table). Latency recovers within two minutes; you confirm the SLI; the post-mortem schedules online index creation and adds a check to the migration review. Metrics found it, traces located it, logs explained it, the deploy marker named the change, and the alert was on the symptom.

### The whole answer, in one minute

> "Observability lets me ask new questions about a running service from its telemetry. Metrics, counters, gauges and histograms through Micrometer, with percentiles rather than averages, low-cardinality tags and RED, USE and business signals, show that something is wrong and where; traces, propagated with W3C `traceparent` and instrumented through OpenTelemetry with sensible sampling, show which hop is slow; and structured logs stamped with the trace id through MDC explain the failing request, with exemplars linking the three. I define SLOs and alert on symptoms users feel, using multi-window burn rates and absence checks, each with a runbook and an owner, while causes such as CPU or GC go on dashboards, since cause-based alert floods train people to ignore pages. During incidents I mitigate first by rolling back or toggling a flag, diagnose from metrics to traces to logs with deploy markers, and then write a blameless post-mortem that adds the missing signal."

### Reading the diagram

Four boxes: `request (trace id)`, `service A (log and time)`, `service B (same id)` and `telemetry (query)`. **The last box is where all that stamped data lands, so that during an incident you can ask one question, "show me everything for this id", instead of searching each service separately.** Say which signal should wake someone up and which should wait on a dashboard.

### What an interviewer will push on

*"What should you alert on?"* "Symptoms that users feel and that need action now, such as an error ratio or latency SLO burn rate, or no orders arriving, with multi-window thresholds, a runbook and an owner; causes like CPU or GC go on dashboards, because cause-based alerts create fatigue and miss novel failures."

*"How do you handle an incident?"* "Detect through symptom alerts, mitigate first with a rollback, flag or failover, then diagnose from metrics to traces to logs while checking what changed, verify the SLI recovered, and hold a blameless post-mortem with owned action items, including any missing telemetry."

> **New words**
> - **Alert fatigue:** ignoring alerts because too many are noise.
> - **Symptom / cause alert:** user-visible problem / its underlying reason.
> - **Burn rate:** how fast the error budget is consumed.
> - **Runbook:** documented response steps for an alert.
> - **Synthetic probe:** a scripted check of a user journey.
> - **Dead-man's switch:** an alert that fires when signals stop.
> - **MTTD / MTTR:** time to detect / restore.
> - **Blameless post-mortem:** a review focused on systems, not individuals.

### Check yourself

**1. Why is "CPU above 80%" a poor paging alert?**
It's a cause that often harms nobody and misses failures where CPU looks normal; page on user-visible symptoms.

**2. What is the first step in most incidents, before root-causing?**
Mitigate: roll back, toggle a flag or shed load to stop user impact.
