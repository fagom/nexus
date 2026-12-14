## Decisions and trade-offs

- **One queue per channel and priority,** so a marketing blast cannot delay a login code.
- **Deduplicate or risk repeats:** a key per notification and recipient.
- **Several providers** give failover and need a common model of their errors.

## How it fails

A provider slows and workers block, stalling every channel. A retry after an unknown outcome sends the same push twice. A bug in a campaign query messages everyone. Invalid device tokens accumulate and hurt sending reputation. Messages queued during an outage arrive at three in the morning.

## In production

Honour preferences, quiet hours and unsubscribe at send time, not only when queued. Give time-sensitive messages an expiry. Require a dry run and an approval for bulk sends, with a kill switch. Track delivery, bounce and complaint rates per provider, respect provider rate limits, and keep personal content out of logs.
