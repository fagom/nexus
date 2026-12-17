## 1
### "Was that an earthquake?"

At 11:42 pm, a tremor is felt across Delhi. Within ten seconds, thousands of people pick up their phones, open X and type one word into the search box:

> **earthquake**

They do not want the best article ever written about earthquakes. **They want what somebody in Noida posted eight seconds ago**: *"was that an earthquake?? my fan is swinging."*

If search returns yesterday's posts, it has failed. That is the problem of this lesson: **make a post findable within seconds of it being written**, at very large scale.

### How this differs from web search

You may have done the search engine lesson. It is worth putting the two side by side, because the differences drive the whole design.

| | Web search | **Real-time search** |
|---|---|---|
| New content appears in results after | Hours or days | **A few seconds** |
| What matters most | Quality and authority | **Recency**, then quality |
| Index is | Built in batches, then served | **Written continuously while being read** |
| A document | A long page | 280 characters |
| Writes | Modest compared with reads | **Thousands to tens of thousands a second, all day** |
| Most queries are about | Anything, from any year | **The last few hours** |

The third row is the hard one. A web index can be built offline and swapped in. **This index can never stop accepting writes, and never stop answering queries.**

### Numbers

```
new posts                     6,000 per second average
                             25,000 per second in a spike
searches                     30,000 per second
time from post to findable   under 10 seconds
query latency                p99 under 200 ms
posts, all time              hundreds of billions
```

### The data structure, in one minute

Search of any kind rests on the **inverted index**, so here it is from scratch.

The naive way to find posts containing *earthquake* is to read every post and check. With billions of posts, that is hopeless. So turn the data inside out, like the index at the back of a book. **For each word, keep the list of posts that contain it.**

```
posts
  #101  "was that an earthquake"
  #102  "great chai at the station"
  #103  "earthquake in delhi just now"
  #104  "delhi traffic again"

inverted index
  earthquake  →  [ 101, 103 ]
  delhi       →  [ 103, 104 ]
  chai        →  [ 102 ]
  traffic     →  [ 104 ]
```

Each list is called a **posting list.** Now:

- *earthquake*: look up one entry. **101 and 103**
- *earthquake delhi*: intersect two lists, `[101, 103]` and `[103, 104]`. **103**

No scanning. **And adding a new post means appending its id to the list of each word in it.** Hold on to that: appending is cheap, and the design will be arranged so that appending is all we ever do.

### The requirements as a sentence

> **The index is written as hard as it is read, and the newest data is the most valuable.**

Each later step is a consequence of that:

| Consequence | Step |
|---|---|
| Writes must flow in continuously and be spread over machines | 2 |
| The index structure must support appending while being read | 3 |
| A query must ask many machines at once | 4 |
| Recent and old data deserve different storage | 5 |
| Ranking needs signals that change by the second | 6 |
| Everyone searches the same word at once | 7 |
| A machine will die, and posts get deleted | 8 |

### Reading the diagram

Three boxes, not yet connected into anything useful: **new posts**, a **searcher** and a **query router.** One person in Noida is at the first box and ten thousand people are at the second. **The lesson is everything that has to exist between them for those ten thousand to find that post within ten seconds.**

### What an interviewer will push on

*"Design search for Twitter."* Contrast with web search immediately: freshness in seconds, continuous writes into a live index and recency-dominated ranking. Then outline a stream into sharded indexers, append-only in-memory segments, scatter-gather queries and tiering of older data to disk.

> **New words**
> - **Inverted index:** a structure mapping each term to the list of documents that contain it.
> - **Posting list:** the list of document ids for one term.

### Check yourself

**1. Given `chai → [2, 5, 9]` and `station → [5, 7, 9]`, which documents match "chai station"?**
5 and 9, the intersection of the two lists.

**2. Why can't a real-time search index be rebuilt in a nightly batch?**
Posts must be findable within seconds of being written, so the index has to accept writes continuously.

## 2
### Getting a post into the index

The person in Noida presses Post at 11:42:07. **Follow that post until it can be found.**

### Don't index in the request

The tempting design: the server that handles the post also updates the search index before replying. Two things go wrong.

- **Posting becomes as slow and as fragile as search.** If an index server is down, people cannot post
- **A spike hits the index directly.** During the earthquake, posts jump from 6,000 to 25,000 a second in under a minute. The indexers would have to absorb that instantly or fail

### Put a log in between

So the post is saved to the posts database, **and an event is appended to a durable log**, such as Kafka. Indexers read from the log.

```
11:42:07.0   post saved                          user sees "posted"
11:42:07.1   event on the log  { id, text, ... }
11:42:07.6   an indexer reads it, tokenises it
11:42:08.2   appended to the shard's index
11:42:08.2   ── findable ──                      about 1 second
```

The log earns its place three times over:

- **It decouples.** Posting works even if search is completely down
- **It absorbs spikes.** At 25,000 a second, the log grows a little and indexers catch up. **Freshness slips from 1 second to 5.** Nothing breaks
- **It can be replayed.** A new index, or a rebuilt one, is made by reading the log again, which matters in step 8

### What an indexer does

Three steps per post: break the text into terms, decide which shard it belongs to and append.

```python
for event in log.consume("posts"):
    terms = tokenize(event.text)
    # "Was that an EARTHQUAKE?? #Delhi"
    #   → ["was", "that", "an", "earthquake", "#delhi", "delhi"]

    shard = shards[hash(event.id) % len(shards)]
    shard.append(event.id, terms)
```

**Tokenising** deserves a sentence, since it decides what can be found: lowercase everything, keep hashtags and mentions as terms and split scripts properly. A post in Hindi, or in Hindi written in Latin letters, *"bhukamp aaya kya"*, needs language-aware handling or it is invisible to half the country. The same function must be applied to the query.

### More than one shard

One machine cannot hold the index or take all the writes, so it is split into **shards**, each holding a complete inverted index **of some of the posts.**

There are two ways to split an index, and the choice is a classic question:

| | **By document**: each shard has some posts, all terms | By term: each shard has some terms, all posts |
|---|---|---|
| Writing one post with 15 words | **Touches one shard** | Touches up to 15 shards |
| Query for one word | **Asks every shard** | Asks one shard |
| Query for two words | Every shard intersects locally | **Two shards must ship lists to each other** |
| Everybody searches "earthquake" | **Load is spread over all shards** | **One shard is crushed** |

**Split by document.** For a write-heavy index with sudden hot terms, the first column wins on three rows out of four. The price is that every query must ask every shard, and step 4 handles that.

Hashing the post id spreads new posts evenly. Note that it means **the earthquake posts, all arriving in the same minute, are divided evenly across all shards**, which is exactly what we want.

### How much lag is there?

One number to monitor above all others: **the time from a post being created to it being findable.** It is essentially the consumer lag on the log. A dashboard reading *"p99 freshness: 3.2 s"* says that the product is working. One reading *"47 s and rising"* says that search is broken, **even though every query is returning results quickly.**

### Reading the diagram

The pipeline has appeared: **stream**, **indexers**, **shard 1** and **shard 2**, with the change marked **+ real-time indexing pipeline.** Follow the Noida post from the left, and put a timestamp on each arrow. Then turn the indexers off for thirty seconds and say what posters notice and what searchers notice.

### What an interviewer will push on

*"How does a new post get into the search index?"* It's appended to a durable log after being saved, and indexers consume the log, tokenise and append to a shard chosen by post id. I'd shard by document so a write touches one shard and hot terms spread. Queries fan out. Freshness is the lag metric to watch.

> **New words**
> - **Tokenisation:** splitting text into the terms that are stored in and matched against an index.
> - **Document partitioning / term partitioning:** splitting an index by documents / by terms.

### Check yourself

**1. The indexers are down for two minutes. Can users still post?**
Yes. Posts are saved and queued on the log. They become searchable once the indexers catch up.

**2. Why is term partitioning a poor fit for a breaking news event?**
Every post and every query about the event involves the same terms, so the shards owning those terms receive all of the load.

## 3
### Reading a list while it is being written

Here is the technical core. Look at one posting list on one shard at 11:42:15:

```
earthquake  →  [ … 5501, 5507, 5512, 5518 ]
```

**Right now, an indexer is appending 5523 to it. And right now, four hundred queries are reading it.**

The standard answer to "readers and writers on the same structure" is a lock. With thousands of appends and thousands of reads a second, a lock would have them all queuing behind each other. It turns out that no lock is needed, because of a property of the data.

### Ids increase with time

Give each post an id that **grows with time**, such as a Snowflake id, or simply a counter within the shard. Then posts arrive in id order, and two things follow.

**1. Appending keeps the list sorted.** The new id is always larger than every id already there, so it goes at the end. **There is never an insertion into the middle.**

**2. Sorted by id means sorted by time.** The newest posts are at the end of the list.

### So readers and the writer never collide

The writer only ever adds past the end. A reader notes the length of the list when it starts, **and reads only up to there.**

```python
class PostingList:
    def __init__(self):
        self.ids = []
        self.size = 0                   # published length

    def append(self, doc_id):           # one writer per shard
        self.ids.append(doc_id)         # 1. put the data in place
        self.size += 1                  # 2. then publish it

    def newest_first(self):
        n = self.size                   # snapshot the length once
        for i in range(n - 1, -1, -1):
            yield self.ids[i]
```

The order of the two lines in `append` matters: **the data is written before the length is increased**, so a reader can never see a length that includes a slot that is not filled yet. No locks, no waiting. It is the same idea as the high watermark in the distributed log.

