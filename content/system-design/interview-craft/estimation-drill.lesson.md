---
title: Practising estimation
level: beginner
minutes: 13
summary: From "10 million users" to a decision in under two minutes. With a handful of numbers that you know by heart, and one question that you mustn't forget.
outcomes:
  - Convert daily figures into figures per second in your head
  - Name the numbers that are worth learning
  - Draw a conclusion from every estimate
key_points:
  - One day has about 100,000 seconds. One million a day is therefore about ten a second.
  - Round boldly. A factor of two doesn't matter, but a factor of a hundred does.
  - The peak is two to ten times the average.
  - '"So what?" An estimate without a conclusion is wasted time.'
references:
  - {kind: code, title: Napkin math, url: "https://github.com/sirupsen/napkin-math", source: Simon Eskildsen, minutes: 20, why: "The best table of basic figures, measured and explained, plus exercises."}
  - {kind: video, title: "Back-of-the-envelope estimation", url: "https://www.youtube.com/watch?v=UC5xf8FbdJc", source: ByteByteGo, minutes: 8, why: "The method in eight minutes, with examples."}
  - {kind: article, title: Delivery framework, url: "https://www.hellointerview.com/learn/system-design/in-a-hurry/delivery", source: Hello Interview, minutes: 15, why: "With a worthwhile opinion, namely only estimate when the result decides something."}
interview:
  - q: Estimate the bandwidth for 10 million viewers a day, each watching 30 minutes at 3 megabits a second.
    level: beginner
    a: 30 minutes are 1,800 seconds, times 3 megabits makes 5,400 megabits per person, so about 675 megabytes. Times 10 million is roughly 6.75 petabytes a day. Divided by 100,000 seconds it's about 540 gigabits a second on average, more precisely 625. In the evening perhaps three times as much, so nearly 2 terabits. It follows that no single location can deliver this. We need a CDN, and the costs for sending will be the largest item.
  - q: How many servers do you need for 50,000 requests a second?
    level: beginner
    a: I assume that one manages about 1,000 with some logic and a database call, so 50 at full load. I'd run them at 60 to 70% at most, so about 75, and distribute them across three zones so that one may fail, which makes around 110. More important than the exact number is that they keep no state, so that I can simply add some. And I'd say that I'd confirm the 1,000 with a load test.
---
How many piano tuners are there in Chicago?

Nobody knows. But you can work it out: about 3 million people, say one piano per 50, tuned once a year, a tuner manages 1,000 a year … so perhaps 60. That may be 40 or 90. **It certainly isn't 5 or 5,000.**

That's all it's about. You don't want to be exact. You want to know what **kind** of problem you've got.

## The one trick

A day has 86,400 seconds. Say **100,000**. Then all the divisions are child's play:

| Per day | Per second |
|---|---|
| 100,000 | 1 |
| 1 million | 10 (exactly 12) |
| 100 million | 1,000 (exactly 1,160) |
| 10 billion | 100,000 |

Just delete five zeros. The result's 14% too low, and that doesn't matter in the slightest.

:::quiz
questions:
  - q: "50 million users open an app 4 times a day. How many requests a second, on average?"
    options: ["About 20", "About 200", "About 2,000", "About 200,000"]
    answer: 3
    why: "50 × 4 = 200 million. Delete five zeros: 2,000. At the peak perhaps 6,000 to 10,000."
  - q: "Each of the 200 million requests also saves 1 KB. How much is that per year?"
    options: ["About 70 GB", "About 700 GB", "About 7 PB", "About 70 TB"]
    answer: 4
    why: "200 million × 1 KB = 200 GB a day. × 365 ≈ 73 TB. So it no longer fits comfortably on one machine, but in object storage it's nothing special."
:::

## Numbers for the back pocket

You needn't learn many by heart. These are enough:

:::cards
title: What does roughly …?
items:
  - {front: "… one server manage?", back: "1,000 to 10,000 simple requests a second. If a database call's included, rather the lower end."}
  - {front: "… one database manage?", back: "5,000 to 20,000 simple queries a second. Writes fewer, a few thousand."}
  - {front: "… Redis manage?", back: "Around 100,000 simple operations a second per node."}
  - {front: "… a message, a picture, a minute of video weigh?", back: "1 KB. 200 KB to 1 MB. 20 to 50 MB."}
  - {front: "… one round trip take?", back: "In the data centre 0.5 ms. Across an ocean 100 ms. Reading from an SSD 0.1 ms."}
