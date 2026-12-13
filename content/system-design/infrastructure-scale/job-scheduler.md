## Requirements

"Design a distributed cron" or "a task queue for millions of scheduled jobs". The traps are duplicates, missed runs and clocks.

**Functional:** one-off and recurring jobs; delays and cron schedules; priorities; retries with backoff; cancel; see status and history.

**Non-functional:** no job silently lost; fire within a second or so of due time; survive scheduler and worker failures; millions of jobs; one tenant cannot starve others.

## Numbers

100M scheduled executions a day ≈ 1,200/s on average, but cron schedules cluster on the hour and midnight: assume 100k due in the same second. **Design for the spike, not the average.** With 2-second jobs at 1,200/s you need about 2,400 concurrent slots; the midnight spike needs either far more or a tolerated backlog.

## Data model

```
jobs(id, tenant, schedule, payload, retry_policy, next_run_at, enabled)
runs(job_id, scheduled_for, state, attempt, lease_owner, lease_until)
     unique(job_id, scheduled_for)
index on (shard, next_run_at)
```

The unique key is the heart of the design: **a run is identified by the job and its scheduled time**, so creating it twice is harmless.

## Architecture

- **API** validates and stores jobs.
- **Schedulers** own shards of the schedule. Each repeatedly takes rows that are due, creates runs, enqueues them and advances `next_run_at`.
- **Queues** per priority and tenant.
- **Workers** pull, take a lease, execute, report.
- **Reaper** returns expired leases to the queue.

## Deep dive 1: exactly once is not on offer

A worker can finish the side effect and die before reporting. The system then cannot know whether it happened. So the choice is:

- **At-least-once:** retry on lease expiry. Jobs must be idempotent.
- **At-most-once:** never retry an uncertain run. Some runs are skipped.

Google's SRE chapter on distributed cron chooses to skip rather than double-launch, because undoing a duplicate may be impossible. Make it a per-job setting and give handlers a stable run id to deduplicate with.

For side effects in your own database, record the run id in the same transaction. For external calls, pass it as an idempotency key.

## Deep dive 2: finding what is due

Scanning the whole table is hopeless. Options:

- **Indexed poll** on `(shard, next_run_at)`: simple, durable, fine to tens of thousands per second.
- **Timing wheel** in memory for the next few minutes, loaded from the index: precise and cheap for dense short delays.
- **Delay queues** in the broker: good for short delays, awkward to cancel or edit.

Combine the first two: the database is truth; memory holds only the near future.

Smear midnight: let jobs declare a window ("any time between 00:00 and 01:00") and place them by hashing the job id.

## Deep dive 3: leadership, leases and fencing

