---
title: Partitioning
level: advanced
minutes: 12
summary: One large table, stored as many small ones. It's splendid for deleting old data, and no cure at all for slow queries that don't name the key.
outcomes:
  - Explain partition pruning and when it doesn't happen
  - Choose a partition key by how data is queried and deleted
  - Say when an index is enough
key_points:
  - The database only opens the partitions that the condition allows.
  - The greatest gain is deletion. DROP takes milliseconds, whereas DELETE takes hours.
  - Every unique key has to contain the partition key.
  - Create partitions ahead of time, automatically, or inserting fails one night.
references:
  - {kind: docs, title: Table partitioning, url: "https://www.postgresql.org/docs/current/ddl-partitioning.html", source: PostgreSQL docs, minutes: 28, why: "Including the list of limitations, and advice on how many to have."}
  - {kind: video, title: "PostgreSQL Partitioning in Production: A Practical Guide", url: "https://www.youtube.com/watch?v=edQZauVU-ws", source: Jimmy Angelakos, minutes: 40, why: "Moving a live table over, step by step."}
  - {kind: video, title: They Enabled Postgres Partitioning and their Backend fell apart, url: "https://www.youtube.com/watch?v=YPorP8BsF_c", source: Hussein Nasser, minutes: 32, why: "What happens with locks when a query touches every partition."}
  - {kind: code, title: pg_partman, url: "https://github.com/pgpartman/pg_partman", source: pgpartman, why: "Creates new partitions and removes old ones by itself."}
interview:
  - q: When would you partition a table?
    level: advanced
    a: "When data is deleted by age, or nearly every query names the key and the table no longer fits comfortably into memory. A rough mark is over 100 GB, or when VACUUM takes too long. For quick access to single rows an index is enough, however large the table is."
  - q: What's the difference between partitioning and sharding?
    level: intermediate
    a: Partitioning divides a table within one database server. Queries, joins and transactions stay as they are. Sharding spreads the data over several servers. That gives more writing power, but joins and transactions across shards become difficult. I use sharding only when one server really isn't enough.
---
Your bills for the last ten years are in one enormous box. To throw out 2016 you'd have to pick up every sheet. If each year had a folder of its own, you'd take the folder and be done.

That's **partitioning**. And the example already contains its most important use.

## One table on the outside, many inside

```sql
CREATE TABLE events (
  happened_on  date   NOT NULL,
  user_id      bigint NOT NULL,
  kind         text   NOT NULL
) PARTITION BY RANGE (happened_on);

CREATE TABLE events_2026_01 PARTITION OF events
  FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
CREATE TABLE events_2026_02 PARTITION OF events
  FOR VALUES FROM ('2026-02-01') TO ('2026-03-01');
```

Your program still writes to `events` and reads from `events`. Postgres puts each row in the right folder by itself. The upper end isn't included, so the months fit together without a gap.

## Leaving out folders

:::slides
title: Which partitions are opened?
nodes:
  q: user 0,2 Query
  j: db 6,0 January
  f: db 6,1.35 February
  m: db 6,2.7 March
  a: db 6,4.05 April
frames:
  - title: With the key
    text: "WHERE happened_on = '2026-02-10'. The planner knows that this can only be in February. The other three aren't even opened. This is called pruning."
    links: ["q ~> f"]
    hot: [f]
  - title: Without the key
    text: "WHERE user_id = 42. This user could be in any of them. All four are searched. With 120 months it's 120 searches instead of one."
    links: ["q ~> j", "q ~> f", "q ~> m", "q ~> a"]
  - title: Away with the old
    text: "DROP TABLE for January. A few milliseconds, no dead rows, and the disk space is free straight away."
    links: ["q ~> f", "q ~> m", "q ~> a"]
:::

You can see it in the plan. With the key:

```text
Seq Scan on events_2026_02 events
  Filter: (happened_on = '2026-02-10')
```

Without the key there's an `Append` with one scan per partition below it.

This is the point at which many people are disappointed. They partition because "the queries are slow", and afterwards the ones without the key are **slower**. For access to single rows, an index on a large table hardly gets slower with size. A thousand times as many rows is about one more step.

