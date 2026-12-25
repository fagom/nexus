---
title: "Numbers to know by heart"
level: staff
minutes: 25
summary: "Twenty-five numbers are enough. Time, throughput, money, availability and AI, measured on hardware from 2026. And above all what follows from each one, because a number without a \"so\" is only trivia."
outcomes:
  - Name the order of magnitude of every step between processor and ocean
  - Say in one sentence why something belongs in memory, on an SSD or in object storage
  - Convert availability into minutes, and tokens into money
  - Notice that a design is too big for its load
key_points:
  - Learn levels and not digits. A factor of two never decides anything.
  - Inside a data centre, a network round trip costs about as much as reading from an SSD.
  - Memory costs about a hundred times as much as object storage.
  - The most expensive thing in the cloud is often the way out of it.
  - One modern machine can do far more than most designs give it credit for.
references:
  - {kind: code, title: napkin-math, url: "https://github.com/sirupsen/napkin-math", source: Simon Eskildsen, minutes: 32, why: "The source for most of the numbers here. Measured rather than copied, and updated in 2026."}
  - {kind: docs, title: Numbers Every Programmer Should Know By Year, url: "https://colin-scott.github.io/personal_website/research/interactive_latency.html", source: Colin Scott, minutes: 6, why: "Move the slider, and see what's got faster over the decades, and what hasn't."}
  - {kind: docs, title: Availability table, url: "https://sre.google/sre-book/availability-table/", source: Google SRE Book, minutes: 2, why: "Nines converted into minutes."}
  - {kind: docs, title: Claude pricing, url: "https://platform.claude.com/docs/en/about-claude/pricing", source: Anthropic, minutes: 10, why: "Prices per million tokens. They change often, so look before each interview."}
  - {kind: article, title: Numbers to Know for System Design Interviews, url: "https://www.hellointerview.com/learn/system-design/core-concepts/numbers-to-know", source: Hello Interview, why: "How much a modern machine can do. The beginning is free to read."}
interview:
  - q: Does the data fit on one machine?
    level: staff
    a: Far more often than people think. Today you can rent machines with hundreds of processor cores, terabytes of memory and tens of terabytes of SSD. So with 2 TB of data and 5,000 queries a second, I'd begin with one large database and replicas, and not with partitions. I'd partition when writes, or the time for backup and recovery, become too much for one machine. I still need a second one for failure, but that's a different reason, and it leads to a much simpler design.
  - q: Memory, SSD or object storage?
    level: advanced
    a: I look at how often it's read and how long somebody may wait. Per gigabyte and month, memory costs around 2.50 dollars, SSD 15 cents, object storage 2 cents. The first answers in under a microsecond, the second in about 200 microseconds, the third in 50 to 100 milliseconds. So the small part that's constantly being read goes into memory, the active part onto SSD, and everything goes into object storage as the truth. If only 5 percent is really active, this costs a fraction of keeping it all in memory.
---
Someone asks a cook how much salt goes into the soup. They don't say "4.7 grams". They take a pinch, and it's right.

You need this feeling for systems. *"One terabyte in memory? That's a few thousand dollars a month. For a list that nobody looks at? No."* This takes three seconds, and changes the design.

You already know the small set from *Practising estimation*. Here's the large one, with what follows from it. The figures for time and money come from the **napkin-math** project. It measures them on current cloud machines, last in 2026. All of them are rounded, and list prices for large customers are lower.

## 1. Time: five levels

:::bars
title: How long does it take?
unit: " μs"
caption: "Rounded, according to napkin-math 2026. The object store takes over 300,000 times as long as memory."
items:
  - {label: "Reading from memory", value: 0.15}
  - {label: "Database query by key, without the network", value: 40}
  - {label: "Reading from an SSD", value: 200}
  - {label: "Round trip, same data centre", value: 250}
  - {label: "Round trip, neighbouring data centre", value: 1000}
  - {label: "Object storage", value: 50000}
  - {label: "Across the Atlantic", value: 100000}
:::

Five levels to remember:

1. **Memory:** nothing. Under a microsecond.
2. **SSD and network nearby:** a quarter of a millisecond.
3. **Neighbouring data centre, network disk:** one millisecond.
4. **Object storage, across a continent:** 50 milliseconds.
5. **Across an ocean:** 100 to 200 milliseconds.

And **so**?

