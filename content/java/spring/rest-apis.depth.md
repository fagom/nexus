## Going deeper

A request passes servlet filters, the dispatcher, handler mapping, interceptors, argument resolution, your method and message conversion. Each request occupies a thread for its duration unless virtual threads or async are used. `RestClient` is the modern synchronous client; give it connect and read timeouts, because defaults can wait for ever. Problem Details responses can be enabled for framework errors so all failures share a shape.

## Harder questions, answered

**How would you make `POST /orders` safe to retry?** Require an idempotency key, store it with the result in the same transaction and return the saved response for a repeat.

**How do you paginate stably?** Keyset pagination on a unique ordering, returning an opaque cursor.
