---
title: Sharding
level: intermediate
minutes: 16
summary: When one database can no longer do all the writing, you split it up. By what, is the decision you'll live with for years.
outcomes:
  - Say when sharding is due, and what to try first
  - Judge a shard key by three questions
  - Explain how to move data around without stopping
key_points:
  - Splitting is the last step, not the first. It costs you joins, transactions and peace of mind.
  - A good key spreads the load evenly and keeps the most frequent queries on one shard.
  - Make many small logical parts and few machines. Then you move parts and don't have to recalculate.
  - There's always one customer who's larger than all the others. Have a plan for them.
references:
  - {kind: article, title: "Herding elephants: lessons learned from sharding Postgres at Notion", url: "https://www.notion.com/blog/sharding-postgres-at-notion", source: Notion, minutes: 18, why: "The best public account: why, by what, and how the move was done. With the mistakes."}
  - {kind: article, title: How Figma's databases team lived to tell the scale, url: "https://www.figma.com/blog/how-figmas-databases-team-lived-to-tell-the-scale/", source: Figma, minutes: 18, why: "A different way: first simulate the split and only then really do it."}
  - {kind: article, title: The history of Postgres sharding, url: "https://planetscale.com/blog/the-history-of-postgres-sharding", source: PlanetScale, minutes: 15, why: "Which ready-made tools there are today. Written by a vendor, so read with that in mind."}
interview:
  - q: How do you choose the shard key for a business app with workspaces?
    level: intermediate
    a: By the workspace. Nearly every query is about one workspace, so it stays on one shard, and transactions within it go on working. There are many workspaces, so they can be spread well. The weak point is very large customers. I'd therefore plan from the start for a table that says which workspace is where, so that I can move a large one to a shard of its own. By user would be worse, because colleagues share the same documents.
  - q: What would you try before sharding?
    level: intermediate
    a: First, find out what's running short. Then in this order, slow queries and missing indexes, a bigger machine, a cache and read replicas if it's about reading, and moving out single large tables that have little to do with the rest. Archiving old data is worth a look as well. Only if writing or the sheer size of one table exceeds the largest sensible machine do I split. And then I'd check whether a database that does it by itself is cheaper than building it.
---
A library has run out of space. There's a second building, and the books are to be divided between the two.

By author? Then a reader who wants several books by one author only needs to go to one building. By date of purchase? Then all new books are in building 2, and everybody crowds in there. At random? Then every query means two trips.

There's no neutral way of dividing. **Every one makes some questions easy and others hard.** And afterwards nobody wants to carry the books back.

## Is it really necessary?

Splitting a database is called **sharding**, and the parts are called **shards**. It's the only remedy when *writing* or sheer size exceeds the largest machine.

It's also the most expensive step in this whole module. So first:

:::order
prompt: What do you try, from cheap to expensive?
items:
  - Fix slow queries and missing indexes
  - A larger machine
  - A cache and read replicas
  - Move whole tables to a database of their own
  - Split a table across several machines
why: "Each step buys you time, often years. The fourth step, known as vertical partitioning, is what Figma did first too: tables that belong together moved out together."
:::

## By what?

The **shard key** decides where a row lives. Three questions are enough to judge one:

1. Does it spread the load **evenly**?
2. Do the most frequent queries stay on **one** shard?
3. Does it **never change** for a row?

:::slides
title: Splitting up orders, three attempts
nodes:
  a: server 0,1.5 Shop
  x: db 6.4,0 Shard 1
  y: db 6.4,1.5 Shard 2
  z: db 6.4,3 Shard 3
frames:
  - title: "By date"
    text: "January here, February there. All new orders go to the same shard. Two are idle, and one is on fire."
    links: ["a ~> z: all of them"]
    hot: [z]
  - title: "By order number, mixed"
    text: "Beautifully even. But \"Mia's orders\" are spread over all of them, so every customer page has to ask everyone."
    links: ["a ~> x: Mia?", "a ~> y: Mia?", "a ~> z: Mia?"]
  - title: "By customer, mixed"
    text: Even, and everything about Mia is in one place. Orders, addresses and payments of a customer can still be changed together in one transaction.
    links: ["a ~> y: Mia"]
  - title: "The price"
    text: "\"Best-selling product today?\" now has to ask everybody. Such questions are moved to an analytics copy."
    links: ["a -> x", "a -> y", "a -> z"]
:::

:::compare
title: By range or mixed?
tabs:
  - label: Range
    text: |
      A to F here, G to M there. **Neighbours stay together**, so "all from … to …" is easy.

      The danger is that everything new lands in the same place, with dates or rising numbers.
  - label: Mixed (hash)
    text: |
      A calculation turns the key into a seemingly random number, and that decides.

      Very even. In return, neighbours are scattered, and ranges can no longer be read in one go.
  - label: A table
    text: |
      A small directory says: customer 42 is on shard 7.

      The most flexible, because you can move individuals. But everybody has to ask the directory, so it must never fail.
:::

:::quiz
questions:
  - q: "A chat app is to be split. The most frequent query is \"the latest 50 messages of this conversation\". Which key?"
    options: ["The time of the message", "The sender", "The message ID", "The conversation"]
    answer: 4
    why: "Then a conversation is in one place, and the query asks one shard. By sender, a group chat with 30 people would be spread over up to 30 places."
  - q: "What's lost when customer and product are on different shards?"
    options: ["Simple joins and transactions across both", "Nothing", "The data's accuracy", "Indexes"]
    answer: 1
    why: "Changing both together now requires a procedure of its own (see the lesson on sagas). That's why you choose the key so that what's changed together lies together."
:::

## Few machines, many parts

A seemingly practical formula: *customer number modulo number of machines*. With 4 machines, customer 42 goes to number 2. It works until the fifth machine arrives. Then the result changes for **80% of all customers**, and nearly everything has to be moved.

So you put a layer in between. You divide the data at the start into many **logical parts**, many more than machines. Customer 42 always belongs to part 317. Only the question of which machine part 317 is on can change.

:::diagram
title: The layer in between
nodes:
  k: crowd 0,1.5 Customer 42
  p: doc 4,1.5 Part 317 | of 480, fixed
  m: db 8.4,0 Machine 3 | until today
  n: db 8.4,3 Machine 9 | from tomorrow
links: ["k -> p: always", "p ..> m", "p ~> n: moves as a whole"]
caption: "Notion chose 480 logical shards on 32 machines at first. 480 can be divided by many numbers, so later growth goes in convenient steps."
:::

## The largest customer

Whatever you choose, somebody will be out of proportion. The company with 40,000 employees among all the small teams. The pop star with 100 million followers. This is called a **hot spot**.

:::cards
title: What do you do about it?
items:
  - {front: "One customer makes up 30% of a shard's load.", back: "Move them to a shard of their own. For that you need a directory or movable parts."}
  - {front: "A single key gets a million writes a second, for instance a like counter.", back: "Divide it into 100 small counters and add them up when reading."}
  - {front: "Everyone's reading the same post.", back: "That's reading and not writing. A cache in front of it is enough."}
:::

## Moving with the engine running

:::order
prompt: How do you move data to a new shard without closing?
items:
  - Write every change to both places from now on
  - Copy the old data in the background
  - Compare the two sides and correct differences
  - Read from the new place, first for a few users
  - Switch over completely
  - Delete the old data, after a safe interval
why: "In this order, you can go back until just before the end. The comparison is the step that people like to skip, and the one that finds the mistakes."
:::

:::note
kind: tip
title: Don't build it if you can buy it
text: "Some databases split and move by themselves, such as DynamoDB, CockroachDB and Spanner. For MySQL there's Vitess, and for Postgres Citus and several newer projects. You still have to choose a sensible key. But you're spared the moving."
:::

:::video
youtube_id: 5faMjKuB9bc
title: "What is DATABASE SHARDING?"
channel: Gaurav Sen
minutes: 8
why: "The basic idea and the typical problems, using pizza as an example."
:::

:::think
prompt: |
  A platform for online shops splits by shop. 200,000 shops, 16 machines, everything's going well. On Black Friday one single shop holds a sale and gets as much traffic as all the others together. What happens, and what could you have prepared?
answer: |
  The machine that this shop is on is overwhelmed, and with it all the **other** shops that happen to be there. About 12,500 uninvolved shops go down as well. That's the actual disaster, because one customer has brought down others.

  You could prepare three things. First, isolation: a limit on connections and queries per shop, so that one shop can only use up its own share. Second, mobility: known large shops get a machine of their own beforehand, and you ask them about planned sales. Third, relief: during a sale, most of it is reading, so product pages have to come from the cache.

  If a shop is too large even for a whole machine, you have to split it further, for instance by shop **and** order. That should remain the exception, because then the simple transactions within this shop are gone too.
:::
