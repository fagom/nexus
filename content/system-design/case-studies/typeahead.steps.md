## 1
### What happens between two keystrokes

You tap a search box and type `how to b`. Before your finger reaches the next key, a list has appeared:

```
how to b|
  how to boil eggs
  how to bake bread
  how to book train tickets
  how to block a number
  how to buy gold
```

That feature is **typeahead**, or autocomplete. It is a lovely interview question because the functionality can be stated in one sentence and the constraint is brutal.

### The constraint is time

A fast typist presses a key every 100 to 150 ms. **If suggestions take 400 ms, they describe what the person was typing three letters ago**, and they are worse than useless, because the list changes under their eyes.

So the target is that suggestions appear within about **100 ms of a keystroke**, which after subtracting the network leaves **the server something like 20 to 50 ms**, at p99.

Hold that against what the server is being asked: *out of hundreds of millions of distinct queries people have ever typed, find the 5 most popular that start with these characters.* **In 20 ms.** The design follows almost entirely from that sentence.

### Scope

Questions worth asking first, with reasonable answers:

| Question | Take this |
|---|---|
| Complete whole queries, or individual words? | **Whole queries**, from what people have searched |
| How many suggestions? | 5 to 10 |
| Ranked by what? | **Popularity.** No personalisation at first |
| How fresh? | Hourly is fine, with faster handling of breaking news |
| Typos? | Later, as an extension |
| Languages? | One, to start |

### Numbers

```
searches               500 million a day  ≈  6,000 per second
keystrokes per search  about 15
requests after client-side debouncing
                       about 5 per search ≈ 30,000 per second
peak                   × 3               ≈ 90,000 per second

distinct queries worth suggesting         ≈ 10 million
average length                              25 characters
raw size                                  ≈ 250 MB
```

Two results are worth saying aloud:

- **The read rate is a multiple of the search rate.** Typeahead traffic is larger than search traffic itself
- **The data is small.** Ten million queries is a few hundred megabytes, or a few gigabytes with structure around it. **It fits in the memory of one machine.** So this can be served entirely from RAM, and that is how 20 ms becomes possible

### Why a database query is not the answer

The first thing most people would write:

```sql
SELECT query FROM queries
WHERE query LIKE 'how to b%'
ORDER BY searches DESC
LIMIT 5;
```

It is correct. An index can find the rows starting with `how to b`, and there might be **80,000 of them**, which must then be sorted by popularity to find five. For the prefix `h`, there are **a million.**

And notice the perverse shape: **the shortest prefixes are the most expensive, and they are also the most frequently requested**, since every search passes through them. We need a structure in which finding the top 5 for `h` costs the same as for `how to b`.

### Debouncing, on the client

One more piece belongs in the first step, because it is free. Do not send a request for every keystroke. **Wait until the typing pauses briefly**, and cancel any request that has been overtaken:

```javascript
let timer, controller;

input.oninput = () => {
  clearTimeout(timer);
  timer = setTimeout(async () => {
    controller?.abort();                 // drop the stale one
    controller = new AbortController();
    const res = await fetch(`/suggest?q=${encodeURIComponent(input.value)}`,
                            { signal: controller.signal });
    render(await res.json());
  }, 80);
};
```

This is **debouncing.** It removes a large share of the requests, and the `abort` fixes a real bug: without it, **the slow response for `how` can arrive after the fast one for `how to` and overwrite it.**

### Reading the diagram

Two boxes: a search box marked **debounce 80 ms** and a suggest service marked **trie in memory.** You now know the first label. The second is the data structure that makes the constraint achievable, and it is the next step.

### What an interviewer will push on

*"Why not just use `LIKE 'prefix%'` on a table?"* It finds all matches and then has to sort them by popularity, and short prefixes match millions of rows. With a 20 ms budget we want the top results precomputed per prefix, in memory.

> **New words**
> - **Typeahead (autocomplete):** suggesting completions of a query while the user is typing it.
> - **Prefix:** the characters typed so far, at the start of a possible query.
> - **Debounce:** waiting for a short pause in events before acting on them.

### Check yourself

**1. A response for `ca` arrives after the response for `cat` has been rendered. What goes wrong without protection, and what is the fix?**
The older suggestions overwrite the newer ones. Cancel in-flight requests when a new one starts, or ignore responses for text that is no longer in the box.

**2. Why is it significant that the set of suggestible queries is only a few gigabytes?**
It fits in memory, so requests can be answered without touching disk or a database, which is what makes the latency target realistic.

## 2
### A tree made of letters

We need a structure that answers *"the top 5 queries starting with this prefix"* in microseconds. It is built in two ideas.

### Idea 1: share the beginnings

