---
title: "Design: a cloud data warehouse"
level: staff
minutes: 30
summary: "A question about ten trillion rows, answered in seven seconds. The secret isn't calculating quickly but knowing what you don't have to read. How Snowflake and its relatives are built."
outcomes:
  - Calculate how much of a query disappears before it begins
  - Separate storage, computing and metadata, and say what that costs
  - Explain why files that never change make so many things easy
  - Deal with joins, skew and a query that's far too large
key_points:
  - The fastest read is the one that doesn't take place.
  - Data that never changes can be copied, cached and shared without asking anyone.
  - The metadata is the actual database. Everything else is files.
  - Between two computers, data moves slowly. Most of the cleverness serves to avoid that.
  - Code can be rolled back in minutes. A changed data format often can't.
references:
  - {kind: paper, title: "Pruning in Snowflake: Working Smarter, Not Harder", url: "https://arxiv.org/abs/2504.11540", source: "Snowflake, SIGMOD 2025", why: "How 99.4 percent of the data is skipped. The core of this lesson, with real measurements."}
  - {kind: paper, title: Building an Elastic Query Engine on Disaggregated Storage, url: "https://www.usenix.org/conference/nsdi20/presentation/vuppalapati", source: "Snowflake, NSDI 2020", why: "Observations from 70 million real queries. Several of them are surprising."}
  - {kind: article, title: "Summary of the paper above", url: "https://blog.acolyer.org/2020/03/09/snowflake/", source: The Morning Paper, minutes: 10, why: "The most important points if you're short of time."}
  - {kind: article, title: "Snowflake update caused a blizzard of failures worldwide", url: "https://www.theregister.com/2025/12/18/snowflake_update_caused_a_blizzard/", source: The Register, why: "The bad day of this lesson."}
  - {kind: video, title: "Snowflake Query Pruning: A deep dive", url: "https://www.youtube.com/watch?v=WdAyFlRkqjQ", source: SELECT, minutes: 41, why: "Shows with real query plans what gets skipped, and what prevents it."}
interview:
  - q: Why separate storage and computing?
    level: advanced
    a: Because they grow at different rates. Data stays for years and is cheap, computing is needed for two hours a day and is expensive. If they sit on the same machines, you pay for computers just to hold data. Separated, several independent computing clusters can work on the same data, so the finance department's report doesn't slow down the analysts. The price is that all data comes over the network. That's why you need a cache on the computing nodes, columnar files and above all metadata that say which files needn't be read.
  - q: A query has been running for an hour. How do you find out why?
    level: staff
    a: I look at three things in this order. How much was read, compared with the size of the table? If it's nearly everything, the pruning isn't working, for example because the filter wraps the column in a function or because the data isn't sorted by it. Then, does one worker take much longer than the others? That's skew, often one customer or an empty value that has most of the rows. And third, was data written to disk or even to remote storage because memory ran out? Then an intermediate result is too large, often because of a join in the wrong order.
  - q: How can hundreds of people write to a table while others are reading it?
    level: staff
    a: Files are never changed. A write produces new files, and at the end one small transaction in the metadata says which files now belong to the table. Readers who started earlier keep their list and see the old state consistently, without locks. If two writers want to replace the same files, the second one notices when committing and has to try again. This works well for large batches and badly for many tiny updates, so I'd collect those first.
---
*"How many customers in France have ordered twice within a week, by device, for the last two years?"*

The table has **ten trillion rows**. If you printed one line for each, the strip of paper would reach the moon many times over.

The analyst presses Enter, gets up to fetch a coffee, and sits down again. Seven seconds. The answer's there.

How is that possible? Not through especially fast computers. A system that knew **where the answer isn't** has thrown away almost everything before anyone started reading.

Ten minutes for you. Assume a petabyte of data and 32 computers. Why isn't that enough if you do nothing clever?

## 1. What are we building?

