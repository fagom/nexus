## The three kinds

**Metrics** are cheap aggregates for dashboards and alerts. **Logs** are detailed events. **Traces** show one request's path and timing across services. In Spring Boot, Micrometer records metrics and Actuator exposes them; OpenTelemetry is the common standard for traces.

## Decisions and trade-offs

- **Sampling:** keeping every trace is expensive; sample, but keep errors and slow requests.
- **Structured logs** (JSON fields) can be queried; free text mostly cannot.

## How it fails

- An average latency looks fine while 1% of users wait ten seconds.
- A high-cardinality label brings down monitoring during an incident.
- Secrets or personal data in logs.
- Alerts so frequent that they are ignored.

## At large companies

Google's SRE book recommends the four golden signals as the core of a service dashboard. Amazon's guidance has every service record a trace id and pass it to each service it calls, so measurements for one request can be pulled together.

## In production

Define a service level objective, alert on how fast its error budget burns, and link each alert to a runbook. After an incident, add the measurement you wished you had had.