:::sort
prompt: Does partitioning by month help?
buckets: [Helps a lot, Helps little or hurts]
items:
  - {text: "Delete everything that's older than 13 months", into: Helps a lot, why: "Drop one table instead of deleting millions of rows."}
  - {text: "Look up one order by its id", into: Helps little or hurts, why: "The id says nothing about the month. Every partition is searched."}
  - {text: "Reports on last month, over a table with ten years in it", into: Helps a lot, why: "One of 120 parts is read."}
  - {text: "A table with 2 million rows that feels slow", into: Helps little or hurts, why: "That's small. Look at the plan and the indexes."}
  - {text: "VACUUM takes nine hours on the events table", into: Helps a lot, why: "Old months no longer change, so only the current one has to be tidied up."}
:::

## Three ways of dividing

:::compare
tabs:
  - label: RANGE
    text: |
      By ranges, nearly always **time**. For events, measurements, logs, orders. The new goes in at one end, and the old drops off the other.
  - label: LIST
    text: |
      By fixed values, such as country or tenant. Useful if a few large tenants should be kept apart, or data has to be deleted per tenant. Watch out for one part becoming huge.
  - label: HASH
    text: |
      Spread evenly by a hash value, for example into 16 parts. Makes maintenance and indexes smaller. But you can't drop anything sensibly, because everything's in every part.
:::

## The rules that come with it

**A unique key has to contain the partition key.** Each partition only checks itself, so a `PRIMARY KEY (id)` can't be guaranteed across all of them. It becomes `PRIMARY KEY (id, happened_on)`. This is often the point at which a plan fails, since other tables were pointing to `id` alone.

**Create them beforehand.** What happens on 1 May if nobody's created a partition for May?

```text
ERROR:  no partition of relation "events" found for row
DETAIL: Partition key of the failing row contains (happened_on) = (2026-05-01).
```

At midnight, on the first of the month, when nobody's watching. So a job creates the next three months in advance, and an alarm goes off if there are fewer than two. A `DEFAULT` partition catches everything else, but if things land there unnoticed, moving them later is tiresome.

**Not too many.** Planning gets more expensive with each partition a query touches, and each needs a lock. A few hundred are fine. Daily partitions for ten years, with three indexes each, are over 14,000 objects.

:::note
kind: tip
title: DETACH before DROP
text: |
  `ALTER TABLE events DETACH PARTITION events_2025_01 CONCURRENTLY;` takes the part out without holding up the others. Then archive it at leisure as an ordinary table, and drop it.
:::

:::order
prompt: How do you move a large, live table over to partitions?
items:
  - "Create the new, partitioned table beside it"
  - "Write to both"
  - "Copy the old data in portions, month by month"
  - "Compare the counts and sums for each month"
  - "Swap the names in one short transaction"
  - "Keep the old table for a while, then drop it"
why: The same pattern as with every migration. Expand, move over, contract. You can't turn an existing table into a partitioned one with a single command.
:::

:::quiz
questions:
  - q: "events is partitioned by month. Which query opens only one partition?"
    options: ["WHERE user_id = 42", "WHERE kind = 'login'", "ORDER BY user_id LIMIT 1", "WHERE happened_on = '2026-02-10' AND user_id = 42"]
    answer: 4
    why: Only a condition on the key lets the planner leave parts out.
  - q: "Why can't the primary key be only id if the table is partitioned by date?"
    options: ["Primary keys must have two columns", "Each partition can only check uniqueness within itself", "id would be too large", "Dates have to be unique"]
    answer: 2
    why: There's no index across all the partitions. With the partition key in it, equal values necessarily land in the same part.
  - q: "What's usually the strongest reason to partition?"
    options: ["Getting rid of old data quickly and cleanly", "Faster lookups by id", "Fewer indexes", "Easier joins"]
    answer: 1
    why: DROP instead of DELETE. No dead rows, no hours of locks, and disk space is free at once.
:::

:::video
youtube_id: YPorP8BsF_c
title: They Enabled Postgres Partitioning and their Backend fell apart
channel: Hussein Nasser
minutes: 32
why: "A real case in which queries without the key took locks on every partition. Good for getting a feeling for the limits."
:::

:::think
prompt: |
  An online shop has 40 million orders in 8 years. Most queries are "all the orders of customer X" and "order number Y". A colleague wants to partition by year. What do you say?
answer: |
  Neither query contains the year, so each one would have to look in eight places instead of one. 40 million rows with good indexes is comfortable for one table. What about deleting? Orders often have to be kept for years by law, so that argument is weak too. I'd say: "Which problem are we solving?" If the answer is "backups and VACUUM take too long", we can talk again. If it's "queries are slow", I'd like to see a plan first.
:::