### And newest first means stopping early

The second gift. The query for *earthquake* wants the 20 most recent matches. **It walks the list backwards from the end and stops after 20.**

```
earthquake  →  [ 12, 88, 140, … 2 million ids … 5512, 5518, 5523 ]
                                                              ◀── start here
                                                    stop after 20
```

The list has two million entries, **and the query touched twenty.** For two terms, intersect backwards from both ends in step, and again stop as soon as there are enough.

### Segments

A list cannot grow for ever, and the structure that is good for appending is not the structure that is good for storing. So a shard's index is cut into **segments**, each covering a range of posts, say a few million.

```
shard 1

  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐
  │ segment 1  │  │ segment 2  │  │ segment 3  │  │ segment 4  │
  │  FROZEN    │  │  FROZEN    │  │  FROZEN    │  │  ACTIVE    │
  │ compressed │  │ compressed │  │ compressed │  │ appending  │
  └────────────┘  └────────────┘  └────────────┘  └────────────┘
     yesterday      this morning     this evening     now
```

- **One segment is active.** It takes all the appends, and is laid out for fast appending
- **When it is full, it is frozen.** It will never change again, and a new empty segment becomes active
- **A background job compacts each frozen segment** into a tighter form, and swaps it in

### What freezing buys

Because a frozen segment never changes, it can be made very efficient.

**Compression.** In a sorted list of ids, store the gaps and not the values:

```
ids      5000012   5000019   5000020   5000041
gaps     5000012        +7        +1       +21
```

Small numbers take very few bits. **Posting lists typically shrink by a factor of four to ten**, which decides how much history fits in memory.

**Free concurrency.** Any number of threads can read an immutable structure with no coordination at all.

**Easy expiry.** To drop posts older than a week from the memory tier, **delete whole segments.** No searching for individual entries.

This design, an append-only active segment plus immutable frozen ones, is described in the paper on Twitter's search system, **Earlybird**, and it is closely related to how Lucene works and to LSM trees in databases.

### A query over a shard

So one shard answers by walking its segments from newest to oldest:

```python
def search_shard(terms, limit=20):
    found = []
    for seg in segments_newest_first():
        for doc_id in seg.match(terms):      # newest first within segment
            found.append(doc_id)
            if len(found) == limit:
                return found                 # often: never left the active one
    return found
```

For a term that is hot right now, **the active segment alone fills the page.** The older segments are never touched.

### Reading the diagram

The boxes are unchanged. Open up **shard 1** and draw four segments inside it, three frozen and one active. Put the Noida post into the right one. Then run the query *earthquake* and mark **how far to the left you had to read to find twenty results.**

### What an interviewer will push on

*"How can you read an index while it's being written at thousands of posts a second?"* Assign time-increasing ids so posting lists are append-only and sorted by time. Readers snapshot the published length and walk backwards without locks, stopping once they have enough. Segments are frozen when full, then compressed, so most of the index is immutable.

> **New words**
> - **Segment:** a self-contained part of an index covering a range of documents.
> - **Frozen (immutable) segment:** a segment that no longer accepts writes.
> - **Delta encoding:** storing differences between successive sorted values to save space.

### Check yourself

**1. Why does assigning ids in time order keep posting lists sorted for free?**
Each new id is larger than all previous ones, so appending it to the end preserves the order.

**2. A query wants the 10 newest posts containing a term with 5 million matches. Roughly how many ids must be read?**
About 10, by walking the list from the newest end and stopping.

## 4
### One question, many machines

Posts were divided over shards by id. So the earthquake posts are spread over **all** of them, say 40. **A search for *earthquake* must ask all 40.**

This pattern is called **scatter-gather**, and it has three stages.

### Scatter, search, gather

```
                         "earthquake"
                              │
                        ┌─────▼──────┐
                        │   router   │
                        └─────┬──────┘
              scatter to all shards, in parallel
          ┌──────────────┬────┴────────┬──────────────┐
          ▼              ▼             ▼              ▼
      ┌───────┐      ┌───────┐     ┌───────┐      ┌───────┐
      │shard 1│      │shard 2│     │shard 3│  ... │shard40│
      └───┬───┘      └───┬───┘     └───┬───┘      └───┬───┘
       its best 20    its best 20   its best 20    its best 20
          └──────────────┴────┬────────┴──────────────┘
                              ▼
                        merge 800 → top 20
```

1. **The router sends the query to every shard at once**
2. **Each shard searches its own segments** and returns its best 20, with a score for each
3. **The router merges the 40 lists** and keeps the best 20 of the 800

```python
async def search(query, k=20):
    terms = tokenize(query)
    lists = await asyncio.gather(*(s.search(terms, k) for s in shards))
    merged = heapq.nlargest(k, chain.from_iterable(lists),
                            key=lambda hit: hit.score)
    return merged
```

