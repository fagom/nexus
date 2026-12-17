## 1
### You already use one

On a Linux machine, this line sends a report every night at two:

```
0 2 * * *  /usr/local/bin/send-daily-report
```

That is cron, and it is a job scheduler. Now put a company on top of it.

- **The machine reboots at 1:58.** The report never runs, and nobody is told
- **There are now two machines**, for safety, both with that line in their crontab. **Every customer receives the report twice**
- **The script hangs.** It is still running at 2 am the next night, when a second copy starts
- **A user clicks "remind me in 3 days".** That is a job created by the product, at runtime, and there will be **forty million of them**
- **Somebody asks: did the invoices for March go out?** The answer is in a log file on a machine that was replaced in April

Each bullet is a requirement. This lesson builds the system that handles all five.

### What it does

Two kinds of request:

```python
# once, at a future time
jobs.schedule("send_reminder", {"user": 4411},
              run_at="2026-12-20T09:00:00+05:30")

# repeatedly
jobs.schedule("daily_report", {"team": "sales"},
              cron="0 2 * * *", timezone="Asia/Kolkata")
```

*Run this later, or run this every night.* AWS EventBridge Scheduler, Temporal's schedules and countless internal systems are versions of it.

### Requirements

| Requirement | In human terms |
|---|---|
| **Fire on time** | A 9:00 reminder arrives at 9:00 and a few seconds |
| **Never silently lost** | If a machine dies, the job still runs, or somebody is told that it did not |
| **Not blindly duplicated** | One invoice per customer per month |
| **Scale** | Millions of jobs due per hour |
| **Visible** | For any job: did it run, when and with what result? |

Look at the wording of the third. **It does not say "exactly once"**, and that is deliberate. Step 4 will show that running a job exactly once cannot be promised, and what is promised in its place.

### Numbers

```
jobs stored               500 million
runs per day              100 million     ≈ 1,200 per second average
peak, at midnight         100,000 due in the same second
typical job duration      seconds; some take an hour
lateness target           p99 under 10 seconds
```

The interesting figure is the gap between the average and the peak: **almost a hundred times.** Humans schedule things on the hour, and especially at midnight. That will need its own step.

### The central separation

One idea organises the design, and it is worth stating before drawing anything:

> **Deciding that a job is due and actually running the job are different activities.** They fail differently and scale differently.

- Deciding is cheap and time-critical: look at a clock and a table
- Running is slow and unpredictable: it might take an hour, use 8 GB of memory or crash

If one process does both, **a job that hangs stops other jobs from being noticed as due.** So there will be **schedulers**, which decide, and **workers**, which run, with a queue between them.

### The two things to store

The second early distinction, which saves a lot of confusion later: **a job and a run of that job are different rows.**

```sql
CREATE TABLE jobs (                 -- the definition. "every night at 2"
  id           bigint PRIMARY KEY,
  handler      text        NOT NULL,
  payload      jsonb       NOT NULL,
  cron         text,
  next_run_at  timestamptz NOT NULL
);

CREATE TABLE runs (                 -- one occurrence. "the one on 17 Dec"
  job_id        bigint      NOT NULL,
  scheduled_for timestamptz NOT NULL,
  status        text        NOT NULL,   -- queued, running, done, failed
  attempts      int         NOT NULL DEFAULT 0,
  PRIMARY KEY (job_id, scheduled_for)
);
```

"The nightly report" is one row in `jobs`, for years. **"Last night's nightly report" is one row in `runs`**, with a status. The question *"did March's invoices go out?"* is now a query. And that primary key will do something clever in step 3.

### Reading the diagram

Three boxes: a **job API**, a table of **jobs + runs** with `next_run_at` on it and **workers** marked *leases.* One thing is conspicuously missing: **nobody is looking at the clock.** That component is the next step.

### What an interviewer will push on

*"Design a distributed cron."* Separate deciding what is due from executing it, separate job definitions from individual runs and state the delivery guarantee early: at-least-once execution with idempotent handlers, since exactly-once can't be promised. Then note the midnight spike.

> **New words**
> - **Job / run:** a definition of work to be done / one scheduled occurrence of it.
> - **Cron expression:** a compact notation for a recurring schedule, such as `0 2 * * *` for 02:00 daily.

### Check yourself

**1. Running the same crontab on two servers for redundancy causes what problem?**
Both servers fire every job, so each job runs twice.

**2. Why store runs separately from jobs?**
A recurring job has many occurrences, each with its own status, attempts and result. Keeping them as rows gives history and lets each be retried on its own.

## 2
### Who is watching the clock?

