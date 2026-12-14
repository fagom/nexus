## Decisions and trade-offs

- **Freshness needed:** streaming is justified when minutes matter; batch is simpler to reason about and rerun.
- **One code path or two:** separate batch and speed layers drift; reprocessing a log with the streaming job avoids a second implementation.
- **Windows and lateness:** waiting longer gives more complete results later.

## How it fails

Late events are dropped or counted in the wrong window. A restart reprocesses data and doubles totals because output was not idempotent. State grows without bound for keys never seen again. A batch job quietly takes longer than the interval between runs. A bug is found weeks later and the input was not kept.

## In production

Keep raw input long enough to recompute. Make output writes idempotent or transactional. Monitor watermark delay, lag, state size and run duration, and check counts against the source. Version pipelines and backfill into a new table, compare, then switch.
