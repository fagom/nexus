## Decisions and trade-offs

- **One thread per instrument** gives determinism and speed; scale by spreading instruments.
- **In memory with a replicated input log** rather than a database on the path.
- **Fairness** may require equalising network paths, at cost.

## In production

The input log is the source of truth: replaying it must reproduce every trade, which forbids randomness and wall-clock reads inside matching. Run a hot standby fed from the same sequence and compare. Enforce pre-trade risk limits and have a halt control. Keep tamper-evident audit records, and test failover and recovery more than features.
