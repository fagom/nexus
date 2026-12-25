---
title: A leaderboard in real time
level: advanced
minutes: 13
summary: '"You''re in place 1,204,318." A question that a database finds surprisingly hard, and a single clever data structure finds easy.'
outcomes:
  - Explain why "which place am I in?" is expensive with an ordinary table
  - Use a sorted set, and know its limits
  - Handle ties, cheats and crashes
key_points:
  - The place is the number of those who are better. Counting them takes long.
  - A sorted set knows the place in a few steps, even with ten million players.
  - The exact place for the top, a percentage for all the others.
  - The board can be thrown away. The truth is in the database of matches.
references:
  - {kind: docs, title: Redis sorted sets, url: "https://redis.io/docs/latest/develop/data-types/sorted-sets/", source: Redis, minutes: 10, why: "The data structure of this lesson, with a leaderboard as its example."}
  - {kind: docs, title: Fast leaderboards with Redis, url: "https://redis.io/solutions/leaderboards/", source: Redis, minutes: 6, why: "Typical variants, such as by week, by friends and by region. From a provider, so read it accordingly."}
  - {kind: docs, title: PostgreSQL window functions, url: "https://www.postgresql.org/docs/current/tutorial-window.html", source: PostgreSQL, minutes: 8, why: "`rank()` in the database. For small lists, that's all you need."}
interview:
  - q: Why is `COUNT(*) WHERE score > mine` slow?
    level: advanced
    a: Even with an index on the score, the database has to walk over all entries that lie above me, because an ordinary B-tree doesn't remember how many entries there are below each branch. For someone in place 5 million, that's 5 million entries per question. A sorted set stores at each jump how many elements it skips, so it can add up the place on the way and needs around 20 steps.
  - q: How do you handle a tie?
    level: advanced
    a: First ask what the game wants. Either both share the place, or whoever got there first is in front. For the second, I pack the time into the score, so that the points are the large part and the small part says how early it was reached. I have to watch out for the precision, since the score in Redis is a floating-point number with 53 bits. If the two don't fit, I keep a separate table for ties at the top.
---
After a running race, a thousand runners stand in the finish area. You ask: *"Which place did I come?"*

If there's no list, somebody has to count: everybody who was faster than you. If you're third, that's quick. If you're 734th, it takes a while.

And now everyone asks, all the time. And everybody's still running.

## Why this is hard

`SELECT count(*) FROM players WHERE score > 4,210`

The index on `score` finds the point at which you are immediately. But the question isn't *where* but **how many are before it**. And for that, the database has to walk over all of them. For a player in the middle of ten million, that's five million steps. For *one* question.

:::bars
title: Steps for "which place am I in?" with 10 million players
unit: steps
caption: "For someone in the middle. The sorted set needs around log₂ of the number."
items:
  - {label: "Count with an index", value: 5000000}
  - {label: "Sorted set", value: 24}
:::

## The express lane

The solution is a list with express lanes, called a **skip list**. Think of an underground railway: the ordinary train stops everywhere. The express stops at every tenth station. Another at every hundredth.

:::slides
title: Which place has 4,210 points?
nodes:
  s: note 0,1.5 Start
  a: panel 4.6,0 9,000 points | skips 1,000
  b: panel 9.2,0 5,000 points | skips 600
  c: panel 9.2,3 4,400 points | skips 40
  m: user 13.6,3 Mia | 4,210
frames:
  - title: "Take the express"
    text: The first jump goes past 1,000 players. That's written on the track, so remember 1,000.
    links: ["s ~> a: +1,000"]
  - title: "Again"
    text: Another jump, 600 more. The next would be too far, so change to a slower train.
    links: ["a ~> b: +600", "b ~> c"]
  - title: "The last few"
    text: "+40, then +3 one at a time. Mia's in place 1,000 + 600 + 40 + 3 + 1 = **1,644**. Four jumps instead of 1,643 steps."
    links: ["s -> a", "a -> b", "b -> c: +40", "c ~> m: +3"]
:::

In Redis this is called a **sorted set**, and a complete leaderboard consists of three commands:

- `ZADD board 4210 mia` – new score
- `ZREVRANK board mia` – which place?
- `ZREVRANGE board 0 9` – the first ten

