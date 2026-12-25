---
title: Replication
level: intermediate
minutes: 16
summary: The same data on several machines. How the copies keep up, what users notice when they don't, and what's dangerous about switching over.
outcomes:
  - Compare synchronous and asynchronous copying
  - Recognise the three typical effects of lag, and prevent them
  - Describe what can go wrong in a failover
key_points:
  - "Usually one writes and the others copy its log. That's simple and enough for most."
  - If you don't wait for the copy, you're faster and can lose the last few seconds.
  - Copies lag behind. Users should at least always see their own changes.
  - The most dangerous moment is switching over, because two may think they're in charge.
references:
  - {kind: docs, title: Log-shipping standby servers, url: "https://www.postgresql.org/docs/current/warm-standby.html", source: PostgreSQL, minutes: 30, why: "How it's really set up, with all the settings for waiting and not waiting."}
  - {kind: article, title: Scaling PostgreSQL to power 800 million ChatGPT users, url: "https://openai.com/index/scaling-postgresql/", source: OpenAI, minutes: 15, why: "Dozens of read copies in several regions, and what that does to the primary."}
  - {kind: article, title: Leader election in distributed systems, url: "https://aws.amazon.com/builders-library/leader-election-in-distributed-systems/", source: Amazon Builders' Library, minutes: 20, why: "How to make sure that there's only one boss, and why clocks play a part in it."}
interview:
  - q: A user changes their name, the page reloads, and the old name is there. Why, and what do you do?
    level: intermediate
    a: The write went to the primary and the read to a copy that was a moment behind. The user has to see their own changes, so I read from the primary for a few seconds after a write, at least for this user's own data. More precise is to remember the position in the log after the write and only read from a copy that has got that far. Other users may see the old name for a second, and nobody notices that.
  - q: What is split brain?
    level: advanced
    a: Two servers both think they're the primary and accept writes. It typically happens when the old primary was only cut off or paused, the system has chosen a new one, and the old one comes back. Then there are two versions of the truth, which can hardly be merged. It's prevented by a majority having to agree on the new one, and by actively shutting out the old one. Each period in office gets a rising number, and the storage rejects anything with an older one.
---
One database, one disk. The disk breaks.

That one sentence is reason enough for a second copy. There are two more: more people can read at the same time, and copies can stand close to the users.

Making a copy is easy. **Keeping it right while everything changes** is the subject of this lesson.

## One writes, the others follow

By far the most common way: there's one **primary**. Every change goes there. It writes a log anyway (last lesson), and sends this log to the **replicas**, which carry out the same steps.

:::slides
title: How a change travels to the copies
nodes:
  a: client 0,1.5 App
  p: db 4.6,1.5 Primary
  x: db 10.4,0 Replica 1
  y: db 10.4,3 Replica 2
frames:
  - title: "Writing: only here"
    text: All changes go to one place. So there's one clear order and no contradictions.
    links: ["a ~> p: new name"]
  - title: "The log travels on"
    text: The replicas replay the same steps in the same order. Usually they're a few milliseconds behind.
    links: ["p ~> x: log", "p ~> y: log"]
  - title: "Reading: everywhere"
    text: Most apps read far more than they write. Ten replicas mean roughly ten times as much reading. Writing doesn't get any faster because of it.
    links: ["x ~> a: read", "y ~> a: read"]
  - title: "The primary fails"
    text: One of the replicas is promoted. How up to date it is depends on a decision you made earlier.
    links: ["a ~> x: write here now", "x -> y: log"]
    hot: [p]
:::

## To wait or not to wait?

You save something. May the primary say "done" straight away, or must it wait for a copy to confirm?

:::compare
title: Three answers
tabs:
  - label: Don't wait
    text: |
      **Asynchronous.** Fast. If a replica is slow, nobody's bothered.

      If the primary dies now, whatever hadn't been sent is lost, although the user was told "saved".
  - label: Wait for all
    text: |
      **Synchronous.** Nothing is lost.

      But if one single replica fails, nobody can save any more. Nobody does this with many copies.
  - label: Wait for one
    text: |
      **Semi-synchronous.** At least one of several has to confirm.

      Nothing is lost if one machine fails, and one slow replica doesn't hold up everybody. The usual compromise for important data.
:::

The price of waiting is the distance. Within a city, it's one or two milliseconds. Across the Atlantic it's 80, **for every single save**. That's why people usually wait for a copy nearby and send another one far away without waiting.

:::quiz
questions:
  - q: "A shop replicates asynchronously. The primary fails with 300 ms of changes not yet transmitted. What does that mean?"
    options: ["Nothing, the log is on its disk", "All orders of the day are gone", "Orders from the last 300 ms are missing on the new primary, although customers received a confirmation", "The replicas stop"]
    answer: 3
    why: "Perhaps they can be rescued from the old disk later. But they won't be there when it carries on, and that's the point at which you have to decide whether you can live with it."
  - q: "What do more replicas **not** help with?"
    options: ["Too many reads", "Too many writes", "A broken server", "Users on another continent who read"]
    answer: 2
    why: "Each replica has to carry out every write as well. If the primary can't keep up with writing, you have to split up the data. That's the next lesson."
:::

## What users notice

Replicas lag behind, mostly by milliseconds, but in bad moments by minutes. It leads to three effects that you should know by name.

:::cards
title: What's happened here?
items:
  - {front: "Mia changes her photo. The page reloads, and the old one is back.", back: "She wrote to the primary and read from a lagging replica. **Remedy:** after your own change, read from the primary for a few seconds."}
  - {front: "Ben reloads and sees 12 comments. He reloads again and sees 11.", back: "The second request went to a slower replica. Time runs backwards. **Remedy:** the same user always reads from the same replica."}
  - {front: "Someone sees the answer in a chat, but not the question.", back: "The two came by different routes, and the answer was quicker. **Remedy:** things that belong together go through the same log."}
:::

The first point is worth remembering as a rule: **everybody sees their own changes at once.** Others may see them a second later, and nobody will ever complain about that.

:::sort
prompt: May this be read from a replica?
buckets: [Replica is fine, Better the primary]
items:
  - {text: "Other people's profile pages", into: Replica is fine, why: "Nobody knows that a new photo was uploaded a second ago."}
  - {text: "The balance just before a payout", into: Better the primary, why: "An old value would mean real money."}
  - {text: "The settings page after \"Save\"", into: Better the primary, why: "One's own change must be visible."}
  - {text: "Last month's report", into: Replica is fine, why: "It even relieves the primary of heavy queries."}
:::

## The dangerous moment

The primary doesn't answer. Is it dead? Or is only the network slow? **From outside, you can't tell the difference.** And this is where it becomes dangerous.

:::slides
title: Two bosses
nodes:
  a: crowd 0,0 Users A
  b: crowd 0,3 Users B
  o: db 5.4,0 Old primary
  n: db 5.4,3 New primary
  w: server 10.6,1.5 Watcher
frames:
  - title: "Silence"
    text: The old primary doesn't answer. In truth, only its connection to the watcher is broken.
    links: ["w ..> o: are you there?"]
  - title: "A new one is chosen"
    text: After 30 seconds the watcher promotes a replica.
    links: ["w -> n: you now"]
  - title: "Split brain"
    text: The old one has noticed nothing of all this. Some still write there. Now there are two truths that contradict each other.
    links: ["a ~> o: order", "b ~> n: order"]
    hot: [o, n]
  - title: "The remedy"
    text: "The old one is shut out **before** the new one starts, and each period in office has a number. Anything that comes with an old number is rejected."
    links: ["w -> o: locked out", "b ~> n: period 8"]
:::

So how patient should the watcher be? If it reacts after two seconds, it'll change the primary for every hiccup. If it waits for five minutes, everything's at a standstill for five minutes. Usual values are 10 to 30 seconds. And practise it: a switch-over that has never been tried out usually doesn't work.

:::note
kind: insight
title: The other two families
text: "**Several primaries** allow writing on every continent. Then two people can change the same thing at the same time, and somebody has to decide who's right. **No primary at all** is how systems in the style of Dynamo work: you write to, say, two of three copies and read from two of three. Since the two groups always overlap, at least one has the latest version. You'll meet both again later."
:::

:::note
kind: warning
title: A copy isn't a backup
text: "Someone runs `DELETE` without a `WHERE`. A tenth of a second later all the replicas have faithfully deleted everything too. Replication protects against broken machines and not against mistakes. For those, you need backups, and you need to have practised restoring them."
:::

:::think
prompt: |
  At night, a job changes 20 million rows in one go. During this time customers report "vanished" orders, which are there again an hour later. What's going on, and how do you prevent it?
answer: |
  The job has produced a huge amount of log. The replicas have to replay all of it, and new orders are waiting behind it in the queue. The replicas are lagging by many minutes. The app reads "My orders" from a replica, so fresh orders are missing. They were never lost.

  Several things help. The job should work in small portions, with short breaks in between, and pause as soon as the replicas lag by more than a few seconds. Measure the lag and raise an alarm. The app should no longer send requests to replicas that are too far behind. And for "my orders" the rule from above applies: after your own change, read from the primary.
:::
