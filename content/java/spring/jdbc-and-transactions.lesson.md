---
title: Five thousand rupees on the way
level: advanced
minutes: 11
summary: "₹5,000 are debited from Asha. Before they reach Ravi, the power goes. Either both or neither: that's a transaction. How Spring does it, when it quietly doesn't, and why it should be short."
outcomes:
  - Use JdbcClient and placeholders
  - Set the boundaries of a transaction
  - Know the traps of @Transactional
  - Prevent lost updates
key_points:
  - All or nothing. Also if the server falls over.
  - Placeholders always. Never put SQL together from input.
  - "@Transactional only works through the wrapping, so not on self-calls."
  - Checked exceptions don't roll back by default.
  - No foreign calls within a transaction.
  - Calculate in the UPDATE, not in Java.
references:
  - {kind: docs, title: "Declarative Transaction Management", url: "https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative.html", source: Spring, minutes: 25, why: "How the wrapping works, and which exceptions roll back."}
  - {kind: docs, title: "JDBC Core Classes", url: "https://docs.spring.io/spring-framework/reference/data-access/jdbc/core.html", source: Spring, minutes: 15, why: "JdbcClient and its relatives with examples."}
  - {kind: docs, title: "Transaction Isolation", url: "https://www.postgresql.org/docs/current/transaction-iso.html", source: PostgreSQL, minutes: 20, why: "What two simultaneous transactions see of each other, with examples."}
interview:
  - q: Why does @Transactional sometimes do nothing?
    level: intermediate
    a: "Because it works through a proxy. If I call the method from the same class, the call goes past the proxy. The same goes for private methods and for objects I created with new. And another case: it does start, but doesn't roll back, because a checked exception was thrown, or because I caught the exception myself inside."
  - q: How do you prevent a lost update?
    level: intermediate
    a: "If possible, calculate in the UPDATE itself, set stock = stock - 1 where stock > 0, and look at the number of rows changed. If a person edits something in between, optimistic locking: a version column in the WHERE, zero rows means that somebody was faster, then 409. With a lot of contention, SELECT FOR UPDATE, in a short transaction."
---
Asha sends Ravi ₹5,000. Two steps: minus for Asha, plus for Ravi. In between the server crashes.

Without protection, the money's gone. Not at Asha's, not at Ravi's.

A **transaction** puts a bracket around both: **all or nothing**. If the power goes in between, the database pretends after the restart that nothing ever happened.

## All or nothing

:::slides
title: Two endings
nodes:
  s: service 0,1.4 transfer()
  a: db 5.4,0 Asha
  r: db 5.4,2.8 Ravi
  l: doc 10.4,1.4 Commit
frames:
  - title: "BEGIN, debit"
    text: "Asha: 10,000 → 5,000. Nobody else sees that yet."
    links: ["s ~> a: -5000"]
    hot: [a]
  - title: "Credit, COMMIT"
    text: "Both become visible in one instant, and are safe on disk."
    links: ["s -> a", "s ~> r: +5000", "a ~> l", "r ~> l"]
    hot: [l]
  - title: "Or: an error"
    text: "ROLLBACK. Asha has 10,000 again. As though nothing had happened."
    links: ["s ..> a: back", "s ..> r"]
    hot: [s]
:::

```text
@Service
class Transfers {
    private final JdbcClient db;
    Transfers(JdbcClient db) { this.db = db; }

    @Transactional
    void transfer(long from, long to, long amount) {
        int n = db.sql("UPDATE account SET balance = balance - :a WHERE id = :id AND balance >= :a")
                  .param("a", amount).param("id", from).update();
        if (n == 0) throw new NotEnoughMoney(from);                // RuntimeException → rollback
        db.sql("UPDATE account SET balance = balance + :a WHERE id = :id")
          .param("a", amount).param("id", to).update();
    }
}
```

`:a` and `:id` are **placeholders**. The value goes separately to the database, and can never become a command. With `"… id = " + id`, somebody sends `7 OR 1=1`.

## When it does nothing

:::sort
prompt: "Is everything rolled back here?"
buckets: ["Yes", "No"]
items:
  - {text: "A `RuntimeException` flies out of the method", into: "Yes", why: "The normal case."}
  - {text: "An `IOException` (checked) flies out", into: "No", why: "By default it **commits**! `rollbackFor = Exception.class`, or use unchecked ones."}
  - {text: "`catch (Exception e) { log.error(…) }` inside", into: "No", why: "The wrapping sees nothing of the error, and commits half of it."}
  - {text: "Called via `this.transfer(…)`", into: "No", why: "Past the wrapping. There's no transaction at all, each statement stands alone."}
  - {text: "The JVM crashes in the middle", into: "Yes", why: "Without a COMMIT, the database throws it away."}
