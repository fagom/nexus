---
title: Dates, text and JSON
level: intermediate
minutes: 12
summary: The three kinds of data that look harmless and cause the oddest reports. Which day is it, anyway, and for whom?
outcomes:
  - Store points in time so that they're right in every time zone
  - Group by day without shifting orders into the wrong one
  - Decide when JSON is a good idea in a table, and when it isn't
key_points:
  - Store instants as timestamptz. Convert to a local time zone only when displaying or grouping by day.
  - "\"Per day\" always needs an answer to \"in which time zone?\""
  - JSONB suits data whose shape varies. What you filter, join or check belongs in columns.
  - A future appointment is a local time plus a place, and not an instant.
references:
  - {kind: docs, title: Date/time types, url: "https://www.postgresql.org/docs/current/datatype-datetime.html", source: PostgreSQL docs, minutes: 19, why: "What timestamptz really stores, and what it doesn't."}
  - {kind: docs, title: JSON types, url: "https://www.postgresql.org/docs/current/datatype-json.html", source: PostgreSQL docs, minutes: 20, why: "json against jsonb, the operators, and indexes on them."}
  - {kind: article, title: "Don't do this", url: "https://wiki.postgresql.org/wiki/Don%27t_Do_This", source: PostgreSQL wiki, minutes: 18, why: "The section on dates explains why timestamp without a time zone is so rarely right."}
interview:
  - q: The daily revenue in your report differs from the finance team's. What do you check first?
    level: intermediate
    a: The time zone in which the day is cut. If I group in UTC and finance in Indian time, five and a half hours of each day land on the neighbouring one. Totals over a month are nearly the same and individual days aren't, which is a typical sign. After that I'd compare which statuses are counted.
  - q: When would you use a JSONB column?
    level: intermediate
    a: For data whose shape I don't control or that varies, such as a payment provider's raw reply or the properties of very different products. Anything I filter by regularly, join on or need to guarantee becomes a proper column. JSON has no foreign keys, and a typo in a key goes unnoticed.
---
An order comes in on 2 March at 23:30 in London. In Pune it's already 5 in the morning, on 3 March. In which day's revenue does it belong?

That isn't a trick question. It's *the* question behind half of all reports that don't agree.

## One instant, many clocks

`timestamptz` stores an **instant**: a point on the world's timeline. The name is misleading, since no time zone is stored. When reading, Postgres converts it into the zone you ask for.

```sql
SELECT '2026-03-02 23:30+00'::timestamptz AT TIME ZONE 'Asia/Kolkata';
-- 2026-03-03 05:00:00
```

:::slides
title: The same instant
nodes:
  ev: clock 0,1.6 Order | one instant
  db: db 3.8,1.6 timestamptz | stored as UTC
  lon: user 8,0 London | 2 March, 23:30
  pun: user 8,1.6 Pune | 3 March, 05:00
  nyc: user 8,3.2 New York | 2 March, 18:30
frames:
  - title: Storing
    text: "Whatever zone the time arrives in, an instant is stored."
    links: ["ev ~> db"]
  - title: Displaying
    text: "Three people look at the same order. They see three clock times, and even two different dates. All of them are right."
    links: ["db ~> lon", "db ~> pun", "db ~> nyc"]
:::

A plain `timestamp` leaves the zone out. It says "23:30" but not where. If the server moves, or two services assume different things, nobody can put it right afterwards.

## Per day, but whose?

```sql
SELECT (ordered_at AT TIME ZONE 'Asia/Kolkata')::date AS day,
       count(*)
FROM orders
GROUP BY day
ORDER BY day;
```

The order matters: **first** convert, **then** cut down to the date. If you write `ordered_at::date`, the zone of the current connection decides. That may be a different one on your laptop from the one on the server, and suddenly the same query gives two results.

:::note
kind: tip
title: Write it beside the number
text: |
  "Revenue on 2 March (Indian time)". Four words that save a whole meeting.
:::

## Calculating with calendars

