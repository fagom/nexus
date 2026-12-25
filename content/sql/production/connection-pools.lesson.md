---
title: Connection pools
level: advanced
minutes: 12
summary: Every connection costs the database a process and memory. A pool shares a few among many, and a smaller pool is surprisingly often the faster one.
outcomes:
  - Explain why opening a connection for each request doesn't work
  - Estimate a sensible pool size
  - Know what stops working behind PgBouncer in transaction mode
key_points:
  - In Postgres each connection is a process of its own on the server.
  - More connections than the server can work through only create a crowd.
  - Total connections = instances × pool size. Scaling up multiplies it.
  - In transaction mode you get a different connection each time, so nothing may stick to one.
references:
  - {kind: article, title: About pool sizing, url: "https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing", source: HikariCP, minutes: 10, why: "The classic on why a small pool wins."}
  - {kind: article, title: How to manage connections efficiently in Postgres, url: "https://brandur.org/postgres-connections", source: Brandur Leach, minutes: 12, why: "From the first connection limit to PgBouncer, told as growth."}
  - {kind: docs, title: PgBouncer features, url: "https://www.pgbouncer.org/features.html", source: PgBouncer, why: "The table of what works in which mode."}
  - {kind: video, title: "Why 1000 Connections Crash Postgres | Connection Pooling & PgBouncer Explained", url: "https://www.youtube.com/watch?v=y3oAiv4hfIo", source: Chai aur Code, minutes: 20, why: "Shows the effect, live."}
interview:
  - q: How large do you make the connection pool?
    level: advanced
    a: I start from the database and not from the application. As a first value a few connections per CPU core in total, divided among all the instances, and leave some spare for administration. Then I measure waiting time in the pool and load on the database. If the database is busy, a larger pool only makes things worse.
  - q: After scaling from 5 to 40 instances the database reports "too many clients". What do you do?
    level: advanced
    a: 40 instances with 20 connections each are 800. In the short term I reduce the pool per instance. In the long term I put PgBouncer in transaction mode in between, so that many clients share a few real connections, and check beforehand whether the code relies on anything that lives in the session.
---
A bank with 500 customers and four counters. Nobody would think of building 500 counters. You make a queue, and those four never stand idle.

A **connection pool** is that queue.

## What a connection costs

Opening a connection means: network, encryption, checking the password, and in Postgres a **process of its own** on the server. That's many milliseconds before the first query, and several megabytes for as long as it lives.

If every web request opens one and closes it again, the opening often takes longer than the query. So you keep some open and lend them out:

:::slides
title: Lending connections
nodes:
  r1: client 0,0 Request 1
  r2: client 0,1.6 Request 2
  r3: client 0,3.2 Request 3
  p: queue 4,1.6 Pool | 2 connections
  d: db 8.4,1.6 Database
frames:
  - title: Borrow
    text: "Two requests get one each. They're already open, so it takes no time."
    links: ["r1 ~> p", "r2 ~> p", "p -> d"]
  - title: Wait
    text: "The third one waits. That's intended. It waits in your program, where it costs nearly nothing, and not in the database."
    links: ["r3 ..> p: waits"]
    hot: [r3]
  - title: Give back
    text: "Request 1 is finished after 5 ms and gives its connection back. Request 3 gets it. Two connections with 5 ms each manage 400 queries per second."
    links: ["r3 ~> p", "p -> d"]
:::

## Why smaller is often faster

A server with 8 cores can calculate 8 things at the same time. If you give it 300 queries at once, they take turns. Every one of them gets slower, they compete for memory and for locks, and the switching costs time as well.

:::bars
title: "Capacity of a pool, at 5 ms per query"
unit: " /s"
caption: "Simple arithmetic: connections ÷ 0.005 s. It only holds as long as the server can really work on all of them at once. With 8 cores that's over well before 200 connections."
items:
  - {label: 4 connections, value: 800}
  - {label: 10 connections, value: 2000}
  - {label: 20 connections, value: 4000}
:::

