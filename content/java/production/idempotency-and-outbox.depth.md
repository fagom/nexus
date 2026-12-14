## Going deeper

Handle the in-progress case: a second request arriving while the first is still running should get a conflict or wait, not start again. Scope keys by caller so one client cannot read another's result. Store enough of the response to replay it. For the outbox, order by a sequence per aggregate, and select rows with `FOR UPDATE SKIP LOCKED` so several relays can run without sending the same row together.

## Harder questions, answered

**Can you get exactly-once delivery?** Not over an unreliable network; you get at-least-once delivery with exactly-once effects through deduplication.

**Where does the consumer deduplicate?** In the same transaction as its change, with a unique constraint on the event id.
