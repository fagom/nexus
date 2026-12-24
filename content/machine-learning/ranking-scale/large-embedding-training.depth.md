## Decisions and trade-offs

- **Table size against collisions** when hashing ids.
- **Synchronous or asynchronous updates.**
- **Expire rare ids** to save memory.

## In production

Balance shards, since popular ids create hot spots. Checkpoint huge tables incrementally, keep training and serving versions aligned and monitor the share of unknown ids.