Take five queries: `tea`, `team`, `teapot`, `ten`, `toast`. They have a lot of letters in common. Store them as a tree in which **each edge is a letter**, so that shared beginnings are stored once:

```
        (root)
          │ t
          t
        ┌─┴──┐
      e │    │ o
        te   to
     ┌──┴─┐   │ a
   a │  n │   toa
    tea  ten   │ s
   ┌─┴─┐      toas
 m │   │ p     │ t
 team  teap   toast
        │ o
       teapo
        │ t
       teapot
```

This is a **trie**, pronounced like "try". Every node stands for a prefix. To find everything starting with `te`, walk `t`, then `e`, and **everything below that node is a match.**

Notice what the walk costs: **one step per character typed.** Whether the trie holds five queries or ten million, reaching the node for `te` is two steps.

### But then we would have to search below

Reaching the node is instant. Below the node for `h` there may be a million queries, and we would have to visit all of them to find the five most popular. We have the same problem as the SQL query.

### Idea 2: write the answer on the node

So do that work **in advance.** When building the trie, at every node, compute the top 5 completions below it and **store them on the node itself.**

```
node "te"
  top: [ ("tea",    91_000),
         ("teapot", 14_200),
         ("team",   12_800),
         ("ten",     9_100),
         ... ]
```

Now a query is: **walk to the node, return the list that is written there.** For `h`, one step and a read. For `how to b`, eight steps and a read. The size of the subtree no longer matters.

It is the same idea as an index at the back of a book: somebody did the searching once, so that readers do not have to.

### The code is short

```python
class Node:
    __slots__ = ("children", "top")
    def __init__(self):
        self.children = {}
        self.top = []

def build(queries, k=5):
    root = Node()
    # most popular first, so each node's list fills in order
    for text, count in sorted(queries, key=lambda q: -q[1]):
        node = root
        for ch in text:
            node = node.children.setdefault(ch, Node())
            if len(node.top) < k:
                node.top.append(text)
    return root

def suggest(root, prefix):
    node = root
    for ch in prefix:
        node = node.children.get(ch)
        if node is None:
            return []
    return node.top
```

The one clever line is the `sorted`. **By inserting queries from most to least popular, the first five that pass through any node are that node's top five.** No merging is needed. It is very writable on a whiteboard.

### What we traded

Every design choice here is the same trade, so state it:

| | Search at query time | **Precomputed at each node** |
|---|---|---|
| Time to answer | Proportional to matches. Up to seconds | **Proportional to prefix length. Microseconds** |
| Memory | Small | **Larger**: a list at every node |
| Updating one query's count | Trivial | **Awkward**: every ancestor's list may change |

We spent memory and update cost to buy read speed. For a system with 90,000 reads a second and data that can be an hour old, **that is obviously the right direction.** Step 4 deals with the awkward bottom row by never updating in place at all.

### Making it smaller

Two standard refinements, worth a sentence each:

- **Compress chains.** In the drawing, `teapo` has a single child. Runs of nodes with one child can be merged into one edge labelled `pot`. This is a radix tree
- **Cap the depth.** Past 30 or 40 characters, suggestions add little. Stop building
- And store **ids into a string table** on the nodes, and not copies of the strings

### Is there an alternative?

A fair question. A plain hash map from every prefix to its top 5, `{"te": [...], "tea": [...]}`, gives the same lookup and is even simpler. It uses more memory, since prefixes are stored whole, and at this data size **it is a perfectly reasonable answer**, including as rows in Redis. Mentioning it shows that you know the trie is a means and not the point. The point is **precomputing the answer per prefix.**

### Reading the diagram

A new box: **node "how to b".** It is one node of the trie, pulled out for you to look at. Say what is stored in it, and then narrate a request: eight steps down, one list read, done.

### What an interviewer will push on

*"What data structure would you use?"* A trie in memory with the top-k completions precomputed at every node, so a lookup costs O(prefix length) regardless of how many queries match. Then name the cost: more memory, and updates are expensive, so it is rebuilt offline.

> **New words**
> - **Trie (prefix tree):** a tree in which each path from the root spells a prefix, so strings with a common beginning share nodes.
> - **Top-k:** the k highest-ranked items.
> - **Radix tree:** a compressed trie in which chains of single-child nodes are merged.

### Check yourself

**1. With top-5 precomputed at each node, how does the cost of answering `a` compare with answering `apple pie recipe`?**
`a` is cheaper: one step instead of sixteen. Neither depends on how many queries start with the prefix.

**2. What is the main disadvantage of storing the top-k at every node?**
Memory, and the cost of updates: a change in one query's popularity can alter the stored lists of all its ancestor nodes.

## 3
### The same question, a million times

We can answer in microseconds. Now look at **what is being asked.**

