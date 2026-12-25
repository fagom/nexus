---
title: Joins
level: beginner
minutes: 14
summary: Facts live in different tables. A join puts them side by side, and the only hard question is what happens to rows without a partner.
outcomes:
  - Combine two or more tables with JOIN and ON
  - Choose between INNER and LEFT JOIN by asking about the missing rows
  - Spot when a join multiplies rows or quietly drops them
key_points:
  - A join pairs every row on the left with every matching row on the right.
  - INNER JOIN drops rows without a partner. LEFT JOIN keeps those on the left and fills up with NULL.
  - A condition on the right table belongs in ON. In WHERE it turns a LEFT JOIN into an INNER JOIN.
  - If a row has three partners, it appears three times. Sums then become too large.
references:
  - {kind: video, title: 6 SQL Joins you MUST know! (Animated + Practice), url: "https://www.youtube.com/watch?v=Yh4CrPHVBdE", source: Anton Putra, minutes: 10, why: "Animations of each type of join."}
  - {kind: docs, title: Table expressions, url: "https://www.postgresql.org/docs/current/queries-table-expressions.html", source: PostgreSQL docs, minutes: 26, why: "The exact definition of each join, with small tables."}
  - {kind: article, title: A visual explanation of SQL joins, url: "https://blog.codinghorror.com/a-visual-explanation-of-sql-joins/", source: Jeff Atwood, minutes: 6, why: "The famous circles. Good for remembering, though they hide the fact that rows can multiply."}
  - {kind: course, title: PostgreSQL exercises, url: "https://pgexercises.com/", source: pgexercises.com, why: "A whole section on joins, with solutions."}
interview:
  - q: How do you find customers who've never ordered anything?
    level: beginner
    a: Either LEFT JOIN orders and WHERE orders.id IS NULL, or NOT EXISTS with a subquery. Both ask for missing partners. I prefer NOT EXISTS because it says what's meant. NOT IN is risky if the column can contain NULL.
  - q: After joining a second table, your revenue has doubled. What happened?
    level: intermediate
    a: The rows multiplied. The second table has several matches per order, for example several payments, so each item is counted once for each payment. I'd add up each side on its own first, in a CTE or subquery, and then join one row to one row.
---
Name tags at a party: on one table lie the coats with a number, on the other a list with number and name. To say whose coat it is, you hold the number against the list. That's a **join**.

Our shop does the same. The order doesn't say "Asha". It says `customer_id = 1`. Asha's name exists exactly once, in `customers`. If Asha changes it, it's right everywhere.

## Pairing up

```sql
SELECT c.name, o.id, o.status
FROM customers c
JOIN orders o ON o.customer_id = c.id
ORDER BY o.id;
```

```text
 name  | id |  status
-------+----+-----------
 Asha  |  1 | paid
 Asha  |  2 | paid
 Ben   |  3 | paid
 Divya |  4 | cancelled
 Divya |  5 | paid
 Chen  |  6 | open
```

`c` and `o` are short names, so that you needn't write out the tables each time. `ON` says when two rows belong together. Look closely at two things:

- **Asha appears twice**, because Asha has two orders.
- **Emil doesn't appear**, because Emil has none.

Those two observations are nearly the whole subject.

:::slides
title: Who finds a partner?
nodes:
  a: user 0,0 Asha
  b: user 0,1.6 Ben
  e: user 0,4 Emil
  o1: doc 4.4,0 Order 1
  o2: doc 4.4,1.3 Order 2
  o3: doc 4.4,2.6 Order 3
  r: doc 4.4,4 Extra row | with NULL
frames:
  - title: One customer, two orders
    text: "Asha has two matches. So two rows come out, both with Asha's name in them. A join can produce **more** rows than each table had."
    links: ["a -> o1", "a -> o2"]
  - title: One customer, one order
    text: "Ben has one match, so one row."
    links: ["b -> o3"]
  - title: No match
    text: "Emil has none. With JOIN, which is short for INNER JOIN, Emil disappears without a word."
    hot: [e]
  - title: LEFT JOIN
    text: "With LEFT JOIN everyone on the left stays. Emil gets a row in which all the order columns are NULL."
    links: ["a -> o1", "a -> o2", "b -> o3", "e ..> r"]
:::

## Left out, or kept?

