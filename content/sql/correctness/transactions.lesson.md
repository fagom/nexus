---
title: All or nothing
level: advanced
minutes: 14
summary: A transaction bundles steps together. What it protects from other people at the same time depends on the isolation level, and the default protects less than most people think.
outcomes:
  - Use a transaction so that no half-finished state remains
  - Explain read committed, repeatable read and serializable by what goes wrong in each
  - Prevent a lost update in three different ways
key_points:
  - Between BEGIN and COMMIT, either everything counts or nothing does.
  - In read committed, the default, every statement sees a fresh state.
  - Repeatable read shows one snapshot throughout. Serializable behaves as if one ran after the other.
  - On the higher levels transactions can fail. Your program must repeat them.
references:
  - {kind: docs, title: Transaction isolation, url: "https://www.postgresql.org/docs/current/transaction-iso.html", source: PostgreSQL docs, minutes: 17, why: "What Postgres really guarantees at each level. Stricter than the standard in places."}
  - {kind: article, title: "Hermitage: testing the I in ACID", url: "https://martin.kleppmann.com/2014/11/25/hermitage-testing-the-i-in-acid.html", source: Martin Kleppmann, minutes: 8, why: "The same level means different things in different databases. This one tested it."}
  - {kind: video, title: Transaction Isolation Levels With PostgreSQL as an example, url: "https://www.youtube.com/watch?v=G8wDjV0N9tk", source: mkdev, minutes: 8, why: "Two terminals side by side, step by step."}
interview:
  - q: What does read committed not protect you from?
    level: advanced
    a: Two reads in the same transaction may give different results. And from lost updates if the program reads a value, calculates, and writes it back. The database sees two valid updates one after the other. Against that, calculate in the UPDATE itself, use SELECT … FOR UPDATE, or a version column.
  - q: What is write skew?
    level: staff
    a: Two transactions read the same data, each decides based on it, and they write different rows. Each one on its own is right, and together they break a rule. The classic is two doctors who both go off duty because the other one is still there. Repeatable read doesn't notice it, because no row is written twice. Serializable does, or an explicit lock on a common row.
---
You transfer 30 from your account to a friend's. Two steps: 30 off yours, 30 on theirs. Between them, the power fails.

Without a transaction, 30 have now vanished from the world. With one, it never happened.

## The bracket

```sql
BEGIN;
UPDATE accounts SET balance = balance - 30 WHERE id = 1;
UPDATE accounts SET balance = balance + 30 WHERE id = 2;
COMMIT;
```

Up to `COMMIT` nobody else sees anything of it. If anything goes wrong before that, a `CHECK`, a lost connection, a `ROLLBACK`, everything's as it was. After `COMMIT` it holds, even if the server goes down a second later.

Every single statement is a small transaction in itself, by the way. An `UPDATE` of a million rows never changes half of them.

:::note
kind: warning
title: Nothing slow inside
text: |
  No call to a payment service and no email between `BEGIN` and `COMMIT`. While you're waiting, the transaction holds its locks and a connection. And an email that's been sent can't be rolled back.
:::

## What does one see of the others?

All or nothing is the easy half. The hard one: **a hundred transactions run at the same time.** How much of each other should they notice? You choose that with the **isolation level**.

I ran the same thing at two levels. A reads 100. Then B sets it to 90 and commits. A reads again:

:::compare
tabs:
  - label: Read committed
    text: |
      The default in Postgres. A sees **100, then 90**. Every statement gets a fresh view of everything that's been committed.

      Fine for most things. Not for a report whose totals have to match each other.
  - label: Repeatable read
    text: |
      A sees **the same value both times**. The transaction works on a snapshot from its beginning.

      If A now wants to change the same row, the database says:

      ```text
      could not serialize access due to concurrent update
      ```
  - label: Serializable
    text: |
      The strictest. The result is as if all the transactions had run **one after the other**, in some order. If the database can't guarantee that, it stops one.

      Easiest to think about. The price is some extra work, and transactions that have to be repeated.
:::

## The lost update

:::slides
title: 100, minus 30, minus 20
nodes:
  a: server 0,0 A | sells for 30
  b: server 0,3.2 B | sells for 20
  db: db 5.5,1.6 balance
