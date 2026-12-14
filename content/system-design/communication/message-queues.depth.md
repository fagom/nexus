## Decisions and trade-offs

- **Queue or direct call:** a queue absorbs spikes and hides failures from the caller, who now gets no immediate result.
- **Standard or ordered:** ordering limits parallelism to the number of keys.
- **At least once** with idempotent consumers is the practical guarantee.

## How it fails

The backlog grows for hours unnoticed because the producer sees only success. A message that always fails is retried for ever and blocks others. A consumer takes longer than the visibility timeout, so a second one processes the same message. A queue with no limit fills the broker's disk, and old messages arrive when they no longer make sense, such as a one-time code.

## In production

Alert on the age of the oldest message, which reflects user impact better than depth. Set retry limits, backoff and a dead-letter queue with an owner and a replay tool. Put an expiry on time-sensitive messages. Size consumers for catching up after an outage, not only for steady state, and check the downstream can take that rate.