- A database for **analysis**: large questions, few of them, over a great many rows
- Customers with 10 GB up to 10 PB
- Each customer switches **computing clusters** on and off as required, within seconds
- Many read, some write, nobody disturbs the others
- Billing by the second

What we leave out: single records in milliseconds (that's what an ordinary database is for), and the charts on top.

The question that shapes everything: **what do the filters look like?** Almost all questions contain a time period. *Last week. This quarter.* We're going to build on that.

## 2. The calculation

One table, 1 PB, 100 columns, two years. A cluster with 32 computers, each of which reads 2 GB a second. Together 64 GB/s.

**Read everything:** 1 PB ÷ 64 GB/s = 15,600 seconds. More than **four hours**.

**Only the necessary columns.** The question needs 5 of 100. If each column is stored on its own, that leaves 50 TB. 13 minutes.

**Only the necessary days.** The question is about 7 of 730. If we know which files belong to which days, that leaves 480 GB. **7.5 seconds.**

:::bars
title: The same question, asked more and more cleverly
unit: " s"
caption: "1 PB, 32 computers at 2 GB/s. Own calculation. No computer has become faster between the first row and the last."
items:
  - {label: "Read everything", value: 15600}
  - {label: "Only 5 of 100 columns", value: 780}
  - {label: "And only 7 of 730 days", value: 7.5}
:::

:::note
kind: insight
title: It isn't a trick for special cases
text: |
  Snowflake measured this across all of its customers: on average, **99.4 percent** of the data blocks are skipped. So the engine that calculates handles half a percent. Whoever only talks about faster calculating in the interview is improving the wrong 0.6 percent.
:::

## 3. The simple design

:::slides
title: Three layers that grow independently
nodes:
  u: client 0,1.6 Analyst
  g: gateway 4.2,1.6 Planner
  m: db 8.6,0 Metadata | files, min, max
  a: server 8.6,3.4 Cluster A | finance
  b: server 13,3.4 Cluster B | analysts
  s: blob 17.4,1.6 Object storage
frames:
  - title: Ask
    text: "The planner checks permissions and looks for the cheapest way of answering the question."
    links: ["u ~> g"]
    hot: [g]
  - title: Which files at all?
    text: "The metadata contain the smallest and largest value of each column for every file. After that, 600 of 60 million files remain."
    links: ["g ~> m"]
    hot: [m]
  - title: Calculate
    text: "The cluster gets the list and shares it out. Whatever's on its local disk needn't be fetched again."
    links: ["g ~> a", "s ~> a"]
    hot: [a]
  - title: At the same time, others
    text: "Cluster B works on **the same data** with its own computers. If the analysts do something foolish, finance doesn't notice."
    links: ["s ~> b"]
    hot: [b]
  - title: Afterwards
    text: "Nobody's asking any more? The cluster is switched off after a minute. The data stay where they are, and cost pennies."
    links: ["s -> b"]
    hot: [s]
:::

How much can the local cache do? In a study covering 70 million real queries, it only had room for around **0.1 percent** of the customer data. And still it answered almost 80 percent of the reads for pure read queries. People ask about the same few things again and again.

## 4. Deep dive 1: files that never change

Every table consists of many small files, a few megabytes each. The most important rule: **a file is never changed.** If you want to change a row, write a new file and declare the old one invalid.

Sounds wasteful. Look at what you get for it:

:::slides
title: A table is a list of files
frames:
  - title: "10:00"
    text: "The table “orders” is a list with three entries. More isn't needed to describe it."
    viz:
      - {type: table, title: Version 7, cols: [File, From, To], cells: [["a1", "1 Mar", "2 Mar"], ["a2", "3 Mar", "4 Mar"], ["a3", "5 Mar", "6 Mar"]]}
  - title: 10:01, somebody corrects an order
    text: "The order is in a2. A new file a4 is created with the corrected content. Nobody touches a2."
    viz:
      - {type: table, title: Version 7, cols: [File, From, To], cells: [["a1", "1 Mar", "2 Mar"], ["a2", "3 Mar", "4 Mar"], ["a3", "5 Mar", "6 Mar"]]}
      - {type: table, title: Not visible yet, cols: [File, From, To], cells: [["a4", "3 Mar", "4 Mar"]], tones: {"0,0": amber, "0,1": amber, "0,2": amber}}
  - title: 10:02, one small transaction
    text: "Version 8 says a4 instead of a2. This one line in the metadata is the whole change. It either happens or it doesn't."
    viz:
      - {type: table, title: Version 8, cols: [File, From, To], cells: [["a1", "1 Mar", "2 Mar"], ["a4", "3 Mar", "4 Mar"], ["a3", "5 Mar", "6 Mar"]], tones: {"1,0": done, "1,1": done, "1,2": done}}
  - title: Both versions exist
    text: "Whoever began at 10:00 carries on reading version 7, undisturbed. New questions get version 8. After a few days, a2 is deleted."
    viz:
      - {type: table, title: Version 7, cols: [File], cells: [["a1"], ["a2"], ["a3"]], tones: {"1,0": dim}}
      - {type: table, title: Version 8, cols: [File], cells: [["a1"], ["a4"], ["a3"]], tones: {"1,0": done}}
:::

- **Reading without locks.** Whoever started at 10:00 keeps the list from 10:00.
- **Going back in time.** "The table as it was yesterday" is an old list. You only have to keep the files for a while.
- **A copy in one second.** A test copy of a 1 PB table is a second list that points to the same files. Only changes need storage.
- **Caching without worrying.** A file with this name will always have this content.

And the price? **Many small changes are poison.** A thousand single inserts are a thousand tiny files. So collect them for a few seconds, and in the background regularly merge small files into sensible ones.

What's really the database here? Not the files. It's the **metadata**: which files belong to which table, since when, with which values. It has to be transactional, highly available and quick, since every question begins with it. Behind Snowflake that's a distributed key-value store.

:::quiz
questions:
  - q: "Someone wants a copy of a 500 TB table for testing. What happens?"
    options: ["500 TB are copied overnight", "A new list is created that points to the same files", "The table's locked", "Only the first million rows are copied"]
    answer: 2
    why: "Because files never change, two tables can share them without danger. Only what changes afterwards costs storage."
  - q: "The filter is `WHERE year(date) = 2026`. The query reads the whole table. Why?"
    options: ["2026 is too recent", "The table's too small", "The date is missing", "The smallest and largest value are known for `date`, but not for the result of the function"]
    answer: 4
    why: "Write `date >= '2026-01-01'` instead. Good systems convert simple cases by themselves, but don't rely on it."
:::

## 5. Deep dive 2: knowing what to skip

For every file, we note the minimum and maximum of each column. A file with orders from 3 to 4 March needn't be opened for a question about May.

That only works if the data are **sorted accordingly**. By time, this often happens by itself, as new data arrive in order. But what about *customer number*? They're scattered everywhere. Each file contains customers from 1 to 9 million, and none can be skipped.

:::compare
title: "Filter by customer number. What helps?"
tabs:
  - label: Sort anew
    text: |
      Rewrite the files in the background, sorted by customer number. Skipping works again.

      It costs computing time, permanently, as new data keep arriving. And you can only sort by **one** thing properly. Sorted by customer, the filter by time suffers.
  - label: Sort by two things
    text: |
      Interleave time and customer (space-filling curves). Neither is perfectly sorted, but both can be skipped reasonably well.

      A good compromise for two or three columns. With ten, nothing works any more.
  - label: A small index
    text: |
      For each file, a small filter that says "this customer is *certainly not* in here" or "perhaps".

      Good for searching for individual values. Useless for ranges.
:::

The paper shows that skipping reaches further than many people think:

- **`LIMIT 10`** without sorting: as soon as you know that one file has ten suitable rows, that one is enough.
- **The 10 largest:** if you already have ten orders over 90,000 euros, skip each file whose maximum is less than that. The limit rises while you're reading.
- **Joins:** if only 40 customers are left on the small side, pass on this list, and skip files of the large table that contain none of the 40.

## 6. Deep dive 3: when two tables have to meet

The hard part begins where data have to travel **between** the computers.

:::slides
title: Orders and customers, joined
nodes:
  o1: server 0,0 Computer 1
  o2: server 0,3.2 Computer 2
  x: queue 6,1.6 Exchange
  r1: server 12,0 Computer 3
  r2: server 12,3.2 Computer 4
frames:
  - title: One side is small
    text: "200 countries, 10 billion orders. Send the small table to **everyone**. Nobody has to move the large one."
    links: ["x ~> r1: countries", "x ~> r2: countries"]
    hot: [x]
  - title: Both are large
    text: "Then rows with the same customer number have to come to the same computer. Everyone sends to everyone. That's the expensive part."
    links: ["o1 ~> x", "o2 ~> x", "x ~> r1", "x ~> r2"]
    hot: [x]
  - title: One customer is a giant
    text: "40 percent of the orders belong to “guest”. They all land on computer 4. Three are finished after 5 seconds, and one after 9 minutes."
    links: ["x ~> r2: 40 percent"]
    hot: [r2]
  - title: Split up the giant
    text: "Recognise the frequent value, spread it over all the computers, and send the matching row from the other side to all of them."
    links: ["x ~> r1: part 1", "x ~> r2: part 2"]
    hot: [r1, r2]
:::

And when the memory isn't enough? Then the computer writes to its local disk, and if that's full too, into object storage. Slower, but it finishes. In that study there was no useful relationship between the amount read and the size of the intermediate results. You **can't know it beforehand**. So don't plan for it but build it in such a way that it can overflow gracefully.

## 7. Elasticity, and who pays for it

*"A cluster in two seconds"* sounds like a detail. Starting a virtual machine takes longer than that, and so there has to be a **supply of running ones** that belong to nobody.

When billing was by the hour, that was cheap: a machine that was paid for anyway simply went to the next customer. Since billing has been by the second, every idle machine costs the provider real money. The authors of the paper write openly that this has changed the calculation, and makes sharing between customers more attractive, with all the questions about isolation that follow.

A nice point for the interview: **a change in the price list can overturn an architecture.**

:::order
prompt: "A dashboard with 500 users is to become cheaper. In which order would you try things?"
items:
  - Return finished results, if nothing's changed since
  - Rewrite filters so that skipping works
  - Calculate frequent sums in advance
  - Sort the table by the filtered column
  - Take a larger cluster
why: "From free to expensive. Many teams begin at the bottom, and pay for a larger cluster to read data that nobody needs."
:::

## 8. The bad day

16 December 2025, shortly before 3 in the morning UTC. Snowflake rolls out a new version, as it regularly does. It contains a change to the structure of an internal database.

The new version can handle the new structure. The **old** one can't. And during a rollout, both run side by side. The old ones look for fields that no longer look as expected, and give up. Queries fail, and loading data stops. Ten of 23 regions are affected, and it takes around **13 hours** until everything's working again.

:::think
prompt: |
  "Then just roll back" is what everyone thinks. Why might that not be enough here? And how do you change the structure of a database that two program versions are using **at the same time**?
answer: |
  Rolling back brings the old **code**. But the structure has already been changed, and it's exactly the old code that can't cope with it. Going back makes it worse. Changes to data have no undo button.

  The answer is called **expand and contract**, in separate releases:

  1. *Expand.* Add the new field beside the old one. Both versions run. The old one doesn't even notice.
  2. *Write both.* The new version fills in both fields.
  3. *Fill in the past.* Old rows get the new field in the background.
  4. *Read the new one.* Behind a switch that can be turned back.
  5. *Wait.* Until it's certain that nobody will go back to the old version. Days, not hours.
  6. *Contract.* Only now remove the old field.

  Every step can be undone by itself, apart from the last.

  In addition, **test the combination** and not just the new version: old code against the new structure, automatically, before each release. And roll out in stages, one small region first, with enough time in between for a problem to show. If ten regions are affected at once, then the stages were too close together, or the change took effect in several places at the same time. I don't know what it was in this case. Ask that about your own rollout.
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"The data has to be visible after five seconds.\"", back: "Accept rows into a small, row-based store at once, and query them along with the files. In the background, turn them into proper files. So each question reads two places: a large, sorted one, and a small, fresh one."}
  - {front: "\"The customer wants to keep the files with them, in an open format.\"", back: "Iceberg or something similar: files and table lists in the customer's storage, readable by several engines. You lose control of the layout and the exclusive metadata. In return the customer isn't tied to you, and that's exactly what they want. Your advantage then has to come from the engine."}
  - {front: "\"One customer's query costs 40,000 dollars.\"", back: "Stop before that happens: estimate from the metadata how much will be read, and ask above a limit. Budgets per team, and an automatic stop. And a weekly list with the ten most expensive queries. Usually, three of them have a missing filter."}
  - {front: "\"Thousands of small queries a second.\"", back: "The path through planner and metadata alone costs 50 ms, which doesn't matter for large questions. Here it does. Cache finished plans and results, keep clusters running, and send the same customers to the same nodes. If it's single records, it's the wrong system, so say that too."}
  - {front: "\"Delete everything about this person within 30 days.\"", back: "Files don't change, so rewriting is necessary, for each file that contains the person. Collect the requests, and do it once a week. And think of the old lists: going back in time and backups still contain them. So their retention must be shorter than the deadline."}
