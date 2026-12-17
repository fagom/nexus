## 1
### What is everyone talking about?

Every social app has a box like this:

```
┌──────────────────────────┐
│ Trending in India        │
│  1.  #INDvsAUS           │
│  2.  Kohli               │
│  3.  #BengaluruRains     │
│  4.  metro strike        │
│  5.  JEE results         │
└──────────────────────────┘
```

Behind it is a problem with a name: **top-K**, or **heavy hitters.** *From a stream of events, find the K items that occur most often.* The same problem is *most played songs today*, *most viewed products this hour* and *which API keys are sending the most requests.*

### Start with the version you could write now

If the posts were in a list, this is a few lines of Python:

```python
from collections import Counter

counts = Counter()
for post in posts_from_the_last_hour:
    counts.update(hashtags_and_terms(post.text))

print(counts.most_common(10))
```

Count everything, sort, take ten. **It is correct.** It is worth starting here, in an interview too, because the whole design is a series of answers to "and why doesn't that work?"

### Why it doesn't work

Put the numbers in.

```
posts                     100,000 per second
terms per post            ~10
term events               1,000,000 per second
                          3.6 billion an hour
distinct terms            ~100,000,000 a day
```

Now read the four lines again:

- **"If the posts were in a list."** They are a stream that never ends. There is no list
- **`for post in ...`** One machine cannot process a million events a second, with tokenising, indefinitely
- **`counts`** holds an entry for **every distinct term.** A hundred million strings with counters, in a Python dict, is **tens of gigabytes**, and most are typos and one-off phrases that will never trend
- **"from the last hour"** At 10:01, the last hour is different from at 10:00. **The window moves**, so counts must also go *down* as events age out
- **`most_common(10)`** would have to run over all hundred million entries, every time the box refreshes

### And the answer itself is subtle

There is one more problem, which is not about scale. Run the naive version on a real day and the top five is:

```
1.  the
2.  and
3.  good morning
4.  lol
5.  india
```

**Correct, and useless.** *Good morning* is posted a million times every morning. That is popular. **It is not trending.** What people want from the box is what is *unusually* frequent right now, which needs a notion of what is normal. And once the box exists, **people will try to get things into it with bots.**

### The problems, in order

So the lesson has a shape:

| Problem | Step |
|---|---|
| One machine can't count it all | 2: partition by term |
| Too many distinct terms for memory | 3: a Count-Min sketch and a heap |
| The window moves | 4: one bucket per minute |
| Popular is not trending | 5: compare with a baseline |
| One term can be half the traffic | 6: handle skew |
| Bots | 7: count people |
| We are now approximating | 8: check against the truth |

### Requirements

Worth settling in the first two minutes:

- **Freshness**: something that explodes should appear within a minute or so
- **Accuracy**: approximate is fine. **Nobody cares whether #3 had 48,112 posts or 48,950**
- **Reads**: the result is tiny and read by millions. Compute it once and cache it
- **Scope**: per country, usually. That multiplies the number of top-10s, and changes nothing structural

The second bullet is the most valuable thing to establish. **Permission to be approximate is what makes an efficient design possible**, and it is better to get the interviewer to agree to it explicitly.

### Reading the diagram

Two boxes with nothing between them: **events** on one side and **results** on the other. A million events a second go in, and ten strings come out. **The lesson is a compression problem**, and each step adds one box in the middle.

### What an interviewer will push on

*"Design trending hashtags."* Clarify the window, freshness and whether approximate counts are acceptable. Give the naive hash map and break it with numbers: throughput, memory for distinct terms and the sliding window. Then raise that trending means unusual relative to a baseline, before they have to.

> **New words**
> - **Top-K:** the K items with the highest counts.
> - **Heavy hitter:** an item that accounts for a large number of events in a stream.

### Check yourself

**1. Name two reasons a single in-memory hash map doesn't work for trending terms at scale.**
The event rate exceeds what one machine can process, and the number of distinct terms needs too much memory. The moving time window is a third.

**2. Why would a correct count of the most frequent terms make a poor trending list?**
It would be dominated by words that are always common. Trending is about terms that are unusually frequent compared with their normal level.

## 2
### Split the counting

One machine cannot count a million events a second. Ten can. **The only question is how to divide the work, and one way of dividing it gives wrong answers.**

### The wrong way

Deal events out to machines in turn, round robin, like cards. Each machine counts what it sees and reports its own top 3. Then combine the reports.

Watch what happens. Three machines, and four terms:

```
            machine A    machine B    machine C       TRUE TOTAL
cricket        500           20           15             535
rains           30          480           10             520
exams           25           30          470             525
metro          400          400          400           1,200   ◀── the real #1
─────────────────────────────────────────────────────
local top 1   cricket      rains        exams
```

Suppose each machine reports only its top term. **The aggregator receives cricket, rains and exams. It never hears about metro**, which is by far the most frequent, because metro was spread evenly and was second on every single machine.

Asking each machine for its top 10 in place of its top 1 makes this less likely. **It does not make it impossible.** The method is incorrect, because a term's count is split across machines and no machine knows the total.