Everyone who searches for anything starting with `w` sends a request for `w`. Think about the distribution of the 90,000 requests arriving this second:

| Prefix | Roughly how often it is asked |
|---|---|
| `w` | **Thousands of times a second** |
| `wh` | Hundreds to thousands |
| `weath` | Hundreds |
| `weather in kochi on tu` | **Once today** |

Short prefixes are few and repeated endlessly. There are only 26 one-letter prefixes and 676 two-letter ones. **A small number of distinct requests makes up a large share of all traffic.** And the answer to each is the same for everybody, and changes once an hour.

That is a description of something that should be cached.

### Cache it in three places

**In the browser.** A person types `weat`, deletes the `t` and types it again. The answer for `wea` has been asked for twice in two seconds. A small map in the page answers the second one **with no network at all**:

```javascript
const cache = new Map();

async function suggestions(q) {
  if (cache.has(q)) return cache.get(q);
  const res = await fetch(`/suggest?q=${encodeURIComponent(q)}`);
  const list = await res.json();
  cache.set(q, list);
  return list;
}
```

**At the CDN.** The request is a `GET` whose URL fully determines the response, which makes it ideal. One header:

```http
GET /suggest?q=wea

HTTP/1.1 200 OK
Cache-Control: public, max-age=600
```

Now the first person in Chennai to type `wea` in a ten-minute period reaches our servers, **and everyone else is answered from Chennai in about 15 ms.** This helps twice: it removes load, and it removes the long network round trip, **which was most of the 100 ms budget.**

**In the service.** What gets past both is answered from the trie, which is already memory.

### Count what is left

Illustrative, and the shape is right:

```
keystrokes                         200,000 /s
after debounce                      90,000 /s
after the browser cache             65,000 /s
after the CDN                       20,000 /s   ← our servers see this
```

**A tenth of the keystrokes reach us**, and the ones that do are disproportionately long, rare prefixes. A few machines serve it.

### Make the cache key behave

A cache is only as good as its hit ratio, and small details destroy it. **Normalise the prefix** on the client before building the URL, or these are four different cache entries for one question:

```
"Weather"   "weather"   " weather"   "weather "
```

Lowercase it, trim it, collapse repeated spaces. And **keep anything user-specific out of the request.** If the URL includes a session id or a tracking parameter, every user's `wea` is unique and the CDN hit ratio goes to zero.

### Which raises personalisation

A good follow-up: *"we want to show your own recent searches first."* A personalised response cannot be shared in a CDN. The clean answer is to **split the two**:

- **Global suggestions** from the server, cached for everyone
- **Your recent searches** kept on the device, matched locally
- **Merged in the browser**

The shared part stays shared, the private part never leaves the phone and nothing needed to become uncacheable. It is a pleasing piece of design and worth offering.

### How stale may it be?

The CDN TTL is a product decision with a specific consequence. At ten minutes, **a suggestion that should disappear can linger for ten minutes.** For "bake bread" nobody cares. For something defamatory that has just been reported, somebody cares very much. So there must be a way to purge, and a filter that applies faster than the TTL. That is step 8, and it is good to notice the need now.

### Reading the diagram

A new box between the search box and the service: **edge cache, short prefixes.** Put two requests through the diagram: `w`, and `weather in kochi on tu`. They should end at different boxes. That difference is why the cache works.

### What an interviewer will push on

*"How would you reduce load on the suggestion servers?"* Debounce and cancel on the client, cache in the browser and cache `GET` responses at the CDN, since short prefixes dominate traffic and are identical for all users. Keep personal suggestions on the client so responses stay shareable.

> **New words**
> - **Cache key:** the value, such as a URL, that identifies a cached response.
> - **TTL:** time to live. How long a cached response may be served.

### Check yourself

**1. Why are short prefixes especially good candidates for caching?**
There are very few of them and every search passes through them, so each is requested an enormous number of times with the same answer.

**2. A team adds `&user_id=...` to suggestion requests for analytics and server load triples. Why?**
The user id is part of the URL, so every user's request has a different cache key and the CDN stops serving hits.

## 4
### Where do the suggestions come from?

So far, the trie existed. Somebody has to make it, and keep it current. The source is pleasant: **people tell us what they search for, by searching for it.** The search logs are the dataset.

### The tempting design: update the trie live

Each time someone searches `how to boil eggs`, increment its count and fix up the trie. Walk through what that asks for:

- **6,000 searches a second**, each modifying counts and potentially the top-5 lists of **every ancestor node**
- Writes into a structure that **tens of thousands of requests a second are reading**, so now there are locks on the hot path
- **No opportunity to filter.** A query typed by a troll 500 times in a minute becomes a suggestion, immediately, in front of millions of people

