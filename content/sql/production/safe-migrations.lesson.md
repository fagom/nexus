---
title: Changing tables while the shop is open
level: advanced
minutes: 13
summary: A migration in production is never one step. Expand first, move over, then tidy up, so that the old and new versions of the program can run side by side at any moment.
outcomes:
  - Rename a column without downtime, in steps
  - Tell which changes take milliseconds and which rewrite the table
  - Fill in existing rows without blocking anyone
key_points:
  - During a deployment, old and new code run at the same time. The database has to suit both.
  - Expand, migrate, contract. Never add and remove in the same step.
  - Set lock_timeout, and create indexes CONCURRENTLY.
  - Fill in old rows in small portions, each in a transaction of its own.
references:
  - {kind: article, title: "Zero-downtime Postgres migrations, the hard parts", url: "https://gocardless.com/blog/zero-downtime-postgres-migrations-the-hard-parts", source: GoCardless, minutes: 16, why: "How a harmless foreign key brought down a payment service."}
  - {kind: article, title: Online migrations at scale, url: "https://stripe.com/blog/online-migrations", source: Stripe, minutes: 14, why: "Moving hundreds of millions of rows in four phases."}
  - {kind: code, title: strong_migrations, url: "https://github.com/ankane/strong_migrations", source: Andrew Kane, why: "Made for Rails, but its README is the best list of dangerous changes, whatever your language."}
  - {kind: article, title: Parallel change, url: "https://martinfowler.com/bliki/ParallelChange.html", source: Martin Fowler, minutes: 5, why: "The pattern behind it, in general terms."}
interview:
  - q: You want to rename a column on a busy table. How?
    level: advanced
    a: Not with RENAME, since the old code would break at that second. Add the new column, write to both, fill in the old rows in portions, switch reading over, stop writing to the old one, and drop it in a later release. Each step can be deployed and reversed by itself. If it's only about the name, I also ask whether it's worth it, or whether a different name in the code will do.
  - q: Which ALTER TABLE statements are dangerous on a large table?
    level: advanced
    a: Everything that rewrites the table or checks every row under a strong lock. That includes most type changes, a new column with a default that's different for each row such as random(), SET NOT NULL without preparation, and CREATE INDEX without CONCURRENTLY, which blocks writes. Adding a column with a constant default is quick. Even quick ones need lock_timeout.
---
You're changing the wheels on a train. While it's moving. With passengers in it.

That sounds impossible, and with one trick it isn't: you first fit additional wheels. When they're carrying the weight, you take the old ones off.

## Two versions at once

Why not simply stop everything, change it, and start again? Because a deployment takes time. For minutes, sometimes for hours, **old and new servers are running side by side**. And if the new version has a fault, you want to go back.

So the rule is: every state of the database has to work with the code before it **and** after it.

:::slides
title: "Rename name to full_name"
nodes:
  o: server 0,0 Old code
  n: server 0,3.2 New code
  a: doc 5.5,0 name
  b: doc 5.5,3.2 full_name
frames:
  - title: What everyone does first
    text: "ALTER TABLE … RENAME. It takes a millisecond. From that millisecond on, every server with the old code gets the error: column name does not exist."
    links: ["o ..> a: error", "n -> b"]
    hot: [o]
  - title: Expand
    text: "Add full_name, and allow it to be empty. The old code knows nothing about it, and goes on running."
    links: ["o -> a"]
  - title: Write to both
    text: "The new code writes to both columns, and still reads the old one. Then fill in the existing rows."
    links: ["o -> a", "n -> a", "n -> b"]
  - title: Switch reading
    text: "When full_name is filled everywhere, the code reads from there. It still writes both, so that you can go back."
    links: ["n ..> a: writes", "n <-> b: reads, writes"]
  - title: Contract
    text: "When nobody uses name any more, drop it. Days later, in a release of its own."
    links: ["n <-> b"]
:::

Four releases for one new name. That's honest arithmetic, and it's why you should also ask whether the new name is worth it.

## What's quick, and what isn't

Measured on a table with a million rows:

:::bars
title: "ALTER TABLE on one million rows"
unit: " ms"
caption: "random() has to be calculated for each row, so Postgres rewrites the whole table, and nobody can use it for as long as that takes. A constant default is only noted down. That's been so since Postgres 11."
items:
  - {label: Add column, value: 0.5, note: empty}
  - {label: Add column with DEFAULT 0, value: 1, note: constant}
  - {label: Add column with DEFAULT random(), value: 2442, note: "rewrites the table"}
:::

