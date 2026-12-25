---
title: The chai seller at the station
level: advanced
minutes: 11
summary: "The chai seller doesn't boil each cup individually. There's always a full pot, and it isn't kept for longer than half an hour. Then comes the train with 400 people, and the pot's just empty. Everything important about caching is in this scene."
outcomes:
  - Decide what's worth caching
  - Calculate the effect of a hit rate
  - Prevent a stampede
  - Choose expiry and invalidation
key_points:
  - From 90 to 99% hits means a tenth of the load, not 9% less.
  - Every cache needs an upper limit and an expiry.
  - When a popular entry expires, let one fetch and the others wait.
  - After writing, delete instead of updating.
  - The key must contain everything the answer depends on.
references:
  - {kind: docs, title: "Caffeine", url: "https://github.com/ben-manes/caffeine/wiki", source: Ben Manes, minutes: 15, why: "The standard for caches within a JVM. Read \"Population\", \"Eviction\" and \"Refresh\"."}
  - {kind: docs, title: "Caching", url: "https://docs.spring.io/spring-boot/reference/io/caching.html", source: Spring Boot, minutes: 10, why: "@Cacheable and the providers you can plug in behind it."}
  - {kind: article, title: "Caching challenges and strategies", url: "https://aws.amazon.com/builders-library/caching-challenges-and-strategies/", source: AWS, minutes: 15, why: "When Amazon advises against it, and what happens when the cache drops out."}
interview:
  - q: What's a cache stampede, and how do you prevent it?
    level: advanced
    a: "A popular entry expires, and hundreds of requests see the miss at the same time and all calculate it. Within a JVM a loading cache such as Caffeine makes sure that only one loads per key. Between instances a short lock helps, or renewing in the background shortly before the expiry, so that nobody ever sees a miss. And a random addition to the TTL, so that not everything expires at the same second."
  - q: How do you keep cache and database consistent?
    level: advanced
    a: "Strictly speaking not at all, I decide how old something may be. Usual is: read through the cache, when writing first the database, then delete the entry, not update it, because two writers can overtake each other. A small gap remains, so always a TTL as well, as a safety net. Where staleness isn't acceptable, account balance, stock when buying, I don't read from the cache."
---
A chai seller at the station. Boiling each cup individually would take 5 minutes per customer. So there's always a **full pot**. Pouring: 3 seconds.

They know things that every developer has to learn:

- **What** goes in the pot: chai, because everybody wants it. Not the rare ginger-lemon special.
- **How long**: after half an hour they pour it away. Old chai costs customers.
- **How much**: the pot has a size.
- And the **nightmare**: the express arrives, 400 people, and the pot has just been emptied.

## What does a hit rate bring?

:::bars
title: "Queries at the database, with 10,000 requests per second"
unit: per second
caption: "Requests × (1 − hit rate)."
items:
  - {label: "0% hits", value: 10000}
  - {label: "90%", value: 1000}
  - {label: "99%", value: 100}
  - {label: "99.9%", value: 10}
:::

From 90 to 99% doesn't sound like much. For the database it's **ten times** less. And the other way round: if the rate drops from 99 to 90, it's hit by ten times the load.

```java
import java.util.concurrent.*;
class SmallCache<K, V> {
    private record Entry<V>(V value, long until) {}
    private final Map<K, Entry<V>> map;
    private final long ttl; private final java.util.function.LongSupplier clock;
    SmallCache(int max, long ttl, java.util.function.LongSupplier clock) {
        this.ttl = ttl; this.clock = clock;
        this.map = new LinkedHashMap<>(16, 0.75f, true) {                    // order of last use
            protected boolean removeEldestEntry(Map.Entry<K, Entry<V>> e) { return size() > max; }
        };
    }
    synchronized V get(K key, java.util.function.Function<K, V> load) {
        var e = map.get(key);
        if (e != null && e.until() > clock.getAsLong()) return e.value();
        V v = load.apply(key);
        map.put(key, new Entry<>(v, clock.getAsLong() + ttl));
        return v;
    }
}
long[] t = {0}; int[] loads = {0};
var cache = new SmallCache<String, String>(100, 60, () -> t[0]);
for (int i = 0; i < 5; i++) cache.get("tea", k -> { loads[0]++; return "₹20"; });
loads[0]                                          // 1
t[0] = 61; cache.get("tea", k -> { loads[0]++; return "₹22"; })      // "₹22", loaded again
```

So you've seen the inside: an upper limit, an expiry, a clock. In real life, take **Caffeine**.

:::sort
prompt: Into the cache?
buckets: [Good, Better not]
items:
  - {text: "Product descriptions", into: Good, why: "Read a thousand times, changed once a month."}
  - {text: "The account balance when paying", into: Better not, why: "Must be right. Ask the database."}
  - {text: "Exchange rates, 1 minute", into: Good, why: "Slow to fetch, and one minute old is all right."}
  - {text: "Search results for freely typed text", into: Better not, why: "Nearly every search is different. The hit rate's tiny, the memory full."}
  - {text: "The stock in the overview: \"few left\"", into: Good, why: "For displaying, yes. When ordering, check for real."}
