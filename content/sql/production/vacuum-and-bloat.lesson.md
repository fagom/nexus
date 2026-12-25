---
title: The rows that are still there
level: advanced
minutes: 12
summary: Postgres never overwrites a row. It writes a new one and leaves the old one lying around. VACUUM tidies up afterwards, and one forgotten transaction can stop it doing so.
outcomes:
  - Explain MVCC and where dead rows come from
  - Say what VACUUM does and what it doesn't
  - Find out why a table keeps growing although it hardly gains any rows
key_points:
  - An UPDATE is a new row version plus a dead old one.
  - VACUUM makes the space reusable. It usually doesn't give it back to the operating system.
  - A long-open transaction prevents tidying up in the whole database.
  - Don't switch autovacuum off. Make it run more often on busy tables.
references:
  - {kind: docs, title: Routine vacuuming, url: "https://www.postgresql.org/docs/current/routine-vacuuming.html", source: PostgreSQL docs, minutes: 29, why: "Everything VACUUM does, including the wraparound protection."}
  - {kind: video, title: "PostgreSQL Internals in Action: MVCC", url: "https://www.youtube.com/watch?v=TBmDBw1IIoY", source: Denis Magda, minutes: 16, why: "Shows the hidden columns and old versions with your own eyes."}
  - {kind: article, title: Transaction ID wraparound in Postgres, url: "https://blog.sentry.io/transaction-id-wraparound-in-postgres/", source: Sentry, minutes: 14, why: "What happened when VACUUM couldn't keep up at Sentry. An outage worth reading about."}
interview:
  - q: A table has 100,000 rows, but takes up 20 GB. How can that be?
    level: advanced
    a: "Bloat: many updates have left dead versions behind, and VACUUM couldn't keep up or wasn't allowed to remove them. I check n_dead_tup and last_autovacuum, and look for long transactions, abandoned replication slots and prepared transactions. After fixing the cause I shrink the table with pg_repack, or with VACUUM FULL if a full lock is acceptable."
  - q: Why don't readers block writers in Postgres?
    level: advanced
    a: Because of MVCC. A writer creates a new version and leaves the old one. Each transaction has a snapshot that says which versions it may see. So a reader goes on seeing the old one while the new one is being written. The price is that old versions have to be cleared away later on.
---
A library with an unusual rule: nothing's ever corrected in a book. If there's a mistake on page 12, a new page 12 is glued in at the back, and a slip on the old one says "no longer valid". Whoever's already reading carries on undisturbed.

It's a lovely arrangement for readers. But somebody has to throw out the old pages now and again, or the building fills up.

## Versions instead of overwriting

:::slides
title: UPDATE leaves something behind
frames:
  - title: Before
    text: "One row, one version."
    viz:
      - type: table
        cols: [place, id, balance, valid for]
        cells: [[1, 7, 100, everyone]]
        tones: {"0,2": found}
  - title: UPDATE balance = 110
    text: "Postgres writes a second version. The old one is still there, because a report that began earlier may still need it."
    viz:
      - type: table
        cols: [place, id, balance, valid for]
        cells: [[1, 7, 100, older transactions], [2, 7, 110, newer ones]]
        tones: {"0,2": amber, "1,2": found}
  - title: Nobody needs it any more
    text: "The report is finished. No transaction can see the old version now. It's dead, but it still takes up space."
    viz:
      - type: table
        cols: [place, id, balance, valid for]
        cells: [[1, 7, 100, nobody], [2, 7, 110, everyone]]
        tones: {"0,2": bad, "1,2": found}
  - title: After VACUUM
    text: "The place is free, and the next row can go there. The file on disk hasn't become smaller."
    viz:
      - type: table
        cols: [place, id, balance, valid for]
        cells: [[1, "", "", free], [2, 7, 110, everyone]]
        tones: {"0,3": dim, "1,2": found}
:::

This is called **MVCC**, multi-version concurrency control. It's why readers and writers don't get in each other's way. A `DELETE` works the same: the row is only marked.

## Trying it out

A table with 100,000 rows, autovacuum switched off for the experiment, and three times an `UPDATE` on every row:

:::bars
title: "Size of the same 100,000 rows"
unit: " MB"
caption: "Measured. After three updates about 300,000 dead versions were lying in it. VACUUM made the space free but the file stayed at 14 MB. The next UPDATE used it again without growing. Only VACUUM FULL, which rewrites everything, made it small."
items:
  - {label: At the start, value: 3.5}
  - {label: After three UPDATEs, value: 14}
  - {label: After VACUUM, value: 14}
  - {label: After VACUUM FULL, value: 3.5}
