## Decisions and trade-offs

- **Timeout length:** from the dependency's high percentile latency, within the caller's remaining deadline.
- **Which layer retries:** preferably one.
- **Hedged requests** cut tail latency and add load; use for idempotent reads with a budget.

## How it fails

Retries multiply across layers and turn a brief slowdown into a sustained overload. A timeout leaves the outcome unknown and a retry charges the card twice. Clients retry in step after an outage. A missing timeout ties up every thread behind one stuck dependency.

## In production

Set timeouts on connect and on the whole request, propagate deadlines, use capped exponential backoff with jitter and a retry budget. Make writes idempotent. Export timeouts and retries as separate metrics; a rising retry ratio is an early warning. Test by injecting delay into a dependency.

## At large companies

Amazon's Builders' Library recommends a timeout on every remote call, chosen from downstream latency percentiles, with backoff and jitter. Google's SRE book describes limiting each request to three attempts and each client to about 10% extra traffic from retries.