### Why 20 from each is enough

A small question that interviewers like. We want the best 20 overall, and we asked each shard for only 20. **Could we have missed one?**

No. Suppose a post belongs in the global top 20. Then fewer than 20 posts anywhere are better than it, **so certainly fewer than 20 on its own shard are better than it**, so it is in that shard's top 20. **As long as every shard scores the same way**, asking each for k is exact.

(That condition is real. If scores depended on statistics local to each shard, such as how rare a word is *on that shard*, scores from different shards would not be comparable. Global statistics are distributed to all shards to avoid it.)

### Latency is the slowest shard

The shards work in parallel, so the query takes as long as **the slowest of the 40.** That has an unintuitive consequence.

Suppose each shard answers in 20 ms, **99% of the time**, and takes 500 ms in the remaining 1%, because of a garbage collection pause or a compaction. What share of queries are slow?

```
P(a given shard is fast)        0.99
P(ALL 40 shards are fast)       0.99^40  =  0.67

share of queries that take 500 ms:  33%
```

**A one-in-a-hundred hiccup on a shard has become a one-in-three slow search.** With 200 shards it would be 87% of all queries. This is the **tail latency** problem, and it is the defining operational fact of scatter-gather. Step 7 has the responses to it.

It is also an argument **against too many shards.** More shards means smaller, faster shards and a wider fan-out. There is an optimum, and it is not "as many as possible".

### Re-rank at the end

The merge is also a convenient place for work that is too expensive to do inside the shards. Shards return their best 20 by a **cheap score**, mostly recency. The router then has a few hundred candidates, and can afford to **re-score them with a richer model**: engagement, author, spam signals. It is the funnel again. Step 6 is about those signals.

### Each shard is replicated

One more thing that is true in the real diagram: **every shard exists in two or three copies.** A query picks one replica of each shard. That provides failover, and it is also how **read** capacity is scaled, since 30,000 searches a second times 40 shards is **over a million shard queries a second.**

```
read capacity   →  add replicas of each shard
index size      →  add shards
```

Keeping those two knobs separate in your head is useful.

### Pagination

When the user scrolls down for more, the naive request is *"page 2"*, which would need each shard to return 40 results and discard half. And new posts have arrived meanwhile, **so page 2 would repeat items from page 1.** With time-ordered ids there is a clean answer, **a cursor**: *"20 results with id less than 5,512."* Each shard starts its backwards walk from there.

### Reading the diagram

The router now has arrows to both shards. Send *earthquake* down them and label the arrows back up with what each returns. Then make shard 2 pause for 500 ms **and say how long the user waits.**

### What an interviewer will push on

*"The index is sharded by document. How does a query work?"* Scatter it to one replica of every shard, have each return its local top k and merge at the router, which is exact if scoring is consistent across shards. Then raise tail latency: with 40 shards, a 1% slow rate per shard makes about a third of queries slow.

> **New words**
> - **Scatter-gather:** sending a request to many nodes in parallel and combining their responses.
> - **Tail latency amplification:** the increase in slow requests that results from waiting for the slowest of many parallel calls.

### Check yourself

**1. A query fans out to 10 shards, each slow 2% of the time. Roughly what share of queries are slow?**
About 18%, since 0.98 to the power of 10 is about 0.82.

**2. To return the global top 10, how many results should each shard return?**
10. Any post in the global top 10 must also be in the top 10 of its own shard, provided scores are comparable.

## 5
### How far back?

The service has been running for years, and holds **hundreds of billions of posts.** Everything so far assumed the index is in memory. Check that.

### The arithmetic

```
posts per day                 500,000,000
index size per post,
compressed                    ~100 bytes
                              ─────────────
one day of index              50 GB
one week                      350 GB
five years                    90 TB
```

A week fits in the memory of a modest number of machines, even with three replicas. **Ninety terabytes of RAM, times three, is an extraordinary amount of money.** So the question is whether all of it needs to be in memory.

### Look at what people search for

Measure the age of the results that queries actually return:

```
queries fully answered using only posts from

  the last hour      ████████████████████          52%
  the last day       ██████████████████████████    71%
  the last week      ██████████████████████████████████  93%
  older needed       ███                            7%
```

**More than nine searches in ten never need anything older than a week.** Which makes sense: people come to real-time search for what is happening. *earthquake*, *ind vs aus*, *metro delay.*

And there is a mechanical reason as well, from step 3. A query walks **newest first and stops when it has 20 results.** For any term that is at all current, it has its 20 long before it would reach last month.

### So, two tiers

