## Decisions and trade-offs

- **Few general or many specific tools.**
- **Strict schema** against flexibility.
- **Parallel calls** are faster and unsafe when one depends on another.

## How it fails

Invented arguments, the wrong tool, a call repeated after a timeout, enormous results flooding the context, and errors the model cannot interpret so it retries identically.

## In production

Validate every argument, authorise as the user, make writes idempotent, time-limit and truncate results, and log calls. Return errors that say what to change. Test tools alone with hostile input.
