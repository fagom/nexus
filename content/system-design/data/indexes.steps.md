## 1
### A phone book with the pages shuffled

I hand you a phone book with 50 million names in it and ask for everyone called Fernandes. There is one catch: **the pages are in random order.**

There is only one thing you can do. Start at page one and read every single name, checking each. You cannot stop early when you find one, because there might be another on the last page. It will take you years, and it will take exactly as long if there is one Fernandes or none.

**That is a database table without an index.**

### The query

A customer opens "My orders". Your app runs:

```sql
SELECT * FROM orders WHERE customer_id = 81;
```

It takes **9 seconds**. This customer has 12 orders.

A table is stored roughly in the order rows happened to be inserted, so customer 81's orders are scattered: one from 2019 near the start, one from last week near the end, ten sprinkled between. The database has no way of knowing where they are. So it does the only thing it can: **read all 50 million rows and check `customer_id` on each.** This is called a full table scan, or in Postgres a sequential scan.

To return 12 rows, it examined 50,000,000. That is about **4 million rows read for every row wanted.**

### Ask the database what it is doing

You never have to guess about this. Put `EXPLAIN ANALYZE` in front of a query and Postgres runs it and tells you how:

```
EXPLAIN ANALYZE
SELECT * FROM orders WHERE customer_id = 81;

Seq Scan on orders
  Filter: (customer_id = 81)
  Rows Removed by Filter: 49999988
Execution Time: 9021 ms
```

Read it line by line. `Seq Scan`: it read the whole table. `Rows Removed by Filter: 49999988`: it looked at almost 50 million rows and threw them away. Those two lines are the whole diagnosis, and recognising them is one of the most useful practical skills in backend work.

### Why this hides until production

On your laptop, `orders` has 500 rows and this query takes a millisecond. It was fine in staging with 20,000 rows. It was fine at launch. **A scan gets slower in direct proportion to the table**, so it degrades quietly for two years and then one day it is an incident.

| Rows in the table | Time for this query, roughly |
|---|---|
| 500 | 1 ms |
| 500,000 | 90 ms |
| 5 million | 900 ms |
| 50 million | 9 seconds |

No code changed between the first row and the last.

### And it is not just that one query

Nine seconds for one customer is bad. Now 50 customers open "My orders" in the same minute. That is 50 simultaneous scans of the same enormous table, each occupying a database connection and competing for disk and memory. **Checkout, which has nothing to do with this query, starts timing out.** One missing index can take down a site.

### Reading the diagram

One query on the left, the whole orders table on the right. At the top: 50M rows in the table, **50M rows read**, 9,000 ms. Over the next steps, the middle number is the one to watch. Making a query fast is mostly a matter of making the database read less.

> **New words**
> - **Full table scan (sequential scan):** reading every row of a table to find the ones that match.
> - **EXPLAIN ANALYZE:** a command that runs a query and shows how the database executed it, with timings.
> - **Query plan:** the database's chosen method for answering a query.

### Check yourself

**1. A query took 40 ms a year ago and takes 2 seconds today. Nothing was deployed. What is a strong first suspect?**
It is doing a full scan and the table has grown. Run EXPLAIN ANALYZE and look for a sequential scan.

**2. A query without an index matches zero rows. Is it fast?**
No. The database still has to read every row to be sure that none match.

## 2
### Put the phone book back in order

Now I give you the same 50 million names, sorted alphabetically, and ask for Fernandes again.

You open the book in the middle. "M". Fernandes comes before M, so **you have just eliminated half the book without reading it.** Open the middle of what is left. "D". F is after D. Another half gone. In about 26 moves you are on the right line.

Fifty million names, 26 steps. That is what sorting buys, and **an index is a sorted copy of one column, kept by the database, with a pointer from each value back to its row.**

### Creating one

It is one line:

```sql
CREATE INDEX orders_customer ON orders (customer_id);
```

The database builds something like this:

```
index on customer_id        the table itself
value   row is at           (unsorted)
  79  → page 8812
  80  → page 14
  81  → page 2              page 2:    order for 81
  81  → page 9031           page 14:   order for 80
  81  → page 40017          page 9031: order for 81
  82  → page 551            ...
```

All of customer 81's entries are now **next to each other**, wherever the rows themselves happen to be.

