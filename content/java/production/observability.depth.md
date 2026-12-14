## Going deeper

Use histograms so percentiles can be computed across instances; percentiles already computed per instance cannot be averaged. Propagate context with the W3C `traceparent` header, across message queues too. Put the trace id in the logging context so every line carries it, and clear it after the request. Health, metrics and management endpoints belong on a protected port.

## Harder questions, answered

**What would you alert on for an order service?** Success rate and latency of placing orders against an objective, age of the oldest unprocessed event and saturation of the connection pool, not CPU alone.

**How do you cut logging cost?** Sample successful requests, keep errors, drop noisy debug output and set retention by value.