### The right way: partition by term

Send **every occurrence of a term to the same machine.** Choose the machine by hashing the term.

```python
partition = hash(term) % num_partitions
```

Now:

```
            machine A    machine B    machine C
cricket        535            –            –
rains            –          520            –
exams            –            –          525
metro            –        1,200            –
─────────────────────────────────────────────
local top 1   cricket      metro        exams
```

**Each term's count is complete, in one place.** And now merging local top lists is correct, by a short argument: if a term is in the global top 10, fewer than ten terms anywhere beat it, **so fewer than ten terms on its own machine beat it**, so it is in that machine's top 10.

> **Partition by the thing you are counting, take the top K in each partition and merge. The result is exact.**

This is the central idea of the step, and it applies to any distributed group-by.

### The pipeline

```
posts ──▶ extract terms ──▶  log, partitioned by term
                                 │         │         │
                                 ▼         ▼         ▼
                               proc 1    proc 2    proc 3
                               count     count     count
                               top 10    top 10    top 10
                                 └─────────┼─────────┘
                                           ▼
                                      aggregator
                                      merge 30 → 10
                                           ▼
                                        results
```

The **log**, typically Kafka, does the partitioning for us: producers set the term as the message key, and Kafka sends equal keys to the same partition.

```python
for post in posts:
    for term in set(extract(post.text)):
        producer.send("terms", key=term,
                      value={"user": post.author, "ts": post.time})
```

(`set(...)`, so that a post saying *cricket cricket cricket* counts once.)

Each **processor** owns some partitions and keeps counts for the terms in them. Every few seconds it sends its top 10 to the **aggregator**, which merges and publishes.

```python
def merge(reports, k=10):
    candidates = (item for r in reports for item in r.top)
    return heapq.nlargest(k, candidates, key=lambda x: x.count)
```

### Look at how small the last stage is

A nice property to point out. With 100 processors, **the aggregator receives 1,000 rows every few seconds.** It is trivial work for one machine. The million events a second never come near it.

And the result, ten strings per country, is written to a cache and served from there. **The millions of people viewing the trending box do not touch any of this.**

### What happens when a processor dies

Its counts were in memory. A replacement takes over its partitions **and replays them from the log**, from an hour back, since that is all the window needs. It catches up in minutes. Periodic snapshots of its counts make it faster. **The durable thing is the log.** The processors are disposable.

### The new weakness

Partitioning by term has bought correctness, and created a risk that is worth naming now. **What if one term is 20% of all events?** During a cricket final, it will be. All of it goes to one processor. That is step 6.

### Reading the diagram

The middle has filled in: a **log, by term**, two **processors** and an **aggregator.** Send three posts containing *metro* from three different cities into the diagram. **All three should arrive at the same processor.** Now re-label the log as "round robin" and describe how the answer becomes wrong.

### What an interviewer will push on

*"How do you compute top-K across many machines?"* Partition the stream by term so each term is counted in full on one processor, have each emit its local top K and merge those, which is exact. Explain why partitioning randomly is incorrect with a term that is second everywhere and first overall.

> **New words**
> - **Partition by key:** routing all records with the same key to the same processor.
> - **Aggregator:** a component that combines partial results from several processors.

### Check yourself

**1. Events are distributed randomly over 5 machines and each reports its top 10. Is the merged top 10 guaranteed to be correct?**
No. A term spread evenly may miss every machine's top 10 while being among the most frequent overall.

**2. With partitioning by term, how many rows does the aggregator need from each of 20 processors to compute the global top 5?**
Five from each.

## 3
### A hundred million counters

The work is divided. Each processor now keeps a dictionary: term to count. **Look at what is in it.**

```
"cricket"                    48,211
"metro strike"               12,904
"bengalururains"              9,551
...
"asdfghjkl"                       1
"happybdaypriyankaaaa"            1
"mycatsatonmylaptopagain"         1
"goood mornning"                  1
... 40 million more like these ...
```

Language has a very long tail. **The overwhelming majority of distinct terms appear once or twice**, will never trend and each costs perhaps 100 bytes of memory: the string, the counter and the hash table overhead.

```
40 million terms × 100 bytes  =  4 GB  per processor, per minute bucket
× 60 minute buckets           =  240 GB
```

We are spending nearly all of our memory on terms we do not care about.

### A data structure that does not store the terms

A **Count-Min sketch** estimates counts in a fixed amount of memory, **however many distinct terms there are.** It sounds impossible and is easy to follow by hand.

Take a grid of counters: **3 rows, 8 columns.** All zero. Each row has its own hash function, which turns a term into a column number.

**A post mentions "cricket".** Hash it with each row's function: say 2, 5 and 1. **Add one to those three cells.**

```
          0   1   2   3   4   5   6   7
row A   [ 0 │ 0 │ 1 │ 0 │ 0 │ 0 │ 0 │ 0 ]     cricket → 2
row B   [ 0 │ 0 │ 0 │ 0 │ 0 │ 1 │ 0 │ 0 ]     cricket → 5
row C   [ 0 │ 1 │ 0 │ 0 │ 0 │ 0 │ 0 │ 0 ]     cricket → 1
```