We have a table with 500 million jobs, each with a `next_run_at`. **Something must notice, within seconds, when that moment arrives.**

### The query

At heart it is one question, asked in a loop: *what is due?*

```sql
SELECT id, handler, payload, next_run_at
FROM   jobs
WHERE  next_run_at <= now()
ORDER  BY next_run_at
LIMIT  1000;
```

Without help, that scans 500 million rows. **With an index on `next_run_at`, it does not.** An index keeps the rows sorted by time, so everything that is due is **at the front**, and the database reads the first thousand entries and stops. The cost depends on how many jobs are due, and not on how many exist.

```
index on next_run_at

  09:59:58  job 8812   ┐
  09:59:59  job 1204   │  due now: read these
  10:00:00  job 5591   ┘
  ─────────────────────── now = 10:00:00
  10:00:04  job 77
  10:12:30  job 4410
  ...       500 million more, never touched
```

### The loop

A **scheduler** process asks, and for each due job creates a run, puts it on a queue and moves the job's `next_run_at` forward.

```python
def tick():
    with db.transaction() as tx:
        due = tx.fetch(DUE_SQL)
        for job in due:
            when = job.next_run_at
            tx.insert_run(job.id, when, status="queued")
            tx.outbox.add(queue_for(job), job.id, when)
            tx.set_next_run(job.id, job.next_after(when))  # or delete, if one-off
    return len(due)

while True:
    if tick() == 0:
        sleep(1)
```

Read what one transaction contains: **the run is recorded, the message for the queue is recorded and the job is advanced, together.** If the scheduler crashes in the middle, none of it happened and the job is still due. The message goes through an outbox, the pattern from the sagas lesson, so it is published if and only if the transaction committed.

Note also `job.next_after(when)`: the next time is computed **from the scheduled time and not from the current time.** Otherwise a job that is noticed 3 seconds late drifts 3 seconds later every single day.

### One scheduler is not enough

One process doing this is a throughput limit and a single point of failure. So **split the jobs into shards**, say 256, by a hash of the job id, and give each scheduler some of them.

```
scheduler 1   owns shards   0 –  63
scheduler 2   owns shards  64 – 127
scheduler 3   owns shards 128 – 191
scheduler 4   owns shards 192 – 255
```

Each runs the same loop with `AND shard = ANY(:mine)` added to the query. They never look at each other's jobs, so **they do not contend.** How shards are assigned, and what happens when scheduler 3 dies, is step 5.

(A lighter alternative worth knowing: let any scheduler take any due rows with `FOR UPDATE SKIP LOCKED`, so each grabs a different batch. It is simple and works well up to a moderate scale.)

### Then queue, by priority

The scheduler does not run anything. It puts the run on a **queue**, and workers pull from queues. There is more than one, because jobs are not equal:

| Queue | Example | Acceptable delay |
|---|---|---|
| **High** | "Your OTP expires, send the fallback now" | Seconds |
| **Default** | "Send the 9:00 reminder" | Tens of seconds |
| **Low** | "Rebuild last year's analytics" | Hours |

Without separate queues, **two million analytics rebuilds that came due at midnight sit in front of the reminder due at 12:01.**

### Workers pull

A worker asks a queue for work when it has capacity, does it, acknowledges it and records the result.

```python
for msg in queues.pull(prefer=["high", "default", "low"]):
    run = db.start_run(msg.job_id, msg.scheduled_for)
    result = handlers[run.handler](run.payload)
    db.finish_run(run, result)
    msg.ack()
```

**Pull, and not push**, so that a busy worker is simply not given more, and adding workers adds capacity with no configuration.

### Why not put the delay in the queue itself?

A reasonable question, since some queues support delayed messages. It works for short delays. For "remind me in eight months", several things are awkward: most queues cap the delay, **you cannot easily cancel or edit a message** when the user changes their mind and you cannot query "what is scheduled for this customer?" **A database row can be indexed, updated and deleted.** Keep the future in the database and the present in the queue.

### Reading the diagram

Two new boxes: **schedulers, own shards** and **priority queues**, with arrows labelled *claim due*, *enqueue* and *pull · ack.* Take the 9:00 reminder for user 4411 and walk it from 8:59:59 to done. Name the box that decided and the box that did the work.

### What an interviewer will push on

*"How do you find jobs that are due when there are hundreds of millions?"* An index on next run time, so the query reads only the due rows at the front. Shard the jobs across scheduler instances, record the run and advance the job in one transaction and hand execution to workers through priority queues.

> **New words**
> - **Scheduler / worker:** the component that decides a job is due / the component that executes it.
> - **Shard ownership:** assigning each subset of the data to one process responsible for it.

