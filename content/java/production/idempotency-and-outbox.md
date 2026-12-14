## Idempotency keys

The client generates a unique key per intended operation and sends it with each attempt. The server records the key, a fingerprint of the request and the response. A unique constraint decides between two simultaneous attempts.

## The outbox

In one database transaction, write the business rows and a row describing the event. A relay (polling, or change data capture such as Debezium) publishes unsent rows and marks them sent. A crash between publishing and marking causes a repeat, never a loss.

## Decisions and trade-offs

- **How long to keep keys:** longer than any client retries, often a day or more.
- **Polling or change data capture:** polling is simple and adds load and delay; capture is timely and needs more infrastructure.

## How it fails

- Recording the key and doing the work in separate transactions: a crash leaves one without the other.
- Events published before the commit, describing things that were rolled back.
- A consumer that is not idempotent, sending two e-mails.

## At large companies

Amazon's preferred approach is a unique client request identifier supplied by the caller, rather than guessing duplicates from the parameters, since two identical requests may both be intended. Stripe's API accepts an `Idempotency-Key` header on mutating requests so a network failure can be retried safely.

## In production

Alert on the age of the oldest unsent outbox row, and prune sent rows so the table does not grow for ever.
