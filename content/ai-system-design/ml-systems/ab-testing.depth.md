## Decisions and trade-offs

- **Unit of randomisation:** user, session or cluster.
- **Sample size and duration** set before starting.
- **Guardrail metrics** that block a launch.

## How it fails

Stopping at the first significant reading, testing many metrics and reporting the winner, interference between groups in marketplaces, unequal group sizes revealing broken assignment, and novelty effects.

## In production

Check the assignment ratio first, run at least a full weekly cycle, report intervals rather than a yes or no, and keep a registry of experiments so they do not silently overlap.