And ask what we would gain: suggestions that are fresh to the second. **Nobody needs `how to boil eggs` to be fresh to the second.**

### So build it offline, and swap it in

Once an hour, a batch job builds a **complete new trie** from the logs. The serving machines load it and switch over. The serving trie is **never modified at all.**

```
search logs ──▶ builder ──▶ trie snapshot ──▶ suggest servers
                (hourly)    (a file in        (load, verify,
                             object storage)   switch)
```

This split, **heavy work offline, immutable artefact, simple serving**, is one of the most reusable patterns in system design. It appears in search indexes, recommendation systems and feature stores.

### What the builder does

Five stages, and each exists for a reason.

**1. Count.** Aggregate queries from the logs, after normalising case and spacing.

**2. Decay.** Raw counts over all time would suggest last year's World Cup for ever. Weight recent searches more:

```python
score = sum(
    count * 0.5 ** (days_ago / 7)     # half-life: one week
    for days_ago, count in daily_counts
)
```

A search from today counts fully, one from a week ago counts half and one from a month ago barely counts.

**3. Filter.** Remove what must never be suggested:

- Slurs, sexual content and hate
- **Anything resembling personal data**: phone numbers, email addresses, card numbers. **People paste astonishing things into search boxes**
- **Queries typed by too few distinct people.** If fewer than, say, 50 different users have searched it, drop it. That protects privacy and blunts manipulation in one rule

**4. Build** the trie with top-5 per node, as in step 2.

**5. Validate, then publish.** This stage is the one people forget:

```python
def safe_to_publish(new, current):
    return (
        0.8 < new.size / current.size < 1.25
        and new.suggest("how to") != []
        and golden_queries_pass(new)
        and not blocked_terms_present(new)
    )
```

If the log pipeline broke last night and the new trie has 3% of the usual queries, **you want the job to refuse to publish it.** Yesterday's suggestions are far better than none.

### Swapping it in

On each server, loading the new trie must not interrupt requests:

1. Download the snapshot and build or map it **in the background**, while the old one serves
2. **Swap one reference** from old to new, which is atomic
3. Free the old one

```python
current = load(snapshot_id)      # serving

def refresh(new_id):
    global current
    fresh = load(new_id)         # slow, off to the side
    fresh.self_check()
    current = fresh              # instant
```

A request either sees the old trie or the new one, never a half-built one. It needs enough memory for two copies briefly. **And roll it out to a few servers first**, since a bad snapshot is as dangerous as a bad deploy.

### Versioned snapshots give you rollback

Keep the last few in object storage. If this hour's suggestions are wrong in some way nobody anticipated, **recovery is pointing the servers at the previous file.** It takes a minute and needs no understanding of what went wrong.

### Reading the diagram

A second path has appeared, along the bottom: **search logs, hourly builder with counts · decay · filters, trie snapshots** and an arrow up into the service. Notice that there are now two completely separate flows, one that answers users in milliseconds and one that takes many minutes and no user waits for. Trace each.

### What an interviewer will push on

*"How do suggestions get updated as search trends change?"* Aggregate the search logs in a periodic job, with time decay, filtering and a minimum number of distinct users, build an immutable trie, validate it and atomically swap it into the servers. Mention rollback to the previous snapshot.

> **New words**
> - **Snapshot:** an immutable, versioned copy of a built dataset.
> - **Time decay:** weighting older events less than recent ones.
> - **Half-life:** the time after which an event's weight has halved.

### Check yourself

**1. Why rebuild the trie offline and not update it on each search?**
Live updates would put writes and locks on a read-heavy structure and publish queries with no chance to filter them. Hourly freshness is good enough.

**2. The nightly log export failed and the builder produced a trie with 50 entries. What should happen?**
Validation should reject it on size and golden-query checks, and the servers should keep serving the previous snapshot.

## 5
### 4:12 pm, an earthquake

The hourly build finished at 4:00 and the suggestions are excellent. At 4:12 there is an earthquake in Guwahati.

Within two minutes, hundreds of thousands of people type `earth` into the search box, wanting `earthquake guwahati`. **The box suggests `earth day 2026` and `earthquake meaning in hindi`.** The query everybody wants did not exist an hour ago, so it is not in the trie, and it will not be until the 5:00 build finishes.

For the most important searches of the day, the feature is at its worst.

### Do not speed up the whole pipeline

The first instinct is to run the builder every minute. But look at what it does: reads weeks of logs, filters ten million queries, builds and validates a full trie and ships gigabytes to every server. **Running that every minute, to learn about perhaps fifty new queries, is the wrong shape of solution.**

What is different in the last ten minutes is **small.** So handle the small thing separately.

### A small, fast layer on top

Alongside the big trie, keep a second structure: **an overlay of queries that are rising right now.** A few thousand entries, updated every few seconds by a stream job reading the search events.