frames:
  - title: Both read 100
    text: "Two programs read the balance at the same time."
    links: ["db ~> a: 100", "db ~> b: 100"]
  - title: A writes 70
    text: "100 minus 30. Committed."
    links: ["a ~> db: 70"]
  - title: B writes 80
    text: "100 minus 20. Committed. I tried it on Postgres in the default setting: the result was 80. The 30 are gone, with no error message anywhere."
    links: ["b ~> db: 80"]
  - title: Right would be 50
    text: "Both were in a transaction. That alone doesn't help, since each one was valid on its own."
    hot: [db]
:::

Three ways out:

:::cards
title: Three cures for the lost update
items:
  - {front: "Calculate in the database", back: "`SET balance = balance - 30`. The simplest and quickest. Always use it if the calculation fits into the statement."}
  - {front: "Lock while reading", back: "`SELECT … FOR UPDATE`. The second one waits until the first is finished, and then reads the new value. For cases in which your program has to decide something in between."}
  - {front: "Version column", back: "`UPDATE … SET …, version = 8 WHERE id = 1 AND version = 7`. If zero rows are changed, somebody was quicker: reload, start again. Good if a person has a form open for minutes, since you can't hold a lock that long."}
:::

## The duty roster

The nastiest case: at least one doctor must be on duty. Asha and Ben both are. Both feel ill, and both click "sign off" at the same moment.

Each transaction checks: "Are there still two on duty? Yes." Each one signs off **its own** row. Nobody's changed the same thing twice. Afterwards nobody's on duty.

This is called **write skew**. Repeatable read doesn't notice, because no row was written by both. When I ran it as serializable, the second one was stopped:

```text
could not serialize access due to read/write dependencies among transactions
```

The program repeats it, now sees only one doctor on duty, and refuses.

:::order
prompt: How does a program deal with a serialization failure?
items:
  - "Catch the error with the code 40001"
  - "Roll the transaction back completely"
  - "Wait a short, random time"
  - "Start again from the beginning, with fresh reads"
  - "Give up with a clear message after a few attempts"
why: The reads have to be repeated too, since the decision was based on them. Just sending the last UPDATE again brings the mistake back.
:::

## Which level?

A practical answer: stay with **read committed**, and handle the critical spots deliberately (calculate in the UPDATE, `FOR UPDATE`, constraints). Take **repeatable read** for reports made of several queries. Take **serializable** if a rule spans several rows, and you'd otherwise have to think about every possible order. Then the whole program has to be able to repeat.

And be careful when you move: "repeatable read" means something different in MySQL from what it does in Postgres.

:::quiz
questions:
  - q: "Two requests each read stock = 5, subtract 1 in the program and write 4, both in transactions at the default level. What's the stock?"
    options: ["3", "4", "5", "One of them gets an error"]
    answer: 2
    why: A lost update. Both transactions are valid on their own, and read committed doesn't notice.
  - q: "You're calculating a monthly statement with six queries that have to match. Which level is enough?"
    options: ["Read committed", "None, a transaction isn't needed for reading", "Repeatable read", "It's only possible with a table lock"]
    answer: 3
    why: All six see the same snapshot, while others can go on writing undisturbed.
  - q: "Why should you not charge a credit card between BEGIN and COMMIT?"
    options: ["The payment can't be rolled back, and locks are held while you wait", "SQL can't make network calls", "The transaction would become serializable", "Payments always have to come first"]
    answer: 1
    why: If the COMMIT fails afterwards, the customer has paid and you have no order. Store the intention first, then charge, then store the result.
:::

:::video
youtube_id: G8wDjV0N9tk
title: Transaction Isolation Levels With PostgreSQL as an example
channel: mkdev
minutes: 8
why: "Do it yourself in two terminal windows while watching. It sticks much better."
:::

:::think
prompt: |
  How could you prevent the write skew with the doctors **without** serializable?
answer: |
  You need something that both transactions **have to touch**, so that one waits for the other. For example a row for the shift: `SELECT … FROM shifts WHERE id = 12 FOR UPDATE` as the first step. Or lock all the rows of doctors on duty for this shift with `FOR UPDATE`. The second one then waits, reads anew after the first has committed, and sees that it's the last. The risk: anyone who writes a new piece of code and forgets this lock brings the bug back. That's the argument for serializable.
:::