:::

They're orders of magnitude, no more. If the result is just at the limit, say: "That's close, I'd measure it."

## The question afterwards

This is where most people go wrong. They calculate for four minutes, write "2,000 per second" on the board, underline it twice, **and then never mention it again**.

Every number deserves a "so what?".

:::slides
title: The same question, three sizes
nodes:
  n: note 0,1.5 Writes per second
  a: db 7,0 One database
  b: db 7,1.6 One database | plus care
  c: db 7,3.2 Divided
frames:
  - title: "40 a second"
    text: "\"So a single database is more than enough. I won't spend another word on sharding.\" That's a **result**."
    links: ["n ~> a: 40"]
  - title: "4,000 a second"
    text: "\"One still manages that, but not with something expensive on every write. So collect and write in batches, and keep an eye on it.\""
    links: ["n ~> b: 4,000"]
  - title: "400,000 a second"
    text: "\"One doesn't manage that. We have to divide it up, so what do we divide by?\" Now sharding is a consequence and no longer a buzzword."
    links: ["n ~> c: 400,000"]
:::

And if a number decides nothing, **don't calculate it**. For a chat between doctors in one hospital, nobody has to estimate the storage.

:::sort
prompt: What follows from it?
buckets: [One machine is enough, Has to be divided, CDN]
items:
  - {text: "12 writes a second, 400 GB in total", into: One machine is enough, why: "By far. Plus a replica for safety."}
  - {text: "600 Gbit a second of video", into: CDN, why: "A server typically has 10 to 100 Gbit. It has to be close to people."}
  - {text: "300,000 position updates a second", into: Has to be divided, why: "And possibly not into a database at all but into memory."}
  - {text: "2 million static pictures an hour", into: CDN, why: "560 a second. Your server could do it, but why should it?"}
:::

## The peak

The average is a polite lie. People sleep.

- Ordinary app: peak = **2 to 3 times** the average.
- Lunch delivery, evening television: **5 times**.
- Ticket sales, goal in the final: **100 times**, and then averages are useless. Ask what happens in the worst minute.

:::order
prompt: "An estimate in 90 seconds. In which order?"
items:
  - "State the assumption out loud (\"I'll assume 10 million a day\")"
  - "Multiply by what each of them does"
  - "Delete five zeros"
  - "Times three for the peak"
  - "Say what follows from it"
why: "And round at every step. Whoever says 11,574 has lost time and pretends to know something they don't."
:::

:::note
kind: tip
title: Check with the opposite
text: "If you come out with 40 petabytes a day for a chat, something's wrong. Do a quick check: per person that's 400 MB of text a day. Nobody types that much. The commonest mistake isn't arithmetic but three zeros too many, from mixing up MB and GB. Dividing by the number of people uncovers it nearly every time."
:::

:::think
prompt: |
  Do three quick ones, 90 seconds each. (a) A weather app: 30 million people look 5 times a day. (b) A doorbell camera: 1 million devices, 10 clips a day of 5 MB each, kept for 30 days. (c) A school app: 2,000 schools with 500 pupils each, everybody looks at the timetable at 7:30.
answer: |
  **(a)** 150 million a day → 1,500 a second, at the peak 5,000. So what? The weather for a place is the same for everybody, and changes every few minutes. A CDN with 5 minutes' validity takes nearly all of it. Behind it there's hardly anything left to do. The number sounds large, and the system is small.

  **(b)** 10 million clips a day × 5 MB = 50 TB a day, times 30 = 1.5 PB. About 100 uploads a second, that's harmless, but 500 MB a second are coming in, so around 5 Gbit. So what? Straight into object storage, not through your servers. At about 2 cents per GB a month, storage costs 30,000 a month, so 3 cents per device. Does the subscription cover that? The time limit of 30 days is a decision about money.

  **(c)** 1 million pupils. On average over the day, nothing at all. But "everybody at 7:30": if 80% look within ten minutes, it's 800,000 ÷ 600 ≈ 1,300 a second. So what? The average would've said "10 a second" and been completely wrong. Yet it's still easy: a timetable rarely changes, so load it onto the phone in the evening. Then it's there at 7:30 even in the school bus without a network.
:::