### Check yourself

**1. Why does an index on `next_run_at` make finding due jobs cheap regardless of table size?**
The index is sorted by time, so due jobs are contiguous at its start and the query stops after reading them.

**2. A daily job scheduled for 02:00 is noticed at 02:00:07. What should its next run time be set to?**
02:00 tomorrow, computed from the scheduled time. Computing it from the current time would make the schedule drift.

## 3
### "Did I already do that?"

Here is a moment that will happen. A scheduler is handling the job **monthly invoices**, due at 00:00 on 1 January.

```
00:00:00   scheduler A sees that job 77 is due
00:00:00   creates the run, queues it
           ── A's machine freezes for 40 seconds ──
00:00:20   A is presumed dead. scheduler B takes over its shard
00:00:20   B looks: is job 77 due?
00:00:40   A wakes up and continues what it was doing
```

Depending on exactly where the freeze landed, **there may now be two schedulers that both believe they should create January's invoice run.** If both succeed, every customer is invoiced twice.

Retries, failovers, deploys and impatient operators pressing "run now" all produce the same shape: **the same occurrence, about to be created a second time.**

### Ask what makes two runs "the same"

The fix starts with a modelling question. **What is the identity of this run?**

A tempting answer is a random id, generated when the run is created. But A generates `run_8fk2` and B generates `run_1c9a`. **To the database they are two unrelated runs**, and it will happily keep both.

The right answer is in how a person would describe it:

> *"The **monthly invoices** job, the occurrence **scheduled for 1 January at 00:00.**"*

Two things: **which job, and which scheduled time.** A and B, independently, on different machines, at different moments, **compute the same pair.** That is the identity.

### Let the database enforce it

And it is already the primary key from step 1:

```sql
PRIMARY KEY (job_id, scheduled_for)
```

So creating a run is an insert that is allowed to lose:

```python
def create_run(tx, job) -> bool:
    row = tx.fetch_one("""
        INSERT INTO runs (job_id, scheduled_for, status)
        VALUES (%s, %s, 'queued')
        ON CONFLICT DO NOTHING
        RETURNING job_id""",
        job.id, job.next_run_at)
    return row is not None
```

Replay the freeze:

| | Scheduler A | Scheduler B | `runs` |
|---|---|---|---|
| 1 | insert `(77, 2027-01-01 00:00)`. **Created** | | one row |
| 2 | *freezes* | | one row |
| 3 | | insert `(77, 2027-01-01 00:00)`. **Conflict** | **one row** |
| 4 | *wakes*, tries again. **Conflict** | | **one row** |

**However many times it is attempted, one run exists.** No locks, no messages between A and B and no reasoning about who is alive. The second attempt *fails harmlessly*, as the step puts it, and the caller treats "already exists" as success.

This is idempotency by **deterministic key**, the same move as `po:leela:2026-12-17` for a payout and the idempotency key on a payment.

### It must be the scheduled time

One detail that is easy to get wrong and breaks everything. The key uses **when the run was meant to happen**, taken from `next_run_at`. **Not `now()`.**

```python
# wrong: A computes 00:00:00.412, B computes 00:00:20.097
key = (job.id, now())

# right: both compute 2027-01-01 00:00:00
key = (job.id, job.next_run_at)
```

With `now()`, the two attempts have different keys and the constraint protects nothing.

### Pass the identity on

The same pair is useful further down. When the worker executes the invoice job and calls the payment or email service, **it can derive idempotency keys from the run's identity**:

```python
def monthly_invoices(run):
    for customer in customers():
        billing.create_invoice(
            customer,
            idempotency_key=f"invoice:{customer.id}:{run.scheduled_for.date()}",
        )
```

If this handler crashes after 6,000 of 10,000 customers and is run again, **the first 6,000 calls are recognised as done** and only the remaining 4,000 create invoices.

The scheduled time is also **the right input to the job's own logic.** A report "for yesterday" should compute yesterday from `run.scheduled_for`. If it calls `now()` and is retried at 00:10 the next day, it reports on the wrong day.

### Time zones, briefly

Since identity includes a time, one classic trap is worth a sentence. "Every day at 2:30 am" in a zone with daylight saving **does not exist on one night a year and happens twice on another.** Store the user's zone with the schedule, compute occurrences in that zone, **define the rule for both nights explicitly** and store the resulting `scheduled_for` in UTC.

### Reading the diagram

The boxes are unchanged. Point at **jobs + runs** and put the primary key on it. Then run two schedulers at it simultaneously, for the same job, and say what each is told.

### What an interviewer will push on