Do that for every event. **To ask how often "cricket" has appeared, hash it again and look at its three cells:**

```
          0   1   2   3   4   5   6   7
row A   [ 7 │ 3 │52 │ 9 │ 1 │ 4 │ 6 │ 2 ]     cell 2 says 52
row B   [ 2 │ 8 │ 5 │11 │ 3 │61 │ 1 │ 7 ]     cell 5 says 61
row C   [ 4 │50 │ 2 │ 6 │ 9 │ 3 │ 8 │ 5 ]     cell 1 says 50
```

The true count is 50. The cells say 52, 61 and 50, **because other terms sometimes hash to the same cell** and have added to it. In row B, *cricket* shares its cell with something that appeared 11 times.

Now the key observation. **A collision can only make a cell too large, never too small.** So every one of the three numbers is greater than or equal to the truth, **and the best estimate is the smallest of them: 50.**

That is where the name comes from. **Count** in each row, take the **Min.**

### In code

It is short enough to write on a whiteboard:

```python
class CountMin:
    def __init__(self, rows=5, cols=2**20):
        self.rows, self.cols = rows, cols
        self.grid = [[0] * cols for _ in range(rows)]

    def _cells(self, term):
        for r in range(self.rows):
            yield r, mmh3.hash(term, seed=r) % self.cols

    def add(self, term, n=1):
        for r, c in self._cells(term):
            self.grid[r][c] += n

    def estimate(self, term):
        return min(self.grid[r][c] for r, c in self._cells(term))
```

### What it costs

```
5 rows × 1,048,576 columns × 4 bytes  =  20 MB
```

**Twenty megabytes, in place of 4 gigabytes.** And it is 20 MB whether it sees a million distinct terms or a billion.

What is given up:

| | Dictionary | **Count-Min sketch** |
|---|---|---|
| Memory | Grows with distinct terms | **Fixed** |
| Count for a term | Exact | **Exact or slightly too high. Never too low** |
| Error for a frequent term | None | Tiny, relative to its count |
| Error for a rare term | None | **Can be large.** A term seen once might read as 30 |
| "List all terms" | Easy | **Impossible.** It doesn't store them |

The third and fourth rows are why it suits this problem. **An overcount of 30 is irrelevant for a term with 48,000 posts.** We only care about the big ones, and those are the ones it gets right.

### The last row needs a partner

A sketch can tell you the count of a term you name. **It cannot tell you which terms are on top**, since it does not know any names.

So pair it with a **min-heap of the current leaders**: a small structure holding, say, the best 100 terms seen so far, with the smallest of them always at hand.

```python
def on_event(term):
    sketch.add(term)
    count = sketch.estimate(term)

    if term in leaders:
        leaders.update(term, count)
    elif len(leaders) < 100:
        leaders.push(term, count)
    elif count > leaders.smallest_count():
        leaders.replace_smallest(term, count)
```

Read it as a story. Every event updates the sketch. **Then we ask: with this event, is this term now big enough to be one of the leaders?** If so, it pushes out the smallest leader. *metro strike* starts at nothing, climbs in the sketch and at some moment exceeds the 100th leader and enters the heap.

**Only 100 strings are ever stored.** The forty million typos pass through, increment some counters and are never remembered by name.

### Reading the diagram

The label on the processor has explained itself: **processor 1, sketch + heap**, and the change is marked **+ Count-Min plus heap.** Feed it *cricket* fifty thousand times and *asdfghjkl* once. Say what is in the sketch and what is in the heap afterwards, for each.

### What an interviewer will push on

*"You have hundreds of millions of distinct terms. How do you count them in bounded memory?"* A Count-Min sketch: several rows of counters indexed by different hashes, estimate by the minimum, which can overcount and never undercount. Pair it with a min-heap of the current top candidates, since the sketch doesn't store keys.

> **New words**
> - **Count-Min sketch:** a fixed-size grid of counters that estimates item frequencies, with possible overestimation.
> - **Min-heap:** a structure that gives quick access to its smallest element, used to maintain the top K items.

### Check yourself

**1. A term's cells in three rows read 140, 112 and 118. What is the estimate, and can the true count be 125?**
The estimate is 112. The true count cannot be 125, because every cell is at least the true count.

**2. Why is a heap needed in addition to the sketch?**
The sketch doesn't store the terms, so it cannot say which ones have the highest counts. The heap keeps the names of the current leaders.

## 4
### "In the last hour"

The sketch counts events. **It counts them for ever.** By Friday, it says that *cricket* has 40 million mentions, which tells us nothing about today.

We want counts **over the last 60 minutes**, at every moment. That means that events have to stop counting once they are an hour old.

### The obvious idea, and its price

Remember every event with its timestamp. When it becomes 61 minutes old, subtract it.

At a million events a second, **an hour is 3.6 billion timestamped events to keep**, only so that they can be subtracted later. The sketch got us to 20 MB, and this would take us to hundreds of gigabytes.

