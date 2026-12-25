---
title: How databases write
level: intermediate
minutes: 14
summary: Two ways of putting data on a disk. One tidies up at once, the other later. It explains why some databases are good at reading and others at writing.
outcomes:
  - Explain how a committed change survives a power cut
  - Compare B-trees with LSM trees
  - Tell from a workload which one fits better
key_points:
  - First into the log, then into the data. That's how "saved" remains true after a crash.
  - A B-tree changes data in its place. Reading is quick and predictable.
  - An LSM tree only ever writes new files and merges them later. That's good for many writes.
  - Tidying up in the background isn't free. If it can't keep up, everything becomes slow.
references:
  - {kind: article, title: How RocksDB works, url: "https://artem.krylysov.com/blog/2023/04/19/how-rocksdb-works/", source: Artem Krylysov, minutes: 20, why: "An LSM tree piece by piece, very clearly illustrated."}
  - {kind: article, title: B-trees and database indexes, url: "https://planetscale.com/blog/btrees-and-database-indexes", source: PlanetScale, minutes: 18, why: "The other half of the comparison, interactive."}
  - {kind: docs, title: Write-ahead logging, url: "https://www.postgresql.org/docs/current/wal-intro.html", source: PostgreSQL, minutes: 5, why: "Why the log comes first, briefly, from the source itself."}
interview:
  - q: How does a database make sure that a confirmed change isn't lost in a power cut?
    level: intermediate
    a: It first writes the change to a log at the end of a file and forces it onto the disk. Only then does it confirm. The actual tables are changed later, in memory first. After a crash it reads the log from the last safe point and catches up on what was missing. Writing at the end of a file is quick, so this costs little. In addition, many transactions can share one flush to disk.
  - q: When would you choose a database with an LSM tree?
    level: advanced
    a: When writes dominate and arrive faster than a B-tree can spread them over its pages, such as events, messages or measurements. Compression is usually better too. I'd pay with less predictable read times, because a value may be in several files, and with work in the background. So I'd check whether the disk has enough reserve for merging at the peak. For mixed workloads with many reads and transactions, I stay with a B-tree.
---
You confirm an order. The screen says "Thank you!". A tenth of a second later, the power goes out in the data centre.

Is the order there when the computer starts again?

It has to be. "Thank you" was a promise. How a database keeps it, **without being terribly slow**, is one of the finest tricks in computing.

## First the note, then the filing

Imagine a small office. New documents arrive all the time, and each belongs in one of 500 folders. If the clerk fetched the right folder each time, before saying "received", there'd be a queue out into the street.

So instead they write **one line in a notebook**: *"10:42, order 7, Mia, shoes."* Then they say "received". The documents are filed later, several at once.

:::slides
title: What happens when saving
nodes:
  a: server 0,1.5 Shop
  m: cache 5,0 Memory
  w: stream 5,3 Log | on disk
  t: db 10.4,1.5 Table | on disk
frames:
  - title: "First into the log"
    text: The change is added to the end of a file and pushed onto the disk. Always at the end, no searching. That's fast.
    links: ["a ~> w: order 7"]
  - title: "Then \"thank you\""
    text: Only when the line is safely on the disk does the shop get its answer. The table itself doesn't know anything about it yet.
    links: ["w -> a: saved", "a -> m"]
  - title: "Later: tidying up"
    text: Every few minutes, the changes that have been collected in memory are written to the table. Many small changes become a few large ones.
    links: ["m ~> t: collected"]
  - title: "The power goes out"
    text: The memory is empty and the table is out of date. But the log is there. When starting, the database reads it again and catches up.
    links: ["w ~> t: catch up"]
    hot: [w]
:::

It's called a **write-ahead log**. You'll meet it again: copies of a database arise by sending this log to others (next lesson), and Kafka is basically *nothing but* such a log.

:::quiz
questions:
  - q: "Why is the log written first and not the table?"
    options: ["Because the log is encrypted", "Because tables can't be written directly", "Because adding to the end is much faster than changing the right place, and is enough to restore it", "Out of habit"]
    answer: 3
    why: "The order would survive with the table as well, but every single save would have to change several scattered pages."
  - q: "Someone switches off \"wait until it's on the disk\" to make the database faster. What do they risk?"
    options: ["In a power cut, the last confirmed changes can be missing", "Nothing, that's a normal setting", "The database won't start any more", "Queries return wrong results"]
    answer: 1
    why: "For test data or caches that's fine. For orders it breaks the promise that you've just made to the customer."