*"Two schedulers both decide the same job is due. How do you avoid running it twice?"* Give the run a deterministic identity, job id plus scheduled time, with a unique constraint. The second insert conflicts and is ignored. Derive downstream idempotency keys from the same identity, and never from the current time.

> **New words**
> - **Deterministic key:** an identifier computed from what the operation is, so independent attempts produce the same value.
> - **Unique constraint:** a database rule that rejects a second row with the same key.

### Check yourself

**1. A run's key is `(job_id, time_the_scheduler_noticed_it)`. Why doesn't this prevent duplicates?**
Two schedulers notice the job at different moments, so they compute different keys and both inserts succeed.

**2. A daily report job scheduled for 17 December is retried on 18 December. Which date should it report on?**
The one derived from the run's scheduled time, 17 December's occurrence, and not from the clock at retry time.

## 4
### The worker that went quiet

The run exists, exactly once, and a worker has picked it up: **send the year-end statement to 50,000 customers.** It takes about twenty minutes. Eight minutes in, this appears on a dashboard:

> **worker-31: no contact for 90 seconds**

What has happened to worker-31?

### You cannot know

List the possibilities:

- **It crashed.** Nothing is happening. The job must be given to someone else
- **It is frozen**, in a long garbage collection pause. It will wake up in a minute **and carry on sending**
- **The network between it and us is broken.** It is perfectly healthy **and is sending statements right now**
- **It finished**, and died before it could tell us

From the outside, **these four are identical.** All we observe is silence. Keep that in mind, because it decides what can be promised.

### A lease

We still have to do something, so the worker is given the run **for a limited time**, and must keep renewing it. That is a **lease.**

```python
def execute(run):
    lease = db.acquire(run, worker=me, ttl=60)
    heartbeat = start_thread(renew_every, lease, seconds=20)
    try:
        handler(run)
        db.finish(run, lease)
    finally:
        heartbeat.stop()
```

```sql
-- every 20 seconds, while working
UPDATE runs
SET    lease_until = now() + interval '60 seconds'
WHERE  job_id = :job AND scheduled_for = :t AND worker = :me;
```

A healthy worker renews long before the minute is up, however long the job takes. **A worker that stops, for any reason, stops renewing.**

### The reaper

A background process looks for runs whose lease has expired, and puts them back on the queue.

```sql
UPDATE runs
SET    status = 'queued', worker = NULL, attempts = attempts + 1
WHERE  status = 'running'
AND    lease_until < now()
RETURNING job_id, scheduled_for;
```

So a crash at minute 8 is noticed by minute 9, and another worker picks the run up. **Nothing is silently lost.** That was requirement two.

### And now the uncomfortable part

Return to the third possibility: **the network was broken and worker-31 was fine.**

```
08:00   worker-31 starts sending statements
08:08   network partition. heartbeats stop arriving
08:09   lease expires. reaper requeues the run
08:09   worker-52 picks it up and STARTS SENDING STATEMENTS
08:12   network heals. worker-31 has been sending the whole time
```

**For several minutes, two workers were executing the same run.** Some customers received two statements.

And there is no way to design this out. **Any system that will retry a job when a worker goes silent will sometimes retry a job whose worker was still working**, because silence does not distinguish the cases. A system that never retries in that situation will sometimes never run the job at all.

> **You can have at-least-once or at-most-once. Exactly-once execution is not on the menu.**

That is why the requirement in step 1 was worded "not blindly duplicated".

### So choose, per job

The callout gives the two honest options.

**Option A: allow reruns, and make the handler idempotent.** The default, and right for most jobs.

```python
def send_statements(run):
    for c in customers():
        key = f"statement:{c.id}:{run.scheduled_for.year}"
        if not sent.claim(key):          # unique insert
            continue                     # someone already sent this one
        email.send(c, idempotency_key=key)
```

Run it twice, even at the same time, and **each customer's statement is claimed by one of the two.** The job has become safe to repeat, so at-least-once execution produces an exactly-once *effect.*

**Option B: skip uncertain runs.** For an action that cannot be made idempotent and is worse twice than never, *"fire the confetti cannon at the product launch"*, a run whose lease expired is **marked unknown and handed to a human**, and not retried.

| | At-least-once | At-most-once |
|---|---|---|
| Worker goes silent | **Run it again** | **Don't.** Flag it |
| Risk | It happens twice | **It doesn't happen** |
| Right for | Emails with a dedupe key, report generation, syncs | Actions with no undo and no key |

### A guard on writing the result

One more protection. When worker-31 comes back at 08:12 and tries to record *done*, **it should not be able to overwrite what worker-52 is doing.** So each acquisition increments a number, and results are accepted only from the current holder:

```sql
UPDATE runs SET status = 'done'
WHERE  job_id = :job AND scheduled_for = :t
AND    attempts = :my_attempt;      -- 0 rows if I was replaced
```

That number is a **fencing token**, and it gets fuller treatment in the locks and leases lesson. Note its limit: **it protects our table. It cannot un-send an email.** Effects on the outside world still need idempotency.

### Reading the diagram

A new box: **reaper**, with an arrow back into the queues labelled *requeue.* Kill a worker mid-run and trace the recovery. Then do it again, but only cut the worker's cable to the left of the diagram, **and notice that the reaper does exactly the same thing.** That sameness is the lesson.

### What an interviewer will push on

*"Can you guarantee a job runs exactly once?"* No. If a worker goes silent you can't tell whether it died or is still running, so you either retry and risk a duplicate or don't and risk a miss. I'd use leases with heartbeats for at-least-once execution and require idempotent handlers, with an at-most-once option for the few jobs that need it.

> **New words**
> - **Lease:** a time-limited claim on a resource that must be renewed to be kept.
> - **Heartbeat:** a periodic signal that a process is still alive and working.
> - **At-least-once / at-most-once:** guarantees that an operation runs one or more times / zero or one times.

### Check yourself

**1. A worker's lease is 60 seconds and it renews every 20. It freezes for 90 seconds. What happens?**
The lease expires, the reaper requeues the run and another worker may execute it, possibly while the first wakes up and continues.

**2. A job charges customers' cards. Is at-least-once execution acceptable?**
Only if each charge carries an idempotency key derived from the run and customer, so a repeated execution does not charge again.

## 5
### Two schedulers, one shard

Workers are handled. Now turn the same question on the schedulers. Shard 3 of the jobs table is owned by scheduler A. **What if A dies?**

Nobody looks at shard 3's due jobs, and **a slice of the company's reminders and reports silently stops.** So somebody must take over.

### A lease, again

Ownership of a shard is itself a lease, held in a small consistent store such as etcd or ZooKeeper, or in the database.

```
shard 3   owner: scheduler-A   term: 7   expires: 10:42:30
```

- A renews it every few seconds
- If A stops renewing, the lease expires **and another scheduler takes it**
- Every time ownership changes hands, **the term number goes up by one**

```python
def try_own(shard):
    row = db.fetch_one("""
        UPDATE shards
        SET    owner = %s, term = term + 1,
               expires = now() + interval '15 seconds'
        WHERE  id = %s AND expires < now()
        RETURNING term""", me, shard)
    return row.term if row else None
```

It is a conditional update, so **if three schedulers notice the expiry at once, one gets the shard.**

### The pause

Now the scenario that this step exists for. Read it slowly.

```
10:42:15   A owns shard 3, term 7. It reads the due jobs:
           "job 9001 is due. I will create its run."
10:42:15   ── A is paused by a 40-second GC ──

10:42:30   A's lease expires
10:42:31   B takes shard 3. term 8. It processes the due jobs,
           including 9001, and moves on
10:42:50   the user who owns job 9001 CANCELS it

10:42:55   A wakes up.
           From A's point of view, no time has passed.
           It is the owner. It has a job to create.
           It writes.
```

**A is acting on a decision it made 40 seconds ago, under an authority it lost 25 seconds ago.** It might queue a run for a job that was cancelled, or move `next_run_at` backwards, or undo something B did.

### Why checking the lease first does not help

The natural fix: before writing, A checks that its lease is still valid.

```python
if lease.valid():          # ← check
    # ── the pause can happen exactly here ──
    db.write(...)          # ← act
```

**The pause can land between the two lines.** A checks, is valid, freezes for 40 seconds and then writes. However close together the check and the write are, a process can stop between them. It is check-then-act once more, and no amount of checking on A's side can close it.

### So the storage does the checking

The write itself carries the term, and **the database refuses it if the term is out of date.**

```sql
-- every write a scheduler makes, in the same transaction
SELECT 1 FROM shards
WHERE  id = 3 AND term = 7
FOR SHARE;
-- no row: I am no longer the owner. abort
```

```python
with db.transaction() as tx:
    if not tx.still_owns(shard=3, term=my_term):
        raise LostOwnership()
    tx.insert_run(...)
    tx.set_next_run(...)
```

Replay 10:42:55. **A's write says term 7. The shard row says 8. The transaction is refused.** A logs that it has been replaced and stops working on shard 3.

The check and the write are now **one atomic operation, performed by the party that knows the truth.** It does not matter how long A slept, what its clock says or what it believes.

