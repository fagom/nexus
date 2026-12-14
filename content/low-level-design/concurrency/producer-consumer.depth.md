## Decisions and trade-offs

- **Queue length:** burst absorption against delay and memory.
- **Full queue:** block, reject or drop.
- **In memory or durable.**

## How it fails

Unbounded growth, consumers dying and nobody noticing, shutdown losing queued work, and one bad item stopping the worker.

## In production

Bound the queue, export depth and age, handle errors per item, drain on shutdown with a time limit and use a durable broker if loss is unacceptable.
