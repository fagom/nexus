---
title: CQRS and event sourcing
level: advanced
minutes: 14
summary: Two ideas that are often sold as a pair. One separates writing from reading, the other keeps the history instead of the result. Both are useful, and both are used too often.
outcomes:
  - Explain the two patterns separately
  - Recognise when a separate read model helps
  - Judge what a complete history is worth and what it costs
key_points:
  - "CQRS: one model for changing, another one for showing. A cache and a search index are already a small version of it."
  - "Event sourcing: what's saved is what happened. The current state is calculated from it."
  - An account is the best example. Nobody would store only the balance.
  - Use them for the part that needs them, never for a whole system.
references:
  - {kind: article, title: "Pattern: transactional outbox", url: "https://microservices.io/patterns/data/transactional-outbox.html", source: microservices.io, minutes: 6, why: "How changes reliably get from the write model to the read model."}
  - {kind: article, title: "Pattern: event sourcing", url: "https://microservices.io/patterns/data/event-sourcing.html", source: microservices.io, minutes: 8, why: "Benefits and drawbacks in a list, with an example."}
  - {kind: article, title: "Pattern: command query responsibility segregation", url: "https://microservices.io/patterns/data/cqrs.html", source: microservices.io, minutes: 6, why: "When a query across several services needs a table of its own."}
interview:
  - q: What does CQRS bring, and when would you not use it?
    level: advanced
    a: It separates the model for changes from the one for queries. That helps if the two have very different needs, for example strict rules when writing and many fast, differently cut views when reading. The price is that the read side lags behind and that there are two models to maintain. For an ordinary application with forms and lists, I wouldn't use it. One table and a few good indexes are enough there, and users see their changes at once.
  - q: How do you delete a customer's data under data protection law if events are never changed?
    level: advanced
    a: I don't put personal data into the events directly. Either there's only a reference, and the data itself is in an ordinary table where I can delete it. Or it's encrypted with a key for each person, and to delete it I destroy the key, so the events remain but nobody can read them any more. That has to be planned from the beginning, because changing a history afterwards is what this approach is meant to prevent.
---
Your bank shows a balance: 1,240 euros.

Where does the number come from? The bank doesn't simply store "1,240". It stores every entry since the account was opened: +2,000 salary, −700 rent, −60 groceries. The balance is **calculated**. If you doubt it, it can be proved.

Now think of your last project. In the table it says `status = 'cancelled'`. Who did it? When? What was it before? **Nobody knows. It's been overwritten.**

That contrast is behind the second idea in this lesson. We'll start with the first.

## Separate writing and reading

In a shop, *changing* and *showing* have completely different needs. When ordering, rules count: is it in stock, does the voucher apply? When showing the order overview, only speed counts, and it needs data from five tables.

**CQRS** gives each its own model.

:::slides
title: Two sides of the same order
nodes:
  u: client 0,1.5 Mia
  w: service 4.2,0 Changes
  d: db 8,0 Orders | strict tables
  r: db 8,3 Overview | ready for display
  l: service 4.2,3 Queries
frames:
  - title: "Writing"
    text: The order goes through all the checks into cleanly divided tables. Nothing twice, no contradictions.
    links: ["u ~> w: order", "w ~> d"]
  - title: "Passing it on"
    text: From each change arises a message (you know the outbox). It updates a second table, which already contains everything that the page needs.
    links: ["d ~> r: order placed"]
  - title: "Reading"
    text: The overview is one row, already finished. No joins, no calculation.
    links: ["u ~> l: my orders", "l ~> r"]
  - title: "The price"
    text: Between writing and showing lie a few milliseconds, or sometimes seconds. Mia orders, and the overview doesn't know about it yet.
    links: ["u ~> l: where is it?", "l -> r"]
    hot: [r]
:::

It sounds like a great pattern with a big name. In fact you've probably already used it. **A cache, a search index and a replica for reports** are all read models. CQRS only means doing it deliberately.

:::sort
prompt: Is a separate read model worth it?
buckets: [Worth it, Too much]
items:
  - {text: "Product search with typos, filters and sorting by popularity", into: Worth it, why: "No relational table can do that well. A search index is the read model."}
  - {text: "The settings page of a user", into: Too much, why: "One row in, the same row out."}
  - {text: "A dashboard that combines data from six services", into: Worth it, why: "Asking six services for every view would be slow and fragile."}
  - {text: "An internal tool with 20 users", into: Too much, why: "One table, a few indexes, done."}
