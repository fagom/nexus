## 1
### "How much storage would that need?"

The question arrives in the middle of a design, and for a moment the honest answer in your head is: **I have no idea. Nobody told me anything.**

That is correct. Nobody did. **An estimate begins by making up the inputs**, sensibly and out loud. This first step is only about that, because it is where people freeze.

### You already know roughly

Suppose the system is a food delivery app for Indian cities. You can produce every input it needs from ordinary life:

- How many people use it in a day? *A big one, maybe 10 million*
- How often does a person open it? *A few times. They browse more than they order*
- How often do they order? *Once, say, on a day they use it*
- How big is an order record? *Items, address, prices, timestamps. About a kilobyte*

None of those came from a report. **All of them are within a factor of three of something reasonable, and a factor of three is good enough.**

### Say them as assumptions

The form matters. You are not claiming to know. You are **proposing a number so that it can be corrected.**

> "Let me assume 10 million daily users. Each does about 20 reads, browsing menus and checking orders, and about 2 writes. And I'll call a stored item 1 KB. Tell me if any of those is far off."

That is fifteen seconds. Then **write them in a corner of the board**, where both of you can see them for the rest of the hour:

```
ASSUME
  10M daily users
  20 reads / user / day
   2 writes / user / day
  1 KB per item
```

Now if the interviewer says *"make it 100 million"*, you change one line and re-run the sums. **If your assumptions had stayed in your head, you would have to start again.**

### The four inputs

Nearly every estimate in a system design interview is built from the same four:

| Input | Question | Typical sources |
|---|---|---|
| **Users** | How many, per day? | Given, or proposed: 100k for a startup, 10M for a large app, 500M for a global one |
| **Actions** | How many reads and writes per user per day? | Imagine using it yourself |
| **Size** | How many bytes per thing? | The table below |
| **Time** | How long is it kept? | "Forever", "a year", "30 days". **Ask, or state it** |

### Sizes worth knowing

Memorise a handful and you can size nearly anything:

| Thing | Round to |
|---|---:|
| An id, a number, a timestamp | 10 bytes |
| A tweet or chat message, with metadata | 300 bytes |
| **A typical database row or JSON object** | **1 KB** |
| A web page of text | 100 KB |
| **A phone photo, compressed for serving** | **500 KB** |
| A photo as taken | 3–5 MB |
| A minute of audio | 1 MB |
| **A minute of HD video** | **50 MB** |

If you are unsure and it is some kind of record, **say 1 KB.** It is rarely off by enough to matter.

### Round until the sums are easy

This is permission that people need to hear. **Choose numbers that you can multiply in your head.**

- A day is 86,400 seconds. **Call it 100,000**
- 7.3 million users. **Call it 10 million**
- 1,024 bytes. **Call it 1,000**
- 365 days. **Call it 400, or 350.** Whichever makes the next step easier

Rounding up where it makes you provision more is the safe direction. And nobody has ever failed an interview for using 100,000 seconds in a day. **People do lose minutes to long division at a whiteboard.**

### Powers of ten

The other half of doing it in your head is keeping track of zeros. One small table carries you:

```
thousand   10³    K     1 KB     a row
million    10⁶    M     1 MB     a photo, roughly
billion    10⁹    G     1 GB     a phone app
trillion   10¹²   T     1 TB     a laptop's disk
quadrillion 10¹⁵  P     1 PB     a large company's problem
```

And one rule: **to multiply, add the zeros.** 10 million users is 10⁷. 1 KB is 10³. Together: 10¹⁰, which is **10 GB.** That took no arithmetic at all.

### State the ones that are uncertain

One refinement that sounds very good in a room. When a single assumption could be wildly off **and** the design depends on it, flag it.

> "The number I'm least sure of is peak to average. For food delivery, dinner time could be five times the daily average, or ten on New Year's Eve. I'll use five and keep that in mind for capacity."

You have just shown that you know which of your guesses is load-bearing.

### The drill

This is a skill, so practise it as one. **Set a timer for 30 seconds and write the ASSUME box for each of these:**

1. A photo-sharing app
2. Meeting-room booking for one company
3. Location updates from delivery riders

One possible set of answers, to compare with yours afterwards:

```
1. 50M daily users. view 100 photos, post 0.5. 500 KB a photo
2. 5,000 employees. 4 bookings each. 1 KB a booking
3. 200k riders online. 1 update every 5 s. 100 bytes each
```

Notice the third. **"Per user per day" was the wrong shape**, and "per device per second" was the natural one. Pick whichever unit makes the thing easy to say.

### Reading the diagram

