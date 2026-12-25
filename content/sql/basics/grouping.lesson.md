---
title: Counting and adding up
level: beginner
minutes: 12
summary: GROUP BY makes piles, and an aggregate says one thing about each pile. Most reports are nothing more than that.
outcomes:
  - Summarise rows with GROUP BY and COUNT, SUM, AVG, MIN and MAX
  - Tell WHERE from HAVING
  - Count several things in one query with FILTER
key_points:
  - After grouping, there's one row per group. Every column is either in the group or summarised.
  - WHERE filters rows before the piles are made. HAVING filters finished piles.
  - COUNT(*) counts rows, COUNT(x) counts known values, COUNT(DISTINCT x) counts different ones.
  - An average of averages is nearly always wrong. Go back to the rows.
references:
  - {kind: docs, title: Table expressions, url: "https://www.postgresql.org/docs/current/queries-table-expressions.html", source: PostgreSQL docs, minutes: 26, why: "The GROUP BY and HAVING section, plus GROUPING SETS for subtotals."}
  - {kind: article, title: The FILTER clause, url: "https://modern-sql.com/feature/filter", source: Modern SQL, minutes: 3, why: "How to do it in databases without FILTER, too."}
  - {kind: course, title: PostgreSQL exercises, url: "https://pgexercises.com/", source: pgexercises.com, why: "The aggregates section gets difficult slowly and well."}
interview:
  - q: What's the difference between WHERE and HAVING?
    level: beginner
    a: WHERE decides which rows go into the groups. HAVING decides which finished groups stay, so it may use aggregates such as COUNT(*) > 5. If a condition works in both, it belongs in WHERE, because then fewer rows have to be grouped.
  - q: Conversion was 10 percent on Monday and 20 percent on Tuesday. What was it over both days?
    level: intermediate
    a: It can't be told from those numbers. If there were 1,000 visitors on Monday and 10 on Tuesday, it's just over 10 percent and not 15. I'd add up conversions and visitors separately and divide at the end.
---
You empty your purse onto the table and want to know what's in it. First you make piles: all the ones, all the twos. Then you say one number about each pile. You don't talk about the individual coins any more.

That's `GROUP BY`. The piles are the **groups**. The number is an **aggregate**.

## Making piles

"How much did each order cost?" The items of an order belong in one pile:

```sql
SELECT order_id, sum(quantity * unit_price) AS total
FROM order_items
GROUP BY order_id
ORDER BY order_id;
```

:::slides
title: From items to totals
frames:
  - title: The items
    text: "Eight rows, one for each product in each order."
    viz:
      - type: table
        cols: [order_id, product, qty, unit_price]
        cells: [[1, Teapot, 1, 24.00], [1, Mug, 2, 8.50], [2, Notebook, 5, 4.00], [3, Mug, 4, 8.50], [4, Lamp, 1, 39.00], [5, Lamp, 1, 39.00], [5, Pen, 10, 1.50], [6, Notebook, 1, 4.00]]
  - title: Same order, same pile
    text: "GROUP BY order_id puts rows with the same number together. Orders 1 and 5 have two rows each."
    viz:
      - type: table
        cols: [order_id, product, qty, unit_price]
        cells: [[1, Teapot, 1, 24.00], [1, Mug, 2, 8.50], [2, Notebook, 5, 4.00], [3, Mug, 4, 8.50], [4, Lamp, 1, 39.00], [5, Lamp, 1, 39.00], [5, Pen, 10, 1.50], [6, Notebook, 1, 4.00]]
        tones: {"0,0": blue, "1,0": blue, "2,0": amber, "3,0": violet, "4,0": found, "5,0": active, "6,0": active, "7,0": bad}
  - title: One number per pile
    text: "sum() turns each pile into one row. Six orders, six rows. The products are gone. Which one should be shown for order 1, after all? There were two."
    viz:
      - type: table
        cols: [order_id, total]
        cells: [[1, 41.00], [2, 20.00], [3, 34.00], [4, 39.00], [5, 54.00], [6, 4.00]]
        tones: {"0,0": blue, "1,0": amber, "2,0": violet, "3,0": found, "4,0": active, "5,0": bad}
:::

That last frame explains the most famous error message in this area:

```text
ERROR: column "order_items.product_id" must appear in the GROUP BY clause
       or be used in an aggregate function
```

The database is asking: "You want one row per order, but there are two products in it. Which one do you mean?" Either you group by it as well, or you say how to summarise it, for example with `max(...)` or `string_agg(name, ', ')`.

