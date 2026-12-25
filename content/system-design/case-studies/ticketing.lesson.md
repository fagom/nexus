---
title: "Design: ticket sales"
level: advanced
minutes: 16
summary: 50,000 seats, two million people, one second. Every seat may be sold exactly once, and the page mustn't collapse. And it should feel fair too.
outcomes:
  - Reserve seats with an expiry time, without selling twice
  - Keep a rush away from the core using a waiting room
  - Separate what has to be exact from what may be approximate
key_points:
  - Two million want something, and 50,000 can get it. The design is about how you treat the other 1.95 million.
  - A reservation is a conditional write with an expiry time.
  - The seating plan may be a few seconds out of date. Only the click on a seat has to be exact.
  - The waiting room lets in only as many as the core can cope with.
references:
  - {kind: docs, title: "PostgreSQL SELECT, the locking clause", url: "https://www.postgresql.org/docs/current/sql-select.html", source: PostgreSQL, minutes: 10, why: "Here you find FOR UPDATE and SKIP LOCKED, which give two buyers two different seats."}
  - {kind: article, title: Building a waiting room on Workers and Durable Objects, url: "https://blog.cloudflare.com/building-waiting-room-on-workers-and-durable-objects/", source: Cloudflare, minutes: 20, why: "How you count and let people in worldwide, without every counter being exact."}
  - {kind: article, title: Using load shedding to avoid overload, url: "https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/", source: Amazon Builders' Library, minutes: 25, why: "The reason why a waiting room is better than hope."}
interview:
  - q: How do you prevent a seat from being sold twice?
    level: advanced
    a: There's one row per seat with a state. Reserving is a conditional change, set to held for Mia until 8:10 if it's free or the hold has expired. The database guarantees that only one such change succeeds. When paying, I check in the same transaction whether Mia's hold is still valid and then set it to sold. The seating plan people see is only a copy and may be wrong. The truth is this one row.
  - q: How do you deal with bots that buy everything up?
    level: advanced
    a: No single measure is enough. At the entrance, a login with a confirmed account and a limit per account, card and address. In the waiting room, the order of those who were there before the start is drawn at random, so that being a millisecond faster brings nothing. In addition, conspicuous patterns are checked before payment. The strongest means aren't technical, namely tickets in someone's name, and resale only via our own platform at the original price. That makes it not worthwhile.
---
A baker has the last ten rolls. A thousand people are standing outside.

If he opens the door, ten people get rolls, and the shop window gets broken. If he goes out and says: "Form a queue, I'll let five in at a time", ten people also get rolls. **And tomorrow there's still a bakery.**

Selling concert tickets is this bakery, with two million people at the door at 10:00:00.

## Two problems, not one

:::sort
prompt: What has to be exact, and what may be approximate?
buckets: [Exact, Approximate]
items:
  - {text: "Who's sold seat A12", into: Exact, why: "Two people on one seat means an argument in the hall."}
  - {text: "Which seats are shown as free in the plan", into: Approximate, why: "If it's three seconds old, somebody clicks on a seat that has gone and gets a friendly message."}
  - {text: "\"You're number 41,208 in the queue\"", into: Approximate, why: "An estimate is enough. But it should fall and never rise."}
  - {text: "How much money was charged", into: Exact, why: "It's a payment, with everything you've learned about that."}
:::

That's a relief. The exact part is **tiny**: 50,000 rows, each changed a few times. A single ordinary database can do that. All the rest is there to protect this one.

## A seat, held for ten minutes

Mia chooses A12, and then has to type in her card. In the meantime nobody else may have it. But if she shuts the laptop and goes to bed, it has to become free again.

:::slides
title: The life of a seat
nodes:
  m: user 0,0 Mia
  b: user 0,3 Ben
  s: service 4.8,1.5 Sales
  d: db 9.8,1.5 Seat A12 | free
frames:
  - title: "Hold it"
    text: "\"Set A12 to *held for Mia until 10:12*, **if** it's free.\" It works. One row changed."
    links: ["m ~> s: A12", "s ~> d: hold, if free"]
  - title: "Ben is a moment too late"
    text: The same command, but the condition is no longer true. No row changed. Ben sees "just taken" and the plan is refreshed.
    links: ["b ~> s: A12", "s -> d: hold, if free", "s -> b: just taken"]
    hot: [b]
  - title: "Mia pays"
    text: "In one transaction: is the hold still hers and still valid? Then *sold*."
    links: ["m ~> s: paid", "s ~> d: sold to Mia"]
  - title: "Or Mia goes to bed"
    text: At 10:12, the hold is over. Nobody has to clear it up. The next condition is "free **or expired**", and Ben gets it.
    links: ["b ~> s: A12", "s ~> d: hold, if free or expired"]
:::

The last picture contains a small trick: **no cleaning job is needed.** The expiry time is part of the question. A job that tidies up is only cosmetics, for the display.

:::quiz
questions:
  - q: "Mia's hold expires at 10:12. At 10:11:58 she presses \"pay\", and the bank needs 5 seconds. What now?"
    options: ["Extend the hold as soon as the payment begins, so that she has a few minutes more", "Bad luck, the seat is gone", "Charge the money and check later", "Two people get the seat"]
    answer: 1
    why: "The transition to payment is itself a conditional write, \"from held to being paid, until 10:17\". If the payment comes after the end all the same, and the seat's gone, it has to be refunded automatically. This case will occur."
:::

And if somebody wants "any four together"? Then the system chooses. Two processes that are searching at the same time shouldn't fight over the same rows. Postgres has a fitting command for it, `FOR UPDATE SKIP LOCKED`: *"Give me free ones, and skip those that somebody else is just looking at."*

## The waiting room

Now the two million. If all of them press at once, not even the fastest seating plan will help. So they aren't let in to begin with.

:::slides
title: Out into the queue
nodes:
  c: crowd 0,1.5 2 million
  e: cdn 4,1.5 Waiting room | at the edge
  g: gateway 8,1.5 Admission
  s: service 11.8,1.5 Sales
frames:
  - title: "Before the start"
    text: Whoever arrives before 10:00 is waiting in the same room. A simple page from the CDN that can bear any number.
    links: ["c ~> e"]
  - title: "10:00, the draw"
    text: Everybody who's there gets a **random** place. Being quicker by a millisecond brings nothing, and neither does a bot with a fast line.
    links: ["e -> e: draw places"]
  - title: "In portions"
    text: Admission lets in as many as the sales department can cope with, for example 500 a minute, each with a signed ticket valid for 15 minutes.
    links: ["e ~> g: 500 / min", "g ~> s"]
  - title: "Adapt"
    text: If the sales system gets slower, fewer are let in. If many leave without buying, more. If it's sold out, everybody's told straight away.
    links: ["g ~> s", "s -> g: slower, please"]
:::

This has turned a rush into an even stream. Behind it, everything's boring, and that's exactly what you want.

The pages in the waiting room ask every few seconds "is it my turn?". With two million, that's a lot, so the interval becomes longer the further back somebody is. Whoever's at place 900,000 doesn't have to ask every five seconds.

:::note
kind: insight
title: Honesty is a function
text: "People put up with queues. What they don't put up with is uncertainty. \"You're at place 41,208, there are 50,000 tickets, and it'll take about 40 minutes\" is a good message. \"You're at place 900,000, and there probably won't be any left\" is too, even if it's sad. A loading circle that turns for an hour is an insult."
:::

## Fair?

:::cards
title: What would you do?
items:
  - {front: "A bot opens 5,000 windows in the waiting room.", back: "One place for each logged-in account, not for each window. Accounts must be older than the announcement."}
  - {front: "One person buys 40 tickets.", back: "A limit per account **and** per card and address. Check it when paying, on the server."}
  - {front: "Tickets appear for ten times the price five minutes later.", back: "Names on tickets, and resale only through your own exchange at the original price. Technology alone can't solve it."}
  - {front: "Mia's computer crashes at place 300.", back: "Her place belongs to her account and not to the window. She logs in and is at place 280."}
:::

## The bad day

:::order
prompt: "It's 10:03, and everything's getting slow. What do you do, in this order?"
items:
  - Reduce admission straight away
  - Look at where it's stuck
  - Switch off extras, such as the 3D view of the hall and recommendations
  - Tell the people in the waiting room what's going on
  - Fix the cause, and open up slowly again
why: "Reducing admission first costs nothing and buys you time to think. Nobody loses their place."
:::

And the payment provider? Two hundred payments a second may be fine for you, but not for them. **The slowest point behind the door determines how many people come through it.** Talk to them a week earlier.

:::think
prompt: |
  A city sells 200 places in swimming courses for children, online, on one Saturday at 8 a.m. 4,000 parents are at the ready. Last year it was sold out after 40 seconds, the page crashed twice, and there were complaints because "only those with fast internet" got a place. What do you suggest?
answer: |
  You could build the waiting room. But first ask **why it has to be a race at all**. The goods aren't running away, and the parents don't need to know within seconds. Here, a **draw** is the better design: register for a week, up to three wishes per child, and on Sunday evening lots are drawn. The places are assigned overnight by a small program, and those who miss out go on the waiting list.

  Suddenly, all the technical problems have gone. 4,000 registrations in a week are nothing. No crash, no fast internet, nobody has to get up at 8 on a Saturday. And it can be made fairer: children who missed out last year first, or a share for families with little money. No race can do that.

  Details that still count: one registration per child, checked. The draw should be traceable, for example with a published random number. Confirmation within three days, or else the place goes to the next one.

  The lesson behind it: the rush was a **decision** and not a law of nature. Before you build technology for a million simultaneous people, ask whether they have to come at the same time.
:::