### Buckets

Notice that we do not need to forget events one at a time. **It is fine to forget them a minute at a time.**

So keep **a separate count for each minute**, and add up the last sixty.

```
         minute by minute, for the term "metro"

 09:01  09:02  09:03   ...   09:58  09:59  10:00
┌──────┬──────┬──────┬─────┬──────┬──────┬──────┐
│   12 │    9 │   15 │ ... │  840 │ 1420 │ 2210 │
└──────┴──────┴──────┴─────┴──────┴──────┴──────┘
└────────────────── 60 buckets ─────────────────┘
                 sum = 18,940 in the last hour
```

At 10:01, a new minute begins. **One bucket is added on the right, and the oldest is dropped on the left.**

```
 09:02  09:03   ...   09:58  09:59  10:00  10:01
┌──────┬──────┬─────┬──────┬──────┬──────┬──────┐
│    9 │   15 │ ... │  840 │ 1420 │ 2210 │ 3105 │   ◀── new
└──────┴──────┴─────┴──────┴──────┴──────┴──────┘
   ▲
   09:01 is gone, with its 12
```

**Expiring a billion events has become deleting one bucket.**

This is a **sliding window**, implemented as a ring of fixed-size buckets.

### With sketches

Each bucket is its own Count-Min sketch. And sketches have a very convenient property: **two sketches with the same shape and hash functions can be added together, cell by cell**, and the result is exactly the sketch of both streams combined.

So there is one sketch per minute, plus **a running total** that is kept up to date by adding the new minute and subtracting the old one.

```python
class SlidingSketch:
    def __init__(self, minutes=60):
        self.buckets = deque()
        self.total = CountMin()
        self.current = CountMin()
        self.size = minutes

    def add(self, term):
        self.current.add(term)
        self.total.add(term)

    def tick(self):                              # once a minute
        self.buckets.append(self.current)
        self.current = CountMin()
        if len(self.buckets) >= self.size:
            self.total.subtract(self.buckets.popleft())

    def estimate(self, term):
        return self.total.estimate(term)
```

Memory is **60 sketches of 20 MB, about 1.2 GB** per processor, fixed. A query reads the total, so it costs the same as before.

### Choosing the bucket size

The granularity is a trade, and an easy one to reason about:

| Bucket | Buckets for an hour | Memory | The window edge is accurate to |
|---:|---:|---:|---:|
| 1 second | 3,600 | 72 GB | 1 s |
| **1 minute** | **60** | **1.2 GB** | **1 min** |
| 15 minutes | 4 | 80 MB | **15 min.** The list lurches every quarter hour |

One minute suits a trending box. Nobody can tell whether "the last hour" was 59 or 60 minutes. A rate limiter would want much finer buckets.

### Which clock?

A question that separates people who have run stream processing from people who have read about it. **When a mention arrives at 10:01:05 for a post written at 10:00:58, which bucket does it go in?**

- By **processing time**, when we see it: 10:01. Simple. But if the pipeline stalls for ten minutes and then catches up, **ten minutes of posts land in one bucket and every term appears to explode**
- By **event time**, when the post was written: 10:00. **Correct**, and a replay gives the same answers

Use event time, with a short allowance for late arrivals: keep the last couple of buckets open for, say, a minute, and count anything later than that in the offline recomputation only.

### Old leaders must be able to leave

One subtlety with the heap from step 3. A term entered the heap because its count rose. **As buckets expire, its count falls**, and nothing about an expiring bucket triggers `on_event` for it. *JEE results* from this morning could sit in the heap all evening with a stale number.

So on each tick, **re-estimate the hundred leaders** against the new total and re-sort. It is a hundred lookups a minute.

### Several windows

The same buckets answer other questions for free: the last **5 minutes** is the sum of the newest five, which is good for catching things that are exploding right now. For **the last 24 hours**, roll minute buckets up into hourly ones and keep 24.

### Reading the diagram

The boxes are unchanged. Open one **processor** and draw sixty small sketches inside it, in a ring. Send an event at 10:00 and follow it: which bucket takes it, and **at what time does it stop influencing the results?**

### What an interviewer will push on

*"How do you maintain counts over the last hour as time moves?"* Keep a ring of per-minute buckets, each a sketch, plus a running total: add the new minute, subtract the one falling out, which works because sketches are additive. Bucket by event time, and re-evaluate the current leaders when buckets expire.

> **New words**
> - **Sliding window:** a time range of fixed length that moves forward with the clock.
> - **Event time / processing time:** the time at which something happened / the time at which the system handled it.

### Check yourself

**1. With one-minute buckets and a one-hour window, what happens at the turn of each minute?**
A new empty bucket starts and the oldest one is removed from the total.

**2. A consumer stalls for 15 minutes and then catches up. Why would bucketing by processing time create false trends?**
Fifteen minutes of events would be counted as arriving in one minute, so ordinary terms would appear to spike.

## 5
### Popular is not trending

At 8:00 am, the pipeline produces this, and it is completely correct:

