---
title: Backups and replicas
level: advanced
minutes: 13
summary: A replica protects you from a broken server. A backup protects you from yourself. You need both, and a backup nobody has ever restored is only a hope.
outcomes:
  - Distinguish replicas from backups by what they protect against
  - Explain how the write-ahead log makes point-in-time recovery possible
  - Settle how much data loss and downtime is acceptable before it happens
key_points:
  - A mistaken DELETE reaches the replica within milliseconds. It isn't a backup.
  - A base copy plus the log gives you any point in time you like.
  - RPO is how much data you may lose. RTO is how long it may take.
  - Practise restoring, on a schedule, with a stopwatch.
references:
  - {kind: docs, title: Continuous archiving and point-in-time recovery, url: "https://www.postgresql.org/docs/current/continuous-archiving.html", source: PostgreSQL docs, minutes: 31, why: "How it works, straight from the source."}
  - {kind: article, title: Postmortem of database outage of January 31, url: "https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/", source: GitLab, minutes: 24, why: "Several ways of backing up, and none of them worked when it mattered. Honest and unforgettable."}
  - {kind: docs, title: Log-shipping standby servers, url: "https://www.postgresql.org/docs/current/warm-standby.html", source: PostgreSQL docs, minutes: 24, why: "Synchronous and asynchronous replication, in detail."}
  - {kind: code, title: pgBackRest, url: "https://pgbackrest.org/", source: pgBackRest, why: "One of the well-established tools. Don't write your own script for this."}
interview:
  - q: We have three replicas. Do we still need backups?
    level: beginner
    a: Yes. Replicas copy everything, including a DROP TABLE or a bug that overwrites prices, and within milliseconds. They help against broken hardware. Against mistakes and attacks you need backups that go back in time, are kept elsewhere, and can't be deleted with the same access.
  - q: A user saves their profile, reloads and sees the old values. Why?
    level: intermediate
    a: Writing went to the main server and reading to a replica that was a little behind. Solutions are reading from the main server for a few seconds after a write, waiting for a certain log position on the replica, or only using replicas for things that may be slightly old. I'd also monitor the lag, so that seconds don't become minutes.
---
On 31 January 2017 an engineer at GitLab wanted, late in the evening, to clear an empty directory on the replica. They were on the wrong server. After a second or two they noticed and stopped. Of about 300 GB, 4.5 GB were left.

Then the team went through its backups. One method after another turned out not to be running, or to be empty. What saved most of it was a copy that somebody had happened to make by hand six hours earlier.

GitLab published all of it, which is why the whole industry has learned from it.

## Two different protections

:::sort
prompt: Replica or backup, what helps?
buckets: [Replica, Backup]
items:
  - {text: "The server's hard disk fails", into: Replica, why: "The replica takes over within seconds. Restoring a backup would take hours."}
  - {text: "Somebody runs DELETE without WHERE", into: Backup, why: "The replica has carried it out too, long ago."}
  - {text: "A bug has been writing wrong prices for three days", into: Backup, why: "You need the state from three days ago."}
  - {text: "Many reports are slowing down the shop", into: Replica, why: "Reading can be moved there."}
  - {text: "An attacker encrypts everything they can get at", into: Backup, why: "Only if it's kept separately, with separate access. Otherwise it's gone too."}
:::

## The log makes it possible

Before Postgres changes a table on disk, it writes down what it's going to do in the **write-ahead log**, WAL for short. If the power fails, it reads the log after starting and catches up. That's the promise behind `COMMIT`.

This log can do two more things. Send it to another server as it's written, and you have a **replica**. Store it away, and you can play it back later up to any point:

:::slides
title: Back to 14:02
nodes:
  b: blob 0,1.6 Base copy | Sunday
  w1: doc 3.2,1.6 WAL | Monday
  w2: doc 6,1.6 WAL | Tuesday
  x: clock 8.8,1.6 14:03 | the mistake
  n: db 4.6,4.2 New server
frames:
  - title: What you have
    text: "A complete copy from Sunday, and all the log pieces since. On Tuesday at 14:03, somebody empties the orders table."
    links: ["b -> w1", "w1 -> w2", "w2 -> x"]
    hot: [x]
  - title: Restore the copy
    text: "On a new server, beside the old one. Not over it, since you may still need what's there."
    links: ["b ~> n"]
  - title: Play the log back
    text: "Up to 14:02, and no further. The server goes through Monday and Tuesday again in fast motion."
    links: ["w1 ~> n", "w2 ~> n"]
    hot: [n]
  - title: Fetch the orders
    text: "Now copy the one table back into the live database. Everything that customers have done since then in other tables stays."
    hot: [n]