This is **fencing**: a number that increases with each change of ownership and is verified by the resource being written to. A lease gives you **liveness**, somebody will take over. The fencing token gives you **safety**, the old owner cannot do damage. **You need both**, and saying that pair of words is a good moment in an interview.

### Choosing the lease length

A parameter with a real trade, which is worth a sentence if asked:

| Lease | If the owner really dies | If the owner merely hiccups |
|---:|---|---|
| 3 s | Shard idle for ~3 s | **Ownership flaps constantly** |
| **15 s** | Shard idle for ~15 s | Short pauses are tolerated |
| 5 min | **Jobs up to 5 minutes late** | Very stable |

Fifteen seconds or so suits a system whose lateness target is measured in seconds to tens of seconds. **And because fencing provides safety, the length can be tuned for liveness alone.** A wrong guess costs delay and not correctness.

### After a takeover

When B acquires shard 3, what does it do about jobs that came due during the 15 seconds? **Nothing special.** They are rows with `next_run_at` in the past, so B's first query returns them. Because the source of truth is the table and not anything in A's memory, **recovery is just running the normal loop.**

The one policy decision is for long outages. If a shard was unowned for six hours, a job that runs every minute has **360 missed occurrences.** Run all of them, or one? It is a per-job setting, usually called a **misfire policy**: an invoice job catches up, and a cache warmer runs once and skips the rest.

### Reading the diagram

A new box: **leader election**, with an arrow to the schedulers labelled *lease.* Act out the 40-second pause with scheduler A, and at 10:42:55 point to the box that says no. It is not the election box. **It is the database.**

### What an interviewer will push on

*"A scheduler holding a lease is paused by GC for longer than the lease and then resumes. What happens?"* Another scheduler has taken over, and the old one may try to write. Checking the lease locally can't prevent it, because the pause can fall between check and write. Each ownership has an increasing term, and writes verify the term in the same transaction, so the stale one is rejected.

> **New words**
> - **Term (fencing token):** a number incremented on each change of ownership and checked on writes to reject a previous owner.
> - **Liveness / safety:** the property that progress continues / the property that nothing incorrect happens.
> - **Misfire policy:** what to do with occurrences that were missed while the scheduler was unavailable.

### Check yourself

**1. Why isn't it enough for a scheduler to check that its lease is valid immediately before writing?**
It can be paused after the check and before the write, and resume after another scheduler has taken over.

**2. A shard's term is 12. A write arrives marked term 11. What should the database do?**
Reject it. It comes from a previous owner.

## 6
### 00:00:00

Look at a day of due jobs, per second:

```
due per second

 00:00  ████████████████████████████████  100,000
 01:00  ████                               12,000
 02:00  ███████                            22,000
 03:17  ▏                                     900
 09:00  ████████████                       38,000
 09:41  ▏                                   1,100
 14:23  ▏                                   1,000
```

The average is about 1,200 a second. **At midnight it is 100,000 in a single second.**

The cause is entirely human. Asked "when should the report run?", people say midnight. A cron field filled in as `0 0 * * *` is the path of least resistance. **Thousands of teams, independently, chose the same instant.**

### What the spike does

Follow it through the system as designed so far:

- **Schedulers** find 100,000 due rows at once and issue 100,000 inserts
- **The queue depth** jumps from near zero to 100,000
- **Workers**, sized for a normal minute, take **twenty minutes to drain it.** A job due at 00:00 starts at 00:19
- Worse: **the jobs that do start all hit the same downstream systems together.** Forty thousand reports query the analytics database in the same minute, **and it falls over.** Now the jobs fail, are retried and hit it again

And a reminder that really did need to go out at 00:00:30 is at position 87,000 in the queue.

### Fix 1: ask whether midnight meant midnight

The most effective fix is a product question. When a team scheduled their nightly cleanup for 00:00, **did they mean 00:00:00, or did they mean "some time at night"?**

Almost always the second. So let jobs say so:

```python
jobs.schedule("nightly_cleanup", cron="0 0 * * *",
              window=timedelta(hours=1))     # any time in the hour
```

and the scheduler **spreads them across the window**, deterministically:

```python
def due_time(job, occurrence):
    if not job.window:
        return occurrence                      # exact: leave it alone
    span = int(job.window.total_seconds())
    offset = stable_hash(job.id) % span
    return occurrence + timedelta(seconds=offset)
```

Each job gets its own offset from a hash of its id. **The same job runs at the same time every night**, say 00:23:41, which keeps it predictable for its owner, **and 100,000 jobs spread over an hour are 28 a second.**