:::cards
title: What follows from it
items:
  - {front: "Network and SSD are equally fast", back: "So a cache on another computer isn't faster than a local SSD because of the medium. It's worthwhile if it saves you calculating, or if several share it."}
  - {front: "The database isn't slow, the way to it is", back: "A query by key takes 40 μs of work, and the round trip 250. A hundred single queries one after another are 30 ms. One query for a hundred keys is less than one."}
  - {front: "Three data centres cost one millisecond", back: "Waiting until a second data centre in the same region has the data costs about 1 ms per write. That's nearly always worth it. Across regions it's 50, so you have to ask."}
  - {front: "Nobody beats the speed of light", back: "Europe to America is 100 ms, whatever you buy. Three round trips are 300, and the user notices. So fewer trips, or data nearby."}
:::

## 2. Throughput: how long for one terabyte?

This is the question for backups, rebuilding and moving.

:::bars
title: Reading 1 TB
unit: " s"
caption: "Calculated from napkin-math 2026: memory 200 GB/s with all cores, SSD 5 GB/s, network 3 GB/s, object storage 100 MB/s per connection. Rounded."
items:
  - {label: "From memory, all cores", value: 5}
  - {label: "From an SSD", value: 200}
  - {label: "Over the network", value: 330}
  - {label: "Object storage, 30 connections", value: 330}
  - {label: "Object storage, one connection", value: 10000}
:::

Rule of thumb: **one terabyte takes about five minutes**, if you do it in parallel. With a single connection to object storage it takes nearly three hours.

And so? If one machine has 20 TB, then replacing it takes nearly two hours at full speed, and in practice longer, as it's got other work too. For all this time, you're missing a copy. That's a better reason for smaller machines than the queries.

:::quiz
questions:
  - q: "A page makes 80 database queries one after another. Each takes 0.05 ms in the database. The page needs 25 ms for this. Why?"
    options: ["The database is overloaded", "The disk is slow", "The round trips over the network add up", "Too little memory"]
    answer: 3
    why: "80 × 0.25 ms is 20 ms just for travelling. Fetch it in one query, or send them at the same time."
  - q: "What does it cost in time if each write waits for a second data centre in the same region?"
    options: ["About 1 ms", "About 50 ms", "About 1 second", "Nothing measurable"]
    answer: 1
    why: "Little enough for you to do it by default. It only gets expensive across regions."
:::

## 3. Money: what's a gigabyte worth?

:::bars
title: One gigabyte, one month
unit: " $"
caption: "Rounded list prices according to napkin-math 2026."
items:
  - {label: "Memory", value: 2.5}
  - {label: "SSD", value: 0.15}
  - {label: "Network disk", value: 0.1}
  - {label: "Object storage", value: 0.02}
:::

Remember it as **250 : 15 : 10 : 2**. For one terabyte: 2,500 dollars, 150, 100, 20.

Then three more prices:

- One processor core: about **30 dollars** a month
- One gigabyte **out onto the internet**: about **10 cents**. That's as much as storing it for five months.
- One gigabyte between two data centres in a region: 1 cent, between regions 2 cents
- One gigabyte of logs, with a provider: around **50 cents**

:::sort
prompt: "What dominates the bill?"
buckets: [Computing, Storage, Traffic outwards, Logs]
items:
  - {text: "A video platform", into: Traffic outwards, why: "One film is stored once, and sent a million times. That's why the large ones have their own networks."}
  - {text: "An archive for medical images", into: Storage, why: "Petabytes that hardly anybody ever opens."}
  - {text: "A small web service with debug logging switched on", into: Logs, why: "It happens constantly. 20 KB of logs for each 2 KB answer."}
  - {text: "Image recognition for a factory", into: Computing, why: "Small data, a lot of calculating."}
:::

And so? The sentence *"I'd put everything in Redis"* costs 125 times as much as object storage. Sometimes that's right. But say it with the number: *"200 GB of sessions are 500 dollars a month, and that's not worth thinking about."* Or: *"50 TB would be 125,000 a month. So only the active 2 percent."*

## 4. Availability: nines in minutes

