## Decisions and trade-offs

- **Accuracy against latency:** a synchronous shared counter is exact and on every request's path; local token leases with periodic sync are approximate and fast.
- **Fail open or closed** when the counter store is unreachable, per rule.
- **Where it runs:** a library saves a hop; a separate service is upgraded once.

## How it fails

The counter for one huge client becomes a hot key. Read-then-write races admit more than the limit. A badly written rule, pushed everywhere at once, rejects all traffic, so rules need validation, staged rollout and a way to revert. Clock differences between limiter nodes shift window boundaries.