This is called **smearing**, and it is the same idea as jitter on cache expiry and on retries. Kubernetes and systemd timers both offer versions of it. Making a window **the default**, with exact timing as something you ask for, does most of the work.

### Fix 2: capacity that knows the time

Some of the spike cannot be moved. **Month-end invoices really are due on the first.** But unlike most load spikes, **this one is known in advance, exactly.** The jobs are rows in a table with their due times on them.

So do not wait for autoscaling to react to a queue that has already built up. **Scale the workers ahead of it.**

```python
def plan_capacity():
    upcoming = db.count_due(between=(now() + minutes(10),
                                     now() + minutes(20)))
    workers.scale_to(max(BASE, ceil(upcoming / JOBS_PER_WORKER)))
```

At 23:48, the system sees what midnight holds and starts the machines. **Predictive scaling is unusually easy here, because the future is literally in the database.**

### Fix 3: protect what is downstream

Even with more workers, the analytics database can serve only so many reports at once. **More workers would make that worse.** So concurrency is limited per resource:

```yaml
resources:
  analytics-db:   max_concurrent: 200
  email-provider: max_per_second: 500
```

A worker picking up a report job takes one of the 200 slots, or leaves the job queued and takes a different one. **The queue absorbs the spike, and the database sees a steady 200.** A queue that is long and draining steadily is healthy. A database that is down is not.

### Fix 4: keep the urgent lane clear

The reminder due at 00:00:30 must not care about any of this. That is what the **priority queues** from step 2 are for, with one addition: **the high-priority queue has its own reserved workers**, which do not help with the midnight backlog however long it gets. Otherwise, at 00:00:30 every worker is three minutes into a report.

### The order to say them in

In an interview, these compose into a short answer:

| | Question | Mechanism |
|---|---|---|
| 1 | Does it need to run at that instant? | **Smear it over a window** |
| 2 | If it does, will we have the workers? | **Scale ahead of known load** |
| 3 | If we have the workers, will the dependency survive? | **Per-resource concurrency limits** |
| 4 | While all that drains, is urgent work delayed? | **A reserved high-priority lane** |

### Reading the diagram

No new boxes. Put 100,000 on the arrow from the schedulers to the queues, at 00:00:00, and watch where it piles up. Then apply smearing and write the new number on the same arrow.

### What an interviewer will push on

*"A hundred thousand jobs are scheduled for midnight. What happens?"* A queue spike, late starts and overloaded downstream services. Smear jobs that don't need exact timing across a window using a hash of the job id, scale workers ahead of the known load, cap concurrency per downstream resource and reserve capacity for high-priority jobs.

> **New words**
> - **Smearing:** spreading work that is nominally due at one moment across a time window.
> - **Predictive scaling:** adding capacity before load arrives, based on known or forecast demand.

### Check yourself

**1. 72,000 jobs are due at 00:00 and each accepts a one-hour window. After smearing, roughly how many start per second?**
20.

**2. Why can adding workers make the midnight problem worse?**
More workers run more jobs concurrently against the same downstream systems, which can overload them. Concurrency must be limited per resource.

## 7
### Sharing the machine with strangers

The scheduler is now a platform: **400 teams put jobs into it.** The last problems are the ones that come from sharing.

### Problem 1: the team that scheduled two million jobs

On Tuesday morning, the marketing team launches a campaign by creating **one job per customer: 2 million jobs, all due now.** Perfectly legitimate.

They go into the default queue. At 10:05, the payments team's job *"retry failed refund for order 8812"* becomes due, **and joins the queue behind 1.9 million promotional emails.** It will run at about 4 pm.

One tenant has, without any malice, **starved everybody else.**

### Fair queues

The fix is to stop having one line. **Keep a queue per tenant, and have workers take from them in turn.**

```
before:   [ mkt mkt mkt mkt mkt … 1.9M … mkt  payments ]

after:    marketing   [ mkt mkt mkt … 1.9M ]
          payments    [ refund 8812 ]
          search      [ reindex  reindex ]

workers take:  mkt, payments, search, mkt, search, mkt, mkt …
```

The refund runs within seconds. **Marketing's campaign takes almost exactly as long as it would have**, since it gets all the capacity nobody else is using.

Two refinements make it production-grade:

- **Weights.** Payments may be worth three turns to marketing's one
- **A cap on concurrent runs per tenant**, say 500, so that a tenant whose jobs are slow cannot occupy every worker simply by holding them

```python
def next_run():
    for tenant in wrr.order():                 # weighted round robin
        if running[tenant] < limit[tenant]:
            run = queues[tenant].pop_if_any()
            if run:
                return run
    return None
```

