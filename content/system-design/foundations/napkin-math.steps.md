## 1
### Why interviewers want to see you do arithmetic

Someone asks you to "design a place for people to eat". You start sketching. Ten minutes in, it matters enormously whether they meant a food truck or a stadium, and nothing you have drawn tells you.

"Design a photo-sharing app" is the same question. With 10,000 users, the correct design is **one server, one Postgres database and an afternoon**. With 500 million, it is a company. If you start drawing boxes before you know which, one of two things happens: you build something absurdly complicated for a small problem, or something that collapses on the large one.

Napkin math is the five minutes that prevents this. It is called that because it should fit on a napkin: round numbers, multiplication, no calculator.

### What to ask for

You only need a few inputs, and you get them by asking:

1. **How many people use it each day?** → gives you traffic.
2. **What does one person do in a day?** How many times do they read, and how many times do they write? → gives you requests of each kind.
3. **How big is one thing?** A photo, a message, a video. → gives you storage and bandwidth.
4. **How long do we keep it?** → turns daily storage into total storage.

If the interviewer says "you decide", that is permission, not a trap. Say a reasonable number out loud and label it: *"I'll assume 50 million daily users. Stop me if you had a different scale in mind."*

### The prompt we will use

We will carry one example through the whole lesson:

- **50 million** people use the app each day
- each one **views 30 photos** a day
- each one **uploads 0.2 photos** a day, which is a friendlier way of saying one photo every five days
- an average photo is **2 MB**

From these four lines alone, by the end of the lesson we will know how many servers-worth of traffic there is, what kind of storage it needs, whether it needs a CDN, and whether one database is enough.

### A habit that will save you: write big numbers as powers of ten

Almost all the arithmetic becomes easy if you are comfortable with this small table:

| Written | Means | As a power | Storage name (bytes) |
|---|---|---|---|
| 1 K | thousand | 10³ | KB |
| 1 M | million | 10⁶ | MB |
| 1 B | billion | 10⁹ | GB |
| 1 T | trillion | 10¹² | TB |
| 1 quadrillion | | 10¹⁵ | PB |

To multiply, **add the little numbers**. To divide, subtract them. So a million photos of a megabyte each is 10⁶ × 10⁶ = 10¹² bytes, which is a terabyte. That is the entire technique.

### "Do the exact numbers matter?"

No. You are trying to get the **order of magnitude** right: is it 100, 10,000 or a million? Being off by a factor of 2 almost never changes the design. Being off by a factor of 1,000 always does.

> **New words**
> - **DAU:** daily active users. The number of different people who use the product in a day.
> - **Read / write:** a request that fetches existing data / a request that creates or changes data.
> - **Order of magnitude:** roughly how many zeros a number has.
> - **KB, MB, GB, TB, PB:** kilobyte, megabyte, gigabyte, terabyte, petabyte. Each is about 1,000 times the one before.

### Check yourself

**1. You store 1 billion messages of 1 KB each. How much is that?**
10⁹ × 10³ = 10¹² bytes, so about 1 TB.

**2. An interviewer says "design a note-taking app" and nothing else. What is your first move?**
Ask how many people will use it and what they do with it, or state an assumption and check it. The scale decides the design.

## 2
### The conversion you will do in every interview

Product numbers come **per day** ("50 million people a day"). Systems are sized **per second** ("can this database take 300 writes a second?"). So the first job is always to convert.

There are 86,400 seconds in a day. Dividing by 86,400 in your head is unpleasant. So do not. **Round it to 100,000.** Now dividing is just removing five zeros.

This makes your answer about 15% too low, which does not matter at all, and we are about to multiply by 2 or 3 for peaks anyway.

### Reads, step by step

1. How many photo views per day? 50 million people × 30 views = **1,500 million**, or 1.5 billion.
2. How many per second? 1,500,000,000 ÷ 100,000. Cross off five zeros from each: **15,000.**

So about **15,000 reads a second.**

### Writes, step by step

1. How many uploads per day? 50 million × 0.2 = **10 million.**
2. Per second? 10,000,000 ÷ 100,000 = **100.**

So about **100 writes a second.**

Say both of them out loud in an interview. You have just learned something important that was invisible in the prompt: **this system reads 150 times more than it writes.** Hold on to that.

### Then: nobody uses an app evenly

15,000 a second is the average over 24 hours. But people are asleep at 4 am and on the app at 9 pm. If you build for the average, you fall over every evening.

