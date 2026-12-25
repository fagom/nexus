---
title: Bigger or more
level: beginner
minutes: 12
summary: A server is reaching its limit. Do you buy a larger one, or put a second one next to it? The honest answer is less heroic than most blogs.
outcomes:
  - Compare scaling up with scaling out
  - Find out which resource is running short before you buy anything
  - Say what has to change before a second server is of any use
key_points:
  - Find the bottleneck first. More of the wrong thing doesn't help.
  - A bigger machine is the simplest solution, and today's machines are very big.
  - Several machines survive a failure. That's often the better reason than the load.
  - Web servers are easy to multiply. Databases are hard, so leave them until last.
references:
  - {kind: article, title: "Stack Overflow: the architecture, 2016 edition", url: "https://nickcraver.com/blog/2016/02/17/stack-overflow-the-architecture-2016-edition/", source: Nick Craver, minutes: 20, why: "One of the largest sites of its time on a handful of strong servers. Old, and still the best antidote to exaggerated designs."}
  - {kind: article, title: Scaling PostgreSQL to power 800 million ChatGPT users, url: "https://openai.com/index/scaling-postgresql/", source: OpenAI, minutes: 15, why: "How far you can get with one primary database for writes, if you treat it with care."}
  - {kind: article, title: We have left the cloud, url: "https://world.hey.com/dhh/we-have-left-the-cloud-251760fb", source: David Heinemeier Hansson, minutes: 5, why: "A company moves to a few large machines of its own. An opinion worth disagreeing with, and one with numbers."}
interview:
  - q: When would you scale up rather than out?
    level: beginner
    a: When a single machine will be enough for the foreseeable future and the system is hard to split, which usually means the database. A larger machine needs no change to the code and creates no new kinds of failure. I'd still run a second one as a standby, because size doesn't protect against failure. I scale out when the largest sensible machine isn't enough, when the load swings strongly over the day, or for servers without state, where it costs nothing.
  - q: You've doubled the number of web servers and nothing has become faster. Why?
    level: intermediate
    a: The web servers weren't the bottleneck. They were probably waiting for something they share, such as the database, a lock or another service. The extra servers may even make it worse, because they open more connections to it. I'd look at where requests spend their time, and at the utilisation of processor, memory, disk and connections on every stop. Then I'd fix the one that's full.
---
Your shop runs on one server. On Black Friday it reaches 95% load. You have an evening to do something about it.

Two buttons: **Bigger** (the same server with four times the processors) or **More** (three more servers of the same kind). Which one do you press?

## First, what's full?

Neither, yet. A server has several things that can run short: processor, memory, disk, network, and the number of open connections. More processors are useless if the disk is the brake.

:::cards
title: What's the bottleneck?
items:
  - {front: "Processor at 97%, everything else is relaxed.", back: "It really is computing. More or faster processors help, or less work per request."}
  - {front: "Processor at 10%, but requests take four seconds.", back: "The server is **waiting** for something, mostly the database. More web servers change nothing."}
  - {front: "Memory full, the disk is working hard.", back: "Data no longer fits in memory and is constantly being fetched again. More memory can work wonders here."}
  - {front: "\"Too many connections\", all other values good.", back: "A limit in the settings, or a pool that's too small. That costs nothing but a look."}
:::

It happens embarrassingly often: a missing index makes a query slow, and the team buys servers. **An hour of measuring first is the cheapest scaling there is.**

## Two directions

:::compare
title: Bigger or more?
tabs:
  - label: Bigger (scaling up)
    text: |
      A stronger machine. No change to the code, nothing new to learn.

      **But:** usually a short interruption when changing. There's an upper limit. And if it fails, everything fails.
  - label: More (scaling out)
    text: |
      Several machines share the work. Hardly any upper limit, and one may fail.

      **But:** someone has to distribute the work. And it only functions if it doesn't matter *which* machine answers.
:::

"Bigger" has a bad reputation, because it sounds like a stopgap. That's unfair. You can rent machines with **over a hundred processor cores and several terabytes of memory**. A great many companies will never need more than one of them for their database.

OpenAI reported in 2026 that a single primary PostgreSQL server takes the writes for ChatGPT's hundreds of millions of users, with nearly 50 copies for reading. It wasn't free: they moved write-heavy parts elsewhere and optimised queries hard. But it shows where the limit really lies.