### Why it is called a B-tree

A database does slightly better than halving. It arranges the sorted values as a tree, where each node is a page of a few hundred keys that says "for values in this range, go down here".

```
                 [ 1 ... 50M ]                 root
                /      |       \
        [1..170k] [170k..340k]  ...            branch
           /
   [79, 80, 81, 81, 81, 82, ...]               leaf
```

Because each node points to **hundreds** of children and not two, the tree is very shallow:

- 1 level holds about 400 keys
- 2 levels: 160,000
- 3 levels: 64 million

So **50 million rows are found in about 3 or 4 steps.** Grow the table to 5 billion and it is perhaps 4 or 5. That is why an indexed lookup feels the same on a huge table as on a small one.

### Follow the query now

1. Read the root. "81 is down the first branch."
2. Read that branch. "81 is in this leaf."
3. Read the leaf. There are 12 entries for 81, side by side, each with the location of a row.
4. Fetch those 12 rows from the table.

```
EXPLAIN ANALYZE
SELECT * FROM orders WHERE customer_id = 81;

Index Scan using orders_customer on orders
  Index Cond: (customer_id = 81)
Execution Time: 0.8 ms
```

`Seq Scan` has become `Index Scan`, and **9 seconds has become 0.8 milliseconds.** About eleven thousand times faster, from one line.

### Three ways to have an index and not use it

This catches people constantly.

- **A function on the column.** `WHERE lower(email) = 'a@b.com'` cannot use an index on `email`, because the index is sorted by `email` and not by `lower(email)`. You need an index on the expression.
- **A wildcard at the front.** `WHERE name LIKE '%son'` is asking a sorted phone book for everyone whose name *ends* in "son". Sorting by first letter does not help.
- **It matches too much.** If the condition matches 40% of the table, jumping back and forth to fetch those rows is slower than just reading the table, and the database will correctly choose a scan.

### Do not build it on a live table without thinking

A plain `CREATE INDEX` on a 50 million row table can block writes to that table for minutes, which is its own outage. In Postgres you use `CREATE INDEX CONCURRENTLY`, which takes longer and lets traffic continue.

### Reading the diagram

A root at the top, branches under it, a leaf at the bottom. Trace the path of one lookup. At the top, rows in the table is unchanged at 50M, **rows read has gone from 50M to 12**, and time is 0.8 ms. Write cost has gone from 1 to 2, which is a hint about the last step.

### What an interviewer will push on

*"Why not a hash table? Lookups would be O(1)."* For exact matches it would be fine. But a hash scatters values, so it cannot answer "between January and March", "starting with smi" or "the newest 20". A B-tree does exact matches, ranges and ordering with the same structure, which is why it is the default.

> **New words**
> - **Index:** a separate structure that keeps a column's values sorted, with pointers to the rows.
> - **B-tree:** a balanced tree in which each node holds many keys, so very large indexes are only a few levels deep.
> - **Page:** the fixed-size block, often 8 KB, in which a database reads and writes data.
> - **Leaf:** a node at the bottom of the tree, holding the actual keys and row locations.

### Check yourself

**1. You have an index on `created_at`, and `WHERE date(created_at) = '2026-12-17'` is slow. Why, and how would you rewrite it?**
The function hides the column from the index. Write it as a range: `created_at >= '2026-12-17' AND created_at < '2026-12-18'`.

**2. The table grows 100 times. Does an indexed lookup get 100 times slower?**
No. The tree gains about one level, so it barely changes.

## 3
### The thing sorting gives you for free

Back to the sorted phone book. I ask: *"Give me everyone from Fernandes to Gupta."*

You find Fernandes, the usual way. And then you **just keep reading forward** until you pass Gupta. You do not search again for each name, because in a sorted book all of them are next to each other.

That is a range query, and it is why B-trees are so widely useful.

### Follow one

Finance wants January's orders:

```sql
SELECT * FROM orders
WHERE created_at >= '2026-01-01'
  AND created_at <  '2026-02-01';
```

With an index on `created_at`:

1. Walk down the tree to the first entry on or after January 1st. Three or four steps.
2. The leaves of a B-tree are **linked to each other in order**, like pages of a book. So read forward: this leaf, the next, the next.
3. Stop at the first entry in February.