It is the same reasoning as the rate limiter and the notification lanes: **a shared resource needs a per-customer limit, or its behaviour is set by its worst customer.**

### Problem 2: the job that will never succeed

A job is created to email user 90211. **Its payload contains a malformed date, and the handler crashes on line 3.**

- Attempt 1: crash. It is retried
- Attempt 2: crash
- Attempt 400: crash
- **It is now three days later.** The job has used worker time on every attempt, filled the logs and, if it crashes the worker process, **killed other jobs running alongside it**

This is a **poison job.** Retrying is the right response to a flaky network and the wrong response to a bug, and a scheduler cannot tell which it is looking at from one failure. **It can tell from a pattern.**

So retries are bounded, with growing gaps, and then the job is **set aside**:

```python
def on_failure(run, error):
    if isinstance(error, Permanent) or run.attempts >= MAX_ATTEMPTS:
        dead_letters.put(run, error=error)
        notify(run.owner, f"{run.handler} gave up after "
                          f"{run.attempts} attempts: {error}")
    else:
        delay = min(3600, 10 * 4 ** run.attempts)
        requeue(run, after=jittered(delay))
```

```
attempt 1   now
attempt 2   +40 s
attempt 3   +3 min
attempt 4   +11 min
attempt 5   +43 min
then        dead-letter queue, and the owner is told
```

The **dead-letter queue** is a parking place for runs that need a human. It needs three things to be useful: the error attached, **a notification to the owning team** and a button to **replay** once the bug is fixed. A dead-letter queue that nobody looks at is a polite way of losing jobs, which was requirement two.

### Problem 3: how do you know it is working?

The last question is what to put on the dashboard, and the callout has a specific answer.

The tempting metrics are about the machinery: CPU on workers, queue depth, jobs per second. **All of them can look excellent while reminders are arriving two hours late.**

Ask what the user of a scheduler was promised. **That their job would start when they said.** So measure that:

> **start delay = the time the run actually started − the time it was scheduled for**

and report its **99th percentile, per priority class.**

| Class | SLO: p99 start delay | Today |
|---|---:|---:|
| High | under 5 s | 2.1 s ✓ |
| Default | under 60 s | 41 s ✓ |
| Low | under 2 h | **5 h 12 min ✗** |

Why each word is there:

- **Start delay**, because it is the promise
- **p99**, because an average of 3 seconds can hide thousands of jobs that were an hour late
- **Per class**, because otherwise a million punctual low-priority jobs can make the number look fine while every payment retry is late

This single number catches nearly everything in the lesson: a dead scheduler shard, a tenant flood, a midnight spike, a poison job occupying workers. **If you could alert on one thing, it would be this.** Alongside it: runs that exhausted their retries, and jobs that were due and have no run at all.

### The whole answer, in one minute

> "Job definitions and runs live in a database indexed by next run time. Sharded schedulers, each owning shards through a lease with a fencing term, turn due jobs into runs keyed by job and scheduled time, so duplicates are impossible to create, and put them on priority queues. Workers hold runs with a heartbeat lease, so execution is at-least-once and handlers are idempotent. Flexible jobs are smeared to flatten midnight, tenants get fair queues and concurrency caps, poison jobs go to a dead-letter queue and the headline SLI is p99 start delay per priority."

### Reading the diagram

The complete system, with one last box: **dead letters**, on an arrow from the workers labelled *give up.* Run three jobs through it: the refund for order 8812, one of the two million promotional emails and the job with the malformed date. They should have three quite different days.

### What an interviewer will push on

*"One team floods the scheduler with millions of jobs. How do you protect the others?"* Per-tenant queues served by weighted round robin, with a cap on concurrent runs per tenant. Bounded retries with a dead-letter queue deal with poison jobs, and I'd alert on p99 start delay per priority class, since that is what users experience.

> **New words**
> - **Poison job:** a job that fails every time it is attempted, usually because of bad input or a bug.
> - **Weighted round robin:** serving several queues in turn, with some queues getting more turns than others.
> - **Start delay:** the time between a run's scheduled time and when it actually began.

### Check yourself

**1. Tenant A has a million queued runs and tenant B has one. With per-tenant round robin, roughly how long does B wait?**
About as long as it takes for a worker to become free and B's turn to come round, which is seconds. It does not wait behind A's million runs.

**2. A job has failed five times with the same parsing error. What should happen?**
It should stop being retried, go to the dead-letter queue with the error attached and notify its owner.

**3. Why is p99 start delay a better headline metric than worker CPU usage?**
It measures what users were promised. CPU can look healthy while jobs are starting hours late.
