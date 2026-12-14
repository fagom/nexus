## Decisions and trade-offs

- **Hedging** (a second request after a delay) cuts the tail for a few percent extra load; only for operations safe to repeat.
- **Partial results:** answering without the slowest shard is faster and less complete.
- **Smaller fan-out** against more data per node.

## How it fails

Hedging without a limit doubles load when everything is slow, exactly the wrong moment. Averages across servers hide one slow host. Background work such as compaction, garbage collection or backups adds periodic spikes. Queues behind a few expensive requests delay cheap ones.

## In production

Measure percentiles per host and per dependency, and never average percentiles. Separate expensive and cheap work into different pools. Eject or deprioritise outliers. Set a per-call deadline and decide what the response looks like when it is missed. Test with realistic fan-out, since a one-in-a-hundred delay is nearly certain across a hundred calls.
