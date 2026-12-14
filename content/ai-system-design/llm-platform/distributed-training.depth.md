## Decisions and trade-offs

- **Data, tensor or pipeline parallelism** by what does not fit.
- **Checkpoint frequency:** lost work against overhead.
- **Interconnect** spend against accelerator count.

## In production

Failures are routine: detect hung nodes, restart from checkpoints automatically and verify restored state. Track effective utilisation, not allocation, and test a small run before reserving the large one.