```sql
date '2026-01-31' + interval '1 month'                     -- 28 February
date_trunc('month', now())                                 -- start of this month
now() - interval '7 days'                                  -- a week ago
date_trunc('week', date '2026-04-02')                      -- Monday, 30 March
```

A month isn't a fixed length, and neither is a day: where clocks change, there's one with 23 hours and one with 25. `interval '1 day'` takes that into account, and `interval '24 hours'` doesn't. Which one is right depends on whether you mean "the same time tomorrow" or "in 24 hours".

:::sort
prompt: How do you store it?
buckets: [timestamptz, date, Local time and place]
items:
  - {text: "When a payment arrived", into: timestamptz, why: "An instant in the past. It happened once, everywhere at the same moment."}
  - {text: "A birthday", into: date, why: "No clock time, no zone. Otherwise somebody will turn a day younger when travelling."}
  - {text: "A dentist's appointment in Oslo in eight months, at 9", into: Local time and place, why: "If the clock-change rules are altered, it's still at 9 in Oslo. The instant changes, the appointment doesn't."}
  - {text: "When a login expires", into: timestamptz, why: "A definite point on the timeline."}
  - {text: "A public holiday", into: date, why: "It begins at midnight wherever you happen to be."}
:::

The third one surprises many people. For the future, "9 o'clock in Oslo" is the truth, and the instant is only worked out from it.

## Text

Three small things that come up all the time:

- Comparison is exact. `'Asha@x.com'` and `'asha@x.com'` are different. If you want them to be the same, compare `lower(email)`, and put a unique index on `lower(email)` too, so that nobody signs up twice.
- `trim(name)` removes spaces at the edges, which got there by copying.
- `split_part('a@b.com', '@', 2)` gives `b.com`, and `string_agg(name, ', ')` joins the texts of a group together.

## JSON in a table

Postgres can store and search whole JSON documents. Use `jsonb`, not `json`: it's stored ready for reading and can be indexed.

```sql
SELECT details ->> 'size'                          -- as text: M
FROM products
WHERE details @> '{"tags": ["sale"]}';             -- contains this
```

It's tempting to put everything in there. Then you never have to change a table again. You pay later:

:::compare
tabs:
  - label: A good fit
    text: |
      - The raw reply from a payment provider, kept in case of questions
      - Properties that only some products have: sleeve length, wattage, pages
      - Settings that only one part of the program reads as a whole
  - label: Better as a column
    text: |
      - Everything you filter, sort or join by
      - Everything that must be there or has fixed values
      - Everything that points to another table

      In JSON, no one notices that half the rows say `"color"` and the other half `"colour"`.
  - label: The middle way
    text: |
      Common properties as columns, the rest in one `details jsonb`. If a property turns out to be important, it moves into a column of its own. That isn't a failure. It's exactly how it's meant to work.
:::

:::quiz
questions:
  - q: "Your shop is in India, and the server runs in UTC. How do you count orders per day?"
    options: ["ordered_at::date", "date_trunc('day', ordered_at)", "(ordered_at AT TIME ZONE 'Asia/Kolkata')::date", "Set the server's clock five and a half hours ahead"]
    answer: 3
    why: First into local time, then cut. The first two use the connection's zone, which may be anything.
  - q: "What does a timestamptz column store about the time zone in which a value was entered?"
    options: ["Nothing. It stores the instant only", "The name of the zone", "The difference from UTC", "The user's country"]
    answer: 1
    why: The value is converted and the original zone is lost. If you need it, for example to show the traveller's local time, store it in a column of its own.
:::

:::think
prompt: |
  A weekly email should reach every customer on Monday at 8 in the morning, their time. What do you have to store, and when do you work out the instant?
answer: |
  For each customer the **name** of the time zone, such as `Asia/Kolkata`, and not "+5:30", since the difference changes in many places over the year. You work out the instant each week anew, shortly beforehand: next Monday, 8 o'clock, in this zone. If you store fifty-two instants in advance, half of them will be an hour out after the clocks change.
:::