An old rule of thumb is **cores × 2, plus a bit** for the whole database. That isn't a law, but a good place to begin. From there you measure. If requests are waiting in the pool **and** the database is bored, make it larger. If the database is busy, making the pool larger makes it worse.

## The multiplication nobody does

```text
instances × processes per instance × pool size = connections
   20     ×            4           ×    10     =    800
```

Postgres allows 100 connections out of the box (`max_connections`). The error is called `FATAL: sorry, too many clients already`. It typically comes on the day with the most visitors, when the platform automatically starts more instances.

:::order
prompt: "\"Too many clients already\". What do you do, one after the other?"
items:
  - "Look at who holds how many connections, in pg_stat_activity"
  - "Look for idle ones and for \"idle in transaction\""
  - "Repair the place that doesn't give connections back"
  - "Reduce the pool size per instance"
  - "Put a shared pooler in between"
  - "Raise max_connections, if it's still necessary"
why: Raising the limit is the first idea and should be the last. It hides a leak until it's bigger.
:::

## A shared pooler

With many instances, or with functions that start and die by the second, a pool in each program isn't enough. Then you put **PgBouncer** or something like it in between. Thousands of clients connect to it, and it holds twenty real connections.

:::compare
tabs:
  - label: Session mode
    text: |
      A client keeps its connection until it logs off. Everything works as usual. It saves little if clients stay connected for a long time.
  - label: Transaction mode
    text: |
      A client gets a real connection only for the length of **one transaction**. That's what makes the big saving possible.

      The price: the next transaction may run on a different connection. Whatever's attached to the session gets lost, or lands on a stranger.
  - label: What to look out for
    text: |
      In transaction mode, these don't work or need care:

      - `SET …` for the session (use `SET LOCAL` inside the transaction)
      - advisory locks for the session
      - `LISTEN`
      - temporary tables across several transactions
      - prepared statements, which newer versions of PgBouncer support once `max_prepared_statements` is set
:::

:::note
kind: warning
title: The nasty kind of bug
text: |
  `SET search_path` or `SET app.user_id` in transaction mode sticks to the **real** connection, and the next customer gets it. If your access rules depend on it, somebody sees someone else's data. `SET LOCAL` disappears with the transaction.
:::

## Three settings that help at night

- **A time limit for waiting in the pool**, a few seconds. An early error is better than ten thousand requests queuing up quietly.
- **A maximum lifetime** for connections, half an hour for example. Then a pool also notices when the database has moved to another server.
- **`idle_in_transaction_session_timeout`** on the server. It ends sessions that have forgotten their `COMMIT`.

:::quiz
questions:
  - q: "16 instances with a pool of 25 each. How many connections can that become?"
    options: ["25", "41", "100", "400"]
    answer: 4
    why: Each instance has its own pool. Together that's far above the default limit of 100.
  - q: "Requests wait for the pool, and the database's CPU is at 95 percent. What helps?"
    options: ["Double the pool", "Find the expensive queries", "Remove the pool", "Remove the time limit"]
    answer: 2
    why: The database is the bottleneck. More queries at once would make each one slower still.
  - q: "Which of these is dangerous behind a pooler in transaction mode?"
    options: ["SET app.user_id = 7", "SELECT … FOR UPDATE inside a transaction", "INSERT … RETURNING", "BEGIN … COMMIT with three statements"]
    answer: 1
    why: It stays on the real connection, and the next client inherits it. The others live inside one transaction.
:::

:::video
youtube_id: y3oAiv4hfIo
title: "Why 1000 Connections Crash Postgres | Connection Pooling & PgBouncer Explained"
channel: Chai aur Code
minutes: 20
why: "You see how the server behaves as the number grows."
:::

:::think
prompt: |
  In your program, a request handler takes a connection from the pool, and then, while still holding it, calls a function that takes a **second** one. The pool has 10. What can happen when 10 requests arrive at the same moment?
answer: |
  Each of the ten holds one and waits for a second. None is free, and none ever will be. A deadlock, but **in the pool**, so the database doesn't notice and doesn't help. It goes on until the time limit strikes. The cure: use one connection per request and pass it on. If you really do need two, the pool has to be larger than the number of requests at the same time.
:::