Each shard has one active scheduler, chosen by a consensus service with a lease. A paused scheduler can wake up believing it still leads. Protect the database with a **fencing token** (the lease's term) checked on every write; the unique run key is the second line of defence.

Worker leases are renewed by heartbeat. Too short and long pauses cause duplicates; too long and recovery is slow. For long jobs, heartbeat progress and checkpoint.

## Deep dive 4: fairness and overload

One tenant submits ten million jobs. Without care, everyone else waits.

- Separate queues per tenant and weighted fair dequeueing.
- Concurrency and rate limits per tenant and per job type.
- Priority classes with reserved capacity, so critical jobs never wait behind batch.
- Admission control at submission: reject or delay rather than accept unbounded work.

A downstream that is failing should pause its job type (circuit breaker), not burn retries.

## Failure modes

| Failure | Effect | Defence |
|---|---|---|
| Worker crash | run stuck | lease expiry and retry |
| Scheduler crash | shard stalls briefly | failover, catch up from index |
| Long outage | thousands of missed runs | per-job catch-up policy: all, latest or none |
| Poison job | endless retries | attempt limit, dead-letter |
| Clock skew | early or late firing | one time source per shard |
| Queue backlog | lateness | autoscale on oldest-job age |

The catch-up policy is a favourite follow-up: replaying 600 missed minute-ly reports is rarely what anyone wants.

## Rollout, operations and cost

The key SLI is **scheduling delay**: actual start minus due time, at p99, per priority. Add success rate, retry rate, dead-letter depth and oldest queued age.

Cost is worker compute. Autoscale with the daily curve, pre-scale before the hour, and run flexible jobs on spare or preemptible machines.

## In production

Google's SRE book, *Distributed Periodic Scheduling with Cron*, describes Paxos-replicated cron leaders, recording launch start and end with a quorum, idempotent launch names derived from the scheduled time, and hashing to spread load.

## Debugging a job that did not run, or ran twice

Store every firing as a row with its scheduled time, the time it was dispatched, the worker, attempts and outcome. A missing row means the scheduler did not fire it (leader gap, clock problem, or the job was paused); a row without completion means a worker died. Two executions usually mean a lease expired while the first worker was still running, so make handlers idempotent with a key built from job id and scheduled time, and use fencing tokens where the side effect supports them. After an outage, decide per job whether to run every missed occurrence, only the latest, or none, and spread the catch-up to avoid overloading what the jobs call.

## Follow-up questions

**Cancel a job that is currently running?** Cooperative: set a flag the worker checks on heartbeat. Forced kill needs isolation per job.

**Job B must run after A.** That is a workflow: store dependencies and enqueue B on A's success; for anything richer use a durable workflow engine.

**How do you change the shard count?** Hash jobs into many logical shards up front and move shards between schedulers.

**Daylight saving time?** Store the time zone with the schedule and define what happens to skipped and repeated hours.


## A run, end to end

A nightly billing job is due at 00:00.

1. The shard's scheduler wakes, selects due rows with `next_run_at <= now`, and in one transaction inserts the run row and advances the job's next time.
2. It enqueues the run id. If the scheduler dies between commit and enqueue, a sweeper finds runs that are still "pending" after a few seconds and enqueues them; duplicates are harmless because of the next step.
3. A worker pulls the message and claims the run with a conditional update: `state = running, lease_owner = me WHERE state = pending`. Only one worker wins.
4. It heartbeats every ten seconds with progress.
5. It finishes, marks success with the same lease condition, and acknowledges the message.

Every hand-off is "write state, then act", with something that notices if the action never happened. That pattern (an outbox plus a sweeper) is worth naming.

## Claiming efficiently

Several schedulers or workers selecting the same rows block each other. In Postgres, `SELECT … FOR UPDATE SKIP LOCKED` lets each take a different batch. Keep the hot index small by moving finished runs to a history table or partitioning by day; dropping a partition is far cheaper than deleting millions of rows.

## Retries done properly

| Error | Action |
|---|---|
| Transient (timeout, 503) | retry with exponential backoff and jitter |
| Permanent (bad input) | fail immediately, no retry |
| Unknown outcome | retry only if idempotent |
| Downstream overloaded | pause the job type, respect retry-after |

Cap attempts and also cap total age: a "send your reminder" job is worthless a day late.

## Long-running jobs

A two-hour job should checkpoint so a retry resumes. Its lease stays short and is renewed; on losing the lease the worker must stop, and any output it writes should carry the attempt number so a stale attempt cannot overwrite a newer one. That is a fencing token again.

## Running user code

If tenants submit code, isolate each run (container or microVM), limit CPU, memory, time and network, and never give the runner the scheduler's own database credentials.


## Observability for users

The most common support question is "why did my job not run?". Keep a history per job with every state change, the worker that held it and the error. Show the next scheduled time and why a run is waiting (tenant limit, paused type, no capacity). Alert the *owner* on repeated failure, and the platform team on start delay.

## Choosing the storage

A relational database is the right first answer: transactions give you the claim and the unique key. Shard by job id once one primary cannot take the write rate, roughly tens of thousands of runs a second with batching. A wide-column store scales further but moves uniqueness and claiming into conditional writes. A broker alone is not enough: it cannot answer "what is scheduled?", edit a schedule or cancel cleanly.

## Multi-region

Run a scheduler per region with jobs assigned a home region. On regional failover the new region must know which runs already happened, so replicate run records before relying on them, and accept that a cross-region failover is the most likely time to see a duplicate. State that, and lean on idempotency. Active–active scheduling of the same job is rarely worth the coordination it needs.