:::sort
prompt: On a table with 200 million rows, at midday. Quick or dangerous?
buckets: [Quick, Dangerous]
items:
  - {text: "Add a column without a default", into: Quick, why: "Only a note in the catalogue. Even so, set lock_timeout."}
  - {text: "CREATE INDEX", into: Dangerous, why: "Blocks all writes until it's finished. CONCURRENTLY does it without."}
  - {text: "Change int to bigint", into: Dangerous, why: "Rewrites the whole table. Better a new column, as in the example above."}
  - {text: "DROP COLUMN", into: Quick, why: "The column is only marked as gone. Dangerous only for code that still reads it."}
  - {text: "ALTER COLUMN … SET NOT NULL", into: Dangerous, why: "Reads every row under a strong lock. First add a CHECK … NOT VALID and validate it, and then it's quick."}
:::

## Building an index during operation

```sql
CREATE INDEX CONCURRENTLY orders_customer_idx ON orders (customer_id);
```

Takes longer, but blocks nobody. Two things to know: it can't run **inside** a transaction, and many migration tools open one automatically, which you then have to switch off for this step. And if it's interrupted, an **invalid** index is left behind, which costs time with every write and helps nobody. Delete it and start again.

## Filling in old rows

```sql
UPDATE users SET full_name = name WHERE full_name IS NULL;   -- please don't
```

With 200 million rows that's one transaction lasting hours. It holds locks on every row it has touched, the replicas fall behind, and at the end there are 200 million old row versions lying around. In portions instead:

```sql
UPDATE users SET full_name = name
WHERE id > :from AND id <= :from + 5000 AND full_name IS NULL;
-- commit, short break, next 5000
```

The `IS NULL` makes the whole thing repeatable: if it breaks off, you simply start again.

:::note
kind: tip
title: A migration's seat belt
text: |
  ```sql
  SET lock_timeout = '2s';
  SET statement_timeout = '30s';
  ```

  If it can't get its lock, it gives up instead of holding everybody up. Have it tried again automatically a few times. A migration that fails harmlessly is a success.
:::

## Before you press the button

:::order
prompt: Put it in a safe order.
items:
  - "Run the migration on a copy with a realistic amount of data, and stop the time"
  - "Check that the code that's running now works with the new state"
  - "Deploy the migration by itself, without new code"
  - "Then deploy the code that uses it"
  - "Watch errors and waiting times"
  - "Remove what's old in a later release"
why: If the migration and the code are in the same release, you can't tell what caused a fault, and can't take back only one of them.
:::

Going back deserves an honest thought as well. "Down" migrations sound reassuring, but a dropped column doesn't come back with its contents. That's why you leave time before the last step.

:::quiz
questions:
  - q: "Why does RENAME COLUMN lead to errors, although it only takes a millisecond?"
    options: ["The table is rewritten in the background", "Running servers with the old code still ask for the old name", "The indexes become invalid", "The planner needs new statistics"]
    answer: 2
    why: The problem isn't the database but the time during which two versions of the code are running.
  - q: "How do you add an index to a table that's constantly written to?"
    options: ["CREATE INDEX in a transaction", "CREATE INDEX, at night", "Create a new table and swap", "CREATE INDEX CONCURRENTLY"]
    answer: 4
    why: It leaves writes alone. At night the ordinary one would only block fewer people.
  - q: "What's a good reason to fill in old rows in portions?"
    options: ["Short transactions hold few locks, and can be stopped at any time", "UPDATE is limited to 5,000 rows", "It's always faster in total", "Otherwise the new column stays empty"]
    answer: 1
    why: In total it may even take longer. But nobody notices, and that's the point.
:::

:::read
title: Zero-downtime Postgres migrations, the hard parts
url: https://gocardless.com/blog/zero-downtime-postgres-migrations-the-hard-parts
source: GoCardless
minutes: 16
why: "A real outage, caused by a foreign key that should've taken no time at all. Read how the queue behind the lock came about."
:::

:::think
prompt: |
  The column `users.phone` is to become a table of its own, since a user may now have several numbers. Sketch the steps.
answer: |
  1. Create the table `user_phones`. Nobody uses it.
  2. The code writes to **both** on every change.
  3. Copy existing numbers over in portions, with `ON CONFLICT DO NOTHING`, since some may already be there.
  4. **Compare**: are there users for whom the two places differ? Only go on when the count is zero.
  5. Reading moves to the new table, perhaps for one percent of users first.
  6. Stop writing to the old column, and drop it later.

  The comparison in step 4 is what's most often left out, and it's what lets you sleep. Stripe's article shows the same plan with hundreds of millions of rows.
:::
