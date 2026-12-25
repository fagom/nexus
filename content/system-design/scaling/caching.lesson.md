---
title: Caching
level: beginner
minutes: 16
summary: Remember answers so as not to work them out again. The strongest lever for speed, and the source of the most stubborn mistakes.
outcomes:
  - Estimate what a cache really brings, from its hit rate
  - Choose how entries get in and how they get out again
  - Prevent stampedes, stale data and mixed-up users
key_points:
  - The hit rate decides everything. From 90 to 99% cuts the load on the source to a tenth.
  - "Default: read through the cache, delete the entry on a change, and add an expiry time as a safety net."
  - When a popular entry expires, a thousand requests rush to the database. Let one fetch and the others wait.
  - Ask early on what happens if the cache is empty. If the answer is "outage", it's no longer an optional extra.
references:
  - {kind: article, title: Caching challenges and strategies, url: "https://aws.amazon.com/builders-library/caching-challenges-and-strategies/", source: Amazon Builders' Library, minutes: 20, why: "From people who've been hurt: how a cache turns from help into a dependency."}
  - {kind: article, title: "Sometimes I cache: implementing lock-free probabilistic caching", url: "https://blog.cloudflare.com/sometimes-i-cache/", source: Cloudflare, minutes: 15, why: "An elegant way of renewing entries before they expire, without anybody having to coordinate."}
  - {kind: docs, title: Key eviction, url: "https://redis.io/docs/latest/develop/reference/eviction/", source: Redis, minutes: 8, why: "What happens when the memory is full, and which settings there are."}
interview:
  - q: How do you keep a cache and a database consistent?
    level: intermediate
    a: Completely, I can't, not without great effort, so I first ask how stale the data may be. The usual way is to write to the database and then delete the cache entry, so that the next reader loads it fresh. I delete instead of overwriting, because two simultaneous writers could otherwise leave the older value. A small gap remains, so each entry also gets an expiry time as an upper limit for errors. Where nothing may be stale, such as for a balance during a payment, I read from the database.
  - q: The cache fails completely. What happens to your system?
    level: advanced
    a: That depends on the hit rate. At 95%, the database suddenly gets twenty times the load and probably goes down too. So I have to know beforehand what it can take. My options are several cache nodes, so that only a part is missing at a time, a limit on simultaneous queries to the database, and a plan for which features to switch off. When it comes back it's empty, so I'd let traffic back in gradually.
---
You're asked for the capital of Australia. You think, look it up, and say: Canberra. Two minutes later someone else asks. You don't look it up again.

You've just cached. And you know the problem that comes with it as well: if you're asked about the *weather*, a remembered answer is worthless soon.

## What does it bring?

One number decides: the **hit rate**. How many of 100 questions can the cache answer itself?

:::bars
title: Queries that still reach the database, with 10,000 requests a second
unit: per second
caption: "Simple arithmetic: requests × (1 − hit rate)."
items:
  - {label: "No cache", value: 10000}
  - {label: "80% hits", value: 2000}
  - {label: "90% hits", value: 1000}
  - {label: "99% hits", value: 100}
:::

Look at the last two rows. From 90 to 99 percent sounds like a small improvement. For the database it's **a tenth of the load**.

A high rate is possible because people aren't original. A few products, posts and videos get most of the visits. If you remember those, you've got most of it, even with a small cache.

:::sort
prompt: Is a cache worth it?
buckets: [Worth it, Hardly]
items:
  - {text: "Product pages with thousands of views and rare changes", into: Worth it, why: "Read often, changed seldom. The ideal case."}
  - {text: "Each customer's personal tax calculation, viewed once", into: Hardly, why: "Nobody asks a second time. The hit rate is close to zero."}
  - {text: "Exchange rates that may be a minute old", into: Worth it, why: "One query a minute replaces thousands."}
  - {text: "Sensor data, written all the time and seldom read", into: Hardly, why: "A cache helps with reading, not with writing."}
:::

## How do the answers get in?

The usual way is called **cache-aside**. The application asks the cache first. If there's nothing there, it asks the database and puts the answer into the cache on the way.

:::slides
title: Reading, changing, and the gap in between
nodes:
  a: server 0,1.5 Shop
  c: cache 6,0 Cache
  d: db 11,1.5 Database
frames:
  - title: "A miss"
    text: Nobody has asked for product 42 yet. So the shop fetches it and leaves a copy, valid for ten minutes.
    links: ["a -> c: 42?", "a ~> d: 42?", "d -> a: 19 euros"]
  - title: "Hits"
    text: The next thousand visitors get the copy. The database doesn't notice them.
    links: ["a ~> c: 42?", "c ~> a: 19 euros"]
  - title: "The price changes"
    text: First write to the database, then **delete** the copy. The next reader fetches the new price.
    links: ["a -> d: 1. now 17", "a -> c: 2. delete 42"]
  - title: "If the deleting fails"
    text: The network stutters, and the old copy stays. That's why each one has an expiry time. In the worst case the price is wrong for ten minutes, and not for ever.
    links: ["a -> d: now 17", "a ..> c: lost"]
    hot: [c]
:::

Why delete and not overwrite? If two people change the price at the same time, their messages can arrive in the wrong order, and the cache keeps the older price. An entry that's gone can't be wrong.

:::quiz
questions:
  - q: "Why does every entry need an expiry time, even though you delete it on each change?"
    options: ["Because Redis requires it", "So that the memory stays full", "Because deleting can fail or be forgotten somewhere, and the error would otherwise last for ever", "It makes reading faster"]
    answer: 3
    why: "Somebody will change the database directly, or a new service won't know about the cache. The expiry time limits the damage."
  - q: "How long should the expiry time be?"
    options: ["As long as the business can live with an old value", "As long as possible", "Always 60 seconds", "As short as possible"]
    answer: 1
    why: "It's a question for the product and not for technology. A profile picture may be an hour old, stock numbers perhaps ten seconds."
:::

## Three ways to get hurt

**The stampede.** The start page is in the cache, valid until 12:00:00. At 12:00:01, two thousand people ask, nobody finds anything, and **all two thousand** start the same expensive query. The database collapses, and because of that no answer gets into the cache.

:::compare
title: Remedies for the stampede
tabs:
  - label: One fetches
    text: |
      The first gets the job, and the others wait for its result.

      It's called **request coalescing** or *single flight*. Most CDNs offer it as a setting.
  - label: Better old than nothing
    text: |
      After expiry, the old answer is still served for a while, and in the background *one* request fetches a new one.

      It's known as **stale-while-revalidate**. Nobody waits.
  - label: Spread it out
    text: |
      Give each entry a slightly different expiry time, such as 10 minutes plus or minus one.

      Otherwise a thousand entries that were loaded together will also expire together.
:::

**The mixed-up user.** A page says "Hello Mia" and is saved under the key `/account`. The next visitor opens `/account` and sees Mia's orders. The rule: **everything that changes the answer belongs in the key**: user, language, tenant, permissions. When in doubt, don't cache personal pages at all.

**The silent dependency.** At first the cache is a nice extra. In two years, traffic has grown twentyfold, and the database only copes *because* of it. Then Redis restarts, empty.

:::note
kind: warning
title: The question for every design
text: "\"What happens if the cache is empty in a minute?\" If the honest answer is \"outage\", treat it like a database: several nodes, monitoring, and a brake that lets only as many queries through as the database can bear."
:::

## Not one cache but many

There are caches at every stop on the journey: in the browser, in the CDN, in the server's own memory, in Redis, and in the database itself. The closer to the user, the faster. **And the further from your control.** A copy in Redis is deleted in a millisecond. A copy in ten million browsers stays there until it expires.

:::cards
title: What gets thrown out when it's full?
items:
  - {front: "Whoever hasn't been used for the longest time (LRU)", back: "The usual choice. Weakness: a program that reads everything once pushes out all the popular entries."}
  - {front: "Whoever is used most seldom (LFU)", back: "Protects long-standing favourites. A new favourite has to prove itself first."}
  - {front: "Nothing, new entries are refused", back: "Redis does this unless you set something else. As a cache, that's hardly ever what you want, so check it."}
:::

:::video
youtube_id: dGAgxozNWFE
title: "Cache Systems Every Developer Should Know"
channel: ByteByteGo
minutes: 5
why: "A quick tour of all the places where copies are kept, from the processor to the CDN."
:::

:::think
prompt: |
  A news site shows a list of the "most read articles" on every page. Working it out takes the database 3 seconds. There are 5,000 page views a second. How do you build it?
answer: |
  No reader should ever trigger this calculation. A background job calculates the list every minute and puts it into the cache under a fixed key. Pages only read it. So there's exactly one query a minute, however many visitors come, and no stampede is possible, because nobody but the job fetches it.

  Then consider errors. If the job fails, the old list should stay, so give it a long validity, say an hour, and raise an alarm if it's older than five minutes. If there's nothing there at all, the page leaves the box out. No reader will miss it, and certainly nobody should wait 3 seconds for it.

  Since the list is the same for everybody, each server can also keep it in its own memory for ten seconds. That saves 5,000 questions a second to Redis.
:::
