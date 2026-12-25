---
title: Indexes
level: intermediate
minutes: 15
summary: The difference between three seconds and one millisecond is often a single line. How an index works, and why the wrong order makes it useless.
outcomes:
  - Explain how a database finds one row among a billion
  - Put the columns of an index in the right order
  - Read a query plan and see what's going wrong
key_points:
  - An index is a sorted copy with references. Three or four steps lead to any row.
  - "With several columns the order counts: first what you compare for equality, then what you sort or restrict to a range."
  - Every index makes writing slower. Ten indexes on one table are a warning sign.
  - Don't guess. EXPLAIN shows what the database really does.
references:
  - {kind: article, title: "Use The Index, Luke", url: "https://use-the-index-luke.com/", source: Markus Winand, minutes: 120, why: "A free book on nothing but indexes, for all the common databases. The best there is on the subject."}
  - {kind: article, title: B-trees and database indexes, url: "https://planetscale.com/blog/btrees-and-database-indexes", source: PlanetScale, minutes: 18, why: "Trees to play with: insert values and watch pages split."}
  - {kind: docs, title: Using EXPLAIN, url: "https://www.postgresql.org/docs/current/using-explain.html", source: PostgreSQL, minutes: 25, why: "How to read a query plan, line by line."}
interview:
  - q: You have an index on (country, city). Which queries does it help?
    level: intermediate
    a: Those that restrict the country, and those that restrict country and city. It doesn't help much with the city alone, because the entries are sorted by country first, and a city could be anywhere. It's like a phone book, in which you can find all the Millers, and the Millers whose first name is Anna, but not all the Annas. If the city alone is asked for often, it needs its own index. Some databases can skip through an index with few countries, but I wouldn't rely on it.
  - q: A query uses no index although there's one that fits. Why?
    level: advanced
    a: Often the planner is right. If the query returns a large part of the table, reading it in one go is cheaper than jumping back and forth. Other reasons are a function around the column, such as lower(email), a different data type, a pattern that begins with a wildcard, or outdated statistics. I'd run EXPLAIN ANALYZE and compare the estimated number of rows with the real one. If they're far apart, I refresh the statistics first.
---
A cookbook with 800 pages. You're looking for everything with leeks.

You can leaf through all 800 pages. Or you open the index at the back, go to L, and read: *leeks, 112, 340, 701*. Three pages instead of 800.

A database can do exactly the same. And a database without a suitable index does exactly the other: **it leafs through everything**, for every single request.

## Three steps to a billion

An index is a second, sorted list: the value you search for, and a reference to the row. So that you don't have to go through the list either, it's built like a tree.

:::slides
title: Looking for order 7,300,000
nodes:
  r: server 4.8,0 Root | up to 5 m, up to 10 m …
  a: server 0.8,1.9 0 to 5 million
  b: server 8.8,1.9 5 to 10 million
  l: doc 8.8,3.9 Leaf page | 7,299,900 to 7,300,200
  t: db 1.8,3.9 Table
frames:
  - title: "Step 1: the root"
    text: One page with a few hundred signposts. 7.3 million lies between 5 and 10, so off to the right. This page is always in memory.
    links: ["r ~> b: to the right"]
  - title: "Step 2: one level down"
    text: Again a few hundred signposts, now finer. With each step, the search area shrinks to a fraction.
    links: ["b ~> l"]
  - title: "Step 3: the leaf"
    text: "Here's the value itself, with the place where the row lies."
    links: ["l ~> t: the row lies here"]
  - title: "Why this grows so well"
    text: Each page has hundreds of branches. Three levels cover millions of rows, four cover billions. A thousand times as much data costs one or two more steps.
    links: ["r -> a", "r -> b", "b -> l"]
:::

This structure is called a **B-tree**, and it's the default nearly everywhere. Because the leaves are sorted and linked, it also answers *ranges*: find the start, then simply read on. "All orders from May" is as easy as "order 42".

:::bars
title: Looking for one row among 100 million (an example)
unit: ms
caption: "Rough orders of magnitude for illustration."
items:
  - {label: "Read everything", value: 12000}
  - {label: "With an index", value: 1}
:::

## The order is what counts

Most mistakes happen with indexes over several columns. Think of a phone book: sorted by surname, then by first name.

- All the Millers? Easy.
- Anna Miller? Even easier.
- All the Annas? **Useless.** They're spread over the entire book.

The same goes for an index on `(customer, date)`. It helps with "Mia's orders" and "Mia's latest ten orders". It doesn't help with "all orders since Tuesday".

