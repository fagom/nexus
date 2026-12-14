## Composition

`supplyAsync(task, executor)` starts work; `thenApply`, `thenCompose`, `thenCombine`, `allOf` build a graph; `orTimeout` and `completeOnTimeout` bound it; `exceptionally` and `handle` recover. `join` waits and wraps failures in `CompletionException`.

## Structured concurrency

The structured concurrency API (preview in Java 21 and later) treats related tasks as one unit: if one fails the others are cancelled, and none outlives its scope. It removes most of the leak and error-handling problems below.

## Decisions and trade-offs

- **Futures, reactive or virtual threads?** With virtual threads, plain blocking code in parallel is usually clearer. Futures remain useful for combining and timeouts; reactive streams for backpressured pipelines.
- **Which calls are optional?** Decide per dependency whether its failure fails the request.

## How it fails

- Blocking I/O on the common pool starves everything else that uses it.
- After a timeout the call continues, still holding a connection.
- An exception in a future nobody joins is lost.
- Deep chains give stack traces with no sign of who started the work.

## In production

Give every remote call its own client-level timeout as well as the future's. Propagate trace and security context explicitly, since thread locals do not follow tasks across pools. Record which parts of a response were degraded.