The usual rule of thumb: **peak is 2 to 3 times the average.** So:

| | Average | Plan for at peak |
|---|---|---|
| Reads | 15,000/s | **about 40,000/s** |
| Writes | 100/s | **about 300/s** |

Some products are far spikier. A ticketing site on the morning a tour goes on sale, or a sports app during a final, might see 50 times its average in one minute. If the product has events like that, say so and size for them separately.

### The same thing as a function

If it helps to see the whole calculation in one place:

```python
def per_second(users, per_user_per_day, peak=3):
    per_day = users * per_user_per_day
    average = per_day / 100_000
    return average, average * peak

per_second(50_000_000, 30)   # (15000, 45000)
per_second(50_000_000, 0.2)  # (100, 300)
```

### A shortcut worth memorising

**1 million events a day is about 12 a second.** Call it 10. So if someone says "we get 200 million messages a day", you can answer "so about 2,000 a second" before they have finished the sentence.

### Sanity-check by imagining it

After you get a number, spend three seconds asking if it is plausible. 100 uploads a second, across the whole world, for a photo app with 50 million users? Yes, that sounds right. If you had got 100,000 uploads a second, that would mean every user uploads 170 photos a day, and you would know you dropped a decimal point.

### Reading the diagram

The 50 million users split into two streams, reads and writes, and they are already very different sizes. The **QPS** figure at the top shows the peak read load, 40k. That is the number the read path has to survive.

### What an interviewer will push on

*"Why multiply by 3? Why not 10?"* Because 2 to 3 is typical for a product used through the day across several time zones. Then show you know when it breaks: "If all our users were in one country I'd go higher, and if we had scheduled events like a live final I'd size for that separately."

> **New words**
> - **QPS:** queries per second. Used interchangeably with requests per second.
> - **Peak:** the busiest period you need to handle.
> - **Average load:** total requests divided by total time, which smooths over the peaks.

### Check yourself

**1. A messaging app has 10 million daily users who each send 40 messages a day. Writes per second, average and peak?**
400 million a day ÷ 100,000 = 4,000 a second on average. At 3× peak, about 12,000 a second.

**2. Why round 86,400 to 100,000?**
It turns a hard division into deleting five zeros, and the 15% error is far smaller than the uncertainty in everything else.

## 3
### One division that tells you what kind of system this is

We have 15,000 reads a second and 100 writes a second. Divide one by the other: **150 reads for every write.**

This ratio is one of the most useful numbers in system design, because it tells you where to spend your effort before you have drawn anything.

### Why it makes sense for this app

Think about what happens to one photo. It is uploaded **once**. Then it appears in the feeds of 300 followers, some of whom scroll past it twice. It is written once and read hundreds of times. Most consumer products look like this: articles, videos, product pages, profiles.

### What a read-heavy ratio tells you to do

If the same data is read over and over, then **doing extra work once, at write time, to make reads cheap is a fantastic trade.** Almost every tool for read-heavy systems is a version of this:

- **A cache** keeps the answer to a read so it is not recomputed.
- **A CDN** keeps copies of the photos near users.
- **Read replicas** are extra copies of the database that share the read traffic.
- **Precomputing** builds someone's feed when a photo is posted, not when they open the app.
- **Resizing at upload time** makes the thumbnail once, instead of on each of 150 views.

Look at that last one. Spending half a second of CPU once, on upload, to save work on every one of hundreds of views is obviously right **because of the ratio**. If each photo were viewed once, it would be a waste.

Meanwhile the write path can stay boring. 300 writes a second at peak is well within what a single Postgres database does comfortably. You do not need to shard anything.

### What the opposite looks like

Now take a system that collects temperature readings from a million sensors, every ten seconds, and is looked at by a few engineers a day. That is **100,000 writes a second and almost no reads.** Everything flips:

- A cache is nearly useless, because hardly anybody reads.
- You want storage that is very cheap to append to.
- You batch writes, you partition them across machines, and you put a queue in front.
- You are happy to make reads slower if it makes writes cheaper.

### The range, on one page

| System | Reads : writes, roughly | Where the hard problem is |
|---|---|---|
| Video site, news site | 1,000 : 1 or more | Serving bytes: CDN, caching |
| Photo sharing, social feed | 100 : 1 | Read path: caches, precomputed feeds |
| Online shop catalogue | 100 : 1 | Read path, plus a small and very careful checkout path |
| Chat | close to 1 : 1 | Delivering each write quickly to the right people |
| Metrics, logs, sensors | 1 : 100 or beyond | Write path: batching, partitioning, cheap storage |