```
top terms, last hour
  1.  good morning      412,000
  2.  chai              188,000
  3.  monday            141,000
  4.  office             96,000
  5.  traffic            88,000
  ...
 31.  metro strike       14,200
```

Look at number 31. **The Delhi metro workers walked out at 7:10 this morning, without warning.** It is the only item on that list that anybody would call news.

*Good morning* has 412,000 mentions, **as it does every single morning.** It is popular. It is not trending.

### Say what trending means

> **A term is trending when it is much more frequent than is normal for that term, right now.**

So each count has to be compared with an expectation:

| Term | This hour | **Usual for a Monday at 8 am** | Ratio |
|---|---:|---:|---:|
| good morning | 412,000 | 405,000 | **1.02×** |
| chai | 188,000 | 193,000 | 0.97× |
| monday | 141,000 | 138,000 | 1.02× |
| traffic | 88,000 | 61,000 | 1.4× |
| **metro strike** | 14,200 | **40** | **355×** |

Sort by the last column and the right answer is at the top immediately.

Note the phrase **for a Monday at 8 am.** The baseline has to account for the daily and weekly rhythm. *Good morning* at 8 am compared with its average over all hours would look like a tenfold spike, every day. So compare **with the same hour of the week, over the past few weeks.**

### Where the baseline comes from

A batch job. Once a day, it computes from historical data the typical count of each term for each hour of the week, and publishes a lookup table that the aggregator reads.

```sql
SELECT term,
       hour_of_week,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY mentions) AS typical
FROM   hourly_counts
WHERE  hour_start > now() - interval '6 weeks'
GROUP  BY term, hour_of_week;
```

The **median**, and not the mean, so that last month's one-off spike does not inflate what is considered normal.

### Then the trap on the other side

Ratios have a failure of their own. Look at what else scores highly:

| Term | This hour | Usual | Ratio |
|---|---:|---:|---:|
| `happybdayrahul` | 12 | 0.1 | **120×** |
| `asdfgh` | 6 | 0.01 | **600×** |

**`asdfgh` is the most "trending" thing in the country.** Six people typed it. Dividing by a number close to zero produces enormous ratios from nothing at all.

Two fixes, used together:

- **A floor.** A term is not eligible below a minimum volume, say 1,000 mentions this hour
- **Smoothing.** Add a constant to the baseline, so that no denominator is tiny

```python
MIN_COUNT = 1_000
SMOOTH = 500

def trend_score(count: int, typical: float) -> float:
    if count < MIN_COUNT:
        return 0.0
    ratio = count / (typical + SMOOTH)
    return ratio * math.log(count)
```

Run the three interesting cases through it:

| | count | typical | ratio after smoothing | **score** |
|---|---:|---:|---:|---:|
| good morning | 412,000 | 405,000 | 1.02 | **13** |
| asdfgh | 6 | 0.01 | below the floor | **0** |
| **metro strike** | 14,200 | 40 | **26** | **251** |

The `log(count)` factor is a gentle preference for bigger stories: of two terms that are equally unusual, the one more people are discussing ranks higher.

### Where this runs

Notice that it fits the existing pipeline with one change. The processors still produce **counts for their leading candidates**, more of them now, say their top 1,000, because a trending term need not be a top-10 term by volume. **The aggregator looks up the baseline for each and ranks by score.** It is still a tiny amount of work.

### Product details that are really design

A few, any of which is a good thing to raise:

- **Near-duplicates.** *metro strike*, *#MetroStrike* and *delhi metro strike* are one story. Cluster them, or the top five is one event five times
- **Persistence.** A term that trended at 9 am is still being discussed at 3 pm. Decay its score gradually, or the list flickers
- **Scope.** A metro strike is trending in Delhi and unknown in Chennai. Compute per region, with a baseline per region

### Reading the diagram

A new box: **baselines**, with an arrow into the aggregator. Send two terms into the diagram at 8 am, *good morning* with 412,000 and *metro strike* with 14,200. **Say which one comes out of the aggregator, and which box changed the answer.**

### What an interviewer will push on

*"How is trending different from most popular?"* Trending is frequency relative to what's normal for that term at that hour of the week. I'd compute baselines in batch and score by a smoothed ratio with a minimum-volume floor, otherwise either evergreen terms or near-zero terms dominate. Give an example of each failure.

> **New words**
> - **Baseline:** the expected count for an item under normal conditions.
> - **Smoothing:** adding a constant to a denominator or count so that small numbers don't produce extreme ratios.

### Check yourself

**1. Term A has 50,000 mentions against a usual 48,000. Term B has 8,000 against a usual 200. Which is trending?**
B. It is many times its normal level, while A is about where it always is.

**2. Why is a minimum count threshold needed when ranking by ratio?**
Very rare terms have baselines near zero, so a handful of mentions produces a huge ratio. Without a floor they would top the list.

## 6
### The final over

Step 2 sent every mention of a term to the same processor, and that is what made the counts correct. Now it is **the last over of a World Cup final, and India need six runs.**

