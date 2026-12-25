---
title: Transactions and isolation
level: advanced
minutes: 17
summary: Two people change the same thing at the same time. What the database prevents, what it doesn't unless you ask, and how the last seat gets sold twice.
outcomes:
  - Say what a transaction promises, and what it doesn't
  - Recognise lost updates and write skew
  - Choose between an atomic change, a lock and a strict level
key_points:
  - '"All or nothing" is the easy half. The hard half is what others see in the meantime.'
  - The default setting of most databases lets two people overwrite each other's work.
  - The pattern "read, calculate, write" is the danger sign.
  - "First remedy: do it in a single statement. Then a lock or a version number, and then the strictest level."
references:
  - {kind: docs, title: Transaction isolation, url: "https://www.postgresql.org/docs/current/transaction-iso.html", source: PostgreSQL, minutes: 20, why: "What each level permits, with examples to try out. Among the best pieces of documentation there is."}
  - {kind: docs, title: Consistency models, url: "https://jepsen.io/consistency/models", source: Jepsen, minutes: 15, why: "All the levels on one map, and what each one still lets through."}
  - {kind: video, title: "Transactions: myths, surprises and opportunities", url: "https://www.youtube.com/watch?v=5ZjhNTM8XU8", source: Strange Loop, minutes: 41, why: "Martin Kleppmann shows that the same names mean different things in different databases."}
interview:
  - q: Two customers buy the last ticket at the same moment. How do you prevent it from being sold twice?
    level: intermediate
    a: The mistake arises if the code first reads "1 left" and then writes "0". Both read the 1. The simplest solution is a single statement, reduce the stock by one where the stock is greater than zero, and then check whether a row was changed. The database carries out the two one after the other, and the second finds no row. For numbered seats, a uniqueness rule on event and seat does the same job. I'd only use locks if more has to happen between reading and writing.
  - q: What's write skew?
    level: advanced
    a: Two transactions read the same data, each makes a decision that's right by itself, and they change different rows. Together they break a rule. The classic is two doctors on call who both sign off, because each sees that the other is still there. Since no row was overwritten, snapshot isolation doesn't notice it. What helps is the serializable level, which detects it and aborts one of them, or a lock on the rows that the decision depends on.
---
Mia transfers 50 euros to Ben. That's two steps: 50 less with Mia, 50 more with Ben. After the first step, the power goes out.

Without protection, 50 euros have vanished from the world.

A **transaction** ties the steps together: all or nothing. Everybody knows this half. The other half is more interesting, and this is where the expensive mistakes happen. **What do the others see while it's running?**

## The last ticket

One ticket is left. Two people press "Buy" at the same second. Each has their own transaction, everything's done by the book.

:::slides
title: How one ticket becomes two
nodes:
  m: client 0,0 Mia
  b: client 0,3 Ben
  d: db 8.4,1.5 Tickets | one left
frames:
  - title: "Both look"
    text: Each transaction asks how many are left. Both get the answer 1. That's correct, for both.
    links: ["m ~> d: how many?", "b ~> d: how many?"]
  - title: "Both calculate"
    text: "In the program it says: *1 − 1 = 0, so there's enough, go on.* Twice."
    links: ["d -> m: 1", "d -> b: 1"]
  - title: "Both write"
    text: Mia writes 0. Ben writes 0. No error, no warning. The database has done exactly what it was told.
    links: ["m ~> d: left = 0", "b ~> d: left = 0"]
  - title: "Two confirmations, one seat"
    text: This is called a **lost update**. Mia's change has been overwritten without Ben ever having seen it.
    links: ["d -> m: thank you!", "d -> b: thank you!"]
    hot: [d]
:::

The surprise is that this happens **with** transactions, in the default setting of PostgreSQL, Oracle and SQL Server. It only ensures that you don't see anything unfinished from others. It doesn't ensure that what you've read is still true when you write.

> The danger sign is **read, calculate, write**. Wherever you see this pattern, ask: what if someone else does it at the same time?

## Three remedies

:::compare
title: From simple to strict
tabs:
  - label: In one statement
    text: |
      ```sql
      UPDATE tickets SET left = left - 1
      WHERE event = 7 AND left > 0;
      ```
      Reading and writing happen together. For the second buyer, no row is changed, and you know: sold out.

      **Always try this first.** Short, fast, and no error is possible in between.
  - label: Lock
    text: |
      `SELECT … FOR UPDATE` puts a hand on the row. Everybody else has to wait until you've finished.

      **Good if** something has to be calculated in between. Dangerous if you take your time, because the others are queuing.
  - label: Version number
    text: |
      Each row has a version. You read version 5 and write "only if it's still 5". If nothing was changed, somebody was quicker, and you start again.

      **Good if** collisions are rare or a person is thinking in between, as with a form.
:::