:::

What do you do about the delay? Show the user their own change **directly from the answer** to the write, instead of asking the read side for it. "Your order 7 has been placed" doesn't need an overview.

## Keep the story instead of the result

**Event sourcing** goes further. You don't store the current state at all any more, but only what has happened, in order, unchangeable.

:::compare
title: The same order, stored twice
tabs:
  - label: State
    text: |
      | id | status | total |
      | --- | --- | --- |
      | 7 | cancelled | 0 |

      Compact and immediately readable. **The way there is lost.**
  - label: History
    text: |
      1. placed, 80 euros, 14:02
      2. voucher applied, −10 euros, 14:03
      3. paid, 14:03
      4. address changed, 14:20
      5. cancelled by customer service, reason "duplicate", 15:41

      From this you can calculate the state **at any time**, even that of last Tuesday.
:::

You get answers to questions that nobody had thought of at the start. *How many people change their address after paying?* If you've only saved the state, you'll have to start collecting now. With the history, the answer for the last three years is already there.

:::quiz
questions:
  - q: "An account has 2 million entries. Is every query for the balance now slow?"
    options: ["Yes, that's the disadvantage", "You delete old entries", "You use a faster computer", "No, you save an intermediate state every so often and only add up what came after"]
    answer: 4
    why: "It's called a snapshot. It's only a shortcut and can be recalculated from the entries at any time."
  - q: "You discover a wrong entry in the history. What do you do?"
    options: ["Correct it", "Delete it", "Add a new entry that balances it out", "Start again"]
    answer: 3
    why: "Exactly as in bookkeeping. The mistake and its correction are both part of the story. That's what makes the history trustworthy."
:::

## What it costs

That sounds tempting. Why doesn't everybody do it?

:::cards
title: What you find out after a year
items:
  - {front: "\"Show all the open orders over 100 euros.\"", back: "You can't query that from the history. You need a read model for it, so CQRS on top. That's why the two so often occur together."}
  - {front: "An event from three years ago has a different format.", back: "You can't change it. Your code must be able to cope with **every form that ever existed**, for ever."}
  - {front: "Mia demands that her data be deleted.", back: "The history can't be changed, and the law still applies. So put personal data outside, or encrypt it with a key for each person and destroy the key."}
  - {front: "A new colleague wants to quickly look something up in the database.", back: "They find events and no state. The entry barrier is considerable."}
:::

:::note
kind: warning
title: Don't rebuild the whole house
text: "Both patterns got their bad reputation from projects that applied them **everywhere**. For user settings and product descriptions, that's torture without any benefit. Use event sourcing where the history itself has a value: money, stock, contracts, medical records. And nowhere else."
:::

There's a cheap middle way that's enough for most: an ordinary table with the state **plus** a second one with all the changes, written in the same transaction. Who, when, what, before, after. You can read simply *and* have the story. It's no proof that the two always match, but it answers 90% of the questions.

:::order
prompt: "\"We need to know who changed what.\" What do you suggest, from simple to elaborate?"
items:
  - Two columns, "changed by" and "changed at"
  - A second table with all the changes, in the same transaction
  - Evaluate the database's log and save all the changes from there
  - Event sourcing for this one area
why: "Stop at the first step that answers the question. The most elaborate one is right if the state is legally or financially only the sum of its history."
:::

:::think
prompt: |
  A company manages vouchers with credit. The table has a column "balance". Every week, customers complain that credit is missing, and nobody can explain it. Someone suggests "event sourcing with Kafka and CQRS". What do you think of it?
answer: |
  The diagnosis is right: balances that can't be explained are the textbook case for a history. The treatment is too big.

  What's needed is a table of **entries**: voucher, amount, reason, reference, time. +50 bought, −20 order 7, +20 refund 7. The balance is the sum. Entries are never changed. That's event sourcing in its original form, bookkeeping, and an ordinary database is excellent at it. You need neither Kafka nor a separate read model.

  For speed, you may keep the balance in a column, updated **in the same transaction** as the entry. A nightly check compares it with the sum. If they differ, you know at last on which day and at which entry.

  For the old data, there's an opening entry, "balance on the changeover date". And a rule "reference must be unique per kind of entry" prevents an order from being charged twice, which was probably the cause of the complaints anyway.
:::