## Counting has three meanings

| Expression | Counts | For our customers |
|---|---|---|
| `count(*)` | rows | 5 |
| `count(city)` | rows with a known city | 4 |
| `count(DISTINCT city)` | different cities | 3 |

After a `LEFT JOIN` the difference decides whether it's right. A customer without orders has **one** row, filled with NULL. `count(*)` says 1 there, `count(o.id)` correctly says 0.

## Before or after the pile?

"Categories with more than 40 in paid revenue":

```sql
SELECT p.category, sum(i.quantity * i.unit_price) AS revenue
FROM order_items i
JOIN orders o   ON o.id = i.order_id
JOIN products p ON p.id = i.product_id
WHERE o.status = 'paid'                          -- individual rows
GROUP BY p.category
HAVING sum(i.quantity * i.unit_price) > 40       -- finished piles
ORDER BY revenue DESC;
```

```text
 category | revenue
----------+---------
 kitchen  |   75.00
```

:::sort
prompt: WHERE or HAVING?
buckets: [WHERE, HAVING]
items:
  - {text: "Only orders from this year", into: WHERE, why: "A property of a single row. Known before grouping."}
  - {text: "Only customers with at least three orders", into: HAVING, why: "\"At least three\" only exists once the pile is complete."}
  - {text: "Only products in the kitchen category", into: WHERE, why: "Sorting it out early saves work."}
  - {text: "Only days on which the average was over 50", into: HAVING, why: "An average is a statement about a pile."}
:::

## Several counts at once

Often you want different numbers side by side: all orders and, of those, the paid ones. You don't need two queries:

```sql
SELECT date_trunc('month', ordered_at) AS month,
       count(*)                                   AS orders,
       count(*) FILTER (WHERE status = 'paid')    AS paid
FROM orders
GROUP BY 1
ORDER BY 1;
```

```text
   month    | orders | paid
------------+--------+------
 2026-03-01 |      3 |    3
 2026-04-01 |      3 |    1
```

`GROUP BY 1` means "by the first column in SELECT". Handy when exploring. `FILTER` exists in Postgres and SQLite. Elsewhere you write `sum(CASE WHEN status = 'paid' THEN 1 ELSE 0 END)`.

:::note
kind: warning
title: No average of averages
text: |
  The average order is 41 in one shop and 20 in another. Together 30.50? Only if both had the same number of orders. Always go back to the rows, or carry the sum and the count along, and divide at the very end.
:::

:::bars
title: "Paid revenue by category"
caption: "The result of the query above without HAVING. Reports like this are nearly always a join, a filter and a GROUP BY."
items:
  - {label: kitchen, value: 75, note: "2 orders"}
  - {label: home, value: 39, note: "1 order"}
  - {label: paper, value: 35, note: "2 orders"}
:::

Try adding up the orders in the notes: 2 + 1 + 2 = 5. But there are only four paid orders. One of them contains things from two categories, and is counted in both. That isn't a mistake, but **distinct counts can't be added up**. Anyone who puts a total under such a column is telling an untruth.

:::quiz
questions:
  - q: "You want every customer with their number of orders, and 0 for those without. Which count after the LEFT JOIN?"
    options: ["count(*)", "count(o.id)", "count(c.id)", "count(DISTINCT c.id)"]
    answer: 2
    why: For customers without orders, o.id is NULL and isn't counted. The others count the filler row, or the customer, and give 1.
  - q: "Why does the database reject SELECT order_id, product_id, sum(quantity) … GROUP BY order_id?"
    options: ["sum() can't be used with other columns", "product_id is a foreign key", "GROUP BY needs a HAVING", "An order can have several products, and it isn't clear which to show"]
    answer: 4
    why: There's one row per order. Everything in it has to be unambiguous, or be summarised.
:::

:::think
prompt: |
  "What percentage of the April orders were paid?" How do you calculate it in a single query, and which trap lies in the division?
answer: |
  ```sql
  SELECT round(100.0 * count(*) FILTER (WHERE status = 'paid') / count(*), 1)
  FROM orders
  WHERE ordered_at >= '2026-04-01' AND ordered_at < '2026-05-01';
  ```

  The result is 33.3. The trap: dividing two whole numbers in Postgres gives a whole number, so `1 / 3` is 0. The `100.0` with its decimal point forces an exact calculation. And if there might be no orders at all, `nullif(count(*), 0)` protects you from dividing by zero.
:::
