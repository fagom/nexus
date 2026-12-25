---
title: Choosing a database
level: intermediate
minutes: 14
summary: Tables, documents, keys or graphs? Start with the questions you'll ask of the data, and the choice nearly makes itself.
outcomes:
  - Describe five kinds of database by what they're good at
  - Choose from the queries and not from the fashion
  - Give reasons for starting with Postgres, and for leaving it
key_points:
  - List the questions you'll ask of your data. They decide, and not the shape of the data.
  - A relational database answers questions that you haven't thought of yet. Most others don't.
  - Special databases are fast because they give something up. Know what it is.
  - Every further database costs operation, backups and a way of keeping it in step.
references:
  - {kind: paper, title: "Dynamo: Amazon's highly available key-value store", url: "https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf", source: Amazon, minutes: 60, why: "The paper that started the NoSQL wave. Sections 1 and 2 explain which needs led to it."}
  - {kind: article, title: Scaling PostgreSQL to power 800 million ChatGPT users, url: "https://openai.com/index/scaling-postgresql/", source: OpenAI, minutes: 15, why: "Shows how far an ordinary database goes, and which work was moved elsewhere because it didn't suit."}
  - {kind: article, title: How Figma's databases team lived to tell the scale, url: "https://www.figma.com/blog/how-figmas-databases-team-lived-to-tell-the-scale/", source: Figma, minutes: 18, why: "A team at the limit that considered switching and explains why it stayed with Postgres."}
interview:
  - q: SQL or NoSQL for this design?
    level: intermediate
    a: I'd first list the most important queries with their rates. If there are relations between things, transactions, or questions we don't know yet, I start with a relational database, because it leaves the most doors open. I switch for a part of the data when a number forces me to, such as several hundred thousand simple writes a second under a known key. Then a key-value or wide-column store fits. I'd name what we lose in return, usually joins and flexible queries.
  - q: Why not simply use a document database, since there's no schema to maintain there?
    level: intermediate
    a: The schema doesn't disappear. It moves into the code, which must then be able to cope with every old form of the documents. It's a good choice when an object is always read and written as a whole and hardly refers to others. If I need the same data from different sides, such as all orders of a product and all orders of a customer, I end up copying it and keeping the copies in step. And Postgres can store JSON as well, so I often get both.
---
Two teams argue. One says: "Our data is a tree, so we need a document database." The other says: "We've always used SQL."

Both are looking at the data. But the better question is another one: **what will you ask of it?**

A cookbook sorted by country is perfect for "What do people eat in Portugal?" and useless for "What can I make with leeks?". The recipes are the same in both cases.

## Write down the questions first

Before you choose, make a list. For a shop it might look like this:

- Show product 42. *10,000 times a second.*
- Show Mia's last orders. *500 times a second.*
- Create an order and reduce the stock, both or neither. *50 times a second.*
- Which customers bought shoes in May but nothing since? *Twice a month, and new every time.*

You can already see that these are quite different kinds of question. The last one matters most: **you can't foresee it.** For such questions relational databases are unbeatable.

## Five families

:::compare
title: What each can do, and what it gives up
tabs:
  - label: Relational
    text: |
      Tables with relations. PostgreSQL, MySQL.

      **Good at:** nearly any question, even new ones. Transactions. Rules such as "no order without a customer".

      **Gives up:** splitting across many machines takes work.
  - label: Key-value
    text: |
      A giant dictionary: key in, value out. DynamoDB, Redis.

      **Good at:** the same speed for a thousand entries or a trillion.

      **Gives up:** without the key, you'll find nothing.
  - label: Documents
    text: |
      Whole objects as JSON. MongoDB, Firestore.

      **Good at:** objects that are always read as a whole, such as an article with all its blocks.

      **Gives up:** questions across many documents become laborious.
  - label: Wide-column
    text: |
      Rows sorted within a group. Cassandra, Bigtable.

      **Good at:** an enormous number of writes, and "the latest 50 from this chat".

      **Gives up:** only questions for which you built the table.
  - label: Graph
    text: |
      Points and connections. Neo4j.

      **Good at:** "friends of friends who also…", over many steps.

      **Gives up:** seldom the best choice for the rest of the data.
:::

There are also specialists, for full-text search, time series, analytics and similarity search. Mostly they stand **beside** the main database and get a copy of the data.

:::sort
prompt: What fits the question?
buckets: [Relational, Key-value, Wide-column]
items:
  - {text: "Book a transfer: one account down, another up", into: Relational, why: "Both or neither. That's what transactions are for."}
  - {text: "Fetch the session for a cookie", into: Key-value, why: "One key, one answer, millions of times."}
  - {text: "The latest 50 messages of a chat, with a million writes a second", into: Wide-column, why: "Grouped by chat, sorted by time, and distributed across many machines."}
  - {text: "Any reports for the accounts department", into: Relational, why: "New questions every month."}
:::

## Why Postgres first?

"Take Postgres unless there's a reason not to" is advice you hear a lot, and it holds up. The reason isn't that it's the best at everything. It's that at the beginning you don't yet **know** what you'll be asking.

:::slides
title: How a shop grows without making a mess
nodes:
  a: server 0,1.5 Shop
  p: db 5.2,1.5 Postgres | the truth
  r: cache 10.4,0 Redis | copy
  s: search 10.4,3 Search | copy
frames:
  - title: "Year 1: one database"
    text: Products, orders, and settings as JSON. One backup, one thing to understand. Even the search runs on it.
    links: ["a ~> p"]
  - title: "Year 2: hot data"
    text: The product page is viewed very often. A cache goes next to it. If it's lost, it's refilled from Postgres.
    links: ["a ~> r", "p ..> r: copy"]
  - title: "Year 3: a proper search"
    text: Customers make typos and expect hits anyway. A search engine gets a copy of the products.
    links: ["a ~> s", "p ..> s: copy"]
  - title: "What stays the same"
    text: There's only **one** place where the truth lives. Everything else can be thrown away and rebuilt from it.
    links: ["p ..> r", "p ..> s"]
    hot: [p]
:::

The last picture is the most important one. More databases are no problem as long as it's clear **who's right in case of doubt**.

:::quiz
questions:
  - q: "What does a key-value store give up in order to be so fast at any size?"
    options: ["Security", "Finding things other than by their key", "Storing text", "Backups"]
    answer: 2
    why: "Because everything runs through the key, it knows at once which machine to ask. Without the key it would have to ask them all."
  - q: "What's the hidden price of a second database?"
    options: ["It's always slower", "The licence", "There isn't one", "The data has to be kept in step, and someone has to operate, back up and monitor it"]
    answer: 4
    why: "As soon as the same fact is in two places, they can contradict each other. The lesson on sagas and the outbox shows how to limit that."
:::

## Good reasons to move on

:::cards
title: Is that a good reason to switch?
items:
  - {front: "\"Our data doesn't have a fixed schema.\"", back: "**Seldom.** Postgres can store JSON, and index it too. And usually the data does have a schema, only nobody has written it down."}
  - {front: "\"We write 300,000 events a second.\"", back: "**Yes.** That's beyond one ordinary machine. A store built for writing fits here, at least for these events."}
  - {front: "\"SQL is slow.\"", back: "**No.** Usually an index is missing. Look at the query plan before you look at other databases."}
  - {front: "\"The large companies use Cassandra.\"", back: "**No.** They've got thousands of people and a different problem. Take their reasons and not their tools."}
:::

:::note
kind: insight
title: There's something in between
text: "Databases such as Spanner, CockroachDB and YugabyteDB speak SQL and distribute the data across many machines by themselves. You pay with higher response times for writes, because several machines have to agree. If you know that you need both, relations *and* size, they're worth a look."
:::

:::video
youtube_id: W2Z7fbCLSTw
title: "7 Database Paradigms"
channel: Fireship
minutes: 9
why: "All the families one after another, each with a product and a typical use."
:::

:::think
prompt: |
  You're building an app for running. Every second, a run records position, pulse and speed. Users see their runs, compare themselves with friends, and pay for a subscription. Which data goes where, and why?
answer: |
  Accounts, friendships, subscriptions and the summary of each run (distance, time, average) go into a relational database. They're related to each other, there's money involved, and you'll be asking new questions about them.

  The measurements are different. An hour's run has 3,600 points, and they're always read together: "show me this run". They're never changed. So nobody needs a row for each point. Pack the whole run into one compressed file in file storage and save its address with the summary. That's cheaper and faster than any time-series database.

  You need such a database only if you ask questions *across* the points, such as "average pulse at every kilometre for all runs in May". And even then the runs can be sent there later, because you still have the files. That's a good test for every choice: which decision can I change later without trouble?
:::
