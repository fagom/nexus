---
title: Changing data
level: intermediate
minutes: 12
summary: Adding, changing, deleting. Three short commands, one of which can empty a table in a blink, and how to use them calmly.
outcomes:
  - Insert, update and delete safely, with a look beforehand
  - Use ON CONFLICT to insert or update in one step
  - Get changed rows back with RETURNING
key_points:
  - Without WHERE, UPDATE and DELETE hit every row.
  - Write the WHERE as a SELECT first, and wrap changes by hand in a transaction.
  - Calculate in the database, as in stock = stock - 1, and not in the program.
  - ON CONFLICT turns "check, then insert" into one safe step.
references:
  - {kind: docs, title: INSERT, url: "https://www.postgresql.org/docs/current/sql-insert.html", source: PostgreSQL docs, minutes: 16, why: "ON CONFLICT and RETURNING, with examples at the end."}
  - {kind: article, title: Implementing Stripe-like idempotency keys, url: "https://brandur.org/idempotency-keys", source: Brandur Leach, minutes: 28, why: "What ON CONFLICT makes possible in a real payment system."}
  - {kind: article, title: "Don't do this", url: "https://wiki.postgresql.org/wiki/Don%27t_Do_This", source: PostgreSQL wiki, minutes: 18, why: "Saves you several traps when creating tables."}
interview:
  - q: Two requests at once create the same user. How do you prevent a duplicate?
    level: intermediate
    a: With a unique constraint on the email, because only the database sees both. "SELECT first, then INSERT" doesn't help, since both can see that nothing's there yet. With INSERT … ON CONFLICT DO NOTHING one of them wins, and the other finds out through an empty RETURNING.
  - q: How do you delete ten million old rows from a live table?
    level: advanced
    a: In portions, for example 5,000 rows at a time, each in a transaction of its own, with short breaks. One huge DELETE holds locks for a long time, writes a lot of log at once and leaves replicas behind. If it happens regularly, I'd partition by month and drop whole partitions.
---
It's Friday, a quarter past five. Someone types `DELETE FROM orders`, wants to add the `WHERE` on the next line, and hits Enter with the semicolon already there. The reply comes at once: `DELETE 48210`.

Nearly everyone who works with databases has a story like that. This lesson makes sure that yours stays harmless.

## Inserting

```sql
INSERT INTO products (name, category, price)
VALUES ('Kettle', 'kitchen', 32.00),
       ('Eraser', 'paper', 0.90)
RETURNING id, name;
```

Name the columns. Then the command still works when someone adds a column. One command with a thousand rows is far faster than a thousand commands with one, since each one costs a trip to the server.

`RETURNING` gives back the finished rows, including the new `id`. It works with `UPDATE` and `DELETE` as well, and saves you a second query.

## Changing: look first

:::order
prompt: You're changing data in production by hand. In which order do you go about it?
items:
  - "Write the condition as SELECT count(*) … WHERE …"
  - "Does the number match what you expected?"
  - "BEGIN"
  - "UPDATE … with exactly the same WHERE"
  - "Compare the reported number of rows with the count"
  - "COMMIT, or ROLLBACK if it's different"
why: Up to COMMIT everything can be undone. The two numbers catch almost every mistake. Don't leave the transaction open while you fetch a coffee, though, because it's holding locks.
:::

```sql
BEGIN;
UPDATE products SET price = price * 1.05 WHERE category = 'kitchen';
-- UPDATE 2
COMMIT;
```

:::note
kind: tip
title: A seat belt for psql
text: |
  With `\set AUTOCOMMIT off` in your `~/.psqlrc`, every change waits for a `COMMIT`. Some people also give their prompt a red colour on the production server. And best of all: for looking around, use an account that can't write.
:::

## Let the database calculate

Two customers buy the last three teapots at the same moment. The program does it like this:

:::slides
title: Read, calculate, write back
nodes:
  a: server 0,0 Request A | sells 1
  b: server 0,3 Request B | sells 2
  db: db 5,1.5 stock
