## Decisions and trade-offs

- **Include, retrieve or summarise** each kind of information.
- **Stable prefix** for caching against per-request tailoring.
- **Compaction** timing.

## In production

Treat assembled context as versioned code, log its composition and size, evaluate when any part changes and label untrusted content. Trim what does not measurably help.
