## Decisions and trade-offs

- **Freshness against cost and complexity:** keep only features that measurably help.
- **Window type and lateness.**
- **Exactly-once effect** for counters.

## In production

Monitor end-to-end lag, not only throughput, backfill through the same code, log served values for training and have defaults when the store is slow.
