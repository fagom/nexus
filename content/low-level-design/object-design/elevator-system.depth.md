## Decisions and trade-offs

- **Scheduling:** simple sweep algorithms are fair and predictable; smarter dispatch cuts waiting and can starve floors.
- **One controller or per car.**
- **Optimise average or worst-case wait.**

## How it fails

A car shuttles between two floors while others wait, duplicate calls are served twice, doors and movement overlap because state changes are unguarded, and a car out of service still receives calls.

## In production

Safety rules live below the scheduler and cannot be overridden by it. Model faults and manual modes as states, log every transition and simulate traffic to compare policies before changing them.
