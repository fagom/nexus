## Decisions and trade-offs

- **Dedicated pools per model or shared.**
- **Scale to zero** saves money and pays a long cold start.
- **Offer latency or throughput tiers.**

## In production

Admit by available memory, queue with limits and priorities, and reject early. Roll out model and engine versions by stage with output comparison. Meter tokens per tenant for quota and billing, and alert on time to first token.