:::quiz
questions:
  - q: "What's the strongest argument for two medium-sized servers instead of one large one, even with little load?"
    options: ["Two are always cheaper", "One can fail or be updated without the shop being closed", "Two are faster for each single request", "It looks more professional"]
    answer: 2
    why: "Very often, the second server is there for safety and not for load. A single request doesn't get any faster."
  - q: "A single calculation takes 8 seconds because it runs on one core. Which helps?"
    options: ["Four more servers", "A load balancer", "More memory", "Changing the calculation, or a faster core"]
    answer: 4
    why: "More servers handle more calculations at the same time. They don't make one of them any shorter."
:::

## What has to be true before "more" works

Suppose there are now three web servers. Mia puts shoes in her basket, and server 1 keeps it in its memory. Her next click goes to server 2. **The basket is empty.**

:::slides
title: From one server to many
nodes:
  u: crowd 0,1.5 Users
  l: lb 3.6,1.5 Load balancer
  a: server 7.2,0 Server 1
  b: server 7.2,3 Server 2
  d: db 11.2,1.5 Database
frames:
  - title: "One server"
    text: Everything on one machine, including sessions and uploaded files. Simple, and a perfectly good start.
    links: ["u ~> a"]
  - title: "The database moves out"
    text: Now both can be made larger separately. The most important step, because it separates the easy part from the hard one.
    links: ["u ~> a", "a -> d"]
  - title: "Sessions move out"
    text: Baskets and logins no longer live in the memory of one server, but in a shared place. Now it doesn't matter who answers.
    links: ["a -> d: basket", "b -> d: basket"]
  - title: "Two servers"
    text: The load balancer distributes. From here on, a third server is a matter of minutes.
    links: ["u ~> l", "l ~> a", "l ~> b", "a -> d", "b -> d"]
  - title: "The next limit"
    text: Now everything presses on the database. It's the one part that you can't simply copy, because its copies would have to agree.
    links: ["a ~> d", "b ~> d"]
    hot: [d]
:::

The last slide is the heart of the matter. Servers without a memory of their own are easy to multiply. **The state is what's difficult.** That's why this track has a whole module about data.

## In which order?

:::order
prompt: "A sensible order for a growing product. What comes first?"
items:
  - Measure, and fix the slowest queries
  - Give the machine more memory or cores
  - Add a cache and a CDN for what's read often
  - Several web servers behind a load balancer
  - Copies of the database for reading
  - Split up the data
why: "From cheap and reversible to expensive and permanent. In reality the fourth step often comes earlier, because you want to survive a failure. The last should come as late as possible."
:::

:::sort
prompt: What suits better?
buckets: [Bigger, More]
items:
  - {text: "A database with 800 GB that no longer fits in memory", into: Bigger, why: "An evening's work. Splitting the data would take months."}
  - {text: "Web servers, very busy by day and idle at night", into: More, why: "You can switch some off at night and pay less."}
  - {text: "Resizing a million pictures", into: More, why: "Every picture is independent of the others."}
  - {text: "An old program that keeps everything in its own memory", into: Bigger, why: "Two of them would know nothing about each other."}
:::

:::note
kind: warning
title: "\"We'll build for millions right away\""
text: "Every distributed part brings its own failures, its own monitoring and its own night shifts. A design for a thousand times today's load is rarely right, because by then the product will look different. Plan for about ten times, and know what the next step would be."
:::

:::video
youtube_id: xpDnVSmNFX0
title: "System Design BASICS: Horizontal vs. Vertical Scaling"
channel: Gaurav Sen
minutes: 7
why: "The same comparison, told as a conversation, with the arguments for and against on a board."
:::

:::think
prompt: |
  A start-up has 20,000 users and one server at 40% load. A new colleague suggests splitting the data across eight databases, "so that we're ready". What do you answer?
answer: |
  Thank them for thinking ahead, and work it out together. At 40% load there's room for more than double. A machine with eight times the power can be had in an evening. Together that's a factor of about sixteen, or roughly 300,000 users, without a single line of new code.

  Splitting, on the other hand, costs from day one: queries across several databases, no simple transactions, and eight backups. And you'd have to choose now what you split by, before you know how the product is going to be used. That's the hardest thing to correct afterwards.

  What is worthwhile now is a second machine as a standby, tested backups, and a note: "at 60% on the largest machine but one, we'll start planning". That's being ready too, and it's free.
:::
