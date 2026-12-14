## 1
Ask how precise firing must be and whether a late run is acceptable. Jobs include one-off delays and repeating schedules. Promise at least once execution, and say so, since exactly once cannot be guaranteed across crashes.

## 2
Polling every second with `WHERE next_run_at <= now() FOR UPDATE SKIP LOCKED` lets several schedulers take different rows without blocking. Sharding by job ID keeps each poll small even with millions of jobs waiting.

## 3
A scheduler that crashes after inserting and before enqueueing is repaired by a sweep, and a second insert is rejected by the unique key. The run key also lets the job itself recognise a repeat and skip work already done.

## 4
A paused worker may still finish after its job was given away, so the job itself must be safe to run twice.

## 5
The fencing term stops a leader that was stalled by garbage collection from writing after another took over. Losing the leader delays jobs for a few seconds but must never run them twice unnoticed.

## 6
“Daily” jobs can be spread over the hour. For those that really must run at midnight, start capacity in advance. Adding random seconds to flexible schedules flattens the spike at no cost to users.

## 7
One customer submitting a million jobs must not delay everyone else. Back off failing jobs and alert their owner. A dead-letter queue keeps failed runs for inspection instead of retrying them for ever.