A single box: **assume.** It is first, and it is the one that people skip, going straight to arithmetic and then getting stuck because there is nothing to do arithmetic on. **Fill this box in and the next one is easy.**

### What an interviewer will push on

*"Estimate the storage for a photo-sharing service."* Start by stating inputs aloud: daily users, photos posted per user, size per photo and retention, each rounded. Invite correction. Only then multiply.

> **New words**
> - **Order of magnitude:** a factor of ten. An estimate is "right to an order of magnitude" if it has roughly the right number of zeros.
> - **Retention:** how long data is kept before it is deleted.

### Check yourself

**1. You need the size of a user profile record with a name, email, city and a few settings. What do you say?**
About 1 KB.

**2. Why write assumptions on the board instead of holding them in your head?**
So the interviewer can correct them, and so you can change one and re-run the affected sums without starting over.

## 2
### Turning assumptions into numbers

You have the box from the last step:

```
ASSUME
  10M daily users
  20 reads / user / day
   2 writes / user / day
  1 KB per item
```

Now there are essentially **three calculations**, and they are the same three every time. Learn them as moves.

### Move 1: requests per second

One constant does all the work:

> **A day is about 100,000 seconds.**

So to get from *per day* to *per second*, **knock off five zeros.**

```
reads   10M users × 20       = 200 million a day
        200,000,000 / 100,000 = 2,000 a second

writes  10M users × 2        =  20 million a day
        20,000,000 / 100,000  =   200 a second
```

Worth having the shortcut as a table, because it becomes automatic:

| Per day | Per second |
|---:|---:|
| 100 thousand | 1 |
| 1 million | 10 |
| 10 million | 100 |
| **100 million** | **1,000** |
| 1 billion | 10,000 |
| 10 billion | 100,000 |

*"A million a day is about ten a second"* is perhaps the single most useful sentence in capacity estimation. It is also a useful corrective, because **numbers that sound enormous per day are often modest per second.**

### Move 2: peak

Systems are not provisioned for the average. People order dinner at 8 pm and not at 4 am.

```
              requests
                 ▲                    ╭╮
                 │                   ╭╯╰╮     peak: 6,000/s
                 │          ╭╮      ╭╯  ╰╮
  average 2,000 ─┼─────────╭╯╰╮────╭╯────╰──
                 │        ╭╯  ╰────╯
                 │  ╭─────╯
                 └──┴──────┴────────┴──────▶
                   4am   1pm      8pm
```

**Multiply the average by 3** as a default. Use 5 to 10 if the product has sharp moments: food at dinner, tickets at a sale, sport.

```
reads   2,000 × 3 = ~6,000 a second at peak
writes    200 × 3 =   ~600 a second at peak
```

### Move 3: storage

Writes per day, times size, times how long you keep it.

```
per day    20M writes × 1 KB         = 20 GB a day
per year   20 GB × ~350              = ~7 TB a year
on disk    7 TB × 3 copies           = ~20 TB a year
```

Three things to notice:

- **Only writes create data.** Reads do not appear in this sum
- **Say "before replication" or multiply by three.** Production data is nearly always stored three times. Forgetting it is a common slip, and mentioning it is a cheap point
- **Indexes add more**, often another 20 to 100%. Worth a word if storage is central

### Two more, when they are relevant

**Bandwidth**: requests per second times response size. It only becomes interesting with large payloads.

```
JSON API     6,000 /s × 1 KB   =   6 MB/s    nothing. skip it
photo feed   6,000 /s × 500 KB =   3 GB/s    ≈ 24 Gbit/s. this needs a CDN
```

Same request rate, and completely different systems. (Remember the factor of 8 between bytes and bits: network links are quoted in bits.)

**Memory for a cache**: the usual assumption is that **20% of the data serves 80% of the reads.** If a month of hot data is 600 GB, a fifth of it is about 120 GB, **which is one large cache node or a few small ones.**

**Concurrent anything**, such as open connections or requests in flight, comes from one more identity, called Little's law:

```
how many at once  =  arrival rate × how long each lasts

6,000 requests/s × 0.2 s each  =  1,200 in flight
1,000 calls start/min, 30 min each  =  30,000 live calls
```

### Numbers to compare against

A computed number means nothing until you hold it next to what a machine can do. Carry a few rough capacities:

| Component | Comfortable ballpark |
|---|---:|
| One application server, ordinary requests | ~1,000–5,000 req/s |
| **One Postgres primary, simple writes** | **~5,000–10,000 /s** |
| One Redis node | ~100,000 ops/s |
| One Kafka partition | ~10 MB/s |
| One server holding idle WebSockets | ~50,000 connections |
| One machine's disk | a few TB |
| One 10 Gbit network card | ~1 GB/s |

