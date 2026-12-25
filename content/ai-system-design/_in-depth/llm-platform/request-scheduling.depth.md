## Decisions and trade-offs

- **First come or priority,** with protection against starvation.
- **Preempt** long requests or finish them.
- **Route for cache affinity** against load balance.

## In production

Publish limits per tenant, expose queue time separately from compute time, and test with a realistic mix of short and very long requests. Keep the scheduler simple enough to reason about during an incident.