:::

## Two ways of tidying up

With the filing itself, opinions differ. There are two schools.

**The tidy one: the B-tree.** Every document goes in its folder, at the right place. Those who look for it later find it at once. This is how PostgreSQL and MySQL work, and it's the tree from the last lesson.

**The collector: the LSM tree.** Documents are collected on the desk. When a stack is full, it's sorted and put away as a bundle, and the bundle **is never touched again**. Every now and then, several bundles are merged into one. This is how RocksDB, Cassandra and many others work.

:::compare
title: The same job, two temperaments
tabs:
  - label: Writing
    text: |
      **B-tree:** has to change pages in many places.

      **LSM:** always writes whole sorted files in one go. Copes with far more writes.
  - label: Reading
    text: |
      **B-tree:** one way, three or four steps. Predictable.

      **LSM:** the value may be on the desk or in any of the bundles. It has to look in several.
  - label: Space
    text: |
      **B-tree:** pages are partly empty.

      **LSM:** compresses very well, but keeps outdated versions until the next merge.
  - label: Changing
    text: |
      **B-tree:** overwrites the old value.

      **LSM:** writes a new one. Even deleting is a new note: "42 is gone".
:::

How does an LSM tree avoid having to look through every bundle? Each one carries a small **Bloom filter**. This is a tiny summary that answers the question "Is 42 in here?" with *"definitely not"* or *"perhaps"*. The "definitely not" saves nearly all the unnecessary looking.

:::sort
prompt: Which one fits better?
buckets: [B-tree, LSM tree]
items:
  - {text: "A shop with many reads, transactions and relations", into: B-tree, why: "Predictable reading and mature transactions."}
  - {text: "500,000 measurements a second from machines", into: LSM tree, why: "An enormous stream of writes, rarely changed."}
  - {text: "Chat messages on a very large scale", into: LSM tree, why: "Written all the time, read mostly in blocks."}
  - {text: "Accounts whose balance changes often and must be read at once", into: B-tree, why: "One place, one value, a constant time."}
:::

## Tidying up has its price

Both write more to the disk than you give them. That's called **write amplification**. You change 100 bytes. The B-tree writes a whole page of 8 or 16 kilobytes. The LSM tree writes only a little at first, but copies the same row again and again whenever bundles are merged.

:::note
kind: warning
title: When the merging can't keep up
text: "If data comes in faster than bundles can be merged, there are more and more of them. Reading has to look in more and more places, and at some point the database slows down writing in order to catch up. From outside, it looks like a sudden slump. So keep an eye on the number of files waiting, and leave the disk some reserve."
:::

PostgreSQL has a similar chore. When a row is changed, the old version stays for a while, because other transactions may still need it. A cleaner called **autovacuum** sweeps up later. If it can't keep up, tables and indexes swell and get slower. Notion named this as one of the reasons why they had to split up their database.

:::cards
title: A strange symptom. What's behind it?
items:
  - {front: "Every few minutes, writing is slow for a few seconds.", back: "The collected changes are being written to the tables in one burst. Spread it over a longer time."}
  - {front: "A table with a million rows takes up as much space as one with fifty million.", back: "Dead versions. Usually a transaction that's been open for hours is preventing the cleaning."}
  - {front: "You delete half the data and the disk is just as full.", back: "Both kinds free space only later. With an LSM tree, deleting first of all even needs *more* space."}
:::

:::think
prompt: |
  A service saves every click on a website: 80,000 a second, never changed, and deleted after 30 days. At the moment, everything goes into a PostgreSQL table with four indexes, and the disk is at its limit. What would you improve, before and after replacing the database?
answer: |
  **Before:** each click updates the table and four trees, so remove indexes that nobody uses. Write in batches of a thousand instead of one by one, because then they share one flush of the log. And split the table by day. Then deleting after 30 days means dropping a whole table, which takes milliseconds, instead of deleting seven billion rows a day one at a time.

  Perhaps that's enough. If not, the workload is the textbook case for something else: only adding, never changing, deleting by age. A store with an LSM tree fits, or a column-oriented analytics database, if the clicks are mostly counted and grouped.

  And a question to the people who use it: does anybody look at single clicks after a day? If only totals are needed, you can put them together every minute and store a thousandth of the data.
:::