```
              ┌────────────────────────────────┐
              │  REAL-TIME TIER                │
  query ────▶ │  last 7 days, in memory        │ ──▶  93% of queries end here
              │  takes writes. ~350 GB         │      p99 ~50 ms
              └───────────────┬────────────────┘
                              │ not enough results
                              ▼
              ┌────────────────────────────────┐
              │  ARCHIVE                       │
              │  everything older, on SSD      │ ──▶  7% of queries continue
              │  read-only. ~90 TB             │      p99 ~400 ms
              └────────────────────────────────┘
```

The router asks the recent tier first, **and goes to the archive only if it needs to.**

```python
async def search(query, k=20, before=None):
    hits = await realtime.search(query, k, before)
    if len(hits) < k:
        oldest = hits[-1].id if hits else before
        hits += await archive.search(query, k - len(hits), before=oldest)
    return hits
```

*"earthquake"* during a tremor: twenty results from the last thirty seconds. **The archive is not touched.** *"wedding hampi 2019"*: the recent tier finds two, and the archive supplies the rest, a few hundred milliseconds later, which for a search like that is completely acceptable.

### The two tiers are different systems

It is worth noticing how little they need to have in common:

| | Real-time tier | Archive |
|---|---|---|
| Medium | **RAM** | SSD |
| Writes | **Continuous** | **None.** Built in batches |
| Segments | Active plus frozen | All frozen |
| Built by | Stream indexers | **A batch job**, over the day's posts |
| Optimised for | Freshness and latency | **Cost per post** |
| What it keeps | **Every** post | Can drop spam and posts nobody engaged with |
| Sharded by | Post id | Often **time**, then id |

The last two rows are interesting. The archive can be **smaller than the raw history**, because a great many old posts will never be a good answer to anything. And sharding it by time means that a query restricted to March 2019 **only touches the shards for March 2019.**

### Moving data between them

A post ages out of the first tier into the second. In practice this is not a move. **A batch job builds archive segments for posts older than, say, six days, from the posts database or the log**, verifies them and publishes them. Only after that does the real-time tier drop its oldest segments.

```
day 0 ──────────────── day 6 ── day 7
  real-time tier holds  ├────────────┤
  archive holds    ◀────┤
                        └─ overlap: both have it. duplicates are removed by id
```

The overlap is deliberate. **A gap would make posts unfindable. An overlap merely requires de-duplicating by id in the merge.**

### Explicit date filters

One small product detail that the router should handle. A query with `until:2019-12-31` cannot possibly be answered by the recent tier, **so skip it and go straight to the archive.** Routing on the query's time range is cheap and saves real work.

### Reading the diagram

A new box: **archive, on disk**, with an arrow from the router labelled *older.* Run two queries through the diagram, *earthquake* and *wedding hampi 2019*, and count the boxes each one touches.

### What an interviewer will push on

*"Do you keep the whole index in memory?"* No. Most queries are answered by the last few days, so I'd keep about a week in memory as the real-time tier and older data in an SSD-backed, batch-built archive, queried only when the recent tier doesn't return enough. Show the arithmetic that makes all-in-memory unreasonable.

> **New words**
> - **Tiered storage:** keeping data on different media according to how often and how recently it is needed.

### Check yourself

**1. A daily index is 50 GB. How much memory does a 7-day tier with 3 replicas need?**
About 1 TB.

**2. Why build the archive segments before dropping the corresponding data from the real-time tier?**
Otherwise there would be a period in which those posts are in neither tier and cannot be found. A temporary overlap is harmless.

## 6
### Newest is not the same as best

The tremor was at 11:42. At 11:44, *earthquake* has 90,000 new matches. **Return them newest first** and this is the top of the page:

```
8 s ago    @user88123   "earthquake?"
9 s ago    @user55401   "EARTHQUAKE"
9 s ago    @cheapdeals  "earthquake!!! also buy sunglasses 70% off"
11 s ago   @user99812   "omg earthquake"
...
```

Somewhere at position 4,000, posted forty seconds earlier, is:

```
49 s ago   @IndiaMetDept  "M5.8 earthquake, epicentre near Rohtak, 11:41 IST.
                           Depth 10 km."   ♥ 14,200   ↻ 6,800
```

**That is obviously the best result, and a pure time sort buries it.** So results are ranked.

### Three kinds of signal

A workable score combines:

**1. Recency.** Still the most important. Usually an exponential decay with a half-life: a post loses half its recency value every, say, 30 minutes.

**2. Engagement.** Likes, reposts and replies, **on a logarithmic scale**, so that 10,000 likes is clearly better than 10 and not a thousand times better. A very good signal is **the rate**: likes per minute so far.

**3. Author quality.** Is this a verified public agency, an established account or one created this morning that posts links to sunglasses? Computed offline, and it changes slowly.