```
big trie            10 million queries, rebuilt hourly
trending overlay    ~5,000 queries,     updated every 10 s
```

At query time, ask both and merge:

```python
def suggest(prefix, k=5):
    base  = trie.suggest(prefix)          # precomputed
    fresh = trending.suggest(prefix)      # tiny
    return merge(fresh[:2], base, k)      # at most 2 trending
```

At 4:15, `earth` returns:

```
earthquake guwahati          ← overlay
earthquake today             ← overlay
earth day 2026               ← trie
earthquake meaning in hindi  ← trie
earth hour                   ← trie
```

The `fresh[:2]` is a deliberate cap. **Trending entries may take some slots and never the whole list**, so a bad minute in the stream cannot replace every suggestion on the site.

### What does "rising" mean?

This is the interesting definition, because **"most searched in the last ten minutes" is the wrong one.** The most searched query in any ten minutes is `weather`, or a social network's name. They are not news.

What matters is **searched much more than usual.** Compare the current window with the query's own normal level:

```python
def trend_score(q):
    now_rate = count(q, last="10m") / 10
    normal   = baseline_per_minute(q, hour_of_week())
    return now_rate / (normal + 5)        # +5 damps tiny numbers
```

| Query | Per minute now | Normal | Score |
|---|---:|---:|---:|
| `weather` | 9,000 | 8,800 | **1.0.** Not trending |
| `earthquake guwahati` | 14,000 | 0 | **2,800.** Trending |
| `asdfgh` | 6 | 0 | 1.2. Noise, held down by the +5 |

And the baseline is for **this hour of this weekday**, so that `breakfast near me` does not trend every morning at 8.

### Fast means less checked

The hourly build had time to filter carefully. A path that publishes in seconds is **exactly what a manipulator would like to reach**: get a few hundred bots to search a slur about a public figure and have the site suggest it to the nation.

So the overlay has stricter entry rules than the trie:

- **A minimum number of distinct users**, from many networks
- The same **blocklists**, applied before entry
- **Extra care with names of people** combined with accusations, which many products exclude from trending altogether
- **A kill switch** that turns the overlay off and falls back to the trie alone
- Entries **expire on their own** after an hour or two, by which time the next build has them

### And the cache

One interaction with step 3 to catch: **the CDN is holding the 4:05 answer for `earth` for ten minutes.** The overlay is useless if nobody is asking the server. So shorten the TTL, to a minute or so, or purge the affected prefixes when something starts trending strongly.

### A general pattern

Step back and notice the architecture: **a large, accurate, slow layer and a small, approximate, fast layer, merged at read time.** It is the same shape as batch plus stream from the earlier lesson, as celebrity posts merged into a feed and as a database plus a cache of recent writes. Naming the shape when you use it is a good interview habit.

### Reading the diagram

A new box: **trending overlay, last 10 min**, fed by the logs and feeding the service directly. Compare the two paths into the service: one goes through a builder and snapshots and takes an hour, and one takes seconds. Narrate 4:15 on the diagram.

### What an interviewer will push on

*"A major event happens. How quickly can it appear in suggestions?"* Within a minute or so, through a small streaming overlay of queries whose current rate is far above their baseline, merged with the hourly trie at read time. Then volunteer the abuse risk and the stricter filters on that path.

> **New words**
> - **Overlay:** a small, frequently updated dataset merged over a larger, slowly updated one.
> - **Baseline:** the normal level of a measurement, against which current values are compared.

### Check yourself

**1. Why not define trending as "the most searched queries in the last ten minutes"?**
That list is dominated by queries that are always popular. Trending should measure how far a query is above its own usual rate.

**2. The overlay is updated within seconds, yet users do not see trending suggestions for ten minutes. What would you check?**
The CDN and browser cache TTLs on suggestion responses.

## 6
### When it no longer fits

So far, the whole trie lives in the memory of each server, and we scale by adding identical servers. **This is a very good situation and you should stay in it as long as you can.** Every server can answer every request, and losing one is uneventful.

It ends if the data outgrows a machine. Suppose the product expands to fifteen languages and to longer suggestions, and **the trie is now 400 GB.** We must split it.

### Split by prefix

The trie has an obvious seam. A request for `cha` needs only the part of the tree under `c`. **So give different subtrees to different machines.** A router looks at the first characters and forwards the request.

```
request "cha"  ──▶  router  ──▶  shard for c…
request "wea"  ──▶  router  ──▶  shard for w…
```

The property that makes this good: **every request is answered by exactly one shard.** No fan-out, no merging, no waiting for the slowest of many.

### "26 shards, one per letter"

