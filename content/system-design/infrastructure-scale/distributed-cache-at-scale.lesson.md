---
title: A cache for a billion reads a second
level: staff
minutes: 16
summary: At Meta's size, the cache isn't an extra. Without it, everything stands still. What goes wrong when it's 99% right, and the tricks that solve it.
outcomes:
  - Explain how an old value can end up in the cache for good
  - Use leases against old values and against the stampede
  - Plan for the failure of cache servers
key_points:
  - A hit rate falling from 99 to 98% doubles the load on the database.
  - When writing, delete and don't overwrite. Even then there's a gap, and a lease closes it.
  - Deletions come most reliably from the log of the database.
  - If a cache server fails, a small reserve takes over, and not the neighbours.
references:
  - {kind: paper, title: Scaling Memcache at Facebook, url: "https://www.usenix.org/conference/nsdi13/technical-sessions/presentation/nishtala", source: USENIX NSDI 2013, minutes: 45, why: "The source of nearly everything in this lesson. One of the best papers on practical systems."}
  - {kind: code, title: CacheLib, url: "https://github.com/facebook/CacheLib", source: Meta, minutes: 15, why: "The library underneath many of Meta's caches today, with memory and flash together."}
  - {kind: article, title: Caching challenges and strategies, url: "https://aws.amazon.com/builders-library/caching-challenges-and-strategies/", source: Amazon Builders' Library, minutes: 20, why: "A sober counterweight. When is a cache not worth it?"}
interview:
  - q: The hit rate drops from 99 to 98%. What happens?
    level: staff
    a: It sounds harmless, but the misses double from one to two percent, and only those reach the database. So its load doubles. If it was sized with a reserve of 50%, it's now overloaded, gets slower, and because of the timeouts there are more repeats. That's why I monitor the miss rate and the load on the database rather than the hit rate, and plan the database so that it survives the failure of a part of the cache.
  - q: Why don't you distribute the keys of a dead cache server to the others?
    level: staff
    a: Because keys aren't equally popular. If one of the keys on it was responsible for 20% of that server's traffic, it lands on a single neighbour, which may then fall over as well, and so on. With a small separate group of reserve servers that are otherwise idle, the hot keys land there. They fill up within seconds, and the others don't notice anything. It costs around 1% of the machines.
---
A dam holds back a lake. 99% of the water stays behind it, and 1% flows through into the valley, where a small town is living off it.

Then the dam gets a tiny crack. Now it only holds back **98%**. "One percent," says the engineer, "hardly worth mentioning."

In the valley, twice as much water is arriving.

:::bars
title: What reaches the database with a billion reads a second
unit: million per second
caption: "Only the misses count for the database."
items:
  - {label: "99% hits", value: 10}
  - {label: "98% hits", value: 20}
  - {label: "95% hits", value: 50}
  - {label: "90% hits", value: 100}
:::

At this size, the cache isn't there to make things faster. **It's a load-bearing wall.** So we have to look at it much more closely than in the first lesson on caching.

## How something old stays for ever

The basic rule was: when writing, change the database, then **delete** the entry in the cache. The next reader fetches it anew. That's right, and there's still a gap:

:::slides
title: The old value that never goes away
nodes:
  a: server 0,0 Reader A
  b: server 0,3 Writer B
  c: cache 9.6,0 Cache
  d: db 9.6,3 Database
frames:
  - title: "A reads"
    text: The entry is missing. A asks the database and gets "5". And then A gets stuck for a moment.
    links: ["a -> c: missing", "a ~> d", "d -> a: 5"]
  - title: "B writes"
    text: B changes the value to 6 and deletes the entry in the cache. It was empty anyway.
    links: ["b ~> d: 6", "b ~> c: delete"]
  - title: "A carries on"
    text: "A still has the 5 in its hand and puts it into the cache. From now on, everybody reads 5. **Until someone writes again**, and that may be months."
    links: ["a ~> c: 5"]
    hot: [c]
:::

It's rare, once in a million cases. With a billion reads a second, that's constantly.

The answer is a **lease**, a numbered ticket. If A finds nothing, the cache gives it a ticket: *"You may fill this in, no. 88."* When B deletes, the ticket becomes invalid. If A then comes with its 5 and ticket 88, the cache says: "No longer valid" and throws the 5 away.

The same ticket solves a second problem. If a popular entry disappears, thousands suddenly want to fetch it. But the cache only gives out **one** ticket every few seconds. The others are told: "Somebody's just fetching it. Wait briefly, or take the slightly older value." In the paper, the peak load on the database for such keys fell from 17,000 to 1,300 a second.

:::quiz
questions:
  - q: "Would it help if B wrote the new 6 straight into the cache, instead of deleting?"
    options: ["Yes, then it would always be right", "No. Two writers can overtake each other, and then the older value stays in the cache", "Yes, but only at night", "The cache can't do that"]
    answer: 2
    why: "B writes 6 and C writes 7 to the database. In the cache, 7 arrives first and then 6. Deleting has no order: twice deleted is deleted."
:::

## Deleting, but reliably

B changes the database and then wants to delete. And right in between it crashes. The old entry stays.

So the deletion shouldn't depend on B at all. A separate program reads the **log of the database**, in which every change is written anyway, and deletes the corresponding entries. If it crashes, it carries on where it stopped. No change can be missed.

You know this idea from the lesson on change data capture. The application still deletes itself as well, because that's faster. The log is the safety net.

## A server fails

A cache cluster has a thousand servers. One dies. Its keys are missing. Where to?

:::compare
title: What becomes of the orphaned keys?
tabs:
  - label: To the neighbours
    text: |
      Consistent hashing would do that by itself. But a single very popular key moves to **one** neighbour. If that falls over, the next one's hit. A row of dominoes.
  - label: To the database
    text: |
      A thousandth of a billion is a million a second extra. The database says goodbye.
  - label: To the reserve
    text: |
      About 1% of the servers stand idle, called the *gutter*. If there's no answer, ask there. It fills up within seconds. Entries there live only briefly, so that hardly anything goes stale.
:::

And if a whole new cluster starts up? It's empty, and everybody would go to the database. So it first asks an already **warm** cluster next door, fills itself up from there, and after a few hours it stands on its own feet.

:::order
prompt: "A single key gets 2 million reads a second. In which order do you try it?"
items:
  - "Keep it in the memory of the application servers for a second"
  - "Put several copies under different names (key#1 to key#8)"
  - "A cache server of its own for it"
why: "From cheap to laborious. The first step alone turns 2 million into one question per second and server."
:::

## Two regions

The database writes in the USA, and Europe has a copy that's a second behind. Mia in Europe changes her name. Her write goes to the USA. She reloads the page, the cache in Europe is empty, the **European copy** is asked, and it still says the old name. Worse, now that's in the cache.

The remedy is a small marker: when writing, leave a note in Europe, "this key was changed just now". Whoever finds nothing in the cache but sees the note asks the **USA** instead of the local copy. It costs one round trip and is right.

:::sort
prompt: Which problem does it solve?
buckets: [Old values, Overload]
items:
  - {text: "Deleting by way of the log of the database", into: Old values, why: "No change can be missed any more."}
  - {text: "The reserve servers", into: Overload, why: "The load of the dead one has a place to go."}
  - {text: "The marker between regions", into: Old values, why: "The local copy isn't asked while it's behind."}
  - {text: "Only one ticket for each missing key", into: Overload, why: "One fetches, and a thousand wait."}
:::

:::note
kind: insight
title: When you need all this
text: "Hardly ever. With a thousand reads a second, a simple cache with an expiry time is entirely right, and the rare old value disappears after five minutes. What you should take away even for small systems: **put an expiry time on everything**, delete instead of overwriting, and know whether your database would survive a morning without the cache. Try it out before the cache tries it out for you."
:::

:::think
prompt: |
  Your shop has a cache with a 97% hit rate. For maintenance, a colleague wants to restart all the cache servers one after another, two minutes apart. "They're only caches, after all." What do you ask, and how would you do it?
answer: |
  First the question: how much can the database bear? At 97%, it sees 3% of the reads. If there are 20 servers, and one is empty, 5% more reads arrive in one go, so 8% instead of 3%, that is, **nearly three times** the normal load. Is that all right?

  Then: how long does it take for a server to be warm again? If it's ten minutes and the next one's restarted after two, then five are cold at the same time. That's 25% of the reads at the database, over eight times the normal load. "Two minutes apart" is a figure that nobody has measured.

  So do it like this: at night, one at a time, and the next only when the hit rate **and** the load on the database are back to normal. Make a program check this condition, not a clock. Better still, save the contents before the restart, if the software allows it, or let the new one start next to the old one and fill up before the old one goes.

  And the conversation afterwards is the most important: if we can't restart three cache servers without fear, we've got a dependency that nobody planned. This belongs in the next load test.
:::