It returns 41,000 orders in about **30 ms**, and the other 49,959,000 rows were never touched.

(Notice how the query is written: `>=` the first of January and `<` the first of February. That includes all of January 31st, up to the last microsecond. Writing `BETWEEN '2026-01-01' AND '2026-01-31'` on a timestamp silently drops almost the whole last day, because the second date means midnight at the *start* of the 31st. It is a classic bug.)

### The same trick answers four questions

Once values are sorted, a surprising number of queries become "find a place, then read along":

| Question | How the index answers it |
|---|---|
| `price BETWEEN 100 AND 200` | Find 100, read forward to 200 |
| `name LIKE 'smi%'` | Find "smi", read forward while names start with it |
| `ORDER BY created_at` | Read the leaves in order. **No sorting needed at all** |
| `ORDER BY created_at DESC LIMIT 20` | Go to the last leaf, read backwards, **stop after 20** |

Look hard at the last one, because it is the shape of nearly every feed and "recent activity" screen ever built. Without an index, the database reads everything, sorts all of it, and keeps 20. With one, **it reads 20 entries and stops.**

### And what a hash index cannot do

A hash index runs each value through a function that scrambles it into a bucket number:

```
hash("Fernandes") → bucket 7
hash("Fernandez") → bucket 9123
hash("Gupta")     → bucket 2
```

For "find exactly Fernandes", that is excellent. But look at what happened to the order: **it is gone.** Two nearly identical names are in completely unrelated places. There is no "read forward", so ranges, prefixes and `ORDER BY` get no help at all.

That is the whole comparison. **A hash answers "equal to". A B-tree answers "equal to", "between", "starts with" and "in order".** So B-tree is the default.

### Ranges can still be expensive

A range scan costs roughly **in proportion to how many rows are in the range.** January, at 41,000 rows, takes 30 ms. "All orders since 2019" might be 45 million rows, and no index will make returning 45 million rows fast. In fact the planner will ignore the index and scan the table, which is the right call.

This leads to a design habit: **bound your queries.** A screen should ask for the newest 20 and then the next 20, not for "all of them".

### Pagination, done with an index

The obvious way to get page 5,000 is `LIMIT 20 OFFSET 100000`. It makes the database walk past 100,000 rows just to discard them, so later pages get slower and slower.

The index-friendly way is to say *where you got to*:

```sql
SELECT * FROM orders
WHERE created_at < '2026-03-14 09:12:44'
ORDER BY created_at DESC
LIMIT 20;
```

The database jumps straight to that point and reads 20. **Page 5,000 costs the same as page 1.** This is called keyset or cursor pagination, and it is what infinite scroll should use.

### Reading the diagram

A row of leaf nodes, linked left to right, with an arrow marked "read forward". Rows read at the top is 41,000 and time is 30 ms: more than a point lookup, because there is more to return, and vastly less than 50 million.

### What an interviewer will push on

*"Our activity feed is fast on page 1 and takes 4 seconds on page 800."* This is offset pagination. Explain that `OFFSET` reads and discards everything before the page, and propose a cursor on the sorted column, with the id as a tie-breaker for rows with the same timestamp.

> **New words**
> - **Range query:** a query for values between two bounds.
> - **Range scan:** walking a sorted index from one value to another.
> - **Hash index:** an index that stores values by their hash, supporting exact matches only.
> - **Keyset (cursor) pagination:** fetching the next page by asking for rows after the last one seen, instead of skipping a count of rows.

### Check yourself

**1. Which can a hash index on `email` speed up: `WHERE email = 'a@b.com'` or `WHERE email LIKE 'a%'`?**
Only the first. The second needs values in sorted order.

**2. Why does `ORDER BY created_at DESC LIMIT 10` become very fast with an index on `created_at`?**
The index is already in that order, so the database reads the last 10 entries and stops. It never sorts anything.

## 4
### The real query has two parts

In practice "My orders" is not just "orders for customer 81". It is:

```sql
SELECT id, total, status FROM orders
WHERE customer_id = 81
ORDER BY created_at DESC
LIMIT 20;
```

A filter **and** a sort. Suppose customer 81 is a business with 30,000 orders. With the index on `customer_id` alone, the database finds all 30,000, fetches all 30,000 rows, sorts them by date, and then throws away 29,980. It uses an index and it is still slow.

