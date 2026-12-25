---
title: Unique IDs
level: intermediate
minutes: 12
summary: A number for every order, from a hundred servers at once, without two ever being the same. And why the right choice makes the database faster.
outcomes:
  - Compare counters, UUIDs and time-ordered IDs
  - Take a Snowflake ID apart
  - Say what an ID gives away about your business
key_points:
  - One central counter is simple, and it's a bottleneck and a single point of failure.
  - Random IDs need no coordination, but they scatter new rows all over the index.
  - Time-ordered IDs such as UUIDv7 combine the two. They're a good default today.
  - A sequential number in a web address tells everyone how many orders you have.
references:
  - {kind: docs, title: "RFC 9562: Universally Unique IDentifiers", url: "https://www.rfc-editor.org/rfc/rfc9562.html", source: IETF, minutes: 30, why: "The standard from 2024. Section 5.7 describes version 7, and section 6 the choice."}
  - {kind: article, title: "Goodbye integers. Hello UUIDv7!", url: "https://buildkite.com/resources/blog/goodbye-integers-hello-uuids/", source: Buildkite, minutes: 10, why: "A company describes the way from two numbers for each row to a single time-ordered one."}
  - {kind: article, title: "Herding elephants: lessons learned from sharding Postgres at Notion", url: "https://www.notion.com/blog/sharding-postgres-at-notion", source: Notion, minutes: 18, why: "An example in which IDs that are unique everywhere made splitting up much easier."}
interview:
  - q: Design a service that creates 100,000 unique, sortable IDs a second.
    level: intermediate
    a: I'd avoid a service that's asked for every ID, and let each server create its own. An ID has 64 bits, made of a timestamp in milliseconds, a machine number and a counter within the millisecond. With 10 bits for the machine and 12 for the counter, that's 4,096 per millisecond and machine, far more than needed. Two points need care. Machine numbers have to be unique, so they're assigned when a server starts. And if a clock jumps back, the generator waits or refuses instead of issuing duplicates.
  - q: Which type of key do you use for a new table?
    level: intermediate
    a: If there's one database and the number stays internal, a simple 64-bit counter is small and fast. If IDs are created in several places, or by the client itself before saving, I take UUIDv7. It needs no coordination and is ordered by time, so new rows go to the end of the index. I'd avoid random UUIDs as the primary key of large tables. And if the creation time mustn't be visible outside, I use a separate random ID for public addresses.
---
In the cinema, everybody gets a ticket with a number. There's one roll, one person tears them off, and there are never two the same.

Now a hundred cinemas are to give out numbers, at the same time, and none may ever occur twice. **Do they have to telephone each other for each ticket?**

That's the question behind a tiny field called `id`.

## Three obvious ways, three catches

:::compare
title: Where does the number come from?
tabs:
  - label: One counter
    text: |
      The database counts: 1, 2, 3. Small, readable, sorted.

      **Catch:** everybody has to ask this one place. If you split the database, there are suddenly two counters that both issue 4711.
  - label: Chance
    text: |
      A UUIDv4 is 122 random bits. So many possibilities that two will never coincide in practice. Every device can roll its own.

      **Catch:** completely unsorted. More on that in a moment.
  - label: Blocks
    text: |
      One central place gives each server a block of a thousand numbers. It then uses them up by itself.

      **Catch:** not sorted by time, and after a crash there are gaps. For many purposes, that doesn't matter.
:::

:::quiz
questions:
  - q: "Why are gaps in the numbers usually harmless?"
    options: ["Because databases fill them up", "They aren't harmless", "Because nobody sees them", "They only have to be unique, and nobody relies on them being complete"]
    answer: 4
    why: "An exception is invoice numbers. In some countries they have to be consecutive. Keep a separate number for that, created only when the invoice is issued."
:::

## Why chance is slow

Remember the B-tree from the lesson on indexes. It's sorted. New rows with **rising** IDs all go to the end, onto the same page, which is in memory anyway.

New rows with **random** IDs go anywhere. Each needs a different page. With a small table you don't notice it. With a billion rows, that page isn't in memory, and every insertion first has to fetch one from the disk.

:::diagram
title: Where do the next four rows go?
nodes:
  a: doc 0,0 Page 1
  b: doc 3.2,0 Page 2
  c: doc 6.4,0 Page 3
  d: doc 9.6,0 Page 4
  z: server 0.8,3 Random
  s: server 9.6,3 By time
links: ["z -> a", "z -> b", "z -> c", "z -> d", "s ~> d: all of them"]
caption: "On the right, one page does all the work. On the left, every row touches a different one, and pages split in the middle of the tree."
:::