These vary a lot with hardware and query shape, **and it is fine to say "roughly" every time.**

### Check the answer for sense

Ten seconds that catch most errors. **Compare with something you know.**

- You got 50 million writes a second for a food app. *That would be every person in a large state ordering dinner each second.* A zero has wandered
- You got 2 GB of storage for a video platform. *That is one film.* Units slipped

If it looks wrong, say so and re-run it aloud. That is a good moment in an interview, and not a bad one.

### The drill

Two minutes each, out loud, with a timer. Cover the answers.

**A. 50M daily users each view 100 photos of 500 KB. Peak read bandwidth?**

```
views      50M × 100        = 5 billion a day
per second 5B / 100k        = 50,000 /s
peak       × 3              = 150,000 /s
bandwidth  150k × 500 KB    = 75 GB/s ≈ 600 Gbit/s
```

**B. 200k delivery riders send a 100-byte location every 5 seconds. Writes per second, and storage per day?**

```
writes     200k / 5         = 40,000 /s
per day    40k × 100k s     = 4 billion rows
storage    4B × 100 bytes   = 400 GB a day
```

**C. A shortener creates 1M links a day at 500 bytes. Storage for five years?**

```
per day    1M × 500 bytes   = 500 MB
per year   × ~350           ≈ 175 GB
5 years                     ≈ 900 GB   (< 1 TB)
```

If all three came out within a factor of two of these, you are ready for the whiteboard.

### Reading the diagram

A second box, **compute**, with one arrow into it from *assume.* The arrow is the discipline: **every number in this box should be traceable to a line in the first one.** If you cannot point to where a figure came from, it was a guess wearing a calculation's clothes.

### What an interviewer will push on

*"What QPS should this handle, and how much will it store?"* Daily actions divided by 100,000 for the average, times three or more for peak, and daily writes times size times retention times replication for storage. Narrate each line in a few words and keep the whole thing under two minutes.

> **New words**
> - **QPS:** queries per second. Used loosely for requests per second.
> - **Replication factor:** the number of copies of the data that are stored.
> - **Little's law:** the average number of items in a system equals the arrival rate times the average time each spends in it.

### Check yourself

**1. 500 million events a day. Roughly how many a second on average?**
About 5,000.

**2. A service writes 100 GB a day, keeps data for 30 days and stores three copies. How much disk?**
About 9 TB.

**3. 400 uploads start each second and each takes 5 seconds. How many are in progress at any moment?**
About 2,000, by Little's law.

## 3
### "…so?"

A candidate has just done everything from the previous two steps, and done it well:

> "So that's about 2,000 reads a second, 6,000 at peak, 200 writes a second and roughly 7 terabytes a year."

And then they turn to the whiteboard and draw **a sharded database, Kafka, a Redis cluster and twelve microservices.**

**Nothing in the numbers asked for that.** 200 writes a second is something a laptop could do. The estimate was computed and then not used, which makes it decoration.

The last move is the one that matters. **End every estimate with the word "so", and a decision.**

### The same numbers, finished

```
2,000 reads/s avg, 6,000 peak
  200 writes/s avg,  600 peak
  7 TB/year
```

> "**So** one primary database handles the writes with a lot of room. Reads at 6,000 want a cache in front and a couple of replicas. And 7 TB a year means I don't need to shard for a while, though I'll pick ids now that won't prevent it later."

Three sentences, and **half the architecture has been decided, with reasons.** If the interviewer asks *"why no sharding?"*, the answer is already on the board.

### Each number has a decision it belongs to

This is the map to internalise:

| You computed | Compare it with | And decide |
|---|---|---|
| **Write rate** | What one primary takes, ~5–10k/s | One database, or partition |
| **Read rate** | What the primary can serve | Cache? Replicas? |
| **Read:write ratio** | 1 | **Precompute on write, or compute on read** |
| **Total data** | One machine's disk | Shard or not. Archive or not |
| **Item size** | A comfortable row, ~KB | Database or **object storage** |
| **Bandwidth** | One network card, ~1 GB/s | **CDN or not** |
| **Concurrent connections** | ~50k per server | Size of the gateway fleet |
| **Hot data size** | One machine's RAM | Whether it all fits in a cache |

### The callout

> **A number that changes no decision was not worth computing.**

This works as a filter **before** you calculate. When you feel the urge to estimate something, ask: *what would I do differently if this came out ten times larger?* **If the answer is "nothing", skip it and say that you are skipping it.**

> "I won't compute bandwidth. These are 1 KB JSON responses, so even if I'm off by ten it isn't going to be the problem."

That sentence takes five seconds and replaces a minute of arithmetic.

### Three worked conclusions