:::quiz
questions:
  - q: "A wiki: Ben opens a page, writes for 20 minutes and saves. Meanwhile Mia has changed the same page. What suits best?"
    options: ["A version number, and a message to Ben: \"The page has been changed\"", "Lock the page with FOR UPDATE for 20 minutes", "Nothing, the last one wins", "A single UPDATE"]
    answer: 1
    why: "A lock that waits for a person can last until they come back from lunch. The version number notices the conflict when saving, and Ben can decide."
  - q: "What does `UPDATE … SET left = left - 1 WHERE left > 0` do if two run at the same time?"
    options: ["Both reduce from 1 to 0", "The second waits, then checks the condition again and finds nothing", "The database reports an error", "The result is random"]
    answer: 2
    why: "The row is locked during the change. The second then sees the new value 0, and the condition is no longer met."
:::

## The insidious case

A hospital has a rule: at least one doctor must be on call. Tonight there are two, Anna and Ben. Both feel ill, and at the same moment both press "sign off".

:::slides
title: Each decision is right, together they're wrong
nodes:
  a: client 0,0 Anna
  b: client 0,3 Ben
  x: doc 8.4,0 Row "Anna" | on call
  y: doc 8.4,3 Row "Ben" | on call
frames:
  - title: "Both check the rule"
    text: "\"How many are on call?\" Two. So one may go. Both transactions see that."
    links: ["a ~> x", "a ~> y", "b ~> x", "b ~> y"]
  - title: "Each changes their own row"
    text: No one overwrites anyone. To the database it looks like two changes that have nothing to do with each other.
    links: ["a ~> x: off", "b ~> y: off"]
  - title: "Nobody is on call"
    text: This is **write skew**. Even the level "repeatable read" in PostgreSQL lets it through, because each worked with a correct but frozen picture.
    links: []
    hot: [x, y]
:::

It's the same with meeting rooms (two bookings that overlap), with spending limits (two payments that only *together* exceed the limit) and with usernames.

For such cases there's the strictest level, **serializable**. It promises that the result is as though everyone had taken their turn. If the database notices that this isn't possible, it aborts one of them, and your program tries again. That's a little slower and **you have to program the retry**.

## The levels at a glance

:::cards
title: What does each one still let through?
items:
  - {front: "Read committed (the usual default)", back: "You never see anything unfinished. But values can change between two questions, and updates can be lost."}
  - {front: "Repeatable read / snapshot", back: "You see a frozen picture from the start of your transaction. In PostgreSQL, a lost update is detected and aborted. Write skew remains possible."}
  - {front: "Serializable", back: "As though one after another. Nothing gets through, but you have to expect aborts and repeat."}
:::

:::note
kind: warning
title: Same names, different content
text: "The same name means different things in different databases. MySQL's \"repeatable read\", for example, behaves differently from PostgreSQL's. Don't rely on the word. Read what your database does with it, or try it out in two windows. It takes five minutes."
:::

:::sort
prompt: What do you take?
buckets: [One statement, Uniqueness rule, Serializable]
items:
  - {text: "Reduce stock", into: One statement, why: "`left = left - 1 WHERE left > 0`."}
  - {text: "No email address twice", into: Uniqueness rule, why: "Checking beforehand and then inserting has a gap. A `UNIQUE` in the database doesn't."}
  - {text: "\"At least one doctor on call\"", into: Serializable, why: "The rule concerns several rows at once."}
  - {text: "Seat 12C only once per flight", into: Uniqueness rule, why: "`UNIQUE (flight, seat)`. Let the database do the work."}
:::

## Keep it short

A transaction that's open holds things: locks, a connection, old versions of rows. So there's one habit that's worth more than all the levels: **never wait for something slow within a transaction.** No call to the payment provider, no email, no human being.

And across several databases? There's a procedure called **two-phase commit**: first ask everyone "could you?", then tell everyone "do it". If the one who's asking dies in between, everybody's standing there with locks held. That's why people prefer other ways between services, and there's a lesson about them, on sagas and the outbox.

:::think
prompt: |
  A voucher may be redeemed 100 times. The code: count redemptions, if fewer than 100, insert a new one. The campaign ended with 137 redemptions. Explain why, and give two ways of repairing it.
answer: |
  In the rush, many transactions counted at the same time, say 95. Each found that there was room and inserted its own row. No row was overwritten, so nothing stood out. That's write skew: a rule about a *set* of rows that nobody was guarding.

  **Way 1:** put the counter into one row. `UPDATE vouchers SET used = used + 1 WHERE id = 7 AND used < 100`, and only if a row has changed do you insert the redemption, in the same transaction. Now everyone has to pass this one row, one after the other. With 100 redemptions that's no problem at all.

  **Way 2:** create the 100 places beforehand as rows, and have each redemption take a free one. That fits if the places differ, such as individual codes, and `FOR UPDATE SKIP LOCKED` lets several people get one at the same time.

  "Serializable" would work too, but in a rush there would be many aborts and repeats. And think about whether 137 would actually have been so bad. Sometimes the cheapest solution is to allow for a little too much.
:::
