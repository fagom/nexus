## Decisions and trade-offs

- **Check input, output or both.**
- **Block, rewrite or flag.**
- **Latency:** fast rules first, models only when needed.

## How it fails

False positives drive users away, rephrasing bypasses filters, streaming shows content before the check finishes, and a guard service outage either blocks everything or protects nothing.

## In production

Decide fail-open or closed per risk, monitor block and override rates, sample both blocked and allowed traffic, keep an appeal route and a kill switch, and apply your privacy rules to stored conversations.
