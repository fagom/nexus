---
title: Tables, and the question you ask them
level: beginner
minutes: 12
summary: A database is a set of tables. SQL lets you describe the rows you want, and leaves the searching to the database.
outcomes:
  - Read a table as rows, columns and types
  - Write a query with SELECT, FROM, WHERE, ORDER BY and LIMIT
  - Explain in which order a query is worked through
key_points:
  - A row is one thing, and a column is one fact about it.
  - You describe the result. The database decides how to find it.
  - The clauses run in a different order from the one you write them in. FROM comes first, SELECT nearly last.
  - Without ORDER BY there's no promised order, even if it has always looked right.
references:
  - {kind: docs, title: The SQL language, url: "https://www.postgresql.org/docs/current/tutorial-sql.html", source: PostgreSQL docs, why: "The official tutorial. Short, precise, and written for beginners."}
  - {kind: article, title: SQL queries don't start with SELECT, url: "https://jvns.ca/blog/2019/10/03/sql-queries-don-t-start-with-select/", source: Julia Evans, minutes: 5, why: "The order of execution on one page."}
  - {kind: course, title: SQLBolt, url: "https://sqlbolt.com/", source: SQLBolt, why: "Small exercises that run in the browser. Good right after this lesson."}
interview:
  - q: Why can't you use a column alias from SELECT in the WHERE clause?
    level: beginner
    a: Because WHERE is worked through before SELECT, so the alias doesn't exist yet. ORDER BY comes after SELECT and can use it. To filter on a calculated value, repeat the expression, or calculate it in a subquery or CTE and filter outside.
  - q: A query without ORDER BY has returned rows in the right order for a year. Is that fine?
    level: beginner
    a: No. The order is an accident of how the rows are stored and read. An update, a new index or a parallel scan can change it at any time. If the order matters, it has to be in the query, with a unique last column so that ties are settled too.
---
You walk into a library and tell the librarian: "All books about tea, newest first, only the first ten, please." You don't say: go up the stairs, turn left at the third shelf. You describe **what** you want. How it's found isn't your concern.

SQL works like that. That's what makes it so different from most programming languages, and why it's lasted for fifty years.

## Tables

A small online shop runs through this whole course. It has four tables. This is one of them:

:::slides
title: A table, bit by bit
frames:
  - title: Rows
    text: "Every **row** is one thing. Here, one customer. The shop has five."
    viz:
      - type: table
        cols: [id, name, city, joined]
        cells: [[1, Asha, Pune, 2026-01-10], [2, Ben, Leeds, 2026-01-22], [3, Chen, "NULL", 2026-02-03], [4, Divya, Pune, 2026-02-14], [5, Emil, Oslo, 2026-03-01]]
        tones: {"1,0": active, "1,1": active, "1,2": active, "1,3": active}
  - title: Columns
    text: "Every **column** is one fact, always of the same type. In `joined` there's a date in every row, and never the word \"spring\"."
    viz:
      - type: table
        cols: [id, name, city, joined]
        cells: [[1, Asha, Pune, 2026-01-10], [2, Ben, Leeds, 2026-01-22], [3, Chen, "NULL", 2026-02-03], [4, Divya, Pune, 2026-02-14], [5, Emil, Oslo, 2026-03-01]]
        tones: {"0,3": active, "1,3": active, "2,3": active, "3,3": active, "4,3": active}
  - title: The key
    text: "`id` is the **primary key**: it exists only once and never changes. Names may repeat. Two customers can both be called Ben."
    viz:
      - type: table
        cols: [id, name, city, joined]
        cells: [[1, Asha, Pune, 2026-01-10], [2, Ben, Leeds, 2026-01-22], [3, Chen, "NULL", 2026-02-03], [4, Divya, Pune, 2026-02-14], [5, Emil, Oslo, 2026-03-01]]
        tones: {"0,0": found, "1,0": found, "2,0": found, "3,0": found, "4,0": found}
  - title: Nothing there
    text: "Chen hasn't given a city. The field says **NULL**: unknown. That's neither an empty text nor zero, and it has a lesson of its own next."
    viz:
      - type: table
        cols: [id, name, city, joined]
        cells: [[1, Asha, Pune, 2026-01-10], [2, Ben, Leeds, 2026-01-22], [3, Chen, "NULL", 2026-02-03], [4, Divya, Pune, 2026-02-14], [5, Emil, Oslo, 2026-03-01]]
        tones: {"2,2": amber}
:::

The examples use **PostgreSQL**. Most of it works in MySQL, SQLite or SQL Server as well. Where Postgres does its own thing, the text says so.

## Your first question

"Who lives in Pune? By name, please."

```sql
SELECT name, city
FROM customers
WHERE city = 'Pune'
ORDER BY name;
```

```text
 name  | city
-------+------
 Asha  | Pune
 Divya | Pune
```

Read it aloud, and it's nearly a sentence. Two details that everyone trips over once:

- Text goes in **single** quotes. Double quotes mean a name, such as a column. `city = "Pune"` looks for a column called Pune.
- One equals sign compares. There's no `==`.

To narrow it down further, combine conditions:

```sql
WHERE joined >= '2026-02-01' AND (city = 'Pune' OR city = 'Oslo')
```

The brackets matter. `AND` binds more tightly than `OR`, as multiplication does before addition. Without them you'd get everybody from Oslo, whenever they joined.

## The order in which it really happens

You write SELECT first. The database gets to it nearly last.

:::order
prompt: In which order does the database think a query through?
items:
  - "FROM: which table is it about?"
  - "WHERE: which rows stay?"
  - "SELECT: which columns and calculations?"
  - "ORDER BY: in which order?"
  - "LIMIT: how many of them?"
why: That's the logical order. In between come GROUP BY and HAVING, which you'll meet later in this module. The database may take short cuts, as long as the result is the same.
:::

This explains an error that puzzles beginners:

```sql
SELECT name, price * 1.2 AS gross
FROM products
WHERE gross > 20;          -- ERROR: column "gross" does not exist
```

`WHERE` is evaluated before `SELECT`. At that point `gross` hasn't been thought up. You write `WHERE price * 1.2 > 20`. In `ORDER BY`, on the other hand, `gross` works, because it comes afterwards.

:::note
kind: tip
title: Leave the star at home
text: |
  `SELECT *` fetches all the columns. That's handy when you're looking around. In a program, name the columns you need. Otherwise you carry unnecessary data across the network, and somebody's new column can break your code.
:::

## No order without asking

A table is a set, not a list. If you leave out `ORDER BY`, the database returns the rows in whichever way was easiest. Today that's probably the order in which they were entered. After a few changes it isn't any more.

For "the newest three" you need both:

```sql
SELECT id, name, joined
FROM customers
ORDER BY joined DESC, id
LIMIT 3;
```

The second column, `id`, settles ties. If two people joined on the same day, the result is still the same every time. This is easy to forget, until one customer appears on page one **and** page two of a list.

:::quiz
questions:
  - q: "What does this return: SELECT name FROM products LIMIT 1?"
    options: ["The oldest product", "The product with the smallest id", "Some product. Which one isn't fixed", "An error, because ORDER BY is missing"]
    answer: 3
    why: LIMIT without ORDER BY takes whichever row comes first. It may be the same one for a long time, but nobody promises it.
  - q: "Which condition finds customers from Pune or Oslo who joined in or after February?"
    options: ["joined >= '2026-02-01' AND (city = 'Pune' OR city = 'Oslo')", "joined >= '2026-02-01' AND city = 'Pune' OR city = 'Oslo'", "joined >= '2026-02-01' AND city = 'Pune' AND city = 'Oslo'", "joined >= 2026-02-01 AND city = \"Pune\""]
    answer: 1
    why: AND binds more tightly than OR, so the brackets are needed. No row can be Pune and Oslo at the same time, and dates and text need single quotes.
:::

:::read
title: SQL queries don't start with SELECT
url: https://jvns.ca/blog/2019/10/03/sql-queries-don-t-start-with-select/
source: Julia Evans
minutes: 5
why: "One picture that explains half of all beginners' error messages. It includes the steps you haven't met yet."
:::

:::think
prompt: |
  You need "the three cheapest products that cost more than 5". Write the query in your head. Which clause does what?
answer: |
  ```sql
  SELECT name, price
  FROM products
  WHERE price > 5
  ORDER BY price, id
  LIMIT 3;
  ```

  `WHERE` throws out the cheap ones **before** sorting. If you sorted and cut first, you'd get notebooks and pens, and lose them again afterwards. The result here is Mug, Teapot and Lamp.
:::
