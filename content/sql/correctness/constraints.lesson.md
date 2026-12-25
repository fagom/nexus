---
title: Rules the database enforces
level: intermediate
minutes: 12
summary: Your program checks its inputs. So does the import script, the admin tool and the colleague with psql. Or rather, they don't. A constraint applies to everyone.
outcomes:
  - Use NOT NULL, UNIQUE, CHECK and foreign keys deliberately
  - Decide what should happen to dependent rows on deletion
  - Express rules such as "only one active subscription" in the database
key_points:
  - A rule in the program is an intention. A rule in the database is a fact.
  - Only the database can prevent duplicates when requests run at the same time.
  - A partial unique index allows rules like "at most one active one per customer".
  - Turn the database's error into a kind message. Don't try to predict it.
references:
  - {kind: docs, title: Constraints, url: "https://www.postgresql.org/docs/current/ddl-constraints.html", source: PostgreSQL docs, minutes: 16, why: "All the kinds, including EXCLUDE for overlapping bookings."}
  - {kind: article, title: "Don't do this", url: "https://wiki.postgresql.org/wiki/Don%27t_Do_This", source: PostgreSQL wiki, minutes: 18, why: "Which types do a constraint's job badly."}
  - {kind: video, title: "Learn Database Normalization - 1NF, 2NF, 3NF, 4NF, 5NF", url: "https://www.youtube.com/watch?v=GFQaEYEc8_8", source: Decomplexify, minutes: 29, why: "Good tables need fewer rules, since many mistakes can't even be expressed."}
interview:
  - q: Shouldn't business rules be in the application and not in the database?
    level: advanced
    a: Both, with different jobs. The application checks early, and gives good messages. The database guarantees what must never be untrue, whoever writes and however many write at once. Rules that change often or need outside information, such as discounts, belong in the application. "An order has a customer" and "quantity is positive" belong in the database.
  - q: How do you make sure a meeting room isn't booked twice for overlapping times?
    level: staff
    a: In Postgres with an exclusion constraint on room and time range, using a GiST index. It refuses overlaps even if two requests arrive at the same moment. Checking with SELECT first isn't enough, because both could see the room as free. Without exclusion constraints I'd lock the room's row, or run the transaction as serializable.
---
On a sign at the pool it says "No jumping from the side". On the side of the motorway there's a crash barrier. Both express a rule. Only one of them holds a lorry.

An `if` in the program is the sign. A **constraint** in the database is the crash barrier.

## Five kinds

```sql
CREATE TABLE subscriptions (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id  bigint NOT NULL REFERENCES customers(id),
  plan         text   NOT NULL CHECK (plan IN ('basic', 'plus')),
  price        numeric(10, 2) NOT NULL CHECK (price >= 0),
  starts_on    date   NOT NULL,
  ends_on      date,
  CHECK (ends_on IS NULL OR ends_on > starts_on)
);
```

:::cards
title: What each of them guarantees
items:
  - {front: "`NOT NULL`", back: "There's always a value. The cheapest and most useful rule. Start with it everywhere, and leave it out only if \"unknown\" really makes sense."}
  - {front: "`UNIQUE`", back: "No two rows with the same value. NULL counts as different from NULL here, so several NULLs are allowed."}
  - {front: "`PRIMARY KEY`", back: "UNIQUE and NOT NULL together: the row's identity."}
  - {front: "`REFERENCES`", back: "The row that's pointed to exists. When inserting, and when deleting later on."}
  - {front: "`CHECK`", back: "Any condition on this **one** row. Not on other rows or tables."}
:::

A trap with `CHECK`: it only rejects what's clearly **false**. If the result is NULL, it lets the row through. `CHECK (price >= 0)` without `NOT NULL` accepts a missing price.

## Why checking in the program isn't enough

:::slides
title: Two sign up at the same moment
nodes:
  a: server 0,0 Request A
  b: server 0,3.2 Request B
  db: db 5.5,1.6 users
frames:
  - title: Both ask
    text: "Is there already an account with this email? Both hear: no."
    links: ["a <-> db: exists?", "b <-> db: exists?"]
  - title: Both insert
    text: "Without a rule, both insert. Now there are two accounts with the same address, and the customer lands in one or the other, depending on luck."
    links: ["a ~> db: insert", "b ~> db: insert"]
  - title: With UNIQUE
    text: "The database makes the second one wait until the first is finished, and then refuses it. It's the only one that sees both."
    links: ["a ~> db: insert", "db ~> b: refused"]
    hot: [db]
