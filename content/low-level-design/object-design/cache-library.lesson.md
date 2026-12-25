---
title: "Exercise: a cache library"
level: advanced
minutes: 13
summary: "get, put, done? Not quite. What gets thrown out, when something is too old, what happens when a thousand threads ask for the same missing value at once, and how anyone notices whether it does any good."
outcomes:
  - Keep lookup and order fast at the same time
  - Choose between LRU, LFU and FIFO by the way it's used
  - Load a missing value only once, no matter how many are waiting
  - Make a cache safe for threads and observable
key_points:
  - One table finds, a second structure remembers who has to go. Both change together.
  - Which rule is best depends on the access pattern. So it's exchangeable.
  - Expiry is checked when reading, and tidied up in the background.
  - One load per missing key. Everyone else waits for the same result.
  - A cache without a hit rate is a guess.
references:
  - {kind: docs, title: "Caffeine wiki", url: "https://github.com/ben-manes/caffeine/wiki", source: Ben Manes, minutes: 20, why: "The best-known cache library for Java. Its interface is a good model."}
  - {kind: docs, title: "Caffeine: Efficiency", url: "https://github.com/ben-manes/caffeine/wiki/Efficiency", source: Ben Manes, minutes: 10, why: "Compares hit rates of LRU and newer rules on real traces."}
  - {kind: docs, title: "singleflight", url: "https://pkg.go.dev/golang.org/x/sync/singleflight", source: Go, minutes: 5, why: "The idea \"one load for everyone\" as a tiny package."}
  - {kind: docs, title: "functools.lru_cache", url: "https://docs.python.org/3/library/functools.html", source: Python, minutes: 5, why: "What Python already brings along. Often that's enough."}
interview:
  - q: Why does get need a lock too?
    level: intermediate
    a: "Because with LRU, reading changes something. The entry moves to the front, so several pointers are rewritten. If two threads do that at the same time, the list breaks. Some libraries avoid it by only noting reads in a buffer and working through them later in one go. Then the order is only roughly right, and reading is almost without a lock."
  - q: What do you do if the load fails?
    level: advanced
    a: "Everyone who's waiting gets the same error, and the entry in the table of running loads disappears so that the next call can try again. I don't store the error in the cache by default. If the source is down and a thousand requests a second come, though, I'd remember the failure for a second or two so as not to keep hammering it. And if there's still an expired value, I may return that, provided the caller has agreed to it."
---
The owner of a chai stall in Mumbai keeps a notebook next to the stove: *Mr Iyer, less sugar, ginger.* Looking it up is faster than asking.

But the notebook has only so many pages. When it's full, something has to be crossed out. **What?** And what if Mr Iyer has long since switched to coffee?

Those are the two big questions of every cache.

## What do callers see?

Four methods are enough:

```python
cache = Cache(capacity=10_000, ttl=60)

cache.get(key)                       # value, or None
cache.put(key, value)
cache.invalidate(key)                # throw it away, it has changed
cache.get_or_load(key, load_fn)      # the one people use most
```

A small question with large consequences: what does `get` return if the stored value is `None`? "User 7 has no address" is a good answer worth remembering. So internally use a marker of your own for "not there", and never `None`.

## A table and an order

Finding: a dictionary. But who was used least recently? A dictionary can't say that quickly. A sorted list knows it, but finding something in it takes long.

**So both, and they always have to match.**

:::slides
title: LRU with three places
nodes:
  m: db 0,1.5 Table
  a: doc 5.4,1.5 A
  b: doc 9,1.5 B
  c: doc 12.6,1.5 C
frames:
  - title: "Full"
    text: "On the left the most recently used, on the right the one that's been resting for longest. The table points directly to each entry."
    links: ["m -> a", "a <-> b", "b <-> c"]
    hot: [c]
  - title: "get(C)"
    text: "Found in the table. **And C moves to the front**, because it's just been used. Now B is at the end."
    links: ["m ~> c: found"]
    hot: [c]
  - title: "put(D)"
    text: "No room. B at the end goes, from the list **and** from the table. D goes to the front."
    links: ["m ..> b: deleted"]
    hot: [b]
:::

The list is linked in both directions, so that an entry can be taken out of the middle in one step. In Python, `OrderedDict` does it all in one: `move_to_end(key)` and `popitem(last=False)`.

## Which rule?

:::compare
title: Who gets crossed out?
tabs:
  - label: LRU
    text: |
      **What's been unused for longest.** What was needed just now will probably be needed again soon.

      Weakness: one pass over everything (a report, a backup) flushes out all that's useful, for things that are never needed again.
  - label: LFU
    text: |
      **What's used least often.** Survives such a pass.

      Weakness: last month's hit has a huge counter and stays forever. So let counters decay over time.
  - label: FIFO
    text: |
      **What came first.** Reading changes nothing, so it's very fast with many threads.

      Usually a bit worse at hitting, and sometimes surprisingly good.
  - label: Which one, then?
    text: |
      Record a day of accesses and play it through all three. Modern libraries mix: a small part LRU for new things, the rest by frequency.

      Because it depends, the rule sits behind an interface with three calls: `added(key)`, `used(key)`, `victim()`.
:::

:::quiz
questions:
  - q: "At 3 a.m. a report reads every product once. In the morning the cache is slow. Which rule did it have?"
    options: ["LFU", "None", "LRU", "Random"]
    answer: 3
    why: "A million products were \"used recently\", each of them exactly once. The few popular ones were pushed out."
  - q: "Why must table and order always be changed together?"
    options: ["If an entry is only missing from one, either memory grows for ever or a lookup finds something that has been thrown out", "For speed", "Python demands it", "They needn't be"]
    answer: 1
    why: "That's the invariant of the cache: the same keys in both. And it's what the lock protects later."
