---
title: What happens when you press Enter
level: intermediate
minutes: 12
summary: You say what you want, and the planner decides how. It chooses with the help of statistics, and nearly every slow query is a story of a wrong estimate or a missing path.
outcomes:
  - Follow a query from text to result
  - Explain what a page is and why the cache matters
  - Name the three ways to join and when each is chosen
key_points:
  - The planner compares possible routes by estimated cost, and takes the cheapest.
  - Data is read in pages of 8 KB, never as single rows.
  - The estimates come from statistics that ANALYZE collects.
  - Nested loop for few rows, hash join for many, merge join for sorted input.
references:
  - {kind: docs, title: Using EXPLAIN, url: "https://www.postgresql.org/docs/current/using-explain.html", source: PostgreSQL docs, minutes: 30, why: "Shows the planner's decisions with growing examples."}
  - {kind: video, title: you won't forget how postgres works after this, url: "https://www.youtube.com/watch?v=q9jixKv4h2I", source: Hussein Nasser, minutes: 27, why: "Processes, memory and files, in one drawing."}
  - {kind: article, title: "Use The Index, Luke", url: "https://use-the-index-luke.com/", source: Markus Winand, why: "The book on SQL performance for developers, free to read."}
interview:
  - q: Why does the same query suddenly run a hundred times slower without anyone having changed it?
    level: advanced
    a: The plan has probably changed. The data grew or moved, statistics are out of date after a large import, or a different parameter value makes a different plan look cheap. I'd compare EXPLAIN ANALYZE with the estimate, run ANALYZE, and look at whether the tables have become bloated or the cache is cold.
  - q: When is a sequential scan the right choice?
    level: intermediate
    a: When a large part of the table is needed, or the table is small. With an index, each row costs a jump to a page. If nearly every page is needed anyway, it's cheaper to read them all in order once.
---
You type an address into a navigation app. It doesn't drive off. It first compares routes: motorway, country road, through the town. It knows roughly how long each takes, since it has traffic data. If the data is out of date, it sends you into a traffic jam.

A database does exactly that with your query. The app is called the **planner**.

## Four stations

:::slides
title: From text to rows
nodes:
  q: user 0,1.6 Your SQL
  p: service 3,1.6 Parser | is it valid?
  o: service 6,1.6 Planner | which route?
  e: worker 9,1.6 Executor | drives it
  s: doc 4.5,3.6 Statistics
  c: cache 10.6,3.6 Buffer cache
  d: blob 14,3.6 Disk
frames:
  - title: Understand
    text: "The parser checks the grammar and whether the tables and columns exist. \"column does not exist\" comes from here."
    links: ["q ~> p"]
  - title: Plan
    text: "The planner thinks of several routes, and estimates the cost of each. For that it uses statistics: how many rows are there, which values are common?"
    links: ["p ~> o", "s ~> o"]
    hot: [s]
  - title: Execute
    text: "The executor follows the cheapest plan. It asks the buffer cache for pages first. Whatever isn't there comes from the disk."
    links: ["o ~> e", "e <-> c", "c ..> d: only if missing"]
  - title: Return
    text: "The rows go back to you. Planning usually takes less than a millisecond. Running it is where the time goes."
    links: ["e ~> q: rows"]
:::

## Everything's a page

A table lies on disk as a pile of **pages**, each 8 KB in size. If you want one row, a whole page is read. A table with a million orders took up 58 MB on my test computer, which is about 7,400 pages. Each holds around 135 rows.

That explains a lot: a query isn't slow because it returns many rows, but because it has to **touch** many pages. Twenty rows on twenty different pages cost more than a hundred rows on one.

Pages that have been read stay in memory, in the **buffer cache**. The second run is therefore often much faster than the first. If you're comparing two versions of a query, run each several times.

## Two ways through a table

"All the orders of customer 4242", on a million rows. I measured it:

:::bars
title: "Pages read for 27 matching rows"
unit: " pages"
caption: "Without an index, every page is read and 999,973 rows are thrown away. With one, only the pages with matches. My test took 29 ms and 0.1 to 10 ms, depending on whether the pages were in memory already."
items:
  - {label: Without an index, value: 7424, note: sequential scan}
  - {label: With an index, value: 29, note: "3 index pages, 26 table pages"}
:::

But the index isn't always the winner. When I asked for all the **paid** orders, 93 percent of the table, Postgres ignored the index on `status` and read everything in order. Rightly so. Jumping to 93 percent of the rows one at a time would be slower than reading straight through.

:::note
kind: insight
title: An unused index isn't a bug
text: |
  "Why doesn't it use my index?" Usually because it estimates that the direct route is cheaper. Often it's right. The question is then not "how do I force it", but "is its estimate correct?"
:::

## Where do the estimates come from?

`ANALYZE` takes a sample of each table and notes: how many rows, how many different values, which are the most common and how the rest are spread. In normal operation, autovacuum does this in the background after enough changes.

For customer 4242 the planner estimated 21 rows, and there were 27. Close enough. It becomes dangerous when it's out by a factor of a thousand:

- **After a big import**, before `ANALYZE` has run. So run it yourself at the end of an import.
- **When columns depend on each other.** `city = 'Pune' AND country = 'India'`: the planner multiplies both probabilities, as if they had nothing to do with each other. `CREATE STATISTICS` tells it that they do.

## Three ways to join

:::compare
tabs:
  - label: Nested loop
    text: |
      For each row on the left, look up the matching ones on the right.

      Like looking up five names in a phone book. Unbeatable with **few** rows on the left and an index on the right. A disaster if there are suddenly 100,000 on the left.
  - label: Hash join
    text: |
      Put the smaller table into a hash table in memory, then go through the larger one and look each up.

      The usual choice for **many** rows with `=`. If the hash table doesn't fit into `work_mem`, it's split up and put on disk, which takes time.
  - label: Merge join
    text: |
      Sort both sides, then walk through them side by side, like closing a zip.

      Good if both already come **sorted**, for example out of an index.
:::

You don't choose. But you recognise the typical accident: the planner expects 3 rows, takes a nested loop, and 300,000 turn up. Now it looks something up 300,000 times. So with a slow join, always look first at whether the estimate was right.

:::order
prompt: A query is slow. In which order do you look?
items:
  - "How many rows should come out, and how many were read on the way?"
  - "Are the planner's estimates near the real numbers?"
  - "Is there an index that fits the condition?"
  - "Is the query itself fetching more than it needs?"
  - "Only then: more memory or a bigger server"
why: The first points cost nothing and find most cases. A bigger server makes a bad plan only slightly less slow.
:::

:::quiz
questions:
  - q: "You ask for 60 percent of all rows, and there's an index on the column. What will Postgres probably do?"
    options: ["Read the whole table in order", "Use the index, since it exists", "Report an error", "Build a second index"]
    answer: 1
    why: Fetching so many rows one by one through an index is more expensive than reading every page once.
  - q: "After importing 5 million rows, everything's slow. What's the first thing to try?"
    options: ["Double the memory", "Drop all the indexes", "Restart the database", "Run ANALYZE on the table"]
    answer: 4
    why: The statistics still describe the table before the import. The planner is choosing with old numbers.
:::

:::video
youtube_id: q9jixKv4h2I
title: you won't forget how postgres works after this
channel: Hussein Nasser
minutes: 27
why: "The same way that you've just read about, with the processes and the write-ahead log added."
:::

:::think
prompt: |
  The query takes 900 ms in the morning, and 20 ms the second time. What do you conclude, and what don't you?
answer: |
  The first time the pages came from disk, and the second time from memory. So the query touches **many pages**. You shouldn't conclude that it's fast. In production, other queries compete for the same memory, and yours will often find its pages gone. The number of pages touched is a more honest measure than the time. `EXPLAIN (ANALYZE, BUFFERS)` shows it, and that's what the lesson after next is about.
:::
