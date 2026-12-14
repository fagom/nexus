## Decisions and trade-offs

- **Lock for efficiency or correctness:** if a rare double run only wastes work, a simple lease is enough; if it corrupts data, you need fencing checked by the resource.
- **Lease length:** short recovers quickly and expires under a pause.
- **Avoid the lock** where a unique constraint or compare-and-set will do.
