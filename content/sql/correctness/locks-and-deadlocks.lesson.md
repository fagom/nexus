---
title: Locks and deadlocks
level: advanced
minutes: 13
summary: Locks make sure two people don't write in the same place at once. Things go wrong when somebody holds one too long, or when two of them wait for each other.
outcomes:
  - Say who waits for whom in everyday reading and writing
  - Explain how a deadlock comes about, and prevent it with a fixed order
  - Build a simple job queue with SKIP LOCKED
key_points:
  - In Postgres, readers don't block writers and writers don't block readers.
  - Row locks last until the end of the transaction. Short transactions are the best protection.
  - Deadlocks disappear if everyone locks in the same order.
  - An ALTER TABLE that's waiting blocks everyone who comes after it. Set lock_timeout.
references:
  - {kind: docs, title: Explicit locking, url: "https://www.postgresql.org/docs/current/explicit-locking.html", source: PostgreSQL docs, minutes: 13, why: "The table showing which lock gets in the way of which."}
  - {kind: video, title: All Postgres Locks Explained | A Deep Dive, url: "https://www.youtube.com/watch?v=URwmzTeuHdk", source: Hussein Nasser, minutes: 48, why: "Goes through every kind of lock with examples."}
  - {kind: article, title: Zero-downtime migrations need lock_timeout and retries, url: "https://postgres.ai/blog/20210923-zero-downtime-postgres-schema-migrations-lock-timeout-and-retries", source: Postgres.ai, why: "The queue behind a waiting ALTER TABLE, and how to avoid it."}
interview:
  - q: What is a deadlock, and what do you do about it?
    level: intermediate
    a: Two transactions each hold something the other needs, and both wait for ever. The database notices, and stops one of them. In the program I repeat the stopped one. To prevent it I make sure that all the code locks rows in the same order, for example by ascending id, and keep transactions short.
  - q: How do you build a job queue in Postgres that several workers can use?
    level: advanced
    a: "A jobs table, and each worker takes one with SELECT … WHERE status = 'ready' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED. Others skip the locked row and take the next. If a worker dies, its transaction ends and the job is free again. For long jobs I set a status and a time limit, so that no transaction stays open for minutes."
---
Two cars meet on a narrow bridge, one from each side. Each waits for the other to reverse. They'd still be standing there tonight if the police didn't send one of them back.

That's a **deadlock**. And the police exist in Postgres too. They come after one second.

## Who's in whose way?

Postgres keeps old versions of a row (more about that in the lesson on VACUUM). That gives you a very pleasant rule:

:::compare
tabs:
  - label: Reading and writing
    text: |
      They **don't disturb** each other. If A is changing a row, B still reads the last committed version. No waiting.
  - label: Writing and writing
    text: |
      Two who want to change the **same row**: the second waits until the first commits or rolls back. Different rows: no problem.
  - label: SELECT … FOR UPDATE
    text: |
      Reading with the announcement "I'll be changing this". It counts as writing. Ordinary reading still works, but another `FOR UPDATE` waits.
  - label: ALTER TABLE
    text: |
      Usually wants the **whole table** for itself, against readers too. Mostly for milliseconds. If it gets its turn, that is.
:::

A lock is held until the **end of the transaction**, and not until the end of the statement. If you do `UPDATE` and then spend five minutes calculating something, everyone else who needs this row waits for five minutes.

## The deadlock

Asha transfers money to Ben. At the same moment Ben transfers some to Asha.

:::slides
title: Two transfers, crossing
nodes:
  t1: worker 0,1.6 T1 | Asha to Ben
  t2: worker 10,1.6 T2 | Ben to Asha
  a: lock 5,0 Asha's row
  b: lock 5,3.2 Ben's row
frames:
  - title: Each takes the first
    text: "T1 locks Asha's row, and T2 locks Ben's. No problem so far."
    links: ["t1 -> a: holds", "t2 -> b: holds"]
  - title: Each wants the second
    text: "T1 now needs Ben's row, and waits for T2. T2 needs Asha's, and waits for T1. Neither can go on."
    links: ["t1 -> a", "t2 -> b", "t1 ..> b: waits", "t2 ..> a: waits"]
    hot: [t1, t2]
  - title: The police
    text: "After one second (deadlock_timeout) Postgres checks whether there's a circle, and stops one of them. The other goes on normally."
    links: ["t1 -> a", "t1 ~> b: gets it"]
  - title: The fixed order
    text: "If both always lock the smaller id first, both start with Asha's row. The second one waits at the entrance. No circle can form."
    links: ["t1 -> a: holds", "t2 ..> a: waits"]
    hot: [a]