`LEFT JOIN` keeps **every** row of the left table, whether it has a partner or not. Which one do you need? Don't think of circles. Ask: *what should happen to a customer without orders?*

:::compare
tabs:
  - label: JOIN
    text: |
      "Which orders were placed, and by whom?" Emil has no order, so nothing's missing if he isn't there.

      ```sql
      FROM customers c
      JOIN orders o ON o.customer_id = c.id
      ```
  - label: LEFT JOIN
    text: |
      "How many orders does **each** customer have?" Emil belongs in there, with a zero.

      ```sql
      FROM customers c
      LEFT JOIN orders o ON o.customer_id = c.id
      ```
  - label: Only those without
    text: |
      "Who's never ordered?" Keep everyone, then take the rows where the right side stayed empty.

      ```sql
      FROM customers c
      LEFT JOIN orders o ON o.customer_id = c.id
      WHERE o.id IS NULL        -- Emil
      ```
  - label: The rest
    text: |
      `RIGHT JOIN` is the same mirrored, and you nearly never need it, since you can swap the tables. `FULL JOIN` keeps both sides, for comparing two lists. `CROSS JOIN` pairs everything with everything, such as every product with every month.
:::

## The condition in the wrong place

"Paid orders per customer, including those with none." Two attempts. Only one is right:

```sql
-- A: condition in ON
SELECT c.name, count(o.id) AS paid
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id AND o.status = 'paid'
GROUP BY c.id;

-- B: condition in WHERE
SELECT c.name, count(o.id) AS paid
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id
WHERE o.status = 'paid'
GROUP BY c.id;
```

A returns five customers, with 0 for Chen and Emil. B returns only three. Why? In B the join does keep Emil, with NULL in `status`. Then comes `WHERE status = 'paid'`. NULL isn't "paid", so out goes Emil again. The `LEFT` was for nothing.

:::note
kind: insight
title: A rule to remember
text: |
  With a LEFT JOIN, conditions on the **right** table go in `ON`. They decide which partners count. Conditions on the **left** table go in `WHERE`. They decide who takes part at all.
:::

## When rows multiply

An order has three items and was paid in two instalments. You join orders with items **and** payments. How many rows does this order give? Not five. Six: each item with each payment.

```text
Teapot   | instalment 1
Teapot   | instalment 2
Mug      | instalment 1
Mug      | instalment 2
Pen      | instalment 1
Pen      | instalment 2
```

If you now add up the prices, the revenue is twice what it should be. Nothing turns red. The number is simply wrong. Protection: add up each side on its own **first**, and then join one row to one row. The lesson on CTEs shows how.

A quick check that always pays off: count the rows before and after the join. If you expected one row per order and there are more now, you know why.

:::quiz
questions:
  - q: "customers has 5 rows, orders has 6, and each order has a customer. One customer has no orders. How many rows does customers LEFT JOIN orders have?"
    options: ["5", "6", "7", "30"]
    answer: 3
    why: Six matches, plus one row filled with NULL for the customer without orders.
  - q: "You want all products with their sales in March, including those that didn't sell. Where does the condition on the date go?"
    options: ["In ON, together with the join condition", "In WHERE", "In HAVING", "It makes no difference"]
    answer: 1
    why: The date belongs to the right table. In WHERE it would throw out precisely the products that didn't sell.
  - q: "Your join suddenly returns more rows than there are orders. What's the most likely reason?"
    options: ["The database is counting deleted rows", "LEFT JOIN always returns more", "ORDER BY is missing", "The table you joined has several matches per order"]
    answer: 4
    why: Each match makes a row of its own. That's correct, but dangerous if you add things up afterwards.
:::

:::video
youtube_id: Yh4CrPHVBdE
title: 6 SQL Joins you MUST know! (Animated + Practice)
channel: Anton Putra
minutes: 10
why: "Watch how the rows move, and pay attention to those without a partner."
:::

:::think
prompt: |
  How would you list every pair of customers who live in the same city, without listing anyone with themselves, and without listing each pair twice?
answer: |
  You join the table with **itself**, using two short names:

  ```sql
  SELECT a.name, b.name, a.city
  FROM customers a
  JOIN customers b ON a.city = b.city AND a.id < b.id;
  ```

  `a.id < b.id` does both jobs. It excludes the pair with oneself, and it keeps only one of the two directions. The result is Asha and Divya. Chen doesn't appear, since NULL isn't equal to anything.
:::
