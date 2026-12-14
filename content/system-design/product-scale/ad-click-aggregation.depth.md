## Decisions and trade-offs

- **Speed against accuracy:** a fast estimate for dashboards and a reconciled figure for billing.
- **Lateness allowance** before closing a window.
- **Deduplication window** size against state.

## In production

Treat the raw click log as the legal record: durable, retained and replayable. Reconcile streaming totals with a batch recomputation and alert on differences. Filter fraudulent clicks and keep the reason. Version the aggregation logic so a billed figure can be explained months later, and protect user identifiers, which are personal data.
