---
title: Indexes in practice
level: intermediate
minutes: 14
summary: An index is a sorted copy of a few columns. Whoever keeps that in mind can work out for themselves when it helps, in which order the columns go, and what it costs.
outcomes:
  - Put the columns of a combined index in the right order
  - Recognise conditions that make an index useless
  - Weigh up what an index costs when writing
key_points:
  - An index helps with everything that sorting helps with, such as equality, ranges and order.
  - In a combined index, columns compared with = come first, then the range or the sort.
  - A function around the column makes an ordinary index useless.
  - Every index slows down writing and takes up memory. Remove the ones nobody uses.
references:
  - {kind: article, title: The right column order in multi-column indexes, url: "https://use-the-index-luke.com/sql/where-clause/the-equals-operator/concatenated-keys", source: "Use The Index, Luke", minutes: 9, why: "The most important chapter of the book."}
  - {kind: docs, title: Indexes, url: "https://www.postgresql.org/docs/current/indexes.html", source: PostgreSQL docs, why: "All the types: B-tree, GIN, BRIN, partial ones and those on expressions."}
  - {kind: article, title: We need tool support for keyset pagination, url: "https://use-the-index-luke.com/no-offset", source: "Use The Index, Luke", minutes: 5, why: "Why OFFSET gets slower the further back you page."}
  - {kind: video, title: "Be Inclusive: Welcome Non-Key Columns in B-Tree Indexes", url: "https://www.youtube.com/watch?v=FdIEgGryZyg", source: PostgreSQL Europe, minutes: 41, why: "The author of the book on covering indexes."}
interview:
  - q: "Which index do you build for WHERE customer_id = ? ORDER BY ordered_at DESC LIMIT 20?"
    level: intermediate
    a: "(customer_id, ordered_at DESC). All of one customer's entries lie next to each other, already in the right order, so the database reads twenty and stops. An index on ordered_at alone would run through other people's orders, and one on customer_id alone has to fetch and sort all of the customer's."
  - q: What speaks against indexing every column?
    level: beginner
    a: Each index has to be updated with every insert and with many updates, takes up disk and competes for memory. The planner also has more to consider. I index according to real queries, and check in pg_stat_user_indexes what's never used.
---
A phone book is sorted by last name, then by first name. Finding "Rao, Divya" takes seconds. Finding everyone with the **first name** Divya means reading the whole book.

It isn't that the information's missing. It's sorted wrongly for this question. That's all you need to know about indexes. The rest follows.

## A sorted copy

An ordinary index (a **B-tree**) contains the chosen columns in sorted order, with a pointer to the row. Above it are a few levels of signposts, so that the database gets to any value in three or four steps, even with a million rows.

What helps with a sorted list?

