## Decisions and trade-offs

- **Orchestration or choreography:** a coordinator makes the flow visible and is one more component; events decouple and hide the overall process.
- **Compensation** is a new business action such as a refund, not a rollback, and some steps cannot be compensated, so order them last.
- **Polling or log capture** for the outbox.

## How it fails

A compensation fails and the saga is left half done. Others see intermediate state, such as a reserved item that will be released. A message is delivered twice and a step runs twice. A saga with no timeout waits for ever on a lost reply.

## In production

Persist saga state and give every step a timeout, a retry policy and an idempotency key. Alert on sagas stuck beyond their expected time and provide a way for an operator to resume or cancel. Monitor the outbox's oldest unsent row. Run a periodic reconciliation between services, because something will eventually slip through.