:::slides
title: How long may it be down?
frames:
  - title: The four that you need
    text: "Learn the middle column. A month has 43,200 minutes, and everything follows from that."
    viz:
      - {type: table, title: Allowed downtime, cols: [Availability, Per month, Per year], cells: [["99 %", "7 hours", "3.7 days"], ["99.9 %", "43 minutes", "9 hours"], ["99.99 %", "4 minutes", "53 minutes"], ["99.999 %", "26 seconds", "5 minutes"]]}
  - title: What that means for people
    text: "With 99.9 percent, somebody can be woken up, look and act. With 99.99 percent that isn't possible any more. The machine has to heal itself."
    viz:
      - {type: table, title: Allowed downtime, cols: [Availability, Per month, "Who repairs it?"], cells: [["99 %", "7 hours", "somebody, tomorrow"], ["99.9 %", "43 minutes", "a person, now"], ["99.99 %", "4 minutes", "only automation"], ["99.999 %", "26 seconds", "nobody notices"]], tones: {"1,2": active, "2,2": bad}}
  - title: One behind another
    text: "Five services that all have to work, each with 99.9 percent. The chances multiply: 99.5. That's three and a half hours a month."
    viz:
      - {type: table, title: In a row, cols: [Services, Together], cells: [["1", "99.9 %"], ["5", "99.5 %"], ["30", "97 %"]], tones: {"1,1": amber, "2,1": bad}}
  - title: Side by side
    text: "Two that can replace each other, each with 99 percent: 99.99. But only if they really fail **independently**. The same bad release hits both."
    viz:
      - {type: table, title: Side by side, cols: [Copies, In theory, With the same bug], cells: [["1", "99 %", "99 %"], ["2", "99.99 %", "99 %"], ["3", "99.9999 %", "99 %"]], tones: {"1,1": done, "1,2": bad, "2,1": done, "2,2": bad}}
:::

The same sum for **slowness**: if a page asks 100 services, and each is slow in 1 percent of cases, then 63 percent of all pages are slow. 1 − 0.99¹⁰⁰. This number surprises everybody the first time.

## 5. What can one machine do?

Today you can rent machines with **300 processor cores**, several terabytes of memory and tens of terabytes of SSD. Many "large" systems fit onto one of them. Together with a second one, for failure.