:::

I set this up on my computer. After 1.01 seconds this came back:

```text
ERROR:  deadlock detected
DETAIL:  Process 37261 waits for ShareLock on transaction 9828; blocked by process 37262.
         Process 37262 waits for ShareLock on transaction 9827; blocked by process 37261.
```

The two sentences describe the circle. In the server log you'll also find the two statements.

**Prevention:** lock everything you need at the beginning, in a fixed order.

```sql
SELECT id FROM accounts WHERE id IN (1, 2) ORDER BY id FOR UPDATE;
```

And your program should repeat a transaction that was stopped by a deadlock (code `40P01`). With many different places in the code, you'll never prevent every one.

## Useful skipping

Several workers take jobs from a table. Without care, all of them wait for the same first job. `SKIP LOCKED` says: "If it's taken, give me the next."

```sql
BEGIN;
SELECT id, payload FROM jobs
WHERE status = 'ready'
ORDER BY id
LIMIT 1
FOR UPDATE SKIP LOCKED;
-- do the job
UPDATE jobs SET status = 'done' WHERE id = …;
COMMIT;
```

Two workers at the same time got jobs 1 and 2 in my test, without waiting. If one crashes, its transaction ends and the job becomes free. For many applications that's all the queue they need.

:::note
kind: tip
title: The other setting
text: |
  `FOR UPDATE NOWAIT` doesn't wait and doesn't skip, but reports an error at once. Right if a person is sitting in front of it: "Somebody else is editing this just now."
:::

## The queue behind ALTER TABLE

This has brought down many a shop at lunchtime:

:::order
prompt: How does a harmless ALTER TABLE paralyse the whole application?
items:
  - "A report has been reading the orders table for ten minutes"
  - "ALTER TABLE wants the table for itself, and has to wait for the report"
  - "New requests queue up behind the ALTER TABLE, even plain SELECTs"
  - "All the connections in the pool are waiting"
  - "The website returns errors"
why: The ALTER TABLE itself would've taken a millisecond. It was the waiting that did it. With a time limit it would simply have given up and tried again.
:::

```sql
SET lock_timeout = '2s';
ALTER TABLE orders ADD COLUMN note text;
```

If it doesn't get its turn within two seconds, it gives up. The queue clears. Try again a little later.

## Who's blocking?

```sql
SELECT pid, pg_blocking_pids(pid) AS blocked_by,
       now() - xact_start AS open_for, state, left(query, 60) AS query
FROM pg_stat_activity
WHERE cardinality(pg_blocking_pids(pid)) > 0
   OR state = 'idle in transaction';
```

Look out for `idle in transaction`: a transaction that's open and doing **nothing**. Someone forgot `COMMIT`, or the program is waiting for something else. `idle_in_transaction_session_timeout` ends such sessions by itself.

:::quiz
questions:
  - q: "In Postgres, A is changing row 5 and hasn't committed yet. B runs a normal SELECT on row 5. What happens?"
    options: ["B reads the old version straight away", "B waits for A", "B reads the uncommitted value", "There's a deadlock"]
    answer: 1
    why: Readers aren't blocked by writers. B sees the last committed state.
  - q: "What's the most effective way to prevent deadlocks?"
    options: ["Raise deadlock_timeout", "Use a larger server", "Leave out transactions", "Always lock rows in the same order"]
    answer: 4
    why: Without crossing there's no circle. A longer time limit only makes everyone wait longer.
  - q: "Why do SELECTs get stuck when an ALTER TABLE is waiting?"
    options: ["ALTER TABLE has already deleted the table", "SELECT needs a lock on every row", "They line up behind its request for the whole table", "The planner is recalculating"]
    answer: 3
    why: Locks are given out in order. Whoever comes after the ALTER TABLE and gets in its way waits too.
:::

:::think
prompt: |
  A colleague sees many deadlocks in the log, and suggests: "We lock the whole table before every transfer." Does that solve it, and at what cost?
answer: |
  It solves it. With only one lock there can be no circle. But now **all** transfers run one after another, even those between people who've nothing to do with each other. At 5 ms per transfer, that's 200 per second and not one more. Sorting by id costs one line and leaves everything else in parallel. Large locks are easy to think about and expensive to run. Try the order first.
:::