:::quiz
questions:
  - q: "10 million players, about 100 bytes each. Do you need several servers for it?"
    options: ["Yes, at least ten", "It doesn't fit at all", "Only with SSDs", "No. That's about 1 GB and fits easily into the memory of one"]
    answer: 4
    why: "Always do the sums first. Many designs begin by dividing up something that would fit on a laptop."
:::

## If it does get too large

With 500 million players, or very many changes, one is no longer enough. How do you divide it?

:::compare
title: Dividing a ranking
tabs:
  - label: By player
    text: |
      Spread evenly. But for "which place?" you have to ask **every** part how many there are above 4,210, and add them up.

      Works. The writes are nicely distributed.
  - label: By score
    text: |
      Part 1 has 0–1,000, part 2 1,001–2,000 …

      The place is quick: how many are in the parts above, plus the place in your own. But most players are at the bottom, so it's uneven, and people move between parts.
  - label: Don't divide it
    text: |
      Ask what people **want** to know.

      "Place 48,211,904" helps nobody. "Better than 63%" does.
:::

The third way is usually the right one. Exact places for the first 10,000. For all the others a **percentage**, estimated from a small table: "at 4,210 points, 63% are below you", calculated anew every few minutes. That's 100 rows instead of 500 million.

:::sort
prompt: Exact, or is an estimate enough?
buckets: [Exact, Estimate]
items:
  - {text: "Place 1 to 100, with prize money", into: Exact, why: "Every place matters, and there are only a few."}
  - {text: "Place 3,481,200", into: Estimate, why: "\"Top 35%\" is even the nicer message."}
  - {text: "Me among my 40 friends", into: Exact, why: "Fetch 40 scores and sort them. A trifle, and the list that people like best."}
:::

## Honest points

:::order
prompt: "How do points get on to the board?"
items:
  - "The **game server** says who won, never the player's app"
  - "It's saved as a match with an ID in the database"
  - "The same ID a second time? Ignore it"
  - "The new score goes into the sorted set"
  - "Conspicuous results are checked before they count for prizes"
why: "If the app may say \"I've got 9,999,999 points\", someone will have written a program for it within the hour. And if the match is reported twice, the ID protects against double points."
:::

The board itself lives only in memory. If it's gone, it's rebuilt from the matches in the database, in a few minutes. **You can throw it away, and that's what makes it easy to operate.**

:::cards
title: What always comes later
items:
  - {front: "\"This week\" and \"this season\"", back: "A separate board for each, `board:2026-w52`. A finished match goes into all of them. Old ones expire by themselves."}
  - {front: "Two with 4,210 points", back: "Both the same place, or the earlier one first? Decide it as a rule of the game, and write it down **before** there's prize money."}
  - {front: "Someone was banned for cheating", back: "Remove them, and everybody else moves up. That only works because you have the matches."}
  - {front: "The three above me and the three below me", back: "One command, from my place −3 to +3. The most motivating view there is, because the next goal is within reach."}
:::

:::note
kind: insight
title: Not everybody likes first place
text: "Leaderboards spur on those who are near the top. For all the others, they may be discouraging. Small groups of 30 people with a similar standing, renewed every week, work much better for most. That's how language apps do it, for example. And technically, it makes everything **simpler**, since 30 rows can be sorted by anybody."
:::

:::think
prompt: |
  A company wants a leaderboard for its 300 sales people: revenue this month, live on a screen in the office. An intern suggests Redis with a sorted set. What do you say, technically and otherwise?
answer: |
  Technically: 300 rows. A database query, `rank() over (order by revenue desc)`, takes under a millisecond. Refreshed every 30 seconds, that's live enough for a screen. Redis would be a second place in which the numbers could be wrong. The intern has recognised the right structure, though, and that's worth praising. It's needed from hundreds of thousands onwards.

  More difficult is the question of what's counted. Orders or paid invoices? What about cancellations? A large order in which two people were involved? If bonuses depend on it, there'll be an argument over every row, so agree on it beforehand and link each number to the orders behind it.

  And otherwise: ask what the board is supposed to achieve. Whoever's always at the bottom sees it publicly every day. And whoever wants to climb is no longer pleased to help a colleague. Perhaps there's a better variant: the team's shared goal in large letters, and everybody's own number only for themselves. In some countries, by the way, the works council has a say in such a display. That isn't a technical question, but a good engineer asks it before the screen's hanging on the wall.
:::
