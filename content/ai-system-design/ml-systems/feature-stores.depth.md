## Decisions and trade-offs

- **Build a store at all?** It pays when several models share features and serve online.
- **Freshness:** batch, streaming or computed on request.
- **Online store** latency against cost.

## How it fails

Training and serving compute a feature differently. Training joins use values from after the event. A pipeline stops and the model silently reads stale values. Nobody owns a feature others depend on.

## In production

Define each feature once, join point in time, monitor freshness and null rates, give features owners and versions, and log the values actually served so training can use exactly them.