Watch the same move on the three drills from the previous step. **The numbers are similar in difficulty and the conclusions are completely different.**

**A. The photo feed: 600 Gbit/s at peak.**

> "So the images cannot come from our servers at all. They go in object storage behind a CDN, aiming for a 95%+ hit rate, which leaves about 30 Gbit/s at the origin. The application only serves metadata. **Bandwidth is the design problem here**, and the database is not."

**B. Rider locations: 40,000 writes a second, 400 GB a day.**

> "So I don't want each update as a row in Postgres. The current position of each rider is 200k small values, about 20 MB, which lives in Redis with a geospatial index for matching. The history goes to a log and then cheap storage, and probably expires after 30 days. **The insight is that 'where is this rider now' and 'where has this rider been' are different stores.**"

**C. The URL shortener: under 1 TB in five years.**

> "So the entire data set fits on one machine and writes are about ten a second. I'd use Postgres and a cache for redirects. **I'm explicitly not sharding.** The interesting problems are code generation and redirect latency, so I'll spend the time there."

The third may be the most valuable kind. **The estimate's output was a list of things not to build.**

### Ratios decide shapes

One number deserves special attention, because it often determines the central choice in the design: **reads divided by writes.**

```
reads : writes      suggests

  1 : 100           write-optimised. logs, batching, LSM stores
                    (metrics, location tracking)

  1 : 1             nothing special. keep it simple

100 : 1             do work at write time so reads are cheap
                    (timelines, product pages, caches)
```

*"Reads outnumber writes a hundred to one, so I'll fan out on write"* is a complete and strong argument, and it came from one division.

### Look for the number that breaks

A more advanced version of the same skill. **After the averages, ask whether any single key is far above them.**

> "6,000 reads a second is fine on average. But if one restaurant goes viral and takes a third of them, that's 2,000 a second on one cache key, and I'll want to think about hot keys."

Averages size the fleet. **The worst key finds the incident.**

### The full drill

Now all three steps together, in under two minutes, spoken aloud. The prompt: **"Live match scores for a cricket app."** Try it before reading on.

```
ASSUME    20M people watching a big match
          each polls for the score every 10 s
          a ball is bowled every ~30 s. score is 1 KB

COMPUTE   reads   20M / 10 s   = 2 million /s
          writes  1 every 30 s = ~0.03 /s
          ratio   ~60 million : 1
          data    a few MB per match
```

> "So storage is irrelevant and the database is irrelevant: the entire state is one kilobyte that changes twice a minute. This is purely a read fan-out problem. I'd serve it from a CDN with a two-second TTL, or push it over SSE from a gateway fleet of about 400 servers at 50k connections each. I'll start with the CDN, because it's far simpler."

If you produced something like that, you have the skill. **The last paragraph is worth more than all the lines above it.**

### A practice habit

For two weeks, once a day, take any app on your phone and give yourself ninety seconds: assume, compute, *so.* UPI payments. Zomato search. Your bank statement. **Always say the "so" sentence out loud before you stop the timer.** After ten of them, the sums stop taking attention and you start seeing the decision first.

### The whole answer, in one minute

> "I state four assumptions: users, actions per user, size per item and retention. I get average requests per second by dividing daily volume by 100,000, triple it for peak and multiply writes by size and retention for storage. Then I compare each number with what one machine can do and finish with 'so': one database or many, cache or not, CDN or not, shard or not. If a number wouldn't change any of those, I don't compute it."

### Reading the diagram

The third box completes it: **assume → compute → so…** Note that the last box has no number in its name. **It is the only one of the three that the interviewer is really grading**, and the other two exist to make it credible.

### What an interviewer will push on

*"Okay, you've got 500 writes a second and 3 TB. What does that tell you?"* That a single primary with replicas is enough, that sharding would be premature and that my time is better spent on whatever is actually hard. Always be able to say what you would have done differently if the number were 100 times larger.

> **New words**
> - **Read-to-write ratio:** reads divided by writes, a strong indicator of whether to optimise for reading or writing.
> - **Hot key:** a single key that receives a disproportionate share of traffic.

### Check yourself

**1. You estimate 50 writes a second and 200 GB of total data. A colleague proposes sharding over 16 nodes. What do you say?**
That neither number calls for it. One database handles both with plenty of room, and sharding would add cost and complexity for no benefit now.

**2. A service has a read-to-write ratio of 500 to 1 and reads need expensive aggregation. Which direction does that point?**
Toward doing the aggregation at write time or caching the result, so the frequent operation is the cheap one.

**3. Before computing bandwidth, what question tells you whether to bother?**
"Would I do anything differently if it were ten times larger?" If not, skip it.
