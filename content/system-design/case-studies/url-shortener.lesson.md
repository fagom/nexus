---
title: "Design: a link shortener"
level: intermediate
minutes: 16
summary: The classic to warm up with. Small enough to think through completely, and full of decisions that recur everywhere.
outcomes:
  - Work through a design with the six steps
  - Compare three ways of creating short codes
  - Keep redirects fast and count clicks all the same
key_points:
  - Reading outweighs writing by a hundred to one. So the redirect decides the design.
  - Seven characters from 62 give 3.5 trillion codes. That's enough.
  - Counting clicks doesn't belong in the path of the redirect.
  - Short links attract abuse. Checking and blocking are part of the design.
references:
  - {kind: article, title: System design interview guide, url: "https://interviewing.io/guides/system-design-interview", source: interviewing.io, minutes: 60, why: "Shows how interviewers assess such tasks, with sample conversations."}
  - {kind: docs, title: HTTP caching, url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching", source: MDN, minutes: 20, why: "To understand what a browser remembers about a redirect."}
  - {kind: video, title: "System Design Interview: A Step-By-Step Guide", url: "https://www.youtube.com/watch?v=i7twT3x5yv8", source: ByteByteGo, minutes: 9, why: "The course of such a conversation in ten minutes."}
interview:
  - q: How do you stop someone from listing all the short links?
    level: intermediate
    a: With consecutive codes it would be child's play, so I make them look random, for example by scrambling the counter with a reversible calculation, or by drawing them at random from a large space. In addition, there's a limit per address on codes that don't exist, because whoever's guessing hits thin air nearly every time. But I'd tell users clearly that a short link isn't a password. Truly private content needs a login behind it.
  - q: 301 or 302?
    level: intermediate
    a: 301 means "permanently", and browsers may remember it. Repeat visits are then instant and cost me nothing, but I don't see them any more and can't change or block the target for those people. 302 is temporary, so every click comes by. If counting or blocking matters, and with a shortener it nearly always does, I take 302 or a 301 with a short validity.
---
`https://shop.example/catalogue/spring/shoes?campaign=mail&id=88213` becomes `sho.rt/x7Kp2Qa`.

That sounds like an afternoon's work, and for a hundred users it is one. That's why the task is so popular. Everybody understands it straight away, and there's time left for the interesting part: **why this way and not another?**

We'll go by the six steps you'll meet again in the lesson on the interview.

## Job and numbers

Ask first. Do links expire? Can people choose the ending themselves? Are clicks counted? Let's assume: they live for ever unless the owner deletes them, custom endings are allowed, and clicks are to be counted.

Then the arithmetic. 100 million new links a month, and each is clicked a hundred times on average.

- **Writing:** 100 million ÷ 2.6 million seconds ≈ 40 per second.
- **Reading:** a hundred times that, 4,000 per second. At the peak, perhaps 10,000.
- **Storage:** 500 bytes per link × 1.2 billion a year = 600 GB a year.

:::quiz
questions:
  - q: "What do these numbers tell you?"
    options: ["We need hundreds of database servers", "The storage won't fit anywhere", "Writing is harmless, and reading is easy to cache. The demanding part is speed and reliability when redirecting", "It needs a message queue for writing"]
    answer: 3
    why: "40 writes a second is nothing. If you begin with sharding here, you're solving a problem that you haven't got."
:::

## The code

How do you get `x7Kp2Qa`? With upper and lower case letters and digits, there are 62 characters. Seven of them make 62⁷ ≈ **3.5 trillion** combinations. At 1.2 billion a year, that lasts for nearly three thousand years.

:::compare
title: Three ways of getting a code
tabs:
  - label: Hash of the address
    text: |
      Put the long address through a hash and take the first seven characters.

      The same address always gives the same code. But two **different** ones may collide, so you have to check and move on. And if two customers shorten the same address, they'd share one link, statistics included.
  - label: Random
    text: |
      Roll seven characters and try to insert them. If they're already taken, roll again.

      Simple, impossible to guess. As long as only a tiny part is used up, collisions are extremely rare.
  - label: Counter
    text: |
      Number 125 becomes `21` in base 62.

      Never a collision. But it's **guessable**: after `21` comes `22`. So scramble the number reversibly beforehand.
:::

For this size, "random, with a uniqueness rule in the database" is perfectly good. If you want a counter without a bottleneck, each server fetches a block of a million numbers, as in the lesson on IDs.

A custom ending is just another code. The database decides: insert if it doesn't exist. Whoever comes second gets "already taken".

## The redirect

This is where it counts. Everybody who clicks wants to get to the target, and every millisecond is pure waiting time.

:::slides
title: A click
nodes:
  c: client 0,1.5 Browser
  s: server 4.4,1.5 Redirect
  r: cache 8,0 Cache
  d: db 11.4,1.5 Links | code → address
  q: stream 8,3 Clicks
frames:
  - title: "Look in the cache"
    text: A few links get most of the clicks. The answer is nearly always here, in under a millisecond.
    links: ["c ~> s: x7Kp2Qa", "s ~> r"]
  - title: "Otherwise the database"
    text: One lookup by key. A copy goes into the cache, for an hour.
    links: ["s ~> d: x7Kp2Qa", "s -> r: remember"]
  - title: "Off you go"
    text: "302 and the long address. The browser goes there by itself."
    links: ["s ~> c: 302, over there"]
  - title: "Count alongside"
    text: The click is thrown into a stream, and nobody waits for it. If the counting is down, redirects go on working.
    links: ["s ..> q: click"]
:::

The database needs only one question, "which address belongs to this code?". No joins, no ranges. A key-value store is the natural choice. An ordinary Postgres with a replica manages 4,000 of these a second too, and if your company already runs one, that's a good argument.

:::sort
prompt: Permanent (301) or temporary (302)?
buckets: ["301", "302"]
items:
  - {text: "We want to count every click", into: "302", why: "With 301, the browser remembers the target and doesn't come by any more."}
  - {text: "The company has moved to a new address for good", into: "301", why: "Nothing's counted here, and search engines transfer the ranking."}
  - {text: "We have to be able to block harmful targets at once", into: "302", why: "What's in a million browsers can't be called back."}
:::

## The statistics

"How many clicks per day and country?" The clicks lie in a stream. A small job adds them up per minute and link and writes the totals. If a report is wrong, you recalculate it from the stream.

Do it the other way round for a moment: for every click, `UPDATE links SET clicks = clicks + 1`. Then a link that goes viral has a thousand simultaneous changes to **the same row**. They queue up, and the redirects wait behind them. A figure that nobody looks at in real time would bring down the main thing.

## The bad day

:::cards
title: What if …?
items:
  - {front: "… a link gets a million clicks in a minute?", back: "The cache takes it. For extreme cases, each server keeps the most popular links in its own memory for a few seconds."}
  - {front: "… the database fails?", back: "Redirecting goes on from the cache for the popular links. Reading from a replica covers the rest. Only creating new ones stops, and that's bearable."}
  - {front: "… crooks hide a fake bank page behind it?", back: "It'll happen, on the first day. Check targets against lists of dangerous sites when creating them **and** later, because pages change. A blocked link shows a warning."}
  - {front: "… somebody shortens a short link that leads to itself?", back: "A loop. Reject your own domain as a target."}
:::

:::note
kind: tip
title: What interviewers really look for
text: "Hardly anybody fails at the diagram. People fail because they talk about sharding for 20 minutes without having noticed that 40 writes a second don't need it. Say the number out loud and draw a conclusion from it."
:::

:::think
prompt: |
  Marketing would like links to be edited afterwards: the same code, a new target. What does that change in your design?
answer: |
  The link itself is quickly changed. The copies are the problem. In the cache there's the old target for up to an hour. So when changing it, delete the entry, and shorten the validity to a few minutes as a safety net. In browsers there's nothing as long as you've been using 302. With 301, this wish would be impossible to fulfil, which is a nice example of an early decision that closes doors.

  Then come the questions that aren't technical. Someone shares a link to a recipe, and later the owner redirects it to something nasty. The people who shared it are now vouching for something they've never seen. So check the new target exactly like a new link, keep a history of who changed what and when, and perhaps only allow it for verified customers.

  And the statistics have to know which target a click belonged to. If the event in the stream contains the target, that solves itself.
:::