:::

Space taken up beyond what's needed is called **bloat**. A bit of it is normal and even useful, since there's always room for new versions. Four times as much means that every scan reads four times as many pages.

:::compare
tabs:
  - label: VACUUM
    text: |
      Makes dead rows' space reusable, updates the visibility map (good for index-only scans), and protects against the transaction counter running out. Runs alongside normal operation. **Autovacuum** does this by itself.
  - label: VACUUM FULL
    text: |
      Rewrites the table and makes the file small. While it does, **nobody can read or write**. An emergency measure for quiet hours. The `pg_repack` extension does nearly the same with only short locks.
  - label: ANALYZE
    text: |
      Has nothing to do with tidying up. It collects statistics for the planner. Autovacuum does it along the way, which is why the two are often mentioned together.
:::

## When tidying up doesn't work

VACUUM can only remove what **no one can see any more**. If somebody opened a transaction this morning and forgot about it, every version since then might still be visible to it. In the **whole** database, not just in the tables it touched.

:::cards
title: Who's holding on to the old versions?
items:
  - {front: "A forgotten transaction", back: "`idle in transaction` in `pg_stat_activity`, for hours. Set `idle_in_transaction_session_timeout`."}
  - {front: "A long report", back: "Four hours on the main database. It belongs on a replica. If `hot_standby_feedback` is on there, though, even that holds up the main one."}
  - {front: "An abandoned replication slot", back: "Someone's replica was switched off, but its slot is still waiting. It also holds on to the log, until the disk is full. Look in `pg_replication_slots`."}
  - {front: "Autovacuum can't keep up", back: "By default it starts when a fifth of the rows have changed. With 500 million rows that's 100 million. Set `autovacuum_vacuum_scale_factor` for this one table to 0.01."}
:::

```sql
SELECT relname, n_live_tup, n_dead_tup, last_autovacuum
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC LIMIT 10;
```

:::note
kind: warning
title: Don't switch it off
text: |
  "Autovacuum is using so much disk, let's turn it off." That works for a few weeks. Then the tables are bloated, and at some point the database forces a clean-up, because its transaction numbers are running out. In the worst case it stops accepting writes. Better often and little than rarely and a lot.
:::

## Fewer dead rows to begin with

- **Don't update what hasn't changed.** `UPDATE … WHERE status IS DISTINCT FROM 'paid'` doesn't touch rows that already say it.
- **Keep busy columns separate.** A `last_seen` that changes every minute makes a new version of the whole wide user row each time. It's better off in a narrow table.
- **Don't index what changes all the time.** If no indexed column changes and there's room on the page, Postgres can save itself all the work on the indexes (a *HOT update*).
- **Delete by dropping.** Old log data in monthly partitions disappears without leaving a single dead row. That's the next lesson.

:::quiz
questions:
  - q: "You delete half of the rows, and the disk is exactly as full as before. Why?"
    options: ["The deletion failed", "The rows are in the cache", "The space is free inside the table, but the file doesn't shrink", "The indexes have grown"]
    answer: 3
    why: After VACUUM the space can be used by new rows in this table. Only a rewrite gives it back.
  - q: "Dead rows are piling up in every table, although autovacuum is running. What do you look for first?"
    options: ["A transaction that's been open for a long time", "Too little memory", "Missing indexes", "Too many connections"]
    answer: 1
    why: As long as it could still see the old versions, nothing may be removed, anywhere in the database.
:::

:::video
youtube_id: TBmDBw1IIoY
title: "PostgreSQL Internals in Action: MVCC"
channel: Denis Magda
minutes: 16
why: "The versions you've just seen in a drawing, on a real database."
:::

:::think
prompt: |
  You use a table as a job queue: 1,000 jobs per second are inserted, changed to "done" and deleted. The table never holds more than a few hundred live rows. Even so, fetching a job gets slower and slower. Why, and what do you do?
answer: |
  Each job leaves at least two dead versions behind, so 2,000 a second. The worker looks for the oldest job and has to step over all the dead ones at the front of the index. If somebody runs a one-hour report next door, seven million of them pile up. Remedies: autovacuum for this table set very eagerly, no long transactions on this database, and at larger numbers use partitions that you empty in turn with `TRUNCATE`, or a real queue. That's the honest limit of "Postgres is good enough as a queue". It's quite high, but it exists.
:::