```python
def score(post, stats, author, now):
    age_min = (now - post.created) / 60
    recency = 0.5 ** (age_min / 30)                 # halves every 30 min
    engagement = math.log1p(stats.likes + 3 * stats.reposts)
    quality = author.score                          # 0.1 … 2.0
    return recency * (1 + engagement) * quality
```

Run the two posts through it:

| | recency | 1 + engagement | quality | **score** |
|---|---:|---:|---:|---:|
| `@cheapdeals`, 9 s old, 0 likes | 1.00 | 1.0 | 0.1 | **0.1** |
| `@IndiaMetDept`, 49 s old, 14,200 likes and 6,800 reposts | 0.98 | 11.5 | 2.0 | **22.5** |

The official post wins by a factor of two hundred, **and giving up 40 seconds of recency cost it 2%.**

### Where do the numbers come from?

Now the systems problem, which is the point of this step. **Engagement changes by the second.** The Met Department's post had 0 likes when it was indexed and has 14,200 a minute later.

The naive approach is to store the like count in the index. **Then every like is an update to the search index.** Likes arrive at hundreds of thousands a second, far more often than posts, and the index was carefully built to be append-only, with frozen segments that cannot change at all.

### Keep them beside the index

So **split what never changes from what changes constantly.**

```
INVERTED INDEX                       SIGNALS STORE
what words are in which posts        counters, in memory, by post id

  earthquake → [ … 5512, 5518 ]        5512 → { likes: 14200, reposts: 6800 }
  rohtak     → [ … 5512 ]              5518 → { likes: 3,     reposts: 0 }

written once per post                updated thousands of times per post
frozen after a while                 never frozen
```

- The **index** answers *which posts match?*
- The **signals store** answers *how is this post doing right now?*, and is a simple in-memory map fed from the engagement stream

At query time, the shard finds matching ids in the index and **reads their current counters as it scores them.**

```python
def top_k(terms, k):
    candidates = islice(index.match_newest_first(terms), 2000)
    scored = (
        (score(p, signals.get(p.id), authors.get(p.author), now()), p.id)
        for p in candidates
    )
    return heapq.nlargest(k, scored)
```

A like changes one integer in the signals store, **and the next search sees it**, with no reindexing of anything.

Note the `islice(..., 2000)`. Ranking means the shard can no longer stop after the first 20 matches, since the best post might be the 800th newest. **So it scores a bounded window of recent matches**, a couple of thousand, and picks the best of those. That bound is what keeps query cost predictable.

### Two tabs, two sorts

A product note that simplifies the conversation. X shows **Top** and **Latest.** *Latest* is the pure walk from step 3. *Top* is this step. They share the index and differ only in scoring, and saying so is an easy way to show that you have separated retrieval from ranking.

### Spam is a ranking problem too

The sunglasses account is not a curiosity. **A trending term is an invitation**: spammers watch for hot words and post them thousands of times. Author quality handles much of it, and there are two cheap additions: **collapse near-identical posts** so that one copy is shown, and **cap results per author.**

### Reading the diagram

A **result cache** has also appeared, which belongs to the next step. For this one, add a box of your own next to each shard, labelled *signals*, and draw where its updates come from. **The like on the Met Department's post should reach that box and not touch the shard's index at all.**

### What an interviewer will push on

*"How do you rank results when like counts change every second?"* Keep the inverted index immutable per post and store mutable engagement counters in a separate in-memory store keyed by post id, read at query time. Score a bounded set of recent matches using recency decay, log-scaled engagement and author quality.

> **New words**
> - **Half-life decay:** a weighting in which a value halves after each fixed period.
> - **Signals store:** a fast store of frequently changing per-document values used in ranking.

### Check yourself

**1. A post gains 5,000 likes in a minute. What has to be reindexed?**
Nothing. Only its counter in the signals store changes, and the next query reads the new value.

**2. With a 30-minute half-life, how much recency weight does an hour-old post have compared with a brand new one?**
A quarter, since it has halved twice.

## 7
### Ten thousand people, one query

Return to 11:42 pm and look at the query log for the next minute:

```
11:42:10   earthquake        9,800 per second
11:42:10   earthquake delhi  3,100 per second
11:42:10   bhukamp           2,400 per second
11:42:10   everything else   28,000 per second
```

One query is arriving **almost ten thousand times a second.** Each instance fans out to 40 shards, walks posting lists and scores two thousand candidates.

> 9,800 queries × 40 shards = **392,000 shard searches a second, all computing the same answer**

### Cache for one second

The fix is almost comically simple. **Keep the answer to a query for one second.**

```python
async def search(query, k=20):
    key = (normalise(query), k)
    hit = cache.get(key)
    if hit:
        return hit
    result = await scatter_gather(query, k)
    cache.set(key, result, ttl=1.0)
    return result
```

Do the arithmetic, since the callout asks for it:

```
without the cache    9,800 scatter-gathers per second
with a 1 s cache         1 scatter-gather per second
saved                99.99%
```

**392,000 shard searches a second become 40.** And what was given up? A result that is at most one second older than it might have been, **in a system whose indexing lag is already a second or two.** Nobody can perceive it.

It is a lovely property of this kind of cache: **the hotter a query is, the better it works.** A query asked once an hour gets nothing from it and costs nothing. A query asked 10,000 times a second is almost free.

### One detail that matters at this rate

When the entry expires, the next millisecond brings **ten requests that all miss at once**, and all start a scatter-gather. So add **single-flight**: the first request computes and the others wait for its result.

```python
inflight: dict = {}

async def cached_search(key, compute):
    if hit := cache.get(key):
        return hit
    if key not in inflight:
        inflight[key] = asyncio.create_task(compute())
        inflight[key].add_done_callback(lambda _: inflight.pop(key, None))
    result = await asyncio.shield(inflight[key])
    cache.set(key, result, ttl=1.0)
    return result
```

It is the thundering herd fix from the cache lesson.

### What may be cached

One careful thought. **The cache key must contain everything that changes the answer.** If results are personalised, by blocks or by language, then serving one person's cached results to another is a bug, possibly a privacy bug. The usual structure is: **cache the shared candidate list, and apply per-viewer filtering after it.**

### The slow shard: hedge

The cache handles repeated queries. The other problem, from step 4, is tail latency: **one shard having a bad moment makes the whole query slow.**

Every shard has replicas. So: send the request to one replica, and **if it has not answered in the time that 95% of requests take, send the same request to a second replica and use whichever answers first.**

```python
async def ask(shard, terms, k):
    first = create_task(shard.replica().search(terms, k))
    done, _ = await asyncio.wait({first}, timeout=0.040)   # ~p95
    if done:
        return first.result()

    second = create_task(shard.other_replica().search(terms, k))
    done, pending = await asyncio.wait(
        {first, second}, return_when=asyncio.FIRST_COMPLETED)
    for t in pending:
        t.cancel()
    return done.pop().result()
```

This is a **hedged request**, described in Dean and Barroso's paper *The Tail at Scale.* It costs about **5% more requests**, since only the slowest twentieth are duplicated, **and it removes most of the tail**, because two replicas are very unlikely to be having a garbage collection pause at the same moment.

One caution: **if everything is slow because the system is overloaded, hedging adds load at the worst time.** So hedges have a budget, and switch off when too many are firing.

### The stuck shard: answer without it

And if both replicas of shard 17 are unresponsive? **Return the results from the other 39.**

```python
results = await asyncio.wait(tasks, timeout=0.150)
# merge whatever has arrived
```

For search, this is an excellent trade. The missing shard held a random 2.5% of posts. **The user gets 20 good results about the earthquake and has no idea that a few candidates were never considered.** The alternative was an error page during an emergency.

It would be a terrible trade for a bank balance. **Partial answers are right where completeness was never really promised.**

### The three, together

| Problem | Fix | Costs |
|---|---|---|
| The same query, thousands of times a second | **Cache for a second**, with single-flight | Up to 1 s of staleness |
| A shard is occasionally slow | **Hedge to a replica** after p95 | ~5% more requests |
| A shard does not answer | **Return partial results** at a deadline | Slightly fewer candidates |

### Reading the diagram

The **result cache** box now has a job, with an arrow from the router. Send 9,800 copies of *earthquake* into the router and count how many reach the shards. Then make shard 2's replica pause and narrate the next 60 ms for a query that missed the cache.

### What an interviewer will push on

*"A major event happens and everyone searches the same term. How does the system hold up?"* A one-second result cache with request coalescing collapses thousands of identical queries into about one per second. For tail latency I'd hedge slow shard calls to a replica and return partial results at a deadline.

> **New words**
> - **Single-flight (request coalescing):** allowing one computation per key at a time, with concurrent callers sharing its result.
> - **Hedged request:** a duplicate request sent to another replica when the first has not responded within a threshold.

### Check yourself

**1. A query arrives 5,000 times a second and results are cached for 2 seconds. Roughly how many times per second is it actually executed?**
About 0.5, once every two seconds, assuming single-flight.

**2. One shard out of 50 fails to respond by the deadline. What should a search query return?**
The merged results from the other 49.

## 8
### A shard dies, and a post is deleted

Two last problems. They look unrelated, and both come from the same fact: **the index is a copy.**

### Problem 1: losing a shard

At 3:20 am a machine holding shard 17 loses its memory. The real-time tier is in RAM, **so its index of the last seven days is simply gone.**

**First line: replicas.** Each shard exists three times, on different machines in different racks, each independently consuming the log and building the same index. **Queries move to the other two copies within a second.** Nobody searching notices.

