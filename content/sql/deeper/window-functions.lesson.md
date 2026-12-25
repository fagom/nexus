---
title: Window functions
level: intermediate
minutes: 14
summary: GROUP BY melts rows together. A window function lets every row stay, and still lets it look at its neighbours.
outcomes:
  - Calculate rankings, running totals and comparisons with the previous row
  - Read PARTITION BY and ORDER BY inside OVER
  - Solve "the latest per customer" and "the top three per category"
key_points:
  - OVER (…) says which rows each row may look at. No row disappears.
  - PARTITION BY divides into groups, and ORDER BY puts them in order inside the group.
  - ROW_NUMBER never repeats, RANK leaves gaps after a tie, DENSE_RANK doesn't.
  - WHERE can't see window functions. Wrap the query, then filter outside.
references:
  - {kind: docs, title: Window functions tutorial, url: "https://www.postgresql.org/docs/current/tutorial-window.html", source: PostgreSQL docs, minutes: 6, why: "Six minutes, with one table and a growing example."}
  - {kind: video, title: SQL Window Functions | Clearly Explained, url: "https://www.youtube.com/watch?v=rIcB4zMYMas", source: Maven Analytics, minutes: 8, why: "Short, with animated tables."}
  - {kind: video, title: "SQL Window Function | How to write SQL Query using RANK, DENSE RANK, LEAD/LAG", url: "https://www.youtube.com/watch?v=Ww71knvhQ-s", source: techTFQ, minutes: 25, why: "Slower, with more examples to write along."}
  - {kind: course, title: PostgreSQL exercises, url: "https://pgexercises.com/", source: pgexercises.com, why: "Several aggregate exercises are best solved with windows."}
interview:
  - q: Return the most recent order of each customer.
    level: intermediate
    a: Number the orders per customer with row_number() over (partition by customer_id order by ordered_at desc, id desc) and keep number 1 in an outer query. The id settles ties. In Postgres, DISTINCT ON is shorter. With an index on (customer_id, ordered_at desc) both can be quick.
  - q: What's the difference between RANK and DENSE_RANK?
    level: beginner
    a: "Both give equal values the same rank. RANK then skips numbers and DENSE_RANK doesn't. For 50, 40, 40, 30 that's 1, 2, 2, 4 against 1, 2, 2, 3. \"The second-highest salary\" usually means DENSE_RANK."
---
On your bank statement, each line shows an amount, and next to it the balance. The balance comes from **all the lines up to here**. Even so, every line is still there.

`GROUP BY` can't do that. It turns many lines into one. For "every line, plus something from the others" there are **window functions**.

## OVER opens the window

```sql
SELECT name, id, total,
       sum(total) OVER (PARTITION BY name ORDER BY day) AS running
FROM order_totals;
```

```text
 name  | id | total | running
-------+----+-------+---------
 Asha  |  1 | 41.00 |   41.00
 Asha  |  2 | 20.00 |   61.00
 Ben   |  3 | 34.00 |   34.00
 Chen  |  6 |  4.00 |    4.00
 Divya |  4 | 39.00 |   39.00
 Divya |  5 | 54.00 |   93.00
```

Six rows in, six rows out. `OVER` says what each row is allowed to see:

:::slides
title: What the row for order 5 sees
frames:
  - title: OVER () sees everything
    text: "Empty brackets: the window is the whole result. Good for shares: this order as a percentage of everything."
    viz:
      - type: table
        cols: [name, id, total]
        cells: [[Asha, 1, 41], [Asha, 2, 20], [Ben, 3, 34], [Chen, 6, 4], [Divya, 4, 39], [Divya, 5, 54]]
        tones: {"0,2": blue, "1,2": blue, "2,2": blue, "3,2": blue, "4,2": blue, "5,2": active}
  - title: PARTITION BY name
    text: "Now it sees only rows with the same name. Like GROUP BY, except that nothing's melted together."
    viz:
      - type: table
        cols: [name, id, total]
        cells: [[Asha, 1, 41], [Asha, 2, 20], [Ben, 3, 34], [Chen, 6, 4], [Divya, 4, 39], [Divya, 5, 54]]
        tones: {"4,2": blue, "5,2": active, "0,2": dim, "1,2": dim, "2,2": dim, "3,2": dim}
  - title: And ORDER BY day
    text: "With an order, the window reaches from the start of the group **up to the current row**. That's what makes a total into a running total: 39 + 54 = 93."
    viz:
      - type: table
        cols: [name, id, total, running]
        cells: [[Asha, 1, 41, 41], [Asha, 2, 20, 61], [Ben, 3, 34, 34], [Chen, 6, 4, 4], [Divya, 4, 39, 39], [Divya, 5, 54, 93]]
        tones: {"4,2": blue, "5,2": active, "5,3": found}
:::

## Who's first?

