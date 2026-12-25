---
title: The slow query clinic
level: advanced
minutes: 14
summary: Five patients, five typical illnesses. Find the slowest query first, then make a diagnosis, and only then treat it.
outcomes:
  - Find the queries that cost the most in total
  - Recognise five frequent causes and their cures
  - Prove that a change has helped
key_points:
  - The most expensive query is often a quick one that runs constantly.
  - pg_stat_statements collects time and calls for every kind of query.
  - Rewriting usually beats indexing, and indexing beats hardware.
  - Before and after with the same parameters and the same amount of data, or else it's guesswork.
references:
  - {kind: docs, title: pg_stat_statements, url: "https://www.postgresql.org/docs/current/pgstatstatements.html", source: PostgreSQL docs, why: "All the columns of the most important view for this job."}
  - {kind: article, title: "Use The Index, Luke", url: "https://use-the-index-luke.com/", source: Markus Winand, why: "For each illness here there's a whole chapter there."}
  - {kind: code, title: explain.depesz.com, url: "https://explain.depesz.com/", source: depesz, why: "Colours the expensive steps in a plan red. Can make names anonymous."}
  - {kind: code, title: PGTune, url: "https://pgtune.leopard.in.ua/", source: PGTune, why: "A sensible starting point for memory settings, once the queries are in order."}
interview:
  - q: The database is at 90 percent CPU. How do you proceed?
    level: advanced
    a: I look at pg_stat_activity to see what's running right now and whether something is stuck, and then at pg_stat_statements sorted by total time. Usually a handful of queries make up most of it. I take the first and look at its plan. In an emergency I stop a runaway query, but I don't change three settings at once, or nobody will know afterwards what it was.
  - q: A report over a year blocks the shop. What are the options?
    level: advanced
    a: In order of effort, look at the plan and index it, move it to a read replica, calculate daily totals in advance and add those up, or move it into a column store. I'd start with daily totals, because the past doesn't change and only today has to be calculated afresh.
---
In a doctor's waiting room, it isn't the loudest who's called first. It's worth finding out who's really in a bad way.

With databases the "loud" one is the report that takes 40 seconds. It runs once a night and disturbs nobody. The quiet one takes 4 ms, and runs three million times a day.

## Who needs help?

The `pg_stat_statements` extension keeps a list, in which queries that differ only in their values are counted as one:

```sql
SELECT round(total_exec_time)              AS total_ms,
       calls,
       round(mean_exec_time::numeric, 2)   AS mean_ms,
       left(query, 60)                     AS query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 10;
```

:::bars
title: "Total time per day"
unit: " s"
caption: "An invented but typical example. 4 ms × 3 million is 12,000 seconds, over three hours of computing time a day. Halving that helps far more than removing the report altogether."
items:
  - {label: "The report, 40 s × 1", value: 40}
  - {label: "The search, 300 ms × 9,000", value: 2700}
  - {label: "The small one, 4 ms × 3,000,000", value: 12000}
:::

## Five patients

:::compare
tabs:
  - label: 1. The packed column
    text: |
      ```sql
      WHERE date_trunc('day', ordered_at) = '2025-06-01'
      ```

      **Finding:** Seq Scan despite an index on `ordered_at`.
      **Cause:** a function around the column.
      **Cure:** write it as a range. Measured on a million rows: 93 ms to 0.3 ms.
  - label: 2. The far page
    text: |
      ```sql
      ORDER BY id LIMIT 20 OFFSET 900000
      ```

      **Finding:** 900,020 rows read, 20 returned.
      **Cause:** OFFSET counts by reading.
      **Cure:** `WHERE id > last_id`. 90 ms to 0.04 ms.
  - label: 3. The indecisive OR
    text: |
      ```sql
      WHERE customer_id = 7 OR phone = '555-0101'
      ```

      **Finding:** reads everything, although one of the two columns has an index.
      **Cause:** for an `OR`, both sides need a path. If one is missing, everything has to be read for it anyway.
      **Cure:** an index on the other column too. If the columns are in **different** tables, two queries with `UNION` often help.
  - label: 4. The number that isn't one
    text: |
      ```sql
      WHERE order_number::int = 4711
      ```

      **Finding:** Seq Scan.
      **Cause:** `order_number` is text, and every value is being converted.
      **Cure:** compare with the text, `= '4711'`. In MySQL this happens silently, without you seeing a conversion.
  - label: 5. The eager COUNT
    text: |
      ```sql
      SELECT count(*) FROM orders;   -- for "page 1 of 48,211"
      ```

      **Finding:** reads everything, on every page view.
      **Cause:** Postgres has to check for each row whether you're allowed to see it.
      **Cure:** do you need the exact number? "More than 10,000" is often enough. Otherwise use the estimate in `pg_class.reltuples`, or a counter kept up to date.