:::sort
prompt: "Index on ordered_at. Does it help?"
buckets: [Helps, Doesn't help]
items:
  - {text: "WHERE ordered_at = '2026-03-02 09:15+00'", into: Helps, why: "Go straight to the place."}
  - {text: "WHERE ordered_at >= '2026-03-01' AND ordered_at < '2026-04-01'", into: Helps, why: "Go to the start, and read on until the end."}
  - {text: "ORDER BY ordered_at DESC LIMIT 10", into: Helps, why: "Start at the back, and stop after ten."}
  - {text: "WHERE extract(year FROM ordered_at) = 2026", into: Doesn't help, why: "The index is sorted by the date, and not by what the function makes of it."}
  - {text: "WHERE status = 'paid'", into: Doesn't help, why: "The column isn't in this index."}
:::

## The function around the column

The fourth case deserves numbers. A million orders, "how many on 1 June?":

```sql
WHERE date_trunc('day', ordered_at) = '2025-06-01'                    -- 93 ms, whole table
WHERE ordered_at >= '2025-06-01' AND ordered_at < '2025-06-02'        -- 0.3 ms, index
```

The same question, three hundred times faster. The rule: **leave the column alone and convert the other side.** The same goes for `price * 1.2 > 50` (better `price > 50 / 1.2`).

If you can't do without the function, index its result: `CREATE INDEX ON users (lower(email))`. Then it helps with `WHERE lower(email) = …`. And `LIKE '%pot'` with a percent sign at the front can't use a B-tree at all. For that there's the `pg_trgm` extension.

## Several columns: order decides

:::slides
title: Index on (customer_id, ordered_at)
frames:
  - title: Sorted by both
    text: "First by customer, and within a customer by date. Exactly like last name, first name."
    viz:
      - type: table
        cols: [customer_id, ordered_at]
        cells: [[1, 03-02], [1, 03-20], [2, 03-05], [2, 04-11], [4, 04-01], [4, 04-02]]
  - title: Customer 2
    text: "All in one block. The index helps, even though the date isn't mentioned."
    viz:
      - type: table
        cols: [customer_id, ordered_at]
        cells: [[1, 03-02], [1, 03-20], [2, 03-05], [2, 04-11], [4, 04-01], [4, 04-02]]
        tones: {"2,0": found, "2,1": found, "3,0": found, "3,1": found}
  - title: Customer 4, newest first
    text: "Again one block, and already sorted. Read from the back, take one, finished. No sorting needed."
    viz:
      - type: table
        cols: [customer_id, ordered_at]
        cells: [[1, 03-02], [1, 03-20], [2, 03-05], [2, 04-11], [4, 04-01], [4, 04-02]]
        tones: {"4,0": blue, "4,1": blue, "5,0": found, "5,1": found}
  - title: Everything in April
    text: "The matches are scattered. That's the search for the first name. This question needs an index of its own that starts with the date."
    viz:
      - type: table
        cols: [customer_id, ordered_at]
        cells: [[1, 03-02], [1, 03-20], [2, 03-05], [2, 04-11], [4, 04-01], [4, 04-02]]
        tones: {"3,1": bad, "4,1": bad, "5,1": bad}
:::

The rule of thumb: **columns with `=` first, then the one for the range or the sorting.** And a nice side effect: an index on `(customer_id, ordered_at)` makes one on `(customer_id)` alone nearly always unnecessary.

## Special forms that often pay off

:::cards
title: Four tools
items:
  - {front: "Partial index", back: "`CREATE INDEX ON orders (ordered_at) WHERE status = 'open'`. Contains only the open ones. In my test 456 KB instead of 21 MB. Ideal when you always look for the same small part."}
  - {front: "Covering index", back: "`… (customer_id, ordered_at) INCLUDE (total)`. The query finds everything in the index and never visits the table: an *index-only scan*."}
  - {front: "Unique index", back: "Makes sure that a value exists only once, and speeds things up as well. `UNIQUE` and `PRIMARY KEY` create one by themselves."}
  - {front: "GIN", back: "For things with many parts: the words of a text, the keys in JSONB, elements in arrays."}
:::

One index that people forget: a **foreign key** doesn't get one automatically in Postgres. If you delete a customer, the database has to check whether orders point to them, and without an index it reads the whole order table to do so.

## Paging without getting slower

`LIMIT 20 OFFSET 900000` reads 900,020 rows and throws away 900,000. I measured 90 ms. If you remember the last id instead, it takes 0.04 ms:

```sql
SELECT id, total FROM orders
WHERE id > 900000          -- the last id on the previous page
ORDER BY id LIMIT 20;
```

This is called **keyset pagination**. You can't jump to page 317 with it, but who does that?

## What it costs

Each index is a second book that has to be kept up to date. In my test the table took 58 MB and its indexes together over 100 MB. That's quite normal and still a warning. With every `INSERT`, **every** index is written to.

:::note
kind: tip
title: Tidy up twice a year
text: |
  `SELECT indexrelname, idx_scan FROM pg_stat_user_indexes ORDER BY idx_scan;` shows how often each index has been used since the statistics were last reset. Zero after months? A candidate for removal. Check the read replicas first, since they count for themselves. And leave unique indexes alone: they guarantee something, even if nobody searches with them.
:::

:::quiz
questions:
  - q: "Best index for WHERE city = 'Pune' AND joined > '2026-01-01'?"
    options: ["(joined, city)", "(city, joined)", "One on (joined) only", "Two partial indexes"]
    answer: 2
    why: The equality first, then the range. All the Pune entries lie together, sorted by date.
  - q: "There's an index on (a, b). Which query gets little out of it?"
    options: ["WHERE a = 1", "WHERE a = 1 AND b > 5", "WHERE b = 5", "WHERE a = 1 ORDER BY b"]
    answer: 3
    why: Without a value for a, the matches for b are scattered all over the index. Postgres 18 and later can sometimes skip through it if a has very few different values, but don't rely on it.
  - q: "Why is WHERE lower(email) = 'asha@x.com' slow despite an index on email?"
    options: ["Text can't be indexed", "The index is only used from a million rows up", "lower() isn't allowed in WHERE", "The index is sorted by email, and not by lower(email)"]
    answer: 4
    why: The database doesn't know where the converted values would be. An index on lower(email) solves it.
:::

:::think
prompt: |
  A table has indexes on `(customer_id)`, `(customer_id, status)`, `(customer_id, ordered_at)` and `(status)`. Writing is slow. Which one would you look at first?
answer: |
  `(customer_id)` is contained at the front of two others and is nearly certainly unnecessary. `(status)` with three different values rarely helps: "paid" is almost everything anyway. If it's there for open orders, a **partial** index is smaller and better. For the other two, look at the queries and at `idx_scan`. Then remove **one** index at a time with `DROP INDEX CONCURRENTLY`, and watch for a few days.
:::