### "What if different parts have different ratios?"

They usually do, and noticing it is a strong signal. In our photo app, **likes** might be written thousands of times a second on a popular photo. **Profile settings** are written a few times a year. So one product can contain a write-heavy part and a read-heavy part, and it is fine, often right, to store them differently.

### Reading the diagram

Two boxes, labelled 150× and 1×. It is deliberately simple. The imbalance **is** the point, and it is the reason behind most of the components that appear in the last step.

### What an interviewer will push on

*"You proposed a cache. Why?"* The weak answer is "for performance". The strong answer cites the number you calculated: "Because we read 150 times per write, so the same photo metadata is fetched repeatedly. A cache turns most of 40,000 reads a second into memory lookups and leaves the database with a load it can handle."

> **New words**
> - **Read-heavy / write-heavy:** dominated by fetching data / dominated by creating or changing data.
> - **Read path / write path:** everything that happens to serve a read / to process a write.
> - **Precompute:** do the work ahead of time and store the result.
> - **Partition (or shard):** split data across several machines so each holds and handles part of it.
> - **Append:** add new data to the end without changing what is there.

### Check yourself

**1. A service stores GPS positions from delivery bikes every 3 seconds and shows them on a map to the customer waiting for that order. Is a cache the first thing you reach for?**
No. It is write-heavy, and each position is stale within seconds. Start with the write path and with pushing the latest position to the one customer who cares.

**2. Why is generating thumbnails at upload time a good idea in a read-heavy photo app?**
The work is done once and reused on every view. At 150 views per upload, that is a large saving.

## 4
### How much will we have to keep?

We know 10 million photos are uploaded each day and each is 2 MB. Multiply.

1. 10 million × 2 MB = **20 million MB.**
2. A million MB is a terabyte. So that is **20 TB a day.**
3. A year is 365 days. Round to 350 for easy sums: 20 TB × 350 = **7,000 TB, which is 7 petabytes a year.**

To feel how big that is: a good laptop has 1 TB of disk. **We are filling twenty laptops a day.**

### Then add the things people forget

The 7 PB is the originals only. A real system also has:

- **Copies for safety.** Disks die. Storing everything three times is a common baseline: **21 PB.**
- **Resized versions.** Thumbnails and screen-sized copies might add 20%.
- **The metadata**, meaning who uploaded it, when, the caption. Say 1 KB per photo: 10 million × 1 KB = 10 GB a day, about **3.5 TB a year.**

Compare the last one with the photos: **terabytes against petabytes.** That difference tells you something important about the design. The photos go in **object storage** such as S3, which is built to hold huge files cheaply. The metadata goes in an ordinary **database**, and it is small enough that this is completely comfortable. Putting the photos themselves in Postgres would be a serious mistake, and the napkin just told you so.

### How much will we have to send?

Storage is about what we keep. **Bandwidth** is about what leaves the building.

1. 15,000 views a second.
2. When you view a photo in a feed, you do not download the 2 MB original. Your phone screen needs maybe **200 KB.**
3. 15,000 × 200 KB = 3,000,000 KB a second = **3 GB a second.**

Network capacity is usually quoted in bits, and there are 8 bits in a byte: 3 GB/s × 8 = **about 24 Gbit/s**, on average, all day.

A typical server has a 10 or 25 Gbit/s network card. So serving this ourselves would saturate several machines doing nothing but pushing image bytes, at average load, before peak. And cloud providers charge for data leaving: at a few cents per GB, 3 GB a second is **millions of dollars a month.** This is why the design needs a CDN. It is not a nice-to-have, and you can now prove it.

### Look at what the resize did

Suppose we had carelessly served the 2 MB originals. 15,000 × 2 MB = **30 GB a second**, ten times more. One decision, "serve an image that fits the screen", changed the bandwidth bill by an order of magnitude. Napkin math is very good at exposing these.

### The unit traps

These are where estimates actually go wrong, so it is worth being slow here.

- **MB versus Mb.** Capital B is bytes. Small b is bits. They differ by 8×.
- **Per day versus per second.** They differ by about 100,000×. Always write which one.
- **Average versus peak.** 3 GB/s is the average. At peak it is more like 8 or 9.
- **One copy versus all copies.** 7 PB or 21 PB, depending on whether you counted replication. Say which.

### Reading the diagram

