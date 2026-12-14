## Going deeper

Federation moves aggregation from handwritten endpoints into a gateway that plans which services to call. Each service resolves its own types, and a naive resolver that fetches one item per parent recreates the N+1 problem across the network, which data loaders solve by batching. Schema changes need checks against live client queries, because the gateway makes every service's schema a shared contract.

## Harder questions, answered

**When is this architecture not worth it?** With a few services and one client, a plain API or a small backend-for-frontend is simpler to run and debug.

**What would you measure before adopting virtual threads?** Latency and throughput under realistic load, carrier pinning and downstream saturation, on a canary.