| value | `row_number` | `rank` | `dense_rank` |
|---|---|---|---|
| 50 | 1 | 1 | 1 |
| 40 | 2 | 2 | 2 |
| 40 | 3 | 2 | 2 |
| 30 | 4 | 4 | 3 |

- **row_number** simply counts through. For ties, chance decides, unless you add another column to the order.
- **rank** is like sport: two silver medals, no bronze.
- **dense_rank** leaves no gaps. "The three highest prices" is often this one.

## The latest per customer

The most common window question, in real life and in interviews:

```sql
SELECT name, id, day, total
FROM (
  SELECT t.*,
         row_number() OVER (PARTITION BY name ORDER BY day DESC, id DESC) AS n
  FROM order_totals t
) x
WHERE n = 1;
```

Why the wrapping? Because window functions are calculated **after** `WHERE`. In the inner query `n` doesn't exist yet when filtering takes place. So: number them inside, filter outside. For "the top three per category" only the end changes, to `n <= 3`.

:::note
kind: tip
title: Shorter in Postgres
text: |
  `SELECT DISTINCT ON (customer_id) * FROM orders ORDER BY customer_id, ordered_at DESC` keeps the first row for each customer. Neat, but only Postgres knows it. In an interview, show the version with `row_number` first.
:::

## A look at the neighbour

`lag` fetches a value from the previous row, `lead` from the next one:

```sql
SELECT name, day, total,
       total - lag(total) OVER (PARTITION BY name ORDER BY day) AS change
FROM order_totals;
```

For each customer's first order there's no previous one, so the result is NULL. That's right: there's nothing to compare with. With this you answer questions such as "how many days were there between two orders?" or "in which month did revenue fall?"

## The trap with ties

In a running total, two rows on the **same day** can give a surprise:

:::compare
tabs:
  - label: The default
    text: |
      `sum(v) OVER (ORDER BY day)`

      | day | v | total |
      |---|---|---|
      | 1 | 10 | 10 |
      | 2 | 20 | **60** |
      | 2 | 30 | **60** |
      | 3 | 5 | 65 |

      Rows with the same day count as equals, and all get the total including all of them.
  - label: Row by row
    text: |
      `sum(v) OVER (ORDER BY day ROWS UNBOUNDED PRECEDING)`

      | day | v | total |
      |---|---|---|
      | 1 | 10 | 10 |
      | 2 | 20 | **30** |
      | 2 | 30 | **60** |
      | 3 | 5 | 65 |

      `ROWS` counts individual rows. Add a unique column to the order as well, so that it's always the same row that comes first.
  - label: The last 7
    text: |
      `avg(v) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)`

      A moving average over seven rows. It's only seven **days** if every day has exactly one row. Otherwise fill the gaps first, as in the last lesson.
:::

:::sort
prompt: Which tool?
buckets: [GROUP BY, Window function]
items:
  - {text: "Revenue per month, one row per month", into: GROUP BY, why: "Many rows become one."}
  - {text: "Every order, with its share of the month's revenue", into: Window function, why: "The rows stay, and each needs the total of its group."}
  - {text: "The two most expensive products in each category", into: Window function, why: "Number them within the category, then filter."}
  - {text: "Number of customers per city", into: GROUP BY, why: "One statement per city."}
  - {text: "Days since the same customer's previous order", into: Window function, why: "A look at the row before."}
:::

:::quiz
questions:
  - q: "Why does WHERE row_number() OVER (…) = 1 give an error?"
    options: ["Window functions are calculated after WHERE", "row_number starts at 0", "OVER needs a PARTITION BY", "WHERE only works with columns that have an index"]
    answer: 1
    why: When filtering takes place, the numbers don't exist yet. Put the numbering in a subquery or CTE.
  - q: "Salaries 90, 80, 80, 70. What is the salary with dense_rank 3?"
    options: ["80", "90", "There isn't one", "70"]
    answer: 4
    why: dense_rank gives 1, 2, 2, 3. With rank, 70 would be number 4, and nobody would have rank 3.
:::

:::video
youtube_id: rIcB4zMYMas
title: "SQL Window Functions | Clearly Explained | PARTITION BY, ORDER BY, ROW_NUMBER, RANK, DENSE_RANK"
channel: Maven Analytics
minutes: 8
why: "Stop it before each result, and say what will come out."
:::

:::think
prompt: |
  You have logins with user and day. Find every user's longest run of days in a row. Which window function helps, and what's the trick?
answer: |
  Number each user's days with `row_number()`, and subtract the number from the date. As long as the days follow each other, **the difference stays the same**: 5 March minus 1, 6 March minus 2, 7 March minus 3 all give 4 March. When there's a gap, the difference jumps. So you group by user and difference, count the rows, and take the largest number. This pattern is known as "gaps and islands", and it's a favourite in interviews.
:::