Follow it left to right. Uploads add 20 TB a day to object storage. Object storage holds 7 PB a year, times three. The CDN fetches photos from storage and does the 3 GB/s of serving to viewers. **Storage** and **bandwidth** at the top are now filled in.

### What an interviewer will push on

*"Storage grows for ever. What do you do in year five?"* Good answers come from noticing that access is lopsided in time: most views are of photos from the last few weeks. So move old originals to a cheaper, slower storage tier, keep the small resized versions fast, and possibly generate rare sizes on demand instead of storing them.

> **New words**
> - **Object storage:** a service for storing large files by name, cheaply and at almost any scale. Amazon S3 is the best-known.
> - **Metadata:** data describing something, such as a photo's owner and upload time, as opposed to the thing itself.
> - **Egress:** data sent out of your systems to the internet. Cloud providers usually charge for it.
> - **Replication:** keeping more than one copy of the same data.
> - **Storage tier:** a class of storage with its own trade-off between price and speed of access.

### Check yourself

**1. A podcast app gets 50,000 new episodes a day at 50 MB each. Storage per year, one copy?**
50,000 × 50 MB = 2.5 TB a day. × 350 is about 900 TB, so a bit under 1 PB a year.

**2. A colleague says the service needs "100 MB of bandwidth". Why should you ask a follow-up question?**
MB or Mb, and per second? 100 Mbit/s is about 12 MB/s. The two readings differ by a factor of eight.

## 5
### Why memorise anything?

To estimate, you need something to compare your numbers against. "We need 300 writes a second" means nothing until you know that a database can do about 10,000. The good news is that **about ten numbers cover almost every interview.**

### How long things take

| Operation | Roughly | If a memory read took 1 second, this would take |
|---|---|---|
| Read from memory | 100 ns | 1 second |
| Read from an SSD | 100 µs | 17 minutes |
| Round trip inside a data centre | 0.5 ms | 1.4 hours |
| Read from a spinning hard disk | 10 ms | 1 day |
| Round trip across a continent or ocean | 100 ms | **12 days** |

The last column is the one to absorb. These are not "fast, medium, slow". They are different worlds, each roughly a hundred or a thousand times the last.

### How much things can do

| Component | Roughly, per second |
|---|---|
| One decent web server, simple requests | 10,000 to 100,000 requests |
| One Postgres primary, simple writes | about 10,000 writes |
| Redis, one core | about 100,000 operations |
| One 10 Gbit/s network card | about 1 GB of data |

These vary a lot with hardware and with what "simple" means. They are for deciding whether you need **one of something or a thousand**, and they are very good at that.

### How big things are

| Thing | Roughly |
|---|---|
| A chat message or tweet, with metadata | 1 KB |
| A web-sized photo | 200 KB |
| A phone camera photo | 2 to 5 MB |
| One minute of HD video | 50 to 100 MB |

### See them do work

The numbers are only useful in use, so here are three arguments that each take ten seconds once you know them.

**"Should this page make 40 database calls one after another?"**
40 × 0.5 ms round trip = 20 ms of network alone, before the database does anything. Probably batch them.

**"Should our service in Mumbai read from a database in Virginia on every request?"**
A round trip that far is over 200 ms. If a page needs five queries in sequence, that is **more than a second**. No. Put a replica or a cache in the region.

**"Do we need to shard our database for 300 writes a second?"**
One primary does about 10,000. We are at 3% of that. **No**, and saying no confidently is worth a lot in an interview.

### "What if I don't remember one of them?"

Reason from a neighbour, out loud. *"I don't remember SSD read times exactly, but it's much slower than memory and much faster than a spinning disk, so call it 100 microseconds."* Interviewers are generally delighted by this. What goes badly is stating an invented number with confidence.

### Reading the diagram

Two groups: how long things take, and how much things can handle. In an interview you will use the first group to argue about **latency** and the second to argue about **how many machines**.

### What an interviewer will push on

*"You said one Postgres can do 10,000 writes a second. Would you run it at that?"* No. Capacity numbers are ceilings, and latency climbs steeply as you approach them. You would plan for perhaps half to two thirds, and you would also check other limits, such as how fast the data set grows.

> **New words**
> - **ns, µs, ms:** nanosecond, microsecond, millisecond. A billionth, a millionth and a thousandth of a second.
> - **SSD:** solid-state drive. Storage with no moving parts.
> - **Primary:** the database server that accepts writes. Its copies are called replicas.
> - **Core:** one processing unit inside a CPU.

