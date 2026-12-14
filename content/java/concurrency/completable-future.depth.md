## Going deeper

Non-async callbacks run on whichever thread completed the future, or on the caller if already complete, so a slow callback can occupy an I/O thread. `allOf` returns no values; join each afterwards. `anyOf` takes the first completion including a failure. Exceptions arrive wrapped in `CompletionException`, so inspect the cause. A pipeline with no terminal handler drops errors.

## Harder questions, answered

**How do you cancel the other calls when one fails?** `CompletableFuture` will not do it for you: track the futures and cancel them, give each call a client timeout, or use structured concurrency.

**What about tracing context?** Thread locals do not follow; wrap the executor so context is captured at submission and restored in the task.
