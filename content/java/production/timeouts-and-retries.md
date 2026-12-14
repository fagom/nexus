## Timeouts

Java's `HttpClient` takes a connect timeout on the client and a request timeout per request. Database drivers and pools have their own. A deadline for the whole operation should be passed down, so later calls get only the time that is left.

## Retries

Retry transient failures: connection errors, 429, many 5xx. Do not retry validation errors. Calls with side effects need idempotency first, because a timeout does not say whether the work happened.

## Decisions and trade-offs

- **Choosing a timeout:** too long ties up resources; too short turns slowness into failures and retries. Start from the dependency's high-percentile latency.
- **Fail fast or wait** depends on whether the user is still there.

## How it fails

- A retry storm: a slow dependency receives several times its normal load exactly when it can least cope.
- Timeouts longer than the caller's, so work continues after everyone has given up.
- Default client timeouts that are infinite.

## At large companies

- Amazon's Builders' Library describes setting a timeout on every remote call, choosing it from a downstream latency percentile such as p99.9 for an accepted 0.1% false-timeout rate, and using backoff with jitter.
- Google's SRE book describes limiting retries twice: up to three attempts per request, and a per-client budget that stops retrying once retries reach about 10% of requests.

## In production

Count retries as their own metric. A rising retry rate is an early warning, and the budget is what keeps it from becoming the outage.
