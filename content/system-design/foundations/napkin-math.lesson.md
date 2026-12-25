---
title: Napkin maths
level: beginner
minutes: 14
summary: Estimate traffic, storage and bandwidth in two minutes, and let the numbers decide what kind of system you're building.
outcomes:
  - Turn "ten million users" into requests per second
  - Estimate storage and bandwidth with round numbers
  - Use the result to rule out designs
key_points:
  - A day has about 100,000 seconds. So one million a day is about 10 per second.
  - Round boldly. You're looking for the number of zeros, not the last digit.
  - Plan for the peak, not the average, and don't forget copies.
  - An estimate that doesn't change a decision was a waste of time.
references:
  - {kind: code, title: Napkin math, url: "https://github.com/sirupsen/napkin-math", source: Simon Eskildsen, minutes: 20, why: "A table of measured base numbers, and techniques for calculating with them."}
  - {kind: article, title: Latency numbers every programmer should know, url: "https://colin-scott.github.io/personal_website/research/interactive_latency.html", source: Colin Scott, minutes: 5, why: "The famous list with a slider for the year. See what has become faster and what hasn't."}
  - {kind: article, title: IO devices and latency, url: "https://planetscale.com/blog/io-devices-and-latency", source: PlanetScale, minutes: 15, why: "Animated comparison of memory, disks and network storage. The differences become something you can feel."}
interview:
  - q: How many requests per second does a service with 50 million daily users get?
    level: beginner
    a: I need one assumption, how often each user calls it. Say 20 requests a day. That's a billion a day. A day has about 100,000 seconds, so that's 10,000 per second on average. Consumer traffic isn't spread evenly, so I'd plan for two to three times that at the peak, around 30,000. I'd say the assumption out loud, because it matters more than the arithmetic.
  - q: Why estimate at all in an interview, when the numbers are invented anyway?
    level: intermediate
    a: Because the order of magnitude rules out designs. 50 writes a second fit on one database, and 500,000 don't. Two terabytes fit on one disk, and two petabytes need a different kind of storage. The estimate tells me which part is hard, so I can spend the time there. If a number wouldn't change anything, I don't calculate it.
---
"Design an app for sharing photos."

You could start drawing boxes straight away. But how many? One server or a thousand? You don't know yet, because the prompt lacks something: **a size**.

Two minutes of rough arithmetic supply it. No calculator, just a few round numbers.

## The most useful number

A day has 86,400 seconds. Make it **100,000**. It's wrong by 16%, and it makes everything easy:

> **1 million per day ≈ 10 per second.**

From there you only move zeros. 100 million a day are 1,000 a second. A billion are 10,000.

:::quiz
questions:
  - q: "A service sends 300 million messages a day. About how many is that per second?"
    options: ["300", "3,000", "30,000", "300,000"]
    answer: 2
    why: "300 times one million a day, so 300 times 10. The exact value is 3,472. For a decision, that's the same thing."
  - q: "Why is it all right to be wrong by 16%?"
    options: ["Because interviewers don't check", "Because servers are cheap", "It isn't all right", "Because the assumptions are far less certain than that, and you only want the order of magnitude"]
    answer: 4
    why: "Whether each user uploads one photo or two changes the result by 100%. Precision after that point is an illusion."
:::

## Four steps with an example

Assumptions first, and say them out loud: **10 million people a day**. One in five uploads a photo. Everybody looks at 50. A photo has 2 MB, and the small version in the feed 200 KB.

:::slides
title: Our photo app in four sums
nodes:
  u: crowd 0,1.5 10 million | per day
  a: server 5,1.5 App
  d: db 10.4,0 Details
  o: blob 10.4,3 Photos
frames:
  - title: "Writes"
    text: "One in five of 10 million is 2 million uploads a day. That's **20 per second**. One ordinary database smiles at that."
    links: ["u ~> a: 20 per second", "a -> d"]
  - title: "Reads"
    text: "10 million × 50 photos is 500 million a day. That's **5,000 per second**, 250 times as many as writes. So reading is the problem."
    links: ["a ~> u: 5,000 per second"]
  - title: "Storage"
    text: "2 million × 2 MB is 4 TB a day, so about **1.5 PB a year**. That doesn't belong in a database. It needs storage built for files."
    links: ["a ~> o: 4 TB per day"]
  - title: "Bandwidth"
    text: "5,000 a second × 200 KB is **1 GB per second**. No single server should send that. A CDN should."
    links: ["o -> a", "a ~> u: 1 GB per second"]
    hot: [o]
:::