:::

:::quiz
questions:
  - q: "In a `@Transactional` method, first the order's saved, then an email's sent, then an error happens. What's the result?"
    options: ["Nothing happened", "Both gone", "Both there", "The order's gone, the email's sent: \"Thank you for your order\""]
    answer: 4
    why: "A transaction only applies to the database. Emails, files and foreign services don't come back. How to do it properly: the lesson on the outbox."
  - q: "Why not call a foreign service (2 s) within a transaction?"
    options: ["Forbidden", "Meanwhile it holds a connection and locks. With 20 connections, 10 requests per second are enough to block everything", "It'd be rolled back", "No reason"]
    answer: 2
    why: "20 connections / 2 s = 10 per second. First fetch, then open the transaction, write, close."
:::

## Two at the same time

Asha and Ravi both edit product 7. Stock: 10. Both read 10, both sell one, both write 9. One too many sold. That's the **lost update**.

:::compare
title: Three remedies
tabs:
  - label: Calculate in the database
    text: |
      `UPDATE product SET stock = stock - 1 WHERE id = 7 AND stock > 0`

      The database puts the two one behind the other. "0 rows changed" means: sold out. **Always the first choice.**
  - label: Version number (optimistic)
    text: |
      `UPDATE product SET name = ?, version = 6 WHERE id = 7 AND version = 5`

      0 rows: somebody was faster. "Please reload." For forms that somebody has open for minutes.
  - label: Hold on to it (pessimistic)
    text: |
      `SELECT … FOR UPDATE`

      All others wait until you're finished. For short, complicated calculations. Always lock several rows in the same order, otherwise: deadlock.
:::

:::note
kind: insight
title: What do the others see?
text: "By default in PostgreSQL, *read committed*: each statement sees what's finished at that moment. So two queries in the same transaction can give different answers. *Repeatable read* shows the same state throughout, *serializable* behaves as if all ran one after the other, but sometimes breaks one off, and you have to repeat it."
:::

:::order
prompt: "Build a write operation"
items:
  - "Fetch everything that comes from outside"
  - "Check and calculate"
  - "Open the transaction"
  - "Write, with conditions in the WHERE"
  - "Look at the number of rows changed"
  - "Commit"
  - "Only then emails and the like (via an outbox)"
why: "The transaction lasts milliseconds, not seconds. That's the main rule for a healthy database."
:::

:::cards
title: Tools for SQL in Java
items:
  - {front: "`JdbcClient`", back: "Your SQL, results into records. Clear, no surprises."}
  - {front: "Spring Data JDBC", back: "Simple tables, without the magic of JPA."}
  - {front: "jOOQ", back: "SQL as Java code, checked against your real schema when compiling."}
  - {front: "JPA / Hibernate", back: "Objects instead of rows. Next lesson."}
  - {front: "Flyway, Liquibase", back: "Changes to the schema as numbered files in Git."}
:::

:::video
youtube_id: lJjeSQDEwYY
title: "Spring Transactions | @Transactional annotation in Spring Boot | Propagation | Isolation | Rollback"
channel: CodeSnippet by Chetan
minutes: 24
why: "Shows live when it rolls back and when it doesn't."
:::

:::think
prompt: |
  An import of 100,000 rows in one single `@Transactional` method. After 40 minutes row 99,212 fails, and everything's gone. A colleague suggests: one transaction per row. Then it takes three hours. What's between the two, and what do you have to pay attention to?
answer: |
  **In batches**, say 1,000 rows per transaction.

  - One large one: everything lost on error. In addition it holds locks for 40 minutes, and the database can't clear up old versions of rows during this time. Everybody notices that.
  - 100,000 small ones: each COMMIT waits for the disk. 1 to 10 ms × 100,000, that's where the hours come from.
  - 100 batches: 100 commits, and at most 1,000 rows lost.

  And send the 1,000 as a **batch** (`batchUpdate`), otherwise it's still 1,000 trips over the network. That often brings the largest gain, more than the question of the transaction.

  What you pay for it: the import can now be **half finished**. So you need:

  1. A note of how far it got (`import_run`, last row), written in the **same** transaction as the batch. So the two always match.
  2. Writes that tolerate repetition: `INSERT … ON CONFLICT (external_id) DO UPDATE`.
  3. A broken row mustn't block its 999 neighbours: put it in an error table with the reason, carry on.
  4. If nobody should see a half-finished state: import into a separate table first, and at the end switch over in one short transaction.

  Careful in the code: a method `importBatch` with `@Transactional`, called from a loop **in the same class**, has no effect. Another bean, or `TransactionTemplate`.
:::
