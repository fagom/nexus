---
title: Inside a stock exchange
level: staff
minutes: 15
summary: Thousands of orders a second, a strict order, no mistakes and no second chance. And the solution isn't a hundred computers but a single thread.
outcomes:
  - Follow an order through the order book
  - Explain why a single thread wins here
  - Use determinism, that is, the same input gives the same result
key_points:
  - Better price first, and at the same price, whoever was there earlier. That's the entire rule.
  - One sequencer gives every message a number. From then on, everything's decided.
  - A thread that waits for nobody manages millions a second.
  - Whoever processes the same input in the same order comes to the same result. That's how copies and restarts work.
references:
  - {kind: article, title: The LMAX architecture, url: "https://martinfowler.com/articles/lmax.html", source: Martin Fowler, minutes: 35, why: "The famous description of a real exchange with a single thread and 6 million orders a second."}
  - {kind: article, title: LMAX Disruptor, url: "https://lmax-exchange.github.io/disruptor/disruptor.html", source: LMAX, minutes: 30, why: "Why ordinary queues between threads are slow, and what helps instead."}
  - {kind: docs, title: TigerBeetle, url: "https://docs.tigerbeetle.com/", source: TigerBeetle, minutes: 15, why: "A young database for accounts that adopts the same ideas, namely one thread, determinism, replay."}
interview:
  - q: How do you scale the matching?
    level: staff
    a: Not within one security, because there the order is the core. But different securities have nothing to do with each other, so I spread them over several engines, each with its own thread. A single very popular one stays on one, and that manages millions of operations a second if it does nothing but calculate in memory. Everything else, such as checking, recording, distribution of prices, goes before or after it and can be scaled as you like.
  - q: What's dangerous about deterministic replicas?
    level: staff
    a: They all make the same mistakes. If one order triggers a bug and the engine crashes, the copy crashes at the same order. That protects against broken hardware but not against bugs. That's why I check inputs strictly beforehand, can skip a message manually, and test a new version by letting it process the days gone by and comparing the results. Hidden randomness is dangerous too, such as the current time or the order in a hash table. Then the copies drift apart unnoticed.
---
In the old trading hall, there was a man with a book. Whoever wanted to buy or sell called out to him. He wrote down everything, **one after the other**, and when a buyer and a seller matched, he called: "Sold!"

One man. One book. One sequence.

Then came computers, networks, a thousand servers. And how does a modern exchange work? There's **one thread**. And one book. The man was right.

## The book

For each security there are two sides: people who want to buy (*bids*), and people who want to sell (*asks*).

| Buy | Price | Sell |
|---|---|---|
| | 10.03 | 500 |
| | 10.02 | 200 |
| 300 | 10.00 | |
| 800 | 9.99 | |

Between 10.00 and 10.02 there's a gap. Nobody agrees, so nothing's traded.

Now comes: *"Buy 350, at 10.03 at most."*

:::slides
title: An order meets the book
nodes:
  o: user 0,1.5 Buy 350 | max. 10.03
  e: service 5,1.5 Matching
  a: panel 10,0 10.02 | 200
  b: panel 10,1.6 10.03 | 500
  k: panel 10,3.2 10.00 | bids
frames:
  - title: "The best price first"
    text: Who sells most cheaply? 200 pieces at 10.02. Bought. 150 are still missing.
    links: ["o ~> e", "e ~> a: 200"]
  - title: "Then the next one"
    text: At 10.03 there are 500. 150 of them are enough. The order's complete, and 350 are left at 10.03.
    links: ["e ~> b: 150"]
  - title: "Several at the same price"
    text: At 10.03, perhaps three sellers were waiting. The one who was there **first** gets their turn first. Fair, and a law here.
    links: ["e -> b: first come, first served"]
  - title: "No match"
    text: "\"Buy 100 at 9.98.\" Nobody's selling that cheaply. The order's entered in the book and waits, right at the end of its price."
    links: ["o ~> e", "e -> k: enter it"]
:::

*Price before time.* That's the entire rule. In the program it's a sorted list of prices, and at each price a queue.

:::quiz
questions:
  - q: "Two orders at the same price arrive 2 microseconds apart. Why isn't it all right to process them on two servers?"
    options: ["It would then be chance which one goes first, and with it who gets the shares", "It would be too expensive", "Servers can't count microseconds", "It would be all right"]
    answer: 1
    why: "The order **is** the product here. An exchange in which chance decides who was first would be closed by the authorities."
:::

## One gives numbers

The most important part is inconspicuous. At the entrance sits the **sequencer**. It does only one thing: give each incoming message the next number and write it in a log.

*From this moment, everything's decided.* The calculation behind it is only the execution.