:::

There's no trick in the program that closes this gap as reliably. So: leave out the check beforehand, simply insert, and catch the error.

## What happens on deletion?

A customer is to be deleted, but has orders. You decide on that when creating the table:

:::compare
tabs:
  - label: Refuse
    text: |
      `REFERENCES customers(id)`, the default. The deletion fails as long as orders exist. **The right start** for everything that has a value: invoices, payments, orders.
  - label: Delete along with it
    text: |
      `ON DELETE CASCADE`. The dependent rows disappear too. Good for things that mean nothing on their own: the items of a draft, the sessions of a user. Dangerous over several levels: one line, and half the database is gone.
  - label: Leave empty
    text: |
      `ON DELETE SET NULL`. The row stays, without the reference. For example, a comment whose author has closed their account.
:::

And remember the index on the referring column. Without it, each deletion searches the whole table.

## Rules with a condition

"Each customer can have many subscriptions over the years, but only **one active** one." `UNIQUE (customer_id)` would be too strict. A partial unique index says exactly that:

```sql
CREATE UNIQUE INDEX one_active_subscription
ON subscriptions (customer_id)
WHERE ends_on IS NULL;
```

Only rows without an end are in this index, and there each customer may appear once.

This pattern solves a surprising number of tasks: one default address per customer, one open basket, one loan per library copy.

:::sort
prompt: Where does the rule belong?
buckets: [Database, Application]
items:
  - {text: "A quantity is greater than 0", into: Database, why: "Always true, and concerns only this row."}
  - {text: "From three items there's a 5 percent discount in June", into: Application, why: "Will be different in July."}
  - {text: "Each email address only once", into: Database, why: "Requests at the same time can only be caught there."}
  - {text: "The password contains no name from the profile", into: Application, why: "The database should never see the plain password."}
  - {text: "An invoice belongs to an existing customer", into: Database, why: "A foreign key. No exceptions, not even for scripts."}
:::

## Adding a rule to a full table

On an existing table, the database has to check all the rows, and holds a lock while it does. For large tables there are two steps:

```sql
ALTER TABLE orders ADD CONSTRAINT total_positive
  CHECK (total >= 0) NOT VALID;               -- applies to new rows at once

ALTER TABLE orders VALIDATE CONSTRAINT total_positive;   -- checks the old ones, without blocking writes
```

If the second step fails, you've found old mistakes. That isn't bad news. They were there all along.

:::note
kind: tip
title: Give your constraints names
text: |
  `one_active_subscription` in an error message says what's wrong. Your program can recognise the name, and turn it into: "You already have an active subscription." With `subscriptions_customer_id_idx3` neither works.
:::

:::quiz
questions:
  - q: "CHECK (age >= 18), and somebody inserts a row in which age is NULL. What happens?"
    options: ["It's refused", "It's accepted", "age is set to 18", "The table is locked"]
    answer: 2
    why: NULL >= 18 gives unknown, and CHECK only refuses a clear false. Add NOT NULL.
  - q: "A user has many addresses, but only one default address. How do you guarantee that?"
    options: ["UNIQUE (user_id, is_default)", "A SELECT before each INSERT", "CHECK (count(*) = 1)", "A unique index on user_id WHERE is_default"]
    answer: 4
    why: The first one would also allow only one address that isn't the default. The partial index concerns the default ones only.
  - q: "Which table suits ON DELETE CASCADE best?"
    options: ["Login sessions, when a user is deleted", "Invoices, when a customer is deleted", "Payments, when an order is deleted", "Audit entries, when an employee is deleted"]
    answer: 1
    why: A session without its user is worthless. The others have to be kept, some of them by law.
:::

:::think
prompt: |
  In your database there are 214 orders whose customer no longer exists. How could that happen, and in which order do you repair it?
answer: |
  There was never a foreign key, and someone deleted customers directly. Order: **first** stop the leak, by adding the foreign key as `NOT VALID`. It applies to everything new at once. **Then** look at the 214 rows. Can the customers be restored from a backup? If not, create one "unknown customer" and assign them to it, instead of deleting orders that involved money. **Finally** `VALIDATE CONSTRAINT`. If you tidy up first and add the key later, new orphans will have appeared in between.
:::