:::sort
prompt: "One database is enough, or not?"
buckets: [One is enough, It's getting tight]
items:
  - {text: "3 million users, 40 requests each a day", into: One is enough, why: "120 million a day are 1,400 a second. It's bored."}
  - {text: "500 GB of data, 2,000 writes a second", into: One is enough, why: "Comfortably."}
  - {text: "100,000 writes a second", into: It's getting tight, why: "Now it's about partitioning, or collecting writes."}
  - {text: "40 TB, all of it active", into: It's getting tight, why: "Not because of the queries, but because of backup and recovery."}
  - {text: "20,000 reads a second, always the same ones", into: One is enough, why: "With a small cache in front of it, or a second copy for reading."}
:::

This is perhaps the most important use for all of these numbers: **leaving things out.** A design with 40 partitions for 1,400 requests a second isn't cautious but wrong. It costs money, nerves and nights.

## 6. The three formulas

You can do nearly everything with these:

- **Rate:** a day has about 100,000 seconds. 100 million a day are 1,000 a second. Peak: times three.
- **At the same time = rate × duration.** 1,000 a second for 0.2 seconds each: 200 at once. If the duration rises to 5 seconds, it's 5,000. That's how connection pools die.
- **Catching up = outage ÷ reserve.** An hour's downtime with 25 percent reserve: four hours.

:::order
prompt: "Order by how many of them are running at the same time, from most to least."
items:
  - "1,000 a second that take 60 seconds each (video processing)"
  - "20,000 a second at 0.5 seconds (AI, first token)"
  - "5,000 a second at 0.2 seconds (ordinary web page)"
  - "50,000 a second at 0.001 seconds (cache)"
why: "60,000, then 10,000, 1,000 and 50. The highest rate has the smallest number at once. That's why the duration is the first thing to ask about."
:::

## 7. Numbers for AI

These go out of date most quickly. As of December 2026, for Claude, in dollars per million tokens:

:::bars
title: Price for one million tokens read in
unit: " $"
caption: "Claude list prices, December 2026, input. Output costs five times as much with each of them."
items:
  - {label: "Opus 5.6", value: 4}
  - {label: "Sonnet 5.6", value: 2}
  - {label: "Haiku 5.5 (up to 100,000 tokens)", value: 0.1}
:::

What stays right for longer than the prices:

- **1,000 tokens** are very roughly 750 English words, so a page and a half. Newer models divide more finely, so there it can be fewer words.
- **Output costs five times as much as input.** So keep answers short.
- **Reading from the prompt cache** costs a tenth or less.
- **Overnight in a batch**: half.
- **Between the smallest and the largest** there's a factor of 40. No other decision in the design is worth as much.
- One modern GPU costs around **10,000 dollars a month**. So whoever buys one has to keep it busy.

An example out loud: *"One question with 5,000 tokens in and 500 out, with Sonnet: 1 cent for reading, half a cent for writing. 10 million questions a day are 150,000 dollars. So I'd first look at which questions the small model can do."*

:::think
prompt: |
  Test yourself, without looking. A service gets 50 million requests a day. Each one writes 2 KB to the database, and is kept for a year. Everything's sent once to the user's phone. How many requests a second at peak? How much storage after a year? What does the storage cost per month, on SSD and in object storage? What does sending cost per month? And what follows from that?
answer: |
  - **Rate:** 50 million ÷ 100,000 = 500 a second, 1,500 at peak. One database's enough.
  - **Storage:** 50 million × 2 KB = 100 GB a day, about 36 TB a year.
  - **SSD:** 36,000 GB × 0.15 = around 5,400 dollars a month, times three copies 16,000. **Object storage:** 36,000 × 0.02 = 720.
  - **Sending:** 100 GB a day are 3 TB a month, × 0.10 = 300 dollars. Doesn't matter.

  **So:** neither the requests nor the traffic are the problem. The **keeping** is. The last 30 days (3 TB) stay in the database, and everything older goes compressed into object storage. This one sentence replaces a partitioned database.

  It took you perhaps two minutes. With a bit of practice, 40 seconds.
:::

## 8. How to say it

:::compare
title: "The same estimate, three ways"
tabs:
  - label: Senior
    text: |
      "50 million a day, that's 578.7 a second, times 2 KB makes 1.157 megabytes a second …"

      Right. But three decimal places on a guess, and no conclusion.
  - label: Staff
    text: |
      "Around 500 a second, 1,500 at peak. One database. 36 terabytes a year, *that's* the topic. So only one month in the database, and the rest in object storage at a tenth of the price."

      Rounded, compared, decided.
  - label: Principal
    text: |
      "Does anyone actually look at it after a month? If not, I'd ask the lawyers how long we have to keep it. With 90 days instead of a year, we needn't build the archive at all."

      The number leads to a question that saves more than any technology.
:::

:::quiz
questions:
  - q: "How much more does memory cost than object storage, per gigabyte?"
    options: ["About twice as much", "About ten times as much", "The same", "About a hundred times as much"]
    answer: 4
    why: "2.50 dollars against 2 cents. That's why the truth is kept in object storage, and only what's active is kept in memory."
  - q: "A service promises 99.99 percent. What follows for operation?"
    options: ["Somebody has to be on duty day and night", "Repairs have to happen automatically, as four minutes a month aren't enough for people", "It needs five regions", "It mustn't be changed"]
    answer: 2
    why: "Until somebody's awake and has found their laptop, the month's budget is used up."
  - q: "A request asks 100 services at the same time. Each is slow in 1 percent of cases. How many requests are slow?"
    options: ["63 percent", "1 percent", "10 percent", "100 percent"]
    answer: 1
    why: "1 − 0.99¹⁰⁰. With many calls, the rare case becomes the normal one."
:::

## 9. Now you

Write these on one card and carry it around with you for a week:

- **Time:** 0.15 μs · 200 μs · 250 μs · 1 ms · 50 ms · 100 ms
- **Money per TB and month:** 2,500 · 150 · 100 · 20
- **Out onto the internet:** 10 cents per GB
- **Core:** 30 dollars a month. **GPU:** 10,000
- **Nines per month:** 7 h · 43 min · 4 min · 26 s
- **1 TB:** five minutes
- **A day:** 100,000 seconds

And whenever you see a system, whether it's a parcel service, a cash machine or a game: estimate one number, and say what follows from it. On the bus, in the queue. After two weeks, you won't have to think about it in the interview any more.

:::video
youtube_id: FqR5vESuKe0
title: "Latency Numbers Programmer Should Know: Crash Course System Design #1"
channel: ByteByteGo
minutes: 6
why: "Shows the levels of time in pictures. A few of the values are older than the ones here, but the levels are the same."
:::
