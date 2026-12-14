## Decisions and trade-offs

- **Spot assignment:** nearest, by type or load balancing, as a replaceable policy.
- **Pricing** separate from the ticket so it can change.
- **Allow a larger spot** for a small vehicle or keep it for large ones.

## How it fails

Two gates give the same spot, a lost ticket has no path, a clock change produces a negative stay, and counts on the sign drift from reality.

## In production

Allocate with an atomic operation, store money as integers, keep an audit of entries and exits, handle sensors disagreeing with the system and decide what gates do when the server is unreachable.