:::diagram
title: Everything in single file
nodes:
  g: gateway 0,1.5 Entrances | check
  q: stream 4,1.5 Sequencer | 1, 2, 3 …
  m: service 8.4,0 Matching | a thread
  c: service 8.4,3 Copy | same input
  o: stream 12.6,1.5 Results
links: ["g ~> q", "q ~> m", "q ~> c", "m ~> o", "c ..> o: silent"]
caption: "The copy processes the same messages in the same order, but remains silent. If the first one fails, it's at exactly the same point and begins to speak."
:::

## Why a single thread?

It sounds like something from the 1980s. But think about what several threads do with the same book: they wait. For locks, for each other, for the memory. Passing something from one thread to another costs more than the actual calculation.

A single one that has everything in memory and never waits for anybody can do millions a second. LMAX, a London trading platform, published in 2011 that a single thread managed **six million orders a second**, on an ordinary server.

:::cards
title: What this thread must never do
items:
  - {front: "Ask a database", back: "A millisecond of waiting would be a thousand orders. Everything it needs is in its memory."}
  - {front: "Take a lock", back: "From whom? It's alone."}
  - {front: "Clean up memory", back: "Create all objects beforehand and use them again, so that no pause for tidying up is needed."}
  - {front: "Look at the clock", back: "Surprising, but important. More on that in a moment."}
:::

Everything slow happens **before** it or **after** it: checking whether the customer has enough money, sending confirmations, writing reports. For that you can have as many threads and servers as you like.

## The same again

Now the finest trick. If the thread is **deterministic**, so that the same input always gives the same result, then you don't have to save the book. You save the **inputs**.

:::order
prompt: The computer crashes. How do you get the book back?
items:
  - "Load the last snapshot, for example from last night"
  - "Read all the inputs after it from the log"
  - "Process them again, in the same order"
  - "The book's in exactly the same state as before"
  - "Carry on with the next number"
why: "A copy that's constantly calculating along can even take over immediately. And if there's a dispute, you can recreate yesterday precisely, message by message."
:::

But for this, it really must always give the same result. If the program looks at the clock, the copy sees a different time. If it rolls dice, it rolls something different. So the **time comes with the message**, assigned by the sequencer, and nothing random is allowed.

:::sort
prompt: Allowed in the deterministic core?
buckets: [Allowed, Forbidden]
items:
  - {text: "Time that the sequencer put in the message", into: Allowed, why: "The same for all copies."}
  - {text: "`now()`", into: Forbidden, why: "Different each time and on every computer."}
  - {text: "Going through a hash table in whatever order it has", into: Forbidden, why: "The order can vary from process to process. A nasty mistake, because it nearly always works."}
  - {text: "Whole numbers for prices, in cents or finer", into: Allowed, why: "Floating-point numbers would be both inaccurate and risky."}
:::

:::note
kind: warning
title: Same input, same mistake
text: "Three copies protect against broken hardware. Against a bug, they're no help at all: if order 88,213 brings down the first, it'll bring down the second and third too, a millisecond later. So check strictly at the entrance, and let a new version process old days before it's used, and compare every single result."
:::

## When it's too wild

If prices fall 10% in minutes, the exchange stops trading for a while. That isn't a technical failure but a **circuit breaker** on purpose, so that people can think. Every participant also has limits: a program that sends 50,000 orders a second by mistake is disconnected. In 2012, a trading firm lost over 400 million dollars in 45 minutes because of a faulty release. Since then, nobody laughs about emergency switches.

:::think
prompt: |
  You're not building an exchange, but a platform for auctions: a few hundred bids a second, thousands of auctions at the same time, and at the end there's a rush in the last seconds. What do you take from this lesson, and what not?
answer: |
  **What I take is the order.** For each auction, one place decides in which order bids count. But with a few hundred a second that doesn't need a special thread. A row in the database does it: "set the highest bid to 120 for Mia, **if** it's below 120 and the auction is still running". The database puts them one after another. Different auctions don't disturb each other.

  **And the log.** Every bid is saved, including the unsuccessful ones, with a number and a time from the server. If there's a dispute, you can show exactly what happened. That's worth more than any speed.

  **Not needed:** everything in memory, deterministic copies, microseconds. That would be a lot of effort for a problem that isn't there.

  **The rush at the end** I'd solve by the rules instead of by technology. If a bid comes in during the last 30 seconds, the auction is extended by 30 seconds. Then sniping at the last moment brings nothing, the peak is spread out, and the price is fairer for the sellers too. In a real auction, it's just the same: "going once, going twice …".

  And the time that counts is the server's. The phone's countdown is only decoration, so tell people that.
:::