So the ideal ID would be **ordered roughly by time and still not need a central place**.

## Time at the front, uniqueness behind

In 2010, Twitter published a method called **Snowflake**. It fits everything into 64 bits, as much as an ordinary large integer:

| Part | Bits | What for |
| --- | --- | --- |
| Time in milliseconds | 41 | Sorting, enough for about 69 years |
| Machine | 10 | 1,024 machines don't get in each other's way |
| Counter | 12 | 4,096 IDs per millisecond and machine |

Because the time is at the front, sorting by ID means sorting by time. And because the machine number is included, nobody has to telephone.

:::slides
title: Two servers in the same millisecond
nodes:
  a: server 0,0 Server 7
  b: server 0,3 Server 8
  t: db 10,1.5 Table
frames:
  - title: "Same time, different machine"
    text: "Both create an ID in the same millisecond. The numbers 7 and 8 in the middle keep them apart."
    links: ["a ~> t: time · 7 · 0", "b ~> t: time · 8 · 0"]
  - title: "Same time, same machine"
    text: The second ID in the same millisecond gets counter 1. After 4,096, the server waits for the next millisecond.
    links: ["a ~> t: time · 7 · 1"]
  - title: "The clock jumps back"
    text: Computers' clocks are corrected now and then. If the time is suddenly two milliseconds earlier, old IDs could be created again. A good generator refuses to work until the time has caught up.
    links: ["a ..> t: wait"]
    hot: [a]
  - title: "Two servers with the number 7"
    text: The more frequent mistake. Someone has copied a configuration. The machine numbers must therefore be issued, for example when starting up, and not typed in.
    links: ["a ~> t: time · 7 · 0", "b ~> t: time · 7 · 0"]
    hot: [a, b]
:::

Discord, Instagram and others use close relatives of it.

## The convenient default today: UUIDv7

Since 2024 there's been a standard that combines the two worlds. A **UUIDv7** starts with the time in milliseconds, followed by 74 bits that are mostly random. No machine number, no assignment, and still in order. PostgreSQL has had it built in since version 18.

The price is the size: 16 bytes instead of 8. For most tables, that's irrelevant. With a table of ten billion rows and five indexes, do the sum.

:::sort
prompt: What fits?
buckets: [Counter, UUIDv7, Random]
items:
  - {text: "Internal table in a single database", into: Counter, why: "Small, fast, and nobody else creates numbers."}
  - {text: "App creates entries offline and sends them later", into: UUIDv7, why: "The device needs an ID before it can reach the server."}
  - {text: "Link for resetting a password", into: Random, why: "It must be impossible to guess. A visible time only helps an attacker."}
  - {text: "Events from 200 servers", into: UUIDv7, why: "No coordination, and yet in order."}
:::

## What an ID gives away

You place an order and get number 10,412. A week later you place another, number 10,890. **Now you know that this shop has about 480 orders a week.** Its competitor would like to know that too.

:::cards
title: Small ID, big gossip
items:
  - {front: "`/invoices/10412`: what do you try next?", back: "`/invoices/10413`. If the shop doesn't check permissions, you'll see someone else's invoice. A random ID makes guessing harder, but **only checking permissions solves it**."}
  - {front: "A UUIDv7 in a public profile", back: "Reveals to the millisecond when the account was created. Usually harmless, and sometimes not."}
  - {front: "A 64-bit number in JSON for a browser", back: "JavaScript can only represent whole numbers exactly up to about 9 quadrillion (2⁵³). Larger ones are silently rounded. Send them as **text**."}
:::

:::note
kind: tip
title: Two IDs for one row
text: "If you want both, take a small number inside for relations between tables, and a random public ID outside. It costs an extra index and gives you freedom, because you can change the inside without breaking anybody's links."
:::

:::think
prompt: |
  Two companies merge. Both have a table of customers with the numbers 1 to 500,000. You're to combine them. What goes wrong, and how would it have been with UUIDs?
answer: |
  Every number exists twice, for two different people. So one side has to be renumbered, and with it everything that refers to it: orders, invoices, links in emails, exports at the tax adviser. Things that are outside your database can't be changed any more. In practice, you keep a translation table, "old company B number → new number", for ever.

  With UUIDs you'd simply put the two tables together. There are no duplicates, even though the companies never coordinated. That's the real strength of these IDs: they're also unique beyond the limits of today's system. The same advantage helps you with splitting databases, with offline apps and with copying test data.

  It doesn't solve everything, by the way. Someone who was a customer of both now exists twice, and no kind of ID can recognise that.
:::
