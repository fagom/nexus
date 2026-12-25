---
title: Counting views and likes
level: advanced
minutes: 13
summary: Adding one is the simplest calculation in the world. Until a million people want to do it to the same number at the same time.
outcomes:
  - Explain why one row in the database doesn't bear up
  - Count so that repetition does no harm
  - Decide which number has to be right
key_points:
  - A row can only be changed by one at a time. A viral video breaks that.
  - Collect events, add them up in windows, and write rarely.
  - A like is a fact about a person. The number is only derived from it.
  - Quickly and roughly for display. Slowly and precisely for money.
references:
  - {kind: docs, title: HyperLogLog, url: "https://redis.io/docs/latest/develop/data-types/probabilistic/hyperloglogs/", source: Redis, minutes: 8, why: "Count different people with 12 kilobytes, however many there are."}
  - {kind: article, title: How we built rate limiting capable of scaling to millions of domains, url: "https://blog.cloudflare.com/counting-things-a-lot-of-different-things/", source: Cloudflare, minutes: 15, why: "Counting with a small, known error, at huge scale."}
  - {kind: docs, title: Top-K, url: "https://redis.io/docs/latest/develop/data-types/probabilistic/top-k/", source: Redis, minutes: 6, why: "When you aren't looking for all the numbers but only the largest."}
interview:
  - q: How do you avoid counting twice after a restart?
    level: advanced
    a: The sum and the reading position have to be saved together, or the write has to be repeatable. I give each window a name, for example video 7 at 14:03, and write "the value of this window is 412" instead of "plus 412". If it's calculated again after a crash, it writes the same number to the same place. The total is the sum of the windows. In addition, I keep the raw events for a while, so that I can recalculate everything if there's a bug.
  - q: How do you count different viewers?
    level: advanced
    a: Exactly, by keeping a set of all IDs per video, which becomes expensive with millions. For display I take a HyperLogLog, which needs around 12 kilobytes with an error of just under one percent, and can be merged over days and regions. That's the great advantage, because ordinary counts of different people can't be added together. If something's billed on this basis, I calculate it exactly from the raw events, once a day.
---
A turnstile at a football stadium counts everybody who comes in. If there were only **one**, 60,000 people would queue in front of it.

So there are fifty. Each counts for itself. And at the end, someone adds up fifty numbers.

That's nearly the entire lesson.

## Why one row isn't enough

`UPDATE videos SET views = views + 1 WHERE id = 7`

Harmless. But the database has to do it **one after another**: lock the row, read, add, write, release. If this takes a millisecond, at most 1,000 a second are possible for *this* row. A viral video gets 50,000. The other 49,000 wait and take the connections away from everybody else in the process.

A bigger server doesn't help. It isn't short of computing power. It's **the one row**.

:::slides
title: Three ways of counting
nodes:
  c: crowd 0,1.5 50,000 / s
  s: stream 4.2,1.5 Collecting
  w: worker 8,1.5 Add up
  d: db 11.8,1.5 Counts
frames:
  - title: "All on one row"
    text: Everyone queues up. After a few seconds, the database is busy with nothing but waiting.
    links: ["c ~> d: +1 +1 +1 …"]
    hot: [d]
  - title: "A hundred rows"
    text: Each view picks one of 100 rows at random. When reading, add up 100. **Simple, and often entirely enough.**
    links: ["c ~> d: +1 in row 37"]
  - title: "Collect and add up"
    text: "Views only go into a stream. A worker adds them up for ten seconds, and writes once \"+500,000\"."
    links: ["c ~> s", "s ~> w", "w ~> d: +500,000"]
:::

The third way turns 50,000 writes a second into one every ten seconds. The number lags a little behind. Has anyone ever complained that it said 1,204,388 views and not 1,204,391?

:::quiz
questions:
  - q: "The worker has written +500,000 and crashes before it can note how far it's read in the stream. What happens after the restart?"
    options: ["It reads the same events again and writes +500,000 a second time", "Nothing", "The events are lost", "The database notices it"]
    answer: 1
    why: "\"Plus\" isn't repeatable. \"Set the window 14:03:10 to 500,000\" is. Do it twice, and the same number's still there."
:::

## A like isn't a view

This is where many designs go wrong. It looks the same, a number next to a symbol. But:

- A **view** is an event. It happened. It's over.
- A **like** is a *state*. Mia likes this, until she changes her mind. And she can only like it **once**.

