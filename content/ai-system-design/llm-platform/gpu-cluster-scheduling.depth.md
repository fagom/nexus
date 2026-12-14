## Decisions and trade-offs

- **Gang scheduling** prevents partial allocation deadlock and leaves gaps.
- **Quotas with borrowing** and preemption.
- **Pack by topology** against waiting time.

## In production

Health-check accelerators and drain bad ones, since one faulty device can corrupt or stall a large job. Report idle allocated capacity to its owners, require checkpointing for preemptible jobs and forecast demand early, given supply lead times.
