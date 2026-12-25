## Decisions and trade-offs

- **Static or continuous batching:** continuous admits and retires requests each step and uses hardware far better.
- **Maximum batch and wait** set the latency ceiling.
- **Separate pools** for interactive and offline work.

## How it fails

Padding to the longest request wastes most of the batch. One huge prompt stalls generation for others. Queueing grows unnoticed under load. Results differ slightly with batch composition.

## In production

Split long prompt processing into chunks, prioritise interactive traffic and send offline jobs through a cheaper batch path. Watch batch occupancy, queue time and tail latency together, since optimising occupancy alone hurts users.