Look at what's just happened. Four lines of arithmetic, and the shape of the system is there: a small database for the details, file storage for the photos, and a CDN because of the many reads. **The numbers have done the designing.**

## The peak and the copies

Two things are forgotten in nearly every estimate.

**People sleep.** Traffic isn't spread evenly over the day. For an ordinary app, multiply the average by two or three. For events such as ticket sales, forget the average altogether and ask how many people press the button in the first minute.

**Data exists several times.** Usually there are three copies, plus indexes and backups. 4 TB a day quickly becomes 12.

:::sort
prompt: What do you size this with?
buckets: [The average, The peak]
items:
  - {text: "Number of servers for the evening", into: The peak, why: "If they're missing at 8 p.m., it doesn't help that they're idle at 4 in the morning."}
  - {text: "Storage for the next year", into: The average, why: "Storage adds up. It doesn't matter at what time something arrived."}
  - {text: "The monthly bill, if you scale up and down", into: The average, why: "You pay for what you use, over the whole month."}
  - {text: "Database connections", into: The peak, why: "They have to be enough at the worst moment."}
:::

## Numbers worth knowing

You don't have to know many by heart. What matters are the **gaps** between them.

:::bars
title: How long does it take to get there?
unit: µs
caption: "Rounded, usual orders of magnitude. Reading from memory takes about 0.1 µs, too short to be visible here."
items:
  - {label: "Small read from a local SSD", value: 100}
  - {label: "Round trip in the data centre", value: 500}
  - {label: "Seek on a hard disk", value: 5000}
  - {label: "Round trip across the Atlantic", value: 80000}
:::

From these follow a few rules of thumb:

- Memory is about a thousand times faster than an SSD. That's why caches exist.
- One question to a server next door costs little. **A hundred in a row** cost 50 milliseconds.
- Across an ocean, every single question counts.

:::cards
title: Sizes to get a feeling for. Guess first.
items:
  - {front: "A chat message", back: "About 100 bytes of text. With sender, time and IDs, count on **1 KB**, generously."}
  - {front: "A photo from a phone", back: "About **2 to 5 MB**. A small version for a list has 100 to 200 KB."}
  - {front: "One minute of HD video", back: "At 5 megabits a second, about **40 MB**."}
  - {front: "1 billion rows of 1 KB each", back: "**1 TB.** It fits on a single modern disk. \"A billion\" sounds larger than it is."}
:::

:::note
kind: warning
title: Bits and bytes
text: "Networks are sold in **bits**, and files are measured in **bytes**. There are eight bits in a byte. A line with 10 gigabits a second carries 1.25 gigabytes. It's the most common mistake in these sums, and it's worth a factor of eight."
:::

## What for?

An estimate is finished when it **decides** something. Go through these questions:

:::compare
title: What a number tells you
tabs:
  - label: Writes
    text: |
      Up to a few thousand a second, one good database will usually do.

      Clearly above that, you have to split the data. That's a big step, so don't take it without a number.
  - label: Reads
    text: |
      Far more reads than writes? Then copies and caches help.

      About as many of both? Then a cache won't save you.
  - label: Storage
    text: |
      A few terabytes fit in a database. Hundreds of terabytes of pictures or videos belong in file storage.
  - label: Bandwidth
    text: |
      Over a few gigabits a second? Then a CDN is part of the design, and of the bill.
:::

If your sum doesn't change the design, leave it out. Nobody needs to know how many bytes the user names take up.

:::video
youtube_id: UC5xf8FbdJc
title: "Back-Of-The-Envelope Estimation / Capacity Planning"
channel: ByteByteGo
minutes: 8
why: "Goes through another example step by step."
:::

:::think
prompt: |
  A company wants to record the position of 200,000 delivery vans, every 5 seconds, 10 hours a day. A message has 100 bytes. Estimate writes per second and storage per year. What does that tell you about the design?
answer: |
  **Writes:** 200,000 ÷ 5 = 40,000 per second. That's the demanding number. A single ordinary database will struggle if every message is written individually.

  **Storage:** 10 hours are 36,000 seconds, so 7,200 messages per van a day. Times 200,000 that's about 1.4 billion messages, times 100 bytes about 144 GB a day. For 300 working days, roughly 43 TB a year, and about three times that with copies.

  **What follows:** collect messages in a queue and write them in batches, instead of one by one. And ask what's needed. For the map, only the latest position of each van counts, and that's 200,000 small entries, 20 MB in memory. For the history, one position a minute might be enough after a week. The question "do we have to keep all that?" is often worth more than a bigger database.
:::