frames:
  - title: Both read
    text: "A and B read the stock. Both see 10."
    links: ["db ~> a: 10", "db ~> b: 10"]
  - title: A writes
    text: "A calculates 10 minus 1, and writes 9."
    links: ["a ~> db: set 9"]
  - title: B writes
    text: "B calculates 10 minus 2, and writes 8. A's sale has disappeared. Three were sold, and only two are missing from the stock."
    links: ["b ~> db: set 8"]
  - title: Better
    text: "Both send the **change** and not the result: qty = qty - 1 and qty = qty - 2. The database carries them out one after the other. The result is 7."
    links: ["a ~> db: minus 1", "b ~> db: minus 2"]
    hot: [db]
:::

```sql
UPDATE stock SET qty = qty - 2
WHERE product_id = 1 AND qty >= 2
RETURNING qty;
```

The `AND qty >= 2` is the check, and it takes place in the same breath as the change. If no row comes back, there wasn't enough. No gap in between that another request could slip into.

## Insert, or update if it's there

A delivery arrives. If the product is already in the stock table, add to it. If it isn't, create it. The database can do this in one step, called an **upsert**:

```sql
INSERT INTO stock (product_id, qty) VALUES (1, 5)
ON CONFLICT (product_id)
DO UPDATE SET qty = stock.qty + excluded.qty
RETURNING *;
```

There were 3, so now it says 8. `excluded` is the row that you wanted to insert. For this to work, `product_id` has to be unique, through a primary key or `UNIQUE`. The database recognises the conflict by that.

`ON CONFLICT DO NOTHING` is the quiet version: if it's there, leave it alone. Very useful when a message might arrive twice.

## Deleting, or not quite

:::compare
tabs:
  - label: DELETE
    text: |
      Removes rows, one by one, and can be undone until `COMMIT`. If another table still points to one, the database refuses:

      ```text
      ERROR: update or delete on table "customers" violates foreign key
             constraint "orders_customer_id_fkey" on table "orders"
      ```

      That isn't an obstacle. It has just prevented orders without a customer.
  - label: Mark as deleted
    text: |
      `UPDATE … SET deleted_at = now()`. The row stays, and can come back. The price: **every** query now needs `WHERE deleted_at IS NULL`, and one will forget it. A view helps. For personal data that has to go by law, it isn't enough.
  - label: TRUNCATE
    text: |
      Empties a whole table at once, very quickly, and blocks everybody else while it does. For test data, and hardly ever for anything else.
:::

:::quiz
questions:
  - q: "What does UPDATE products SET price = 0 do?"
    options: ["Nothing, because WHERE is missing", "It sets the price of every product to 0", "It asks whether you're sure", "It changes only the first row"]
    answer: 2
    why: No WHERE means all rows. SQL doesn't ask. Hence the habit of writing the condition as a SELECT first.
  - q: "Why is SELECT to check, followed by INSERT, not a safe way to avoid duplicates?"
    options: ["SELECT may read from a cache", "INSERT ignores constraints", "It's too slow", "Two requests can both look before either has inserted"]
    answer: 4
    why: Between looking and writing there's a gap. A unique constraint with ON CONFLICT closes it.
  - q: "After INSERT … ON CONFLICT DO NOTHING RETURNING id, you get no row back. What happened?"
    options: ["The row already existed", "The insert failed with an error", "The transaction was rolled back", "RETURNING doesn't work with ON CONFLICT"]
    answer: 1
    why: Nothing was inserted, so there's nothing to return. That's how your program can tell that it came second.
:::

:::think
prompt: |
  You've run an UPDATE without WHERE, and already typed COMMIT. What are your options?
answer: |
  First: stop anything that keeps writing, and tell someone **straight away**. Then, in this order: Can the old value be worked out? (`price * 1.05` can be divided again, "set to 0" can't.) Is there a history table, or an export? Otherwise a backup, restored **beside** the live database to just before the mistake, from which you copy back only the affected column. The lesson on backups shows how. What doesn't work: `ROLLBACK`. After `COMMIT` it's too late for that.
:::