:::

## The treatment, from cheap to expensive

:::order
prompt: In which order do you try the cures?
items:
  - "Don't run the query at all, or less often"
  - "Fetch less: fewer rows, fewer columns"
  - "Rewrite the condition so that an existing index fits"
  - "Add a suitable index"
  - "Calculate results in advance"
  - "More memory, a replica, a larger server"
why: The further down, the more it costs permanently. An index has to be maintained for ever, and a result calculated in advance can go out of date.
:::

The first point gets overlooked. Why does the start page load the list of countries from the database three million times a day? It last changed in 2011.

## When it isn't the query

Sometimes the plan is perfect and it still takes time. Then it's **waiting**. `pg_stat_activity` shows it:

```sql
SELECT pid, now() - query_start AS duration, state,
       wait_event_type, wait_event, left(query, 50)
FROM pg_stat_activity
WHERE state <> 'idle'
ORDER BY duration DESC;
```

If it says `Lock` under `wait_event_type`, no index will help. Somebody's standing in the way, and the lesson on locks shows how to find out who.

:::slides
title: Where did the time go?
nodes:
  a: service 0,1.5 Your program
  p: queue 3.4,1.5 Pool
  l: lock 6.8,1.5 Lock
  w: db 10.2,1.5 Work
frames:
  - title: Waiting for a connection
    text: "All the connections are taken. The database knows nothing about it, and the query hasn't even started."
    links: ["a ~> p"]
    hot: [p]
  - title: Waiting for a lock
    text: "The query has begun, but another transaction is holding the row. It shows up in pg_stat_activity."
    links: ["a -> p", "p ~> l"]
    hot: [l]
  - title: Real work
    text: "Only this is what EXPLAIN shows you. Then comes the way back, with all the rows across the network."
    links: ["a -> p", "p -> l", "l ~> w"]
    hot: [w]
:::

## Did it help?

Write down before and after: the same parameters, the same amount of data, several runs, and the number of pages as well as the time. After deployment, look at `pg_stat_statements` again. A cure that only works on the test computer isn't one.

:::note
kind: warning
title: One change at a time
text: |
  Two new indexes and a rewritten query, all in one release, and it's faster. What did it? Nobody knows, and the unnecessary index stays for ever because no one dares remove it.
:::

:::quiz
questions:
  - q: "Which query do you look at first?"
    options: ["2 seconds, 10 times a day", "30 seconds, once a day", "8 ms, 5 million times a day", "500 ms, 1,000 times a day"]
    answer: 3
    why: 40,000 seconds a day. The others add up to 20, 30 and 500 seconds.
  - q: "The plan is good, and in pg_stat_activity it says wait_event_type = Lock. What does that mean?"
    options: ["There's an index missing", "The statistics are out of date", "The disk is full", "The query is waiting for another transaction"]
    answer: 4
    why: It isn't doing any work. The question is which transaction is holding on, and why it's taking so long.
:::

:::think
prompt: |
  A colleague suggests: "Let's cache the results for five minutes, then it doesn't matter that the query takes 3 seconds." When's that a good idea?
answer: |
  When the result is the **same for many people** and may be a little old: a list of bestsellers, say. It's a poor idea when every customer gets their own result, since then the cache hardly ever hits. And it hides the problem: every five minutes somebody waits for three seconds, and when the cache is emptied, everyone does at the same time. First look at the plan. If 3 seconds turn into 5 ms, you won't need the cache or the trouble of keeping it fresh.
:::