:::compare
title: How do you store it?
tabs:
  - label: View
    text: |
      Append an event to a stream. Add up. Mostly you can forget the individual ones after a while.
  - label: Like
    text: |
      A row `(mia, video7)` with a uniqueness rule. If Mia presses three times, there's one row.

      The **number** is derived from it, and updated via the change events of this table.
  - label: Why not only the number?
    text: |
      Because the heart has to be red when Mia comes back. Because she must be able to take it back. And because you can recount if the number has drifted.
:::

That's the general rule: **save facts, derive numbers.** If a derived number is wrong, you recalculate it. If you *only* have the number, it's wrong for ever.

## How exactly?

:::sort
prompt: How precise does it have to be?
buckets: [Roughly is enough, Has to be right]
items:
  - {text: "\"1.2 million views\" under a video", into: Roughly is enough, why: "It's rounded anyway."}
  - {text: "Views for which the creator is paid", into: Has to be right, why: "Money. Calculated separately, from raw events and after removing bots."}
  - {text: "Mia's own like is visible to her", into: Has to be right, why: "It's a fact about her and not a count."}
  - {text: "\"340 are watching right now\"", into: Roughly is enough, why: "It's changed by the time you've read it."}
:::

So large platforms have **two numbers**. A quick one that's updated constantly, and a checked one that comes hours later, with bots, repetitions and accidental starts removed. On YouTube, you could sometimes watch the number get smaller. That isn't a bug but the second number arriving.

:::note
kind: example
title: What counts as a view?
text: "One second? Thirty? Half of it? Does autoplay count, with the sound off? If Mia watches it five times, is that one or five? Every platform answers differently, and that's why their numbers can't be compared. Decide **before** you build, write it down, and never change it quietly."
:::

## Different people

"How many *people* have seen this?" is harder than "how often?". You'd have to remember everyone who's already been here.

And you can't add up: 1,000 people on Monday and 1,000 on Tuesday aren't 2,000 people. Perhaps they were the same ones.

**HyperLogLog** is a small miracle for this. It doesn't remember the people but only a *trace* of how rare the hash values seen so far were. (If someone tells you they once tossed ten heads in a row, you can guess that they tossed the coin about a thousand times.) 12 kilobytes are enough for billions, with an error of just under 1%. And two of them can be merged, Monday and Tuesday, and the overlap is taken into account.

:::cards
title: The bad day
items:
  - {front: "The worker is an hour behind.", back: "Nothing's lost, it's all in the stream. The number stands still and then jumps. Show the backlog on the dashboard."}
  - {front: "The counter shows 14,002, but there are 13,990 rows.", back: "It happens, over months. A nightly job recounts a sample and corrects it."}
  - {front: "A video goes from 0 to 5 million in an hour.", back: "Add up beforehand on each receiving server. Then only a few sums per second arrive, no matter how popular it is."}
  - {front: "Mia likes it, and the page still shows 0.", back: "Let the app add the one itself, straight away. She sees 1, and the truth follows."}
:::

:::order
prompt: "How do you grow? From simple to laborious."
items:
  - "One row, +1"
  - "Add up in memory for a few seconds, and then write"
  - "Spread it over several rows"
  - "Stream with windows and a checked second number"
why: "The second stage takes 20 lines and is enough for most companies for ever. A crash costs a few seconds of views. If that's bearable, stop there."
:::

:::think
prompt: |
  An online shop displays "12 people are looking at this right now" and "bought 340 times this week". How do you count the two, and what bothers you about it?
answer: |
  **"Looking at it right now"** is a fleeting figure. Each open page sends a sign of life every 30 seconds. In memory, there's a list of visitors with a time for each product, and whoever hasn't reported for a minute drops out. No database, no stream. If the server restarts, the number is right again after a minute.

  **"Bought this week"** comes from the orders. They're facts in the database, and counting once an hour is entirely sufficient. No separate counter that could drift. Cancelled orders have to be deducted.

  What bothers me: whether it's true. In some shops, these numbers are made up, to create pressure. In the EU and elsewhere, that's prohibited as misleading, and even without a law it's a lie to customers. So if it's displayed, it should be real, and that must be verifiable.

  And even a true number can mislead. "12 people" includes bots, and those who left the tab open yesterday. And for a product with one viewer, "1 person is looking at this" is simply Mia herself. So only from a certain number upwards, without bots, and without herself. If you then hardly ever have anything to display, it's an honest answer to the question of whether this feature is useful.
:::