:::

## 10. What does each level sound like?

:::compare
title: "\"The query is too slow.\""
tabs:
  - label: Senior
    text: |
      "Columnar format, partition by date, and a bigger cluster if necessary."

      Right, and often enough.
  - label: Staff
    text: |
      "First I look at what share of the files was read. If it's over 5 percent with a narrow filter, the layout doesn't match the question. Then I look for skew in the joins. More computers only help if the work can be divided, and with one giant customer it can't."

      Diagnosis before treatment.
  - label: Principal
    text: |
      "Who's asking this, and how often? If 300 people ask the same thing every morning, the answer should be calculated once. I'd see to it that the layout follows the real questions, measured from the log, and is adjusted automatically. Customers shouldn't have to know what a cluster key is. Every setting we don't need to explain is worth more than ten percent of speed."

      Turns a single slow query into a property of the product.
:::

:::quiz
questions:
  - q: "A join runs on 32 computers. 31 are finished after 5 seconds, one needs 9 minutes. What is it?"
    options: ["A broken disk", "Too little memory everywhere", "One value occurs extremely often, and all its rows are on one computer", "The network's too slow"]
    answer: 3
    why: "Skew. More computers don't help, since the giant still ends up on a single one. It has to be split up."
  - q: "What makes it possible to query a table as it was yesterday?"
    options: ["Old files are kept, and yesterday's list still points to them", "A nightly backup is loaded", "Changes are calculated backwards", "It's a guess"]
    answer: 1
    why: "Because files are never changed, an old list is a complete, consistent state."
  - q: "Why wasn't it enough to roll back the software on the bad day?"
    options: ["The backup was missing", "There was no old version", "The customers didn't want it", "The old code couldn't cope with the already changed structure"]
    answer: 4
    why: "Code and data have to be compatible for one version in both directions. Otherwise there's no way back."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I calculate how much needn't be read?
- What are the metadata responsible for, and how large do they get?
- Why are files never changed, and what's the price?
- How do I recognise skew, and what do I do about it?
- What happens if an intermediate result doesn't fit in memory?
- How do I change a structure that two versions are using?

:::video
youtube_id: WdAyFlRkqjQ
title: "Snowflake Query Pruning: A deep dive"
channel: SELECT
minutes: 41
why: "Before each example, guess how much is going to be skipped."
:::