**Second line: rebuild.** A replacement machine needs a copy of the index. It has two ways to get one:

- **Copy frozen segments from a healthy replica**, which is fast, since they are just immutable files
- **Or build from the log**, by reading the events again from seven days ago

That second option is the reason for a configuration decision that is easy to overlook:

> **The log's retention must be at least as long as the real-time tier's window.** If the tier holds seven days and the log keeps three, the tier cannot be rebuilt.

```
log retention         10 days  ├──────────────────────────────┤
real-time tier         7 days           ├─────────────────────┤
                                        a rebuild can start here ✓
```

The rebuild of a shard might take an hour or two at full speed, reading far faster than real time. **While it catches up, it takes no queries.** A shard that answered with three days missing would return confidently wrong results, so it is added to the router only once its lag is near zero.

```python
def ready(shard) -> bool:
    return shard.log_lag_seconds() < 10
```

This also gives a clean answer to a different question: **"we changed the tokeniser, how do we reindex?"** Build a new set of shards from the log with the new code, alongside the old ones, compare them and switch the router over.

### Problem 2: a post that must disappear

A user posts something with their home address in it, realises and deletes it. **Or a moderator removes a post that is putting somebody in danger.**

The post's id is in perhaps thirty posting lists, **some of them inside frozen, compressed, immutable segments.** And its results may be sitting in the query cache. How fast can it stop appearing?

**In the index, lazily.** A delete event arrives on the log, and each shard adds the id to a small **deleted set** that is checked while matching. The entry is physically removed later, when its segment is compacted or expires.

```python
for doc_id in seg.match(terms):
    if doc_id in deleted:
        continue
    yield doc_id
```

That takes effect in a second or two, **usually.** If indexer lag is 40 seconds because of a spike, it takes 40 seconds. If an event is lost because of a bug, **it takes for ever.** And a rebuild from an old snapshot could bring the post back.

### So the index is not the authority

This is the callout, and it is the most important sentence of the step:

> **Check visibility at render time. Never rely on the index for deletes.**

The search produces **ids.** Before anything is shown, the ids are **hydrated**: the text and author are fetched from the posts database, the source of truth. **That fetch is where the check belongs.**

```python
async def render(ids, viewer):
    posts = await post_store.get_many(ids)          # source of truth
    return [
        p for p in posts
        if p is not None                            # hard deleted
        and not p.removed                           # taken down
        and p.visible_to(viewer)                    # private, blocked
    ]
```

The index says *"post 5512 might be a good answer."* **The posts database says whether it is allowed to be seen.** A stale index, a lost event, a lagging shard, a cached result list: none of them can now show a deleted post, because none of them has the final word.

It costs one batched lookup of 20 or 30 rows per search, which has to happen anyway to get the text. **The check is nearly free.**

You have met this rule twice before, in the authorization lesson and in the For You feed. It is worth stating as a general principle: **derived data may decide what is relevant. Only the source of truth decides what is permitted.**

### Over-fetch

A small consequence. If the page needs 20 results and three are filtered out at render time, the user gets 17. **So retrieve 30 and show the first 20 that survive.**

### The whole answer, in one minute

> "Posts are saved, then flow through a log to indexers that append them to document-partitioned shards. Ids increase with time, so posting lists are append-only and can be read newest-first without locks, and full segments are frozen and compressed. A router scatters each query to one replica per shard and merges the top k. The last week is in memory and older data is in an SSD archive. Changing engagement counts live beside the index. Hot queries get a one-second cache, slow shards are hedged, shards rebuild from the log and visibility is checked against the source of truth at render time."

### Reading the diagram

The complete system. Cross out shard 2 and narrate the next second and then the next hour. Then delete a post and **find the last box on its way to the screen that could stop it.** If your answer is a box inside the index, read this step again.

### What an interviewer will push on

*"A user deletes a post. How do you guarantee it stops appearing in search?"* I don't rely on the index for that. Deletes propagate to the index asynchronously as tombstones, but results are hydrated from the posts store before rendering, and deleted or restricted posts are dropped there. Index lag or a lost event then can't leak it.

> **New words**
> - **Tombstone:** a marker recording that an item has been deleted, used until the item can be physically removed.
> - **Render-time check:** verifying against the source of truth, just before display, that an item may be shown.

### Check yourself

**1. The real-time tier holds 7 days and the event log keeps 2 days. What problem will appear when a shard is lost along with its replicas?**
It cannot be rebuilt from the log, because five days of events are no longer there.

**2. Why shouldn't a rebuilding shard serve queries as soon as it has some data?**
It would silently return incomplete results. It should be added to the router only after it has caught up.

**3. A removed post is still in a cached result list. Can it be shown?**
No, provided visibility is checked when the ids are hydrated for display, after the cache.
