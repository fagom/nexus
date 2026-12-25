---
title: Reading EXPLAIN
level: advanced
minutes: 13
summary: EXPLAIN ANALYZE shows what the database really did. Three numbers are enough to find the culprit in most plans.
outcomes:
  - Read a plan from the inside out
  - Compare estimated and real rows, and multiply by loops
  - Recognise the usual warning signs in a plan
key_points:
  - EXPLAIN shows the plan. EXPLAIN ANALYZE also runs the query, including an UPDATE.
  - The deepest step in the plan runs first.
  - Look for large time, large gaps between estimate and reality, and many removed rows.
  - Times and rows are given per loop. Multiply them by loops.
references:
  - {kind: docs, title: Using EXPLAIN, url: "https://www.postgresql.org/docs/current/using-explain.html", source: PostgreSQL docs, minutes: 30, why: "The reference, with every kind of step."}
  - {kind: video, title: A beginners guide to EXPLAIN ANALYZE, url: "https://www.youtube.com/watch?v=31EmOKBP1PY", source: Tiger Data, minutes: 30, why: "Michael Christofides builds a tool for reading plans, and shows how to approach one."}
  - {kind: code, title: explain.dalibo.com, url: "https://explain.dalibo.com/", source: Dalibo, why: "Paste in a plan and see it as a tree. Leave out real customer data."}
interview:
  - q: How do you go about a slow query with EXPLAIN?
    level: advanced
    a: I run EXPLAIN (ANALYZE, BUFFERS) with realistic parameters. Then I look for the step with the most time of its own, and check there whether estimated and real rows agree, how many rows a filter throws away and how many pages are read. If the estimate is wrong, I look at the statistics. If a lot is thrown away, there's usually an index missing.
  - q: What does "Heap Fetches" in an index-only scan mean?
    level: staff
    a: The index doesn't know whether a row is visible to the current transaction. For pages that the visibility map marks as visible to all, that isn't necessary. For the others the table has to be visited after all. Many heap fetches mean that VACUUM is lagging behind.
---
"It's slow" is a feeling. `EXPLAIN` turns it into a list with times on it. And, as with any receipt, you look at the largest item first.

## Two versions

```sql
EXPLAIN SELECT …;                      -- the plan only, takes no time
EXPLAIN (ANALYZE, BUFFERS) SELECT …;   -- runs it and measures
```

:::note
kind: warning
title: ANALYZE means it
text: |
  `EXPLAIN ANALYZE DELETE …` really deletes. Put it between `BEGIN;` and `ROLLBACK;` if you want to look at a plan for a change.
:::

## Your first plan

A million orders, and the ones of customer 4242:

```text
Seq Scan on big_orders  (cost=0.00..19924.00 rows=21 width=27)
                        (actual time=2.212..29.122 rows=27 loops=1)
  Filter: (customer_id = 4242)
  Rows Removed by Filter: 999973
  Buffers: shared hit=2400 read=5024
Execution Time: 29.143 ms
```

:::cards
title: Piece by piece
items:
  - {front: "`Seq Scan on big_orders`", back: "What's done. Here: read the whole table from beginning to end."}
  - {front: "`cost=0.00..19924.00`", back: "The estimate in made-up units. Only useful for comparing plans with each other. It isn't milliseconds."}
  - {front: "`rows=21` (first bracket)", back: "How many rows the planner **expected**."}
  - {front: "`actual time=2.212..29.122`", back: "Milliseconds until the first row, and until the last."}
  - {front: "`rows=27 loops=1`", back: "How many there **really** were, and how often this step ran."}
  - {front: "`Rows Removed by Filter: 999973`", back: "Read and thrown away. The loudest alarm in this plan."}
  - {front: "`Buffers: hit=2400 read=5024`", back: "Pages from memory and pages from outside it."}
:::

999,973 rows thrown away for 27. This is what a missing index looks like.

## Afterwards

With an index on `(customer_id, ordered_at DESC)` that also includes the total, "the five latest orders" becomes:

```text
Limit  (actual time=0.020..0.021 rows=5 loops=1)
  ->  Index Only Scan using bo_cd on big_orders  (actual … rows=5 loops=1)
        Index Cond: (customer_id = 4242)
        Heap Fetches: 0
        Buffers: shared hit=1 read=3
Execution Time: 0.036 ms
```

`Index Cond` instead of `Filter`: the condition is used for **finding**, and no longer for sorting out. Four pages instead of 7,424.

## Trees read from the inside

