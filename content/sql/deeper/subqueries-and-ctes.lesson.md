---
title: Queries inside queries
level: intermediate
minutes: 12
summary: A complicated question is several simple ones in a row. WITH gives each of them a name.
outcomes:
  - Split a question into steps with WITH
  - Choose between IN, EXISTS and a join
  - Generate missing days with a recursive query
key_points:
  - A CTE is a named intermediate result. It makes a query readable from top to bottom.
  - Summarise first and join afterwards. That stops rows from multiplying.
  - EXISTS asks whether there's a match. It never multiplies rows.
  - In current Postgres a CTE used once is usually optimised together with the rest, so it costs nothing.
references:
  - {kind: docs, title: WITH queries, url: "https://www.postgresql.org/docs/current/queries-with.html", source: PostgreSQL docs, minutes: 15, why: "Including MATERIALIZED, and protection against endless recursion."}
  - {kind: course, title: PostgreSQL exercises, url: "https://pgexercises.com/", source: pgexercises.com, why: "The recursive section is the best practice for the last part of this lesson."}
  - {kind: article, title: SQL queries don't start with SELECT, url: "https://jvns.ca/blog/2019/10/03/sql-queries-don-t-start-with-select/", source: Julia Evans, minutes: 5, why: "Explains why so many questions need a step in between."}
interview:
  - q: When do you use EXISTS instead of a join?
    level: intermediate
    a: When I only want to know whether there's a match and need no columns from the other table. A join would return a row for each match, and I'd have to remove duplicates afterwards. EXISTS can also stop at the first match.
  - q: Do CTEs make a query slower?
    level: advanced
    a: Not normally. Since Postgres 12, a CTE that's used once and has no side effects is merged into the main query. Before that it was always calculated separately, which prevented filters from being pushed in. MATERIALIZED brings the old behaviour back, for example if an expensive result is used several times.
---
"Which customers spend more than the average?" You can't answer that in one go, not even in your head. First: how much does each spend? Then: what's the average of that? Then: who's above it?

Three steps. SQL lets you write down exactly those three.

## Naming the steps

```sql
WITH spent AS (                       -- step 1: total per customer
  SELECT o.customer_id, sum(i.quantity * i.unit_price) AS total
  FROM orders o
  JOIN order_items i ON i.order_id = o.id
  WHERE o.status = 'paid'
  GROUP BY o.customer_id
)
SELECT c.name, s.total                -- step 3: who's above it?
FROM spent s
JOIN customers c ON c.id = s.customer_id
WHERE s.total > (SELECT avg(total) FROM spent)      -- step 2
ORDER BY s.total DESC;
```

The part after `WITH` is called a **CTE**, a common table expression. Think of it as a note that you jot down to use further on. It exists only for this one query.

`(SELECT avg(total) FROM spent)` is a **subquery** that returns a single value. You can put it anywhere a value would go.

:::slides
title: What the query goes through
frames:
  - title: Step 1, spent
    text: "Paid orders, added up per customer. Three customers have paid something."
    viz:
      - type: table
        title: spent
        cols: [customer_id, total]
        cells: [[1, 61.00], [2, 34.00], [4, 54.00]]
        tones: {"0,1": active, "1,1": active, "2,1": active}
  - title: Step 2, the average
    text: "149 divided by 3 is 49.67. Notice that it's the average **of the customers who paid**. Emil and Chen, who paid nothing, aren't in it."
    viz:
      - type: table
        title: spent
        cols: [customer_id, total]
        cells: [[1, 61.00], [2, 34.00], [4, 54.00]]
      - type: table
        title: avg
        cols: [avg]
        cells: [[49.67]]
        tones: {"0,0": amber}
  - title: Step 3, compare
    text: "Asha and Divya are above it."
    viz:
      - type: table
        cols: [name, total]
        cells: [[Asha, 61.00], [Divya, 54.00]]
        tones: {"0,0": found, "1,0": found}
:::

You can check each step on its own: write `SELECT * FROM spent` at the end, and look. That's the biggest advantage over nested brackets.

## Summarise first, join afterwards

Remember the order with three items and two payments, which became six rows? This is the cure:

```sql
WITH item_totals AS (
  SELECT order_id, sum(quantity * unit_price) AS items
  FROM order_items GROUP BY order_id
), paid AS (
  SELECT order_id, sum(amount) AS paid
  FROM payments GROUP BY order_id
)
SELECT o.id, t.items, coalesce(p.paid, 0) AS paid
FROM orders o
JOIN item_totals t ON t.order_id = o.id
LEFT JOIN paid p   ON p.order_id = o.id;
```

Each CTE has exactly **one** row per order. One row meets one row. Nothing can multiply.

:::note
kind: insight
title: Know the grain
text: |
  Before each step, say what one row stands for: "one row per order", "one row per customer and month". That's called the **grain**. Nearly every wrong total comes from joining two results with different grain.
:::

## Is there one? Which one? How many?

"Customers who've ordered a mug." You could join, but someone with three mug orders would then appear three times. What you want to know is only **whether**:

:::compare
tabs:
  - label: EXISTS
    text: |
      ```sql
      SELECT c.name FROM customers c
      WHERE EXISTS (
        SELECT 1 FROM orders o
        JOIN order_items i ON i.order_id = o.id
        WHERE o.customer_id = c.id AND i.product_id = 2
      );
      ```

      The inner query refers to `c.id`, the current customer. That's called **correlated**. Each customer at most once.
  - label: IN
    text: |
      ```sql
      SELECT name FROM customers
      WHERE id IN (SELECT o.customer_id FROM orders o
                   JOIN order_items i ON i.order_id = o.id
                   WHERE i.product_id = 2);
      ```

      The same result. Fine for "yes". For "no", so `NOT IN`, watch out for NULL and use `NOT EXISTS`.
  - label: JOIN
    text: |
      Right if you need **something from** the order, such as the date. If you write `DISTINCT` behind it just to get rid of duplicates, you probably wanted `EXISTS`.
:::

## Filling gaps: the recursive CTE

"Orders per day in the first five days of March." If you group by date, the days without orders are missing. A day that doesn't exist in the data can't be counted. So you make a list of days first:

```sql
WITH RECURSIVE days(d) AS (
  SELECT date '2026-03-01'                          -- start
  UNION ALL
  SELECT d + 1 FROM days WHERE d < '2026-03-05'     -- one more, until…
)
SELECT days.d, count(o.id)
FROM days
LEFT JOIN orders o ON (o.ordered_at AT TIME ZONE 'UTC')::date = days.d
GROUP BY days.d
ORDER BY days.d;
```

```text
     d      | count
------------+-------
 2026-03-01 |     0
 2026-03-02 |     1
 2026-03-03 |     0
 2026-03-04 |     0
 2026-03-05 |     1
```

For days, Postgres has the shorter `generate_series`. The recursive form is worth learning because it can do more: walk through a tree. "All the people under this manager, at any level", "all the parts of this machine, down to the last screw". Start, step, and a condition at which it ends.

:::order
prompt: "\"Average order value per city, only cities with at least two orders.\" In which order do you build it?"
items:
  - "Decide on the grain: first one row per order"
  - "CTE: total per order, with its city"
  - "Group the CTE by city"
  - "Keep only groups with at least two orders, using HAVING"
  - "Check one city by hand"
why: If you take the average over items and not over orders, you're answering a different question. Settling the grain first prevents that.
:::

:::quiz
questions:
  - q: "Why do you summarise items and payments separately before joining them?"
    options: ["Because CTEs are faster", "So that each order meets one row, and not every combination of items and payments", "Because SUM only works on one table", "To avoid NULL"]
    answer: 2
    why: Three items and two payments would give six rows, and both sums would be too high.
  - q: "You've written SELECT DISTINCT c.name … JOIN orders … just to list customers with orders. What's clearer?"
    options: ["GROUP BY c.name", "A FULL JOIN", "WHERE EXISTS (…)", "LIMIT 1"]
    answer: 3
    why: EXISTS says what you mean, and produces no duplicates that you'd have to remove. DISTINCT and GROUP BY by name would also merge two different customers called Ben.
:::

:::think
prompt: |
  In the example the average leaves out customers who've never paid. What would change if they counted as 0, and which is right?
answer: |
  The average would fall from 49.67 to 29.80 (149 divided by 5). Then Ben, with 34, would be above it too. Neither is right as such. "Above the average of paying customers" and "above the average of all customers" are **different questions**. That's the point at which you ask whoever wants the report, and then write the answer beside the number.
:::