```
term events per second, by processor

  processor 1   ██                       40,000
  processor 2   ██                       38,000
  processor 3   ████████████████████████ 610,000   ◀── owns "cricket"
  processor 4   ██                       41,000
  processor 5   ██                       39,000
```

**One term is most of the traffic on the platform, and one processor owns it.** It can handle 150,000 events a second. It is receiving 600,000. Its backlog grows by half a million events every second.

The consequences are exactly the wrong way round: **the biggest story of the year is the one that the trending box cannot see**, because its count is twenty minutes behind. And adding processors does not help at all, since *cricket* still hashes to one of them.

This is **skew**, or a hot key. There are two standard fixes.

### Fix 1: add up before sending

Look at what processor 3 is being asked to do. It receives 600,000 messages a second, each saying: ***cricket, +1.***

Six hundred thousand messages carrying **one piece of information: a number.** So do some of the adding earlier. Each of the servers that extracts terms from posts keeps a local tally for one second and sends the totals.

```python
local = Counter()

def on_post(post):
    local.update(set(extract(post.text)))

def flush():                                  # every second
    for term, n in local.items():
        producer.send("terms", key=term, value={"count": n})
    local.clear()
```

With 200 extractor servers:

```
before   600,000 messages/s:   cricket +1, cricket +1, cricket +1, …
after        200 messages/s:   cricket +3,011, cricket +2,987, …
```

**The load on processor 3 from this term has fallen three thousand times**, and the counts are identical. It costs a second of latency, in a system that refreshes every half minute.

The pleasing property is that **it scales with the problem.** The hotter a term is, the more of its events collapse into each message. A rare term gains nothing and needs nothing.

This is called **pre-aggregation**, or a combiner in MapReduce terms. It is the first thing to reach for.

### Fix 2: split the key

Sometimes pre-aggregation is not enough, for instance when the processor needs more than a sum from each event, such as which **users** posted it, for the next step. Then split the hot term deliberately into several keys.

```python
SPLITS = 16

def key_for(term, author):
    if term in hot_terms:
        return f"{term}#{hash(author) % SPLITS}"
    return term
```

`cricket` becomes `cricket#0` to `cricket#15`, **which land on different processors.** Each counts its sixteenth. Then one more stage **adds the parts back together**:

```
cricket#0   38,100  ┐
cricket#1   37,950  │
cricket#2   38,420  ├──▶  strip the suffix, sum  ──▶  cricket  609,800
...                 │
cricket#15  38,010  ┘
```

Addition does not care how the events were divided, so **the total is exact.**

Splitting by a hash of the **author** and not at random is a deliberate choice: all of one person's posts about cricket go to the same part, **so counting distinct authors per part and summing is still correct.** A random split would count the same person up to sixteen times.

### Which terms are hot?

Nobody knows in advance that it will be *cricket*, or *earthquake.* So the list is maintained automatically, **and we happen to have a system that finds the most frequent terms.** The processors' own leaders, above some rate, are published back to the extractors as `hot_terms`.

### Compare

| | Pre-aggregate | Split the key |
|---|---|---|
| Idea | Send sums and not events | Spread one key over several |
| Extra cost | A second of delay | **An extra merge stage** |
| Works for | Anything that adds up | Also heavier per-event work |
| Changes correctness? | No | No, if the combine step is right |
| **Reach for it** | **First** | When a sum is not enough |

### The box for the truth

One more box has appeared in the diagram, fed from the same log: a **warehouse**, for *exact recompute.* It belongs to step 8. For now, note only that **the raw events are being kept**, separately from all of this cleverness.

### Reading the diagram

Put 600,000 events a second labelled *cricket* on the arrow into the log, and see which processor glows. Then apply pre-aggregation and write the new number on the same arrow. **Which box did the work move to?**

### What an interviewer will push on

*"One hashtag is 30% of all traffic. What happens to your partitioned design?"* Its partition becomes a bottleneck and adding partitions doesn't help. I'd pre-aggregate counts at the producers, which collapses a hot term into a few messages per second, and if per-event work is still needed, split the key by author hash and sum the parts.

> **New words**
> - **Skew (hot key):** a very uneven distribution of events over keys, overloading the partitions that own the popular ones.
> - **Pre-aggregation:** combining events into partial sums before sending them on.

### Check yourself

**1. A hot term gets 500,000 events a second across 100 producers that flush totals once a second. How many messages per second reach its processor?**
About 100.

**2. Why does adding more partitions fail to fix a single hot key?**
All events for one key hash to the same partition, whatever the number of partitions.

## 7
### "Vote for Sharma's Coaching"

A coaching institute in Kota works out that appearing in *Trending in India* is worth more than any billboard. They buy a script and 400 accounts. At 6 pm:

```
#SharmaCoachingBest    58,000 mentions in the last hour
                       usual: 0
                       trend score: enormous   →   #1 in India
```

**Every part of our pipeline worked perfectly.** The counts are right. The baseline is right. It is, by the definition we wrote, the most trending thing in the country. **It is also an advertisement produced by 400 accounts and a for-loop.**

