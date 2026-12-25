---
title: SQL from your code
level: intermediate
minutes: 13
summary: Three things go wrong between program and database again and again. Values glued into the text, one query per row, and a transaction nobody closes.
outcomes:
  - Pass values as parameters and explain why that stops injection
  - Recognise an N+1 pattern and fix it
  - Decide between an ORM, a query builder and plain SQL
key_points:
  - Never build SQL by joining strings with user input. Parameters send text and values separately.
  - N+1 means one query for the list and one more for every row in it.
  - An ORM saves typing. It doesn't save you from knowing which SQL it sends.
  - The time spent on the journey counts. Fewer trips beat faster queries.
references:
  - {kind: docs, title: SQL injection prevention cheat sheet, url: "https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html", source: OWASP, minutes: 11, why: "What helps, what doesn't, and what to do with table names."}
  - {kind: video, title: Running an SQL Injection Attack, url: "https://www.youtube.com/watch?v=ciNHn38EyRc", source: Computerphile, minutes: 17, why: "Seen from the other side, on a practice system. Afterwards you'll never join strings again."}
  - {kind: docs, title: Passing parameters to SQL queries, url: "https://www.psycopg.org/psycopg3/docs/basic/params.html", source: psycopg, minutes: 8, why: "How to do it right in Python, including the typical mistakes."}
  - {kind: docs, title: Relationship loading techniques, url: "https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html", source: SQLAlchemy, why: "How one ORM lets you choose between N+1, a join and a second query."}
interview:
  - q: How do parameters prevent SQL injection?
    level: intermediate
    a: The query's text and the values travel separately. The database parses the text first, and the values only fill the gaps afterwards. So a value can never become a command, whatever's in it. Escaping by hand tries to achieve the same with text replacement and always misses a case.
  - q: A page with 50 orders takes 1.5 seconds, but every query takes 1 ms. What's going on?
    level: intermediate
    a: "Probably N+1: one query for the orders, then a few for each order, such as customer, items and products. Several hundred trips of a few milliseconds each. I'd count the queries per request in the log, and fetch the related data together with a join or WHERE id = ANY(…)."
---
Your query is perfect. In the database console it takes one millisecond. In the application the page takes two seconds.

The gap between the two is this lesson's subject.

## Values don't belong in the text

```python
# Never like this
db.execute(f"SELECT * FROM users WHERE email = '{email}'")

# Always like this
db.execute("SELECT * FROM users WHERE email = %s", (email,))
```

Both look the same with an ordinary address. But what if someone types in `' OR '1'='1`?

:::slides
title: The same text, two roads
nodes:
  u: user 0,1.6 Input
  p: server 3.6,1.6 Program
  d: db 9.4,1.6 Database
frames:
  - title: Glued together
    text: "The program makes one text out of it: WHERE email = '' OR '1'='1'. The database can't tell which part came from you. The condition is always true, and out come all the users."
    links: ["u -> p: any text", "p ~> d: one text"]
    hot: [d]
  - title: Separate
    text: "The program sends the text with a gap, and the value beside it. The database reads the text first and fixes what's to be done. Then comes the value, and it's only a value."
    links: ["u -> p: any text", "p ~> d: text + value"]
:::

That's no antique. Injection has been on the lists of the most common security holes for over twenty years, because `f"…"` is so convenient.

:::note
kind: warning
title: What parameters can't do
text: |
  Only **values** can be parameters, and not table or column names. `ORDER BY %s` doesn't sort as you'd expect. If the user may choose the column to sort by, compare it with a fixed list in your code: `{"name": "name", "date": "ordered_at"}[choice]`.
:::

## A query per row

```python
orders = db.execute("SELECT * FROM orders LIMIT 50").fetchall()
for o in orders:
    o.customer = db.execute(
        "SELECT * FROM customers WHERE id = %s", (o.customer_id,)).fetchone()
```

One query for the list, and 50 more for the customers. **N+1.** On your laptop you don't notice, because the database is on the same machine. In production there's a network in between:

:::bars
title: "50 orders with their customers, 1 ms query, 2 ms journey"
unit: " ms"
caption: "Calculated: 51 trips at 3 ms, against one or two trips. The database works about as much in each case. What you save is the travelling."
items:
  - {label: "N+1, 51 trips", value: 153}
  - {label: "Two queries", value: 6}
  - {label: "One join", value: 4}