The obvious split, and it is wrong in an instructive way. **Words are not evenly distributed over letters.** In English, far more queries begin with `s` or `c` than with `x` or `z`. And requests are lopsided too:

```
traffic by first letter, illustrative

s  ████████████████████  11%
c  ████████████████       9%
w  ███████████████        8%   (who, what, when, why, weather)
h  ██████████████         8%   (how)
...
x  █                      0.2%
z  █                      0.3%
```

Split alphabetically and **the `s` machine is on fire while the `x` machine does nothing**, and you have paid for 26.

### Split by traffic

So choose the boundaries from measurements, so that **each shard receives about the same load**, and let a heavy letter be divided on its second or third character:

```
shard 1   a   – bz
shard 2   c   – ch
shard 3   ci  – dz
shard 4   e   – gz
shard 5   h   – how s
shard 6   how t – iz
shard 7   j   – rz
shard 8   s   – sm
...
```

It looks odd and it balances. Note shard 6: **`how t` alone is a meaningful slice of the world's curiosity.**

The routing table is tiny, a sorted list of boundaries held in memory:

```python
import bisect

BOUNDS = ["", "c", "ci", "e", "h", "how t", "j", "s"]

def shard_for(prefix: str) -> int:
    return bisect.bisect_right(BOUNDS, prefix) - 1
```

The builder computes the boundaries from last week's traffic and publishes them **with** the snapshots, so that routing and data change together.

### A wrinkle with short prefixes

A request for `h` spans several shards, since `h` to `how t` is split. Who answers it? **Nobody needs to compute it**: the top 5 for every short prefix is precomputed by the builder and held by the router, or simply served by the CDN, which was answering nearly all of them already. There are only a few thousand one and two letter prefixes.

### Why not hash the prefix?

A reasonable question, since hashing balances keys automatically. It does work for lookups: `hash("cha") → shard 4`. Two things weigh against it:

- **It does not balance traffic**, only keys. A hot prefix is hot wherever it lands
- **It destroys locality.** As someone types `c`, `ch`, `cha`, `char`, their requests hit four different machines, and a trie's shared structure is lost

For range-friendly data with an ordered key, range partitioning by measured load is the better fit.

### Replicate each shard

Sharding split the data, **and in doing so created machines that are each essential.** If shard 6 is one machine and it dies, nobody can complete `how to`. So every shard runs as **at least three replicas in different zones**, and the hottest shards get more replicas than the quiet ones.

The two knobs are independent, which is worth saying: **shards for memory, replicas for traffic and failures.**

### And decide the freshness question

The callout: say how fresh suggestions must be, because it decides batch or streaming. It is worth having as a small table in your head:

| Requirement | Design |
|---|---|
| A day old is fine, such as a product catalogue search | **Nightly batch only** |
| An hour, with breaking news in a minute, such as web search | **Hourly batch + trending overlay** |
| New items must appear in seconds, such as searching for a user who just signed up | **A mutable index updated from a stream**, a different design |

The third row is a good one to know: searching over **usernames** looks identical to this problem and is not, because a person expects to find their friend thirty seconds after they join.

### Reading the diagram

The boxes have not changed: the suggest service is now many machines behind one label. Draw them in your head, three shards by three replicas, and trace `how to b` to one machine. Then kill that machine and trace it again.

### What an interviewer will push on

*"The trie doesn't fit on one machine. How do you shard it?"* Range-partition by prefix, with boundaries chosen from measured traffic and not alphabetically, so each request goes to one shard. Replicate each shard for availability and read capacity. Precompute very short prefixes separately, since they span shards.

> **New words**
> - **Range partitioning:** splitting data into shards by contiguous ranges of the key.
> - **Hot shard:** a shard receiving much more traffic than the others.

### Check yourself

**1. Why is one shard per letter of the alphabet a poor split?**
Both the number of queries and the request volume vary hugely by first letter, so some shards would be overloaded while others idle.

**2. A shard holds 50 GB and fits easily on a machine, but it receives twice the traffic that machine can serve. Do you split it or replicate it?**
Add replicas. The problem is request volume and not data size.

## 7
### `wether`

A person types `wether in pu`. The trie walks `w`, `e`, `t`, `h`, `e`, `r` and finds, at best, something about sheep. They wanted **weather in pune.** One missing letter and the feature has nothing for them.

Typos are common, especially on phones, so at some point someone asks for **fuzzy matching.** This step is about adding it without destroying the latency we built the whole design around.

### What "close" means

The standard measure is **edit distance**: the fewest single-character insertions, deletions or substitutions that turn one string into another. (A common variant also counts swapping two adjacent letters as one.)

```
wether  → weather    insert a            distance 1
wather  → weather    insert e            distance 1
weathet → weather    t → r               distance 1
wetehr  → weather    two or more edits   distance 2+
```