:::

## The express arrives

:::slides
title: Stampede
nodes:
  c: crowd 0,1.4 400 requests
  k: cache 5,1.4 Cache | empty
  d: db 10,1.4 Database
frames:
  - title: "The entry's just expired"
    text: "All 400 see \"not there\". All 400 ask the database for the **same** thing."
    links: ["c ~> k", "k ~> d: 400 ×"]
    hot: [d]
  - title: "One fetches, the rest wait"
    text: "Per key only one loads. The others wait for its result."
    links: ["c ~> k", "k ~> d: 1 ×"]
    hot: [k]
  - title: "Even better: put on new chai in good time"
    text: "After 50 of 60 seconds, fetch anew in the background, and meanwhile hand out the old one. Nobody ever waits."
    links: ["c ~> k: at once", "k ..> d: in the background"]
    hot: [k]
:::

With Caffeine: `refreshAfterWrite(50, SECONDS).expireAfterWrite(5, MINUTES)`. And with Spring, `@Cacheable(sync = true)`.

And add **chance** to the expiry: whoever loads 10,000 products at 9:00 with exactly 60 minutes gets 10,000 misses at 10:00.

:::quiz
questions:
  - q: "`@Cacheable(\"prices\") Price price(long product, String customerGroup)`, and somebody sets `key = \"#product\"`. What happens?"
    options: ["It's faster", "Nothing", "It doesn't start", "The first one to ask determines the price for all: ordinary customers see the wholesale price"]
    answer: 4
    why: "The key must contain **everything** the answer depends on: language, currency, group, user. Forgotten users in the key are a data leak."
  - q: "After changing a price: write the new value into the cache, or delete the entry?"
    options: ["Write, saves a query", "Neither", "Delete: with two writers at the same time, the older value could be written last and remain", "Clear everything"]
    answer: 3
    why: "The next reader fetches the truth. And always a TTL on top, for the cases nobody thought of."
:::

## Where's the cache?

:::compare
title: Near or shared
tabs:
  - label: In the JVM (Caffeine)
    text: |
      Nanoseconds. But every one of 20 copies has its own: different ages, and empty after every deployment.
  - label: Shared (Redis, Valkey)
    text: |
      About a millisecond, over the network. All see the same, survives a deployment. One more system that can fail.
  - label: Both
    text: |
      Near for a few seconds, shared for minutes. Only if you really need it: two places with old values are harder to understand than one.
  - label: At the edge (CDN, browser)
    text: |
      `Cache-Control: max-age=60`. The fastest request is the one that never arrives.
:::

:::note
kind: warning
title: When the cache itself drops out
text: "The database is designed for 100 queries per second, with the cache in front of it for 10,000. If Redis goes, 10,000 come. If the system can't live without the cache, it's no longer an accelerator but a pillar. Then treat it like one: several copies, a limit in front of the database, and test the failure."
:::

:::order
prompt: "Before you introduce a cache"
items:
  - "Measure: what's really slow?"
  - "Can the query be made fast? (an index, less data)"
  - "How old may the answer be? Ask the business side"
  - "Estimate the hit rate"
  - "Key, upper limit, expiry"
  - "Measure hits, misses, load time"
why: "Step 2 is skipped most often. A missing index hidden behind a cache is still missing, and shows itself every time the cache's empty."
:::

:::video
youtube_id: 0eG58W4gjR8
title: "Spring Boot Caching | Redis Cache | Spring Cache | @Cacheable @CacheEvict @CachePut"
channel: CodeSnippet by Chetan
minutes: 35
why: "The annotations at work, first in memory, then with Redis."
:::

:::think
prompt: |
  Product page: price from the cache, TTL 10 minutes. A price is raised from ₹500 to ₹600. A customer sees 500, puts it in the basket and pays 600. They complain. What went wrong, and is "TTL to 10 seconds" the answer?
answer: |
  10 seconds make it rarer, not right. As long as display and payment read from different places, there's always a moment at which they differ. Even without a cache: the customer leaves the page open for an hour.

  The question isn't technical: **which price applies?** The business side has to decide:

  - **The one displayed applies.** Then put the price in the basket, with a time ("valid for 30 minutes"), and use this when paying. The shop bears the difference.
  - **The current one applies.** Then compare before paying: "The price has changed from ₹500 to ₹600. Continue?" Never silently.

  Both are fine. What isn't fine is what happens now: two truths, and the customer finds out from the bill.

  For the cache itself:

  1. When a price is changed, delete the entry (event `PriceChanged`), the TTL is only the safety net.
  2. In the overview, a few minutes of delay don't matter.
  3. In the basket and when paying, **always** the database.

  A good rule: *a cache is for looking, not for deciding.* As soon as money, permissions or the last seat depend on it, ask the source.
:::