### An index on two columns

Think about how a phone book is actually sorted: **by surname, and then by first name within each surname.** That is a composite index.

```sql
CREATE INDEX ON orders (customer_id, created_at);
```

It sorts by customer first, and within each customer by date:

```
customer_id | created_at
     80     | 2026-11-30
     81     | 2024-02-11   ┐
     81     | 2025-07-03   │ all of 81's orders,
     81     | 2026-12-09   │ already in date order
     81     | 2026-12-16   ┘
     82     | 2023-05-21
```

Now the query is: jump to the **end** of 81's section, read backwards, stop after 20. **The filter and the sort are both answered by the same structure**, and 29,980 rows are never looked at.

### Column order is everything

Back to the phone book, sorted by (surname, first name). Which of these is easy?

- "Everyone called **Fernandes**." Easy. They are together.
- "**Priya Fernandes**." Easy. Find Fernandes, then Priya within them.
- "Everyone whose first name is **Priya**." **Hopeless.** The Priyas are scattered through every surname in the book.

The same is true of `(customer_id, created_at)`:

| Query filters on | Can use the index well? |
|---|---|
| `customer_id` | Yes |
| `customer_id` and `created_at` | Yes |
| `created_at` only | **No** |

This is the **leftmost-prefix rule**: a composite index helps queries that use its columns starting from the left. It follows entirely from how the phone book is sorted, so you never need to memorise it.

A good rule for choosing the order: **columns you test for equality first, then the column you sort by or take a range of.**

### One step further: never touch the table

Follow what still happens. The index gives us 20 row locations, and then the database makes 20 trips to the table to fetch `total` and `status`.

What if those two columns were stored in the index as well?

```sql
CREATE INDEX ON orders (customer_id, created_at)
  INCLUDE (id, total, status);
```

Now everything the query asks for is already in the index. **The table is not read at all.** This is a **covering index**, and the plan says `Index Only Scan`. It is like a phone book that prints the number next to the name, so you never have to go and look it up elsewhere.

(In Postgres there is a small print: it may still check the table for rows that changed recently. On a mostly settled table, it really does skip it.)

### The progression, on one page

| | What the database does | Rows touched | Time |
|---|---|---|---|
| No index | Reads the whole table, filters, sorts | 50,000,000 | ~9 s |
| Index on `customer_id` | Finds 30,000, fetches all, sorts | 30,000 | ~200 ms |
| Index on `(customer_id, created_at)` | Reads 20 from the end, fetches 20 rows | 20 | ~1 ms |
| The same, covering | Reads 20 entries, no table access | 20 | ~0.3 ms |

### Do not overdo covering

`INCLUDE (everything)` would make the index nearly as large as the table, slower to update and worse at staying in memory. It is for the one or two queries that run constantly and select a few small columns.

### Reading the diagram

The query on the left, the composite index in the middle, the table on the right with its arrow marked "not needed". At the top: 20 rows read, 0.3 ms.

### What an interviewer will push on

*"Design the index for `WHERE tenant_id = ? AND status = 'open' ORDER BY due_date LIMIT 50`."* Reason it aloud: equality columns first, the sort column last, so `(tenant_id, status, due_date)`. Then offer a refinement: if only open rows are ever queried, a **partial index** with `WHERE status = 'open'` is much smaller.

> **New words**
> - **Composite index:** an index on several columns, sorted by the first, then the second, and so on.
> - **Leftmost-prefix rule:** a composite index is useful to queries that constrain its columns starting from the first.
> - **Covering index:** an index containing every column a query needs, so the table need not be read.
> - **Partial index:** an index over only the rows that satisfy a condition.

### Check yourself

**1. You have an index on `(country, city)`. Which is helped: `WHERE city = 'Pune'` or `WHERE country = 'IN'`?**
`WHERE country = 'IN'`. The index is sorted by country first. The Punes are not together unless you also know the country.

**2. What index for `WHERE user_id = ? ORDER BY created_at DESC LIMIT 10`?**
`(user_id, created_at)`. One structure answers both the filter and the ordering.

## 5
### If indexes are this good, why not index everything?

Because an index is a copy of data that must **always** be correct. Every time the table changes, every index on it has to change too.