Any public ranking that is worth something will be attacked. So this is part of the design.

### Defence 1: count people, not posts

Ask who produced those 58,000 mentions: **400 accounts, at about 145 posts each.** Now compare with something real:

```
#SharmaCoachingBest   58,000 posts from    400 accounts
#BengaluruRains       31,000 posts from 27,500 accounts
```

*How many different people are talking about this?* is a much better question than *how many times was it typed?* Change the unit of counting from posts to **distinct accounts.** The callout states the rule: **one account posting a thousand times should count once.**

After that single change, the coaching hashtag has a count of 400, **below the eligibility floor of 1,000. It disappears.**

### Counting distinct things cheaply

Counting distinct accounts exactly means remembering every account id seen for each term, which for *cricket* is millions of ids. There is a sketch for this too, called **HyperLogLog.**

The intuition is nice. Hash each account id to a long random string of bits. **Ask: what is the longest run of leading zeros you have seen?** A hash starting with 3 zeros happens about one time in 8. One starting with 20 zeros happens about one time in a million. So if the most extreme hash seen started with 20 zeros, **you have probably seen around a million different ids.** And the same id always gives the same hash, **so seeing it again changes nothing.** HyperLogLog averages this over many small buckets.

```
exact set of 2 million account ids      ~100 MB
HyperLogLog, same question               12 KB,  error about ±1%
```

```python
def on_event(term, author):
    authors[term].add(author)            # a HyperLogLog per candidate
    count = authors[term].cardinality()
```

One is kept per candidate term, per bucket, and they merge, so it fits the sliding window.

### Defence 2: not every account is equal

The institute's next move is obvious: **buy 50,000 accounts.** So the second change is to weight each account by how much we believe it.

| Signal | Suggests |
|---|---|
| Created four days ago | Weak |
| 0 followers, follows 2,000 | Weak |
| Posts at 3-second intervals, all night | **Automated** |
| Created in a batch with 900 others from one IP range | **Coordinated** |
| Three years old, normal history, people reply to it | Strong |

Each account gets a weight between 0 and 1, computed offline, and **a term's volume is the sum of the weights of its distinct authors.**

```python
score = sum(trust[a] for a in distinct_authors)
```

Fifty thousand accounts created last week, at a weight of 0.01, are worth **500.** It does not make the attack impossible. **It makes it expensive**, which is usually the achievable goal.

### Defence 3: look at how it grew

Organic and coordinated campaigns have different shapes.

```
a real event                    a campaign

        ▂▄▆█▇▆▄                 ████████
     ▁▃█        ▅▃▂             █      █
  ▁▂▅              ▂▁           █      █
─────────────────────    ───────█──────█──────
ragged, spreads out,            switches on at 18:00:00,
replies and quotes              flat, switches off at 19:00:00
```

A term that goes from zero to full volume in one second, **from accounts that do not follow or reply to each other, using nearly identical text**, can be held back automatically for review.

### Defence 4: a human, for some topics

The last part of the step. **Some false trends are dangerous and not just annoying**: a rumour of child kidnappers in a district, a fabricated video during communal tension, a false claim on polling day. In several countries, viral rumours have led directly to people being killed. **A trending slot is amplification by the platform itself.**

So terms matching sensitive categories, such as violence, religion, elections, health emergencies and named private individuals, **go into a review queue before they can appear**, staffed by people who know the language and the place. It is slower, on purpose.

For an interview, one sentence is enough: *"I'd gate sensitive categories on human review, because the cost of amplifying a false rumour isn't symmetric with the cost of being ten minutes late."*

### Reading the diagram

No new boxes: these are changes to **what a processor counts** and **what the aggregator is willing to publish.** Run `#SharmaCoachingBest` and `#BengaluruRains` through it twice, once counting posts and once counting distinct accounts, and compare the top of the output.

### What an interviewer will push on

*"How do you stop bots from making a hashtag trend?"* Count distinct accounts instead of posts, using HyperLogLog, weight accounts by a trust score, detect coordinated patterns such as synchronised starts and duplicate text and require human review for sensitive topics. The aim is to make manipulation expensive.

> **New words**
> - **HyperLogLog:** a small probabilistic structure that estimates the number of distinct items seen.
> - **Coordinated inauthentic behaviour:** many accounts acting together while pretending to be independent.

### Check yourself

**1. 300 accounts post a hashtag 90,000 times. Counted by distinct accounts, what is its volume?**
300.

**2. Why weight accounts by trust if you already count distinct accounts?**
Accounts can be created or bought in bulk. Weighting new or suspicious accounts near zero stops a large number of them from having a large effect.

## 8
### How do you know it's right?

Take stock of what the system now does to a count before anyone sees it. It is **estimated by a Count-Min sketch.** Distinct authors are **estimated by HyperLogLog.** The window is **rounded to the minute.** Events are **pre-aggregated at the source.** Late events are **left out.**

Each choice was reasonable. And there is an uncomfortable consequence: **if a bug made every count 30% too high tomorrow, nothing would fail.** No exception would be thrown. The trending box would show ten plausible-looking words.