Most real typos are at distance 1. **So "allow one edit" captures most of the benefit.**

### Look at what it costs

An exact lookup walks **one path** down the trie. A fuzzy lookup does not know which character is wrong, so **at every position it must consider other paths**: perhaps this letter should be a different one, perhaps one is missing here, perhaps one is extra.

For a 6-character prefix and a 26-letter alphabet, the variants at distance 1 alone:

```
substitutions   6 × 25  = 150
deletions       6       =   6
insertions      7 × 26  = 182
                         ────
                          ~340 prefixes to look up
```

**At distance 2, it is on the order of 50,000.** So one edit of tolerance multiplies the work by a few hundred, and two edits make it unaffordable per keystroke. That is why the step is titled the way it is.

(Walking the trie while tracking edit distance prunes much of this, since most variants are not prefixes of anything. It remains far more work than an exact walk.)

### So do not pay unless you need to

Look at the traffic. **Most prefixes are typed correctly and have plenty of exact matches.** Charging every request for fuzzy search would be paying, a hundred times a second, for a problem that request does not have.

So make it a fallback:

```python
def suggest(prefix, k=5):
    exact = trie.suggest(prefix)
    if len(exact) >= 3:
        return exact[:k]                 # the fast path

    if len(prefix) < 4:
        return exact                     # too short to correct

    fuzzy = trie.suggest_within(prefix, edits=1,
                                budget_ms=8)
    return dedupe(exact + fuzzy)[:k]
```

Three conditions, each earning its place:

- **Only when exact matching found too little.** `weath` never pays
- **Only when the prefix is long enough.** At two characters, "one edit away" matches almost everything and means nothing
- **With a time budget.** After 8 ms, return what there is

### Rank the corrections sensibly

`wether` is distance 1 from `weather` and also from `whether`. Order the candidates by **popularity, with a penalty for having needed a correction**, so that an exact match always beats a corrected one of similar popularity.

A refinement used in real systems: not all typos are equally likely. **`r` for `t` is a neighbouring key and `r` for `p` is not.** Weighting substitutions by keyboard distance, or better, **learning from the logs what people type and then correct themselves to**, improves results a great deal. When thousands of people search `wether`, see nothing and then search `weather`, they have labelled the data for you.

That suggests the cheapest implementation of all: **mine common misspellings offline and add them to the trie as aliases.** `wether` points at `weather` in the snapshot, and at serving time it is an exact hit, costing nothing extra. Moving work from query time to build time, again.

### Quantify it

The callout asks you to say how much latency one typo of tolerance adds. An answer with numbers, hedged as estimates:

> "An exact lookup is well under a millisecond in memory. Distance-1 search over a trie is typically a few milliseconds, so I'd give it an 8 ms budget and only run it when exact matching returns fewer than three results. If that's, say, 8% of requests, the median doesn't move and the p99 grows by about the budget."

The structure is what matters: **the cost when it runs, how often it runs and what that does to p50 and p99 separately.**

### Where the trie stops being the right tool

If the requirements grow to matching words in any order, `pune weather`, tolerating several typos and searching inside words, **you have left typeahead and arrived at search**, and an inverted index such as Lucene's is the appropriate technology. Saying where your design's limits are is worth more than stretching it.

### Reading the diagram

No new boxes. It all happens inside the suggest service. Narrate three requests through it: `weath`, `wether in pu` and `xq`. Each should take a different branch of the function above.

### What an interviewer will push on

*"Add typo tolerance."* Edit distance 1, only when exact results are insufficient and the prefix is long enough, under a time budget. Mention the combinatorial cost that justifies those conditions, and that frequent misspellings can be precomputed as aliases from query logs.

> **New words**
> - **Edit distance:** the minimum number of single-character edits needed to turn one string into another.
> - **Fuzzy matching:** finding entries that are close to the input and not necessarily identical.
> - **Alias:** an additional key that leads to an existing entry, such as a common misspelling.

### Check yourself

**1. What is the edit distance between `gogle` and `google`?**
1: insert an `o`.

**2. Why not run fuzzy matching on every request?**
It costs orders of magnitude more than an exact lookup, and most requests already have good exact matches. Running it as a fallback keeps the common case fast.

## 8
### A phone call from legal

It is a Sunday. Legal calls: when people type the name of a well-known school principal into our search box, **the third suggestion is an accusation of a serious crime against them.** It is false. A rumour circulated on messaging groups on Friday, thousands of people searched for it and our system, working exactly as designed, **started recommending it to everyone who types the name.**

They would like to know how quickly it can be gone.

### Count the delays

With the design so far, the honest answer:

```
fix the filter list                  10 min
wait for the next hourly build      up to 60 min
build, validate, publish             25 min
servers load the new snapshot         5 min
CDN copies expire                    10 min
browser caches expire                10 min
                                    ───────
                                    ~2 hours
```

**Two hours, during which a company is publishing a defamatory statement about a named person to millions of people.** And it assumes nothing goes wrong.

### A filter on the way out

The fix is to add a check that is independent of the build: **a blocklist applied to every response, at serving time.**

```python
def suggest(prefix, k=5):
    candidates = lookup(prefix, k=k + 5)     # fetch a few spare
    allowed = [s for s in candidates
               if not blocklist.matches(s)]
    return allowed[:k]
```

The blocklist is small, held in memory on every server and **pushed to them within seconds** of being edited, through the same kind of config channel as feature flags.

Note the `k + 5`. If two of the top five are blocked, we still want to show five, so **fetch a few extra and filter.**

Now rerun Sunday:

| Time | |
|---|---|
| 14:02 | Legal calls |
| 14:04 | On-call adds the phrase to the blocklist |
| **14:04:10** | **Every server has stopped returning it** |
| 14:05 | Purge the affected prefixes from the CDN |
| 14:06 | Verified from three cities |

**Four minutes instead of two hours.** Browser caches hold it for a little longer, which is an argument for keeping their TTL short.

### Matching is harder than it sounds

A blocklist of exact strings is beaten by `acc used`, by a different word order and by another script. So matching is done on a normalised form, supports patterns and pairs such as *this name together with any of these words*, and is owned by a trust and safety team with a tool, **and not by an engineer editing a file at night.**

The tool needs: who added the entry, why, an expiry or review date and **a preview of what else it would block.** An over-broad pattern added in a hurry can remove the suggestion list for half the alphabet.

### Keep both filters

A natural question: if we filter at serve time, why filter in the builder too? Because they are good at different things.

| | Build-time filter | Serve-time filter |
|---|---|---|
| Time to take effect | Hours | **Seconds** |
| Can be expensive, such as running a classifier | **Yes** | No. It is on the hot path |
| Good for | **Bulk policy**: slurs, personal data, spam | **Incidents**: this phrase, now |

And the next hourly build picks up the blocklist too, so the entry disappears from the data itself.

### Prevent it: enough distinct people

The callout: **require many distinct users before a query can appear.** It is the single most valuable preventive rule in the system, and it does three jobs:

- **Privacy.** Someone searches their own name with their medical condition. If that could become a suggestion after being typed by one person 40 times, **we would display it to strangers.** With a threshold of distinct users, it never can
- **Manipulation.** One person with a script cannot create a suggestion. They need many real accounts on many networks
- **Noise.** Typos and one-off strings fall out

And count **distinct users**, deduplicated, and not searches. For particularly sensitive shapes, a person's name plus an allegation, many products simply **never auto-suggest**, whatever the volume.

### The general lesson

It is worth extracting, because it applies to any system that publishes machine-generated output to the public: recommendations, trending lists, generated summaries. **Ask how you would remove one bad output, right now, before asking how to produce good ones.** A fast kill path, independent of the slow pipeline, is part of the design.

### The whole answer, in one minute

> "A trie in memory with the top five completions precomputed at each node, so a lookup is a walk down the prefix. It's built hourly from search logs with time decay, filtering and a minimum number of distinct users, validated and swapped in atomically, with a small streaming overlay for breaking queries. Clients debounce and short prefixes are cached at the CDN, so servers see a fraction of keystrokes. If it outgrows a machine I'd range-shard by prefix, balanced by traffic. And there's a serve-time blocklist pushed in seconds, because a bad suggestion can't wait for a rebuild."

### Reading the diagram

The complete system. Take the defamatory suggestion and trace **how it got in**, along the bottom of the diagram, and then **how it gets out**, at the service and the edge. The two paths are different, and that is the point of the step.

### What an interviewer will push on

*"An offensive suggestion is live right now. How fast can you remove it?"* In seconds, with a serve-time blocklist pushed to all servers, plus a CDN purge, without waiting for the rebuild. Then describe prevention: build-time filters and a minimum distinct-user threshold.

> **New words**
> - **Blocklist:** a list of values or patterns that must not be shown.
> - **Purge:** removing cached responses from a CDN before they expire.

### Check yourself

**1. Why is a build-time filter alone insufficient?**
A problem found now would persist until the next build completes and caches expire, which can take hours.

**2. Why count distinct users and not total searches when deciding whether a query may be suggested?**
One person or bot can generate many searches. A distinct-user threshold protects private queries and makes manipulation much harder.

**3. After adding a phrase to the serve-time blocklist, some users still see it. Give one reason.**
A CDN or browser cache is serving an older response. Purge the CDN and keep browser TTLs short.
