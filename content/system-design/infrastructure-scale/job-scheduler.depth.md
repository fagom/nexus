## Decisions and trade-offs

- **At least once** with idempotent jobs, since exactly once cannot be promised across failures.
- **Missed runs:** run late, skip or run all, per job.
- **Spread identical schedules** so everything does not start at midnight.