:::order
prompt: "Query: orders of a customer with the status 'open', from the last 30 days. What order for the columns?"
items:
  - "customer (exactly equal)"
  - "status (exactly equal)"
  - "date (a range)"
why: "First everything that's compared for equality, then the range. After the range column the index can't narrow things down any further, because the rest is no longer sorted across the whole range. Between customer and status, the order hardly matters here, so put first what other queries need as well."
:::

:::quiz
questions:
  - q: "There's an index on (customer, date). Which query does it help **least**?"
    options: ["All orders of customer 7", "The latest ten orders of customer 7", "Orders of customer 7 from yesterday", "All orders from yesterday"]
    answer: 4
    why: "The date is only sorted *within* a customer. Yesterday's orders are spread over the whole index."
  - q: "Why is the query `WHERE lower(email) = 'mia@example.com'` slow despite an index on `email`?"
    options: ["The index holds the original values and not the results of lower()", "Text can't be indexed", "The address is too short", "The equals sign isn't supported"]
    answer: 1
    why: "The index is sorted by something else. The remedy is an index on `lower(email)`."
:::

## Even faster: not needing the table

Normally the index supplies a reference, and then the row is fetched from the table. With a thousand hits, that's a thousand jumps. If the index already contains **everything the query wants**, the jumps disappear. It's called a **covering index**.

It's a strong remedy for a few important queries. As a habit it's expensive, because every extra column makes the index larger.

## Nothing is free

With each new row, *every* index has to be updated. Imagine having to correct eight indexes at the back of the cookbook for each new recipe.

:::sort
prompt: Is an index worth it here?
buckets: [Worth it, Probably not]
items:
  - {text: "Email address in the login, 10 million users", into: Worth it, why: "One hit out of ten million, on every login."}
  - {text: "Column \"active\" in which 95% are true", into: Probably not, why: "It hardly narrows anything down. Reading everything is just as fast. (If you're only looking for the inactive 5%, a partial index can be worth it.)"}
  - {text: "The customer in the orders table", into: Worth it, why: "Every customer page needs it. References to other tables are often forgotten."}
  - {text: "A log table that's written all the time and read once a year", into: Probably not, why: "You'd pay with every write for something that hardly ever happens."}
:::

:::note
kind: warning
title: Creating an index while it's running
text: "In PostgreSQL, a simple `CREATE INDEX` blocks all writes to the table until it's finished. With large tables, that can take minutes, and it's a classic cause of outages. `CREATE INDEX CONCURRENTLY` takes longer but lets the others go on working."
:::

## Don't guess, ask

Put `EXPLAIN ANALYZE` in front of a query, and the database shows you how it goes about it.

```sql
EXPLAIN ANALYZE
SELECT * FROM orders WHERE customer_id = 7 ORDER BY created_at DESC LIMIT 10;
```

:::cards
title: What the plan is telling you
items:
  - {front: "`Seq Scan on orders … Rows Removed by Filter: 9,999,990`", back: "It reads everything and throws nearly everything away. A clear case for an index."}
  - {front: "`Index Scan using orders_customer_date`", back: "It uses the index. With few rows, that's what you want."}
  - {front: "`Sort Method: external merge  Disk`", back: "It has to sort, and on the disk at that. An index that already has the right order saves the sorting."}
  - {front: "Estimated `rows=10`, in fact `rows=800,000`", back: "The database is wrong about the quantity and is choosing the wrong way because of it. Refresh the statistics with `ANALYZE`."}
:::

:::video
youtube_id: -qNSXK7s7_w
title: "Database Indexing Explained (with PostgreSQL)"
channel: Hussein Nasser
minutes: 18
why: "Shows live on a table with millions of rows how plans and times change."
:::

:::think
prompt: |
  A list of notifications has become slow. The query: `WHERE user_id = ? AND read = false ORDER BY created_at DESC LIMIT 20`. There are separate indexes on `user_id`, on `read` and on `created_at`. The table has 200 million rows, of which 3% are unread. What do you do?
answer: |
  Three separate indexes don't replace a joint one. The database will probably take the one on `user_id`, fetch all of this user's notifications, throw away the read ones and sort the rest. For someone with 50,000 notifications, that takes a while.

  Better is one index on `(user_id, created_at DESC)`, restricted to unread ones: `… WHERE read = false`. This is a **partial index**. It contains only 3% of the rows, so it's tiny, and it has the right order. The query reads the first 20 entries and is finished.

  Then tidy up. The index on `read` narrows hardly anything down, and the one on `created_at` is perhaps not used by anybody. Look at the usage statistics, and remove what's unused. That way your change has even made writing faster.
:::