### Count the work for one insert

A customer places an order. With no indexes, the database appends one row. **One write.**

Now suppose that over the years, six indexes have accumulated on `orders`:

```
INSERT INTO orders ...
  1. write the row
  2. insert into orders_pkey          (id)
  3. insert into orders_customer      (customer_id, created_at)
  4. insert into orders_created       (created_at)
  5. insert into orders_status        (status)
  6. insert into orders_email         (email)
  7. insert into orders_coupon        (coupon_code)
```

**Seven writes to place one order**, and most of them land in a different part of the disk, each possibly splitting a full page of a tree. At 100 orders a second, nobody notices. At 10,000 a second, this is what limits you.

### The full bill

- **Slower writes**, as above. Inserts, deletes, and any update that touches an indexed column.
- **Disk.** It is normal for the indexes on a table to take more space than the table.
- **Memory.** Indexes are fast when they are in memory. Six rarely used ones push the two important ones out.
- **Slower maintenance**, backups and restores.

So an index is a trade: **you pay a little on every write, for ever, to make certain reads much faster.** That is a great deal for a query that runs a million times a day and a bad one for a query that runs monthly.

### Some indexes are not worth having at all

Consider an index on `status`, which has three values: pending, shipped, cancelled. 90% of orders are shipped.

`WHERE status = 'shipped'` matches 45 million rows. Looking those up one by one through an index would be far slower than reading the table, so **the database will not use the index.** You pay for it on every write and get nothing.

The property that matters is **selectivity**: how much a value narrows things down. `email` is highly selective. `status` is not. (The exception: the rare value. A partial index on just `status = 'pending'` can be excellent, because pending rows are few and are exactly what a worker queries for.)

### How to do this in a real system

A loop that works:

1. **Find the queries that hurt.** In Postgres, the `pg_stat_statements` extension lists queries by total time. Sort by that: a 50 ms query run a million times matters more than a 3 second one run twice.
2. **Run `EXPLAIN ANALYZE`** on the worst one. Look for a sequential scan over a big table, or a large number of rows removed by a filter.
3. **Add the index that matches it**, concurrently.
4. **Run `EXPLAIN ANALYZE` again** and confirm the plan changed. An index that the planner does not use is pure cost.
5. **Periodically, delete indexes nobody uses.** The database counts this for you:

```sql
SELECT indexrelname, idx_scan
FROM pg_stat_user_indexes
WHERE relname = 'orders'
ORDER BY idx_scan;
```

An index with `idx_scan` at 0 after months in production is a candidate for removal. (Check that it is not enforcing a unique constraint, and check the replicas, which count separately.)

### Duplicates hide easily

If you have `(customer_id, created_at)`, you almost certainly do not need a separate index on `customer_id` alone. The leftmost-prefix rule means the composite one already serves it. This is one of the most common wasted indexes in real databases.

### Reading the diagram

One insert on the left, fanning out to the table and to four indexes. At the top, rows read and time are as good as ever, and **write cost has gone from 2 to 7.** The reads did not get any better. We just kept paying more.

### What an interviewer will push on

*"A team added indexes to speed up their dashboard and now their ingestion job misses its deadline. What do you suggest?"* Recognise the trade: heavy writes are paying for read-side indexes. Options: drop indexes the dashboard does not actually use, move dashboard queries to a read replica or a separate analytics store, or load in bulk and build summary tables, so that the hot write path carries as few indexes as possible.

> **New words**
> - **Write amplification:** one logical write turning into several physical writes.
> - **Selectivity:** how large a share of rows a condition eliminates. High selectivity means few rows match.
> - **pg_stat_statements:** a Postgres extension that records how often each query runs and how much time it takes.

### Check yourself

**1. You have indexes on `(user_id)` and on `(user_id, created_at)`. Which can probably go?**
The one on `user_id` alone. The composite index serves queries on `user_id` by itself.

**2. Why is an index on a boolean `is_active` column, true for 95% of rows, rarely useful?**
It barely narrows anything down, so the database prefers a scan for the common value. A partial index on the rare value can be useful.

**3. You added an index and the slow query is exactly as slow. What is your next command?**
`EXPLAIN ANALYZE`, to see whether the planner is using the index at all.