### Check yourself

**1. Which is faster: reading a value from Redis on another machine in the same data centre, or reading it from your own SSD?**
They are in the same ballpark, with the SSD usually ahead: about 100 µs against about 500 µs of network round trip. Reading it from your own memory would beat both by thousands of times.

**2. You expect 2 million simple requests a second. One web server or many?**
Many. At 10,000 to 100,000 each, you need somewhere between 20 and 200, plus headroom.

## 6
### The payoff

We started with four lines: 50 million users, 30 views, 0.2 uploads, 2 MB. Now watch the design **fall out of the numbers.** Every box below is there because of something we calculated, and that is the standard to hold yourself to.

### One number at a time

**"40,000 reads a second at peak."**
One database handling all of that would be working very hard. But the reads are repetitive, at 150 per write. So: **a cache in front of the database.** If it absorbs 95%, the database sees 2,000 a second, which is comfortable.

**"300 writes a second at peak."**
One primary does about 10,000. So: **a single database primary, no sharding.** This is a decision too, and it removes weeks of complexity. Add a standby in case it fails.

**"7 PB of photos a year, 3.5 TB of metadata."**
So: **photos in object storage, metadata in the database**, and the database row holds the photo's address in storage.

**"3 GB a second going out."**
So: **a CDN**, serving resized images. Our servers should almost never touch image bytes on the way out.

**"Views want 200 KB, originals are 2 MB."**
So: **a background worker that makes the smaller versions** when a photo is uploaded. Nobody needs to wait for it during the upload request.

### The design that results

1. A user opens the app. The **API servers** return the list of photos, reading metadata from the **cache**, and from the **database** on a miss.
2. The list contains image URLs. The phone fetches those from the **CDN**.
3. On a CDN miss, the CDN fetches from **object storage** and keeps a copy.
4. A user uploads. The file goes to **object storage**, a row goes into the **database**, and a job goes on a queue for a **worker** to make thumbnails.

That is a credible architecture for a photo-sharing app, and you derived it.

### How to say it out loud

The content matters and so does the phrasing. Use the pattern **number, consequence, choice**:

> "We have about 40,000 reads a second at peak and only 300 writes, so it's heavily read-dominated. That makes me want a cache in front of the database. Writes are far below what one Postgres primary can take, so I don't want to shard yet. I'd revisit that if writes grew 20 or 30 times."

Notice the last sentence. **Saying what would change your mind** is one of the clearest signals of seniority there is.

### How long to spend on this

In a 45-minute interview, **about five minutes.** A common failure is the opposite of skipping it: twenty minutes computing storage to three significant figures and no time left to design. Get reads per second, writes per second, storage and bandwidth. Draw a conclusion from each. Move on.

### The checklist

1. Users per day, and what each does
2. Reads and writes per second, average and peak
3. The ratio
4. Storage per year
5. Bandwidth out
6. One sentence of design consequence for each

### Reading the diagram

This is the whole design. Point at each box and try to say which number put it there. The CDN is there because of 3 GB/s. The cache is there because of 40k reads and the 150:1 ratio. The object store is there because of 7 PB. If there is a box you cannot justify with a number or a requirement, it probably should not be on the board.

### What an interviewer will push on

*"Now it's ten times bigger. What breaks first?"* Re-run the numbers, do not improvise. Reads become 400k a second, which more cache nodes handle. Writes become 3,000 a second, still fine on one primary. Metadata grows to 35 TB a year, and **that** is where a single database starts to hurt, so the answer is "I'd start planning to shard the metadata". Arithmetic just told you what breaks first.

> **New words**
> - **API server:** a server that answers requests from the app with data.
> - **Cache miss:** the cache did not have the answer, so it had to be fetched from the source.
> - **Standby:** a second copy of a database kept ready to take over if the primary fails.
> - **Background worker:** a process that does jobs from a queue, outside of any user's request.

### Check yourself

**1. A URL shortener gets 10 million new links a day and 1 billion clicks a day. Give reads/s, writes/s and one design consequence.**
About 100 writes a second and 10,000 reads a second on average, so 100:1. It is read-heavy with tiny, very cacheable values, so put a cache in front of a single primary.

**2. Someone proposes sharding the database on day one for a product with 20 writes a second. What do you say?**
That one primary handles about 10,000 writes a second, so we are at 0.2% of it. Sharding would add a great deal of complexity to solve a problem we do not have. State the signal that would make you revisit it.