:::slides
title: The order in a plan
nodes:
  l: service 10.2,1.6 Limit
  so: service 7.2,1.6 Sort
  h: service 4.2,1.6 Hash Join
  s1: db 0,0 Scan orders
  s2: db 0,3.2 Scan customers
frames:
  - title: Where it begins
    text: "In a plan, the deepest-indented steps run first. The arrow `->` marks a step that delivers to the one above it."
    hot: [s1, s2]
  - title: Coming together
    text: "The join takes rows from both. Two steps at the same depth are its two inputs."
    links: ["s1 ~> h", "s2 ~> h"]
  - title: Up to the top
    text: "Sort, and take the first few. The topmost line is the last step, and its time contains all the ones below."
    links: ["h ~> so", "so ~> l"]
:::

That's important when you're looking for the time: the time of a step **includes** its children. If the join takes 800 ms and the scan below it 780 ms, the scan is the problem.

## Loops: the hidden multiplication

```text
Nested Loop  (actual time=0.05..940.2 rows=300000 loops=1)
  ->  Seq Scan on orders     (rows=40 …)    (actual … rows=100000 loops=1)
  ->  Index Scan on items    (rows=3 …)     (actual time=0.004..0.009 rows=3 loops=100000)
```

The lower step looks harmless: 0.009 ms. But it ran 100,000 times, and that makes 900 ms. **Always multiply.** And look further up: the planner expected 40 orders, and 100,000 came. With 40, a nested loop would have been a good choice. The real mistake is the estimate.

:::sort
prompt: What does this sign point to?
buckets: [Missing index, Wrong estimate, Too little memory, All fine]
items:
  - {text: "Rows Removed by Filter: 2,400,000, with 12 left over", into: Missing index, why: "Nearly everything is read for nothing."}
  - {text: "rows=5 expected, rows=480,000 real", into: Wrong estimate, why: "Run ANALYZE, and look for columns that depend on each other."}
  - {text: "Sort Method: external merge  Disk: 210MB", into: Too little memory, why: "The sort didn't fit into work_mem. Or you're sorting more than you need."}
  - {text: "Seq Scan on a table with 40 rows", into: All fine, why: "It's a single page. No index can beat that."}
  - {text: "Hash … Batches: 16", into: Too little memory, why: "The hash table was split up and put on disk. One batch means that it fitted."}
:::

## A calm approach

:::order
prompt: You have a long plan in front of you.
items:
  - "Look at the total time: is this query the problem at all?"
  - "Go down to the step that takes the most time of its own"
  - "Multiply by loops"
  - "Compare the expected rows with the real ones"
  - "Look at what's thrown away and how many pages are read"
  - "Change one thing, and measure again"
why: One change at a time. Otherwise you don't know what helped, and end up with three new indexes of which two are useless.
:::

:::quiz
questions:
  - q: "actual time=0.010..0.020 rows=2 loops=50000. How long did this step take in total, roughly?"
    options: ["0.02 ms", "20 ms", "1 second", "50 seconds"]
    answer: 3
    why: 0.02 ms times 50,000 is 1,000 ms. The time given is the average per loop.
  - q: "What's the difference between Index Cond and Filter?"
    options: ["Index Cond finds the rows, Filter throws out rows that were already read", "Filter is faster", "They're two names for the same thing", "Index Cond only applies to primary keys"]
    answer: 1
    why: If a condition is under Filter, although you expected an index, look there first.
  - q: "Your EXPLAIN on the test database with 200 rows shows a Seq Scan, despite the index. What does that say about production?"
    options: ["That the index is broken", "Hardly anything, because plans depend on size and statistics", "That production will also read everything", "That you need to force the index"]
    answer: 2
    why: With 200 rows, reading everything is right. Test with a realistic amount of data, or look at the plan in production.
:::

:::video
youtube_id: 31EmOKBP1PY
title: A beginners guide to EXPLAIN ANALYZE – Michael Christofides
channel: Tiger Data (creators of TimescaleDB)
minutes: 30
why: "Someone who's read thousands of plans shows where they look first."
:::

:::think
prompt: |
  The plan says 3 ms, but the page takes two seconds. Where do you look?
answer: |
  EXPLAIN measures only the work in the database. Not in it: waiting for a free connection, waiting for a **lock**, transferring a million rows across the network, and turning them into objects in your program. And above all the question of whether the query runs **once** or eight hundred times per page. 800 × 3 ms is over two seconds. You'll meet that pattern, N+1, in the lesson on SQL in code.
:::
