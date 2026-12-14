## Decisions and trade-offs

- **Latency or throughput:** larger batches serve more users per machine and make each wait longer.
- **Hosted API or own serving:** buying avoids operations; self-hosting pays off at high steady volume or for data control.
- **Model size** against quality.

## How it fails

The first token is slow because long prompts must be processed before output begins. Memory is exhausted by many long conversations at once. A few very long requests delay everyone. Cold start of a large model takes minutes, too slow for reactive scaling.

## In production

Measure time to first token, time per output token and requests in flight, at percentiles. Admit only what memory can hold, queue the rest with a limit and reject beyond it. Keep warm spare capacity and set maximum lengths.