:::

Two cures:

:::compare
tabs:
  - label: Join
    text: |
      ```sql
      SELECT o.id, o.ordered_at, c.name
      FROM orders o JOIN customers c ON c.id = o.customer_id
      ORDER BY o.id DESC LIMIT 50;
      ```

      Best if there's **one** thing for each row. An order has one customer.
  - label: Collect and fetch
    text: |
      ```sql
      SELECT * FROM order_items WHERE order_id = ANY(%s);
      ```

      With a list of all 50 ids. Best if there are **many** for each row, since a join would repeat the order's data for each item. Then you sort them into groups in your program.
  - label: In the ORM
    text: |
      `joinedload` and `selectinload` in SQLAlchemy, `select_related` and `prefetch_related` in Django, `include` in Prisma. The first of each pair is a join and the second is the collecting. Without such a hint, many ORMs load on access, and a harmless `order.customer.name` in the template sends a query.
:::

How do you find it? Log the **number of queries per request**. If it grows with the length of the list, you've got it. A test that says "this page needs at most five queries" keeps it away for good.

## With or without an ORM?

:::cards
title: Three levels of help
items:
  - {front: "ORM", back: "Tables become classes. Excellent for loading, changing and saving single things. For reports it gets awkward, and it hides which SQL is sent."}
  - {front: "Query builder", back: "You assemble SQL from building blocks. Good for searches with many optional filters, where strings would get messy."}
  - {front: "Plain SQL", back: "Full power and no surprises. Tools such as sqlc or typed clients check it against the database beforehand. You write more, though."}
:::

They aren't in competition. Many good applications use an ORM for everyday things, and plain SQL for the ten difficult queries. The only wrong answer is: "We've got an ORM, so I don't need to know SQL."

## The transaction and the program

```python
with db.transaction():
    order_id = create_order(db, basket)
    reduce_stock(db, basket)
send_confirmation(order_id)          # outside
```

The `with` block makes sure that `COMMIT` or `ROLLBACK` always happens, even with an error in the middle. The email comes afterwards. If the program crashes exactly between the two, though, there's no email. If that mustn't happen, write "send email" into a table **within** the transaction, and have a worker pick it up. This is called an **outbox**.

:::sort
prompt: Inside the transaction, or outside?
buckets: [Inside, Outside]
items:
  - {text: "Create the order and its items", into: Inside, why: "One without the other makes no sense."}
  - {text: "Ask a delivery service for a price", into: Outside, why: "Takes as long as it likes, while your locks wait."}
  - {text: "Write \"email to be sent\" into the outbox table", into: Inside, why: "Then there's an order exactly when there's also a job."}
  - {text: "Resize a product picture", into: Outside, why: "Computing time with nothing to do with the database."}
:::

:::quiz
questions:
  - q: "A user should be able to sort by a column of their choice. How do you do it safely?"
    options: ["ORDER BY %s with the name as a parameter", "Escape the quotes in the name", "Look the choice up in a fixed list of allowed columns", "Remove all the spaces from the name"]
    answer: 3
    why: Names can't be parameters. A fixed list makes sure that only your own text gets into the query.
  - q: "The list shows 20 products, and the log 21 queries. If you raise it to 100, there are 101. What is it?"
    options: ["N+1", "A deadlock", "A cold cache", "Normal behaviour for a join"]
    answer: 1
    why: The number grows with the list. Fetch the related data in one go.
:::

:::video
youtube_id: ciNHn38EyRc
title: Running an SQL Injection Attack - Computerphile
channel: Computerphile
minutes: 17
why: "On a practice system built for it. It shows how little is needed. Only ever try this on systems that belong to you."
:::

:::think
prompt: |
  You're importing 100,000 rows from a file, with one `INSERT` per row. It takes five minutes. Name three ways to make it faster.
answer: |
  1. **One transaction round the lot**, or for every few thousand. Otherwise each row waits for its own confirmed write to disk.
  2. **Several rows per statement**: `INSERT … VALUES (…), (…), …` with a few hundred at once. That saves trips.
  3. **COPY**, which is made for exactly this, and which most drivers support. Usually the fastest by far.

  And at the end run `ANALYZE`, so that the planner knows about the new data. If the file might contain rows that already exist, load it into an empty intermediate table first, and take it over from there with `ON CONFLICT`.
:::