:::

This is called **point-in-time recovery**, PITR. Managed databases usually offer it at the press of a button. Check how many days it goes back.

:::compare
tabs:
  - label: PITR
    text: |
      A copy of all the files, plus the log. Any point in time, for the whole server. The standard for production.
  - label: pg_dump
    text: |
      Exports the contents as SQL or in a format of its own. Can restore single tables, and suits moving to a newer version. But it's a **snapshot**: with one dump each night, you lose up to a day. And for large databases, restoring takes hours.
  - label: Snapshot of the disk
    text: |
      Quick, offered by every cloud provider. Good as a base copy. By itself it's also only one moment in time.
:::

## Two numbers that somebody has to decide

:::cards
title: How bad may it be?
items:
  - {front: "RPO, recovery point objective", back: "How much data may be lost? \"Five minutes\" means that the log is stored away at least every five minutes."}
  - {front: "RTO, recovery time objective", back: "How long may it take until everything's running again? \"One hour\" means that restoring has to be **practised** to be faster than that."}
:::

This isn't a technical question but one for the business. "None and none at all" is the first answer, until the price is on the table. For a web shop five minutes and one hour are a common result. For an internal wiki, a day may be fine.

## Replicas have a delay

A replica is normally **asynchronous**: the main server confirms `COMMIT` without waiting for it. The delay is mostly milliseconds, but under load it can be seconds or minutes.

That has two consequences. A user may not see their own change straight away if reading goes to the replica. And if the main server dies, the last few transactions may be missing. With **synchronous** replication the main one waits for the confirmation. Nothing gets lost, but every write takes longer, and if the only synchronous replica goes down, writing stops. So people who do this have at least two.

## Practising

:::order
prompt: Four times a year. How does a restore exercise go?
items:
  - "Pick a point in time, such as last Tuesday at 14:02"
  - "Start the stopwatch"
  - "Restore onto a new server, using only the written instructions"
  - "Check the contents: how many orders, when was the last one?"
  - "Write down the time, and compare it with the RTO"
  - "Correct the instructions where they were wrong"
why: The instructions are always wrong somewhere. Better to find out on a Wednesday morning than at three at night. And let somebody do it who's never done it before.
:::

:::note
kind: warning
title: Four questions for your backup
text: |
  Is there an alarm if it **doesn't** run? Is it stored in a different place from the database? Can the person or program that can delete the database also delete the backup? And when did somebody last restore from it?
:::

:::quiz
questions:
  - q: "At 10:00 a table is dropped by mistake. You have a replica and a pg_dump from 02:00. What can you get back?"
    options: ["Everything, from the replica", "The state at 10:00, from the dump", "The state at 02:00, from the dump", "Nothing"]
    answer: 3
    why: The replica has dropped the table as well. Without the archived log, eight hours are missing. With PITR you'd get to 09:59.
  - q: "RPO five minutes, RTO two hours. What does that mean?"
    options: ["At most five minutes of data lost, and running again within two hours", "Backups take five minutes, twice an hour", "The outage lasts at most five minutes", "A restore test every two hours"]
    answer: 1
    why: The P is for the point you get back to, and the T for the time it takes.
  - q: "Why do you restore onto a new server rather than over the damaged one?"
    options: ["It's quicker", "Postgres doesn't allow anything else", "The licence demands it", "The damaged one may still hold data that isn't in the backup"]
    answer: 4
    why: If the restore goes wrong, or a few hours are missing, you still have the original. Never destroy evidence and data in a hurry.
:::

:::read
title: Postmortem of database outage of January 31
url: https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/
source: GitLab
minutes: 24
why: "Pay attention to the tone. It doesn't look for someone to blame, but for the reasons why it was possible."
:::

:::think
prompt: |
  This is the end of the course. A small team runs a shop on a single Postgres server, with a nightly `pg_dump` onto the same disk. Name the three improvements you'd make first.
answer: |
  1. **Get the copy off the disk**, today. To another place, with access that can only add and not delete. As it is, one broken disk takes both.
  2. **Restore it once**, this week. You'll learn whether it's complete, and how long it takes.
  3. **Archive the log**, with a tool such as pgBackRest or by moving to a managed database. That reduces the possible loss from a day to minutes.

  A replica comes only after that. It's the thing people like to build first, because it's more fun. But "somebody deleted something" happens far more often than "the server exploded".
:::