**An approximate system that is wrong looks exactly like an approximate system that is right.**

### Keep the raw events, and count properly, later

So run a second, completely boring path alongside the clever one. The raw events from the log are stored in a **warehouse**, such as BigQuery or files in object storage, and **once an hour a batch job computes the exact answer for that hour.**

```sql
SELECT term,
       COUNT(DISTINCT author_id) AS authors
FROM   term_events
WHERE  event_time >= '2026-12-17 09:00'
AND    event_time <  '2026-12-17 10:00'
GROUP  BY term
ORDER  BY authors DESC
LIMIT  100;
```

It takes a few minutes and uses a lot of memory on a cluster. **That is fine, because nobody is waiting for it.** It is too slow to power the product and perfect for checking it.

### Then compare

```
hour 09:00–10:00            exact     streaming    difference
────────────────────────────────────────────────────────────
1.  metro strike           41,208     41,655         +1.1%
2.  #bengalururains        30,917     31,240         +1.0%
3.  JEE results            22,450     22,391         −0.3%
4.  rupee                  18,003     18,540         +3.0%
5.  #indvsaus              16,771     16,902         +0.8%

overlap of top 10:   10 / 10
worst count error:   3.0%
```

Two numbers summarise the health of the system, and they are what goes on a dashboard:

- **Recall of the top K**: how many of the truly top ten did we show?
- **Relative error**: for the terms we showed, how far off were the counts?

```python
def check(exact, approx, k=10):
    truth = {t for t, _ in exact[:k]}
    shown = {t for t, _ in approx[:k]}
    recall = len(truth & shown) / k
    if recall < 0.9:
        alert(f"trending recall {recall:.0%}. missed: {truth - shown}")
```

### What this catches

It is worth listing, because these are real:

- **The sketch is too small** for current traffic. Traffic tripled over a year, collisions rose and counts for mid-sized terms drift upward
- **A tokeniser change** silently stopped counting Tamil hashtags
- **A processor is stuck** on an old offset, so its terms are missing
- **A timezone bug** shifted the baseline by 5 hours 30 minutes
- **A deploy double-counted** events for an hour

In each case the product kept working and was wrong, **and the hourly comparison is what says so.**

And it gives you the repair as well. If the last six hours are wrong, **recompute them from the raw events.** You can also answer *"what was trending on the night of the election?"* months later, from the same data.

### A known pattern

This arrangement, a fast approximate path for now and a slow exact path for the record, is called the **lambda architecture.** You will see it again in ad click aggregation, where the slow path decides what an advertiser is billed. The reasoning generalises:

> **Whenever you trade accuracy for speed, keep the raw data and measure what the trade is costing you.**

### How to present this whole design

The second callout is advice about the interview itself, and it is good advice. **Do not open with "I'd use a Count-Min sketch."** A candidate who does sounds as if they are reciting. Build up to it:

1. **Start exact.** "A hash map of term to count."
2. **Make it distributed.** "Partition by term, take local top K, merge. Still exact."
3. **Show where it breaks.** "A hundred million distinct terms per hour is hundreds of gigabytes, and almost all of them appear once."
4. **Now introduce the sketch**, as the answer to that specific problem, **and state its error**
5. **Say how you'd check it.** "Exact hourly recount from raw events."

Every piece arrives as the solution to a problem that the interviewer has just agreed exists. **That is the difference between knowing the answer and demonstrating judgement**, and it works for most system design questions.

### The whole answer, in one minute

> "Posts are tokenised and pre-aggregated, then partitioned by term onto a log. Each processor keeps per-minute Count-Min sketches for a sliding hour, a heap of candidate leaders and HyperLogLogs of distinct authors. An aggregator merges the candidates and ranks them by a smoothed ratio against an hour-of-week baseline, with a volume floor, trust weighting and review for sensitive topics. Results are cached per region. Raw events go to a warehouse, where an hourly exact job measures recall and error and can recompute any period."

### Reading the diagram

The complete system. There are two paths out of the **log**: one through the processors to the results, in seconds, and one to the **warehouse**, in an hour. Introduce a bug into processor 2 that doubles its counts, **and say which path tells you.**

### What an interviewer will push on

*"Your counts are approximate. How do you know the output is any good?"* Keep raw events and run an exact batch job over them hourly, then track recall of the top K and count error against it, with alerts. It also gives a way to recompute after a bug.

> **New words**
> - **Lambda architecture:** combining a fast streaming path for recent results with a batch path that computes accurate results from raw data.
> - **Recall:** the share of the true top items that appear in the produced list.

### Check yourself

**1. The exact top 10 and the streaming top 10 have 8 terms in common. What is the recall?**
80%.

**2. Why keep raw events if the streaming system already produces the answer?**
They allow the approximate results to be verified, bugs to be detected and past periods to be recomputed correctly.

**3. In an interview, why start with an exact hash map and not with a sketch?**
It establishes the problem and shows where the simple approach fails, so the sketch is introduced as a justified solution with a known cost.