:::

## Too old

A price changed an hour ago, and the cache still says the old one. So each entry gets an end: `expires_at = now + ttl`.

Who notices when it's reached? **When reading:** too old, so treat it as not there. That's exact. But what nobody ever reads again stays in memory. **So additionally** tidy up in the background now and then, a small sample at a time.

One trap: if you load 10,000 entries at startup, all with 60 seconds, all of them expire **in the same second**. So add some chance: 60 seconds ± 10%.

## The stampede

`get_or_load` looks harmless:

```python
value = self.get(key)
if value is None:
    value = load_fn(key)      # takes 200 ms
    self.put(key, value)
```

The home page, 1,000 requests a second. The entry expires. In the 200 ms until it's there again, **200 requests** find nothing, and all 200 ask the database the same question. It gets slower because of that, so it takes longer, so more come.

:::order
prompt: One load for everyone
items:
  - "Request 1 finds nothing and enters in a table: 'key X is being loaded'"
  - "Request 1 begins loading, without holding the lock"
  - "Requests 2 to 200 find nothing either, but see the note and wait for this result"
  - "The value is there. It goes into the cache, and the note is removed"
  - "All 200 get the same value"
why: "The database gets one question instead of 200. Loading happens **without** the lock, otherwise requests for completely different keys would have to wait too."
:::

```python
def get_or_load(self, key, load_fn):
    with self._lock:
        value = self._lookup(key)
        if value is not MISSING:
            return value
        flight = self._loading.get(key)
        if flight is None:
            flight = self._loading[key] = Future()
            mine = True
        else:
            mine = False
    if not mine:
        return flight.result()                 # waits, or raises the same error
    try:
        value = load_fn(key)
        with self._lock:
            self._store(key, value)
        flight.set_result(value)
        return value
    except BaseException as e:
        flight.set_exception(e)
        raise
    finally:
        with self._lock:
            self._loading.pop(key, None)
```

:::note
kind: warning
title: A race that's easily overlooked
text: "While request 1 is loading, somebody changes the value and calls `invalidate(X)`. The cache is empty, so nothing happens. **Then request 1 stores the old value**, and for 60 seconds it's wrong. Solution: `invalidate` also removes the note about the running load, and whoever's loading only stores if their note is still there."
:::

## Many threads

One lock around everything is **right**, and for most programs fast enough. Measure before you build more.

If it becomes a bottleneck: 16 small caches side by side, and the hash of the key decides which. Then only those who happen to want the same sixteenth get in each other's way. The price: each part throws out its own oldest one, not the oldest overall. Nobody notices.

## Does it do any good?

:::cards
title: The five numbers that belong to the library
items:
  - {front: "Hit rate", back: "Hits ÷ requests. At 95%, the source is asked 5 times per 100. **At 90% it's 10, twice as many.** Small differences at the top are large ones for the source."}
  - {front: "Thrown out for lack of space", back: "A lot, with a poor hit rate: too small."}
  - {front: "Expired", back: "A lot, although nothing changed: the time is too short."}
  - {front: "Loading time", back: "Says what a hit is worth. If loading takes 1 ms, you may not need a cache."}
  - {front: "Loading errors", back: "If this rises, the cache is currently hiding a broken source. As long as the entries last."}
:::

:::sort
prompt: Is that a good candidate for this cache?
buckets: [Good, Better not]
items:
  - {text: "Product descriptions, read 1,000 times a second, changed weekly", into: Good, why: "Lots of reading, little change, and a minute old doesn't bother anyone."}
  - {text: "Account balance before a withdrawal", into: Better not, why: "A stale value here costs money. Ask the source."}
  - {text: "Search results for completely individual queries", into: Better not, why: "Hardly any query comes twice. The hit rate would be near zero, and the memory full."}
  - {text: "Exchange rates that a provider bills per query", into: Good, why: "Every hit saves money, and the rates only change every minute."}
:::

:::video
youtube_id: z9bJUPxzFOw
title: "L18. Implement LRU Cache"
channel: take U forward
minutes: 24
why: "Goes through table and linked list step by step, for whoever wants to build the core by hand."
:::

:::think
prompt: |
  Your service has 20 instances, each with this cache in memory (ttl 60 s). A customer changes their address, sees the new one, reloads the page and sees the old one, then the new one again. Why? Which solutions are there, and which do you take?
answer: |
  **Why:** each instance has a cache of its own. The change went to instance 3, which called `invalidate`. The other 19 know nothing about it, and for up to 60 seconds show the old address. Depending on which instance the reload reaches, the customer sees old or new. The jumping back and forth is worse than being old, as it looks broken.

  **Possible:**

  1. **Send a message to all** ("address 7 changed"), e.g. through Redis pub/sub. Each one throws it away. Usually within milliseconds, but a message can get lost. The 60 seconds remain as a safety net.
  2. **A shared cache** (Redis) for all. One truth, but every request goes through the network, about 1 ms in place of a microsecond.
  3. **Don't cache** their own data for the person who has just changed it, for example by reading directly from the source for one minute after a change.

  **I'd take 3** for the address and leave the rest. The person who made the change is the only one who notices the difference, and they need it to be right. It's a small change, and there's no new system to look after. If it turns out that others are bothered by it as well, 1 is next.
:::
