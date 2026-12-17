## 1
### How hard can counting be?

Under every video there is a small number:

> **1,284,551 views**

Someone watches, the number goes up by one. The first implementation is one line, and it is correct:

```sql
UPDATE videos SET views = views + 1 WHERE id = 8812;
```

For a company with a thousand videos and modest traffic, **stop here. This is the right answer.** This lesson is about what happens when a trailer for the year's biggest film drops at 6 pm and is watched **100,000 times a second.**

### What that line actually does

To add one safely, the database has to make sure that no other transaction changes the number at the same moment. **It locks the row.**

```
transaction 1:  lock row 8812 → read 500 → write 501 → commit → unlock
transaction 2:       waiting...            lock → read 501 → write 502 → unlock
transaction 3:       waiting.....................        lock → ...
```

So updates to one row happen **strictly one at a time.** Each takes perhaps a millisecond, including the commit. Which gives a hard ceiling:

```
1 row  ×  1 ms per update  =  about 1,000 updates per second
```

**The trailer needs 100,000.** We are short by a factor of a hundred.

### Watch it fail

At 6:00:00 the trailer goes live.

- **6:00:01** 100,000 updates arrive for row 8812. 1,000 complete. **99,000 are waiting for the lock**
- **6:00:02** Another 100,000 arrive. The database's connections are all occupied by transactions waiting for this one row
- **6:00:03** A user tries to load a completely different video. **There is no free connection to serve them**
- **6:00:05** The site is down

**One popular video has taken down every video**, through a line of SQL that is correct.

Notice also what does not help. **A bigger database server** barely changes it, because the limit is that the updates are serial. **Sharding the videos table** does not help either: the trailer is one row, and it lives on one shard. This is a **hot key**, and the load is as skewed as load can be. Most videos get almost no views at all, and one gets a hundred thousand a second.

### The first fix worth knowing

There is a simple trick that goes a long way. **Split the one counter into many.**

```sql
-- 100 rows for this video. pick one at random
UPDATE view_shards SET n = n + 1
WHERE  video_id = 8812 AND shard = floor(random() * 100);

-- reading the count adds them up
SELECT sum(n) FROM view_shards WHERE video_id = 8812;
```

A hundred rows can be locked independently, so the ceiling rises from 1,000 to roughly **100,000.** This is a **sharded counter**, and for many products it is the whole solution.

It has costs: reads must sum a hundred rows, every view is still a database transaction and there is no record of *who* viewed or *when.* Those last two are what push a very large system to the design in the rest of the lesson.

### What makes counting a design problem

Beyond throughput, "a number that goes up" hides several different requirements:

| Question | Step |
|---|---|
| Can we avoid a database write per view? | 2 |
| **If a message is retried, is the view counted twice?** | 3 |
| **A like can be undone.** Is it the same problem? | 4 |
| Millions of people read the number. What does that cost? | 5 |
| **Bots** can refresh a video all day. Do they count? | 6 |
| A bug overcounted for six hours. **Can we fix the number?** | 7 |

A useful first move in an interview is to ask which number is being designed, because **a view count, a like count and a bank balance are three very different problems** that all look like "increment".

### Reading the diagram

Three boxes: **viewers**, a **collector** and a **counter store.** Put 100,000 a second on the left-hand arrow and 1,000 a second as the capacity of one row in the box on the right. **Everything that will be added goes between those two numbers.**

### What an interviewer will push on

*"Design the view counter for YouTube."* Show the naive update and its limit: a row lock serialises increments at about a thousand a second, and a viral video needs far more. Mention sharded counters as the simple fix, then move to logging events and aggregating, with raw events kept for correction.

> **New words**
> - **Row lock:** a database lock that lets only one transaction at a time modify a given row.
> - **Sharded counter:** a counter split over several rows, incremented independently and summed when read.

### Check yourself

**1. A row update takes 2 ms including commit. Roughly how many increments a second can one row accept?**
About 500, since updates to the same row are serial.

**2. A counter is split into 50 rows. What has to happen to display the count?**
The 50 rows must be summed.

## 2
### Count in batches

Look at what we were asking the database to do. In one second, the trailer generated these instructions:

```
add 1
add 1
add 1
...            100,000 times
add 1
```

A person asked to keep that tally would not open the ledger a hundred thousand times. They would count for a second and write once:

```
add 100,000
```

**That is the whole idea of this step.**

### Separate recording from counting

It takes two stages.

**1. When a view happens, only record that it happened.** Append a small event to a log, such as Kafka. Appending is what logs are extremely good at, millions of records a second, and there is no row to lock.

```python
def on_view(video_id, user_id):
    log.append(
        topic="views",
        key=video_id,
        value={"video": video_id, "user": user_id, "ts": now()},
    )
    return 204          # done. the viewer is not waiting for any counting
```

**2. Separately, a consumer reads the log and does the arithmetic.** It collects events for a second, adds them up per video and writes the totals.

```python
while True:
    events = log.poll(window_seconds=1.0)

    totals = Counter(e["video"] for e in events)
    # {8812: 100_214,  4471: 37,  9930: 2}

    for video, n in totals.items():
        db.execute(
            "UPDATE videos SET views = views + %s WHERE id = %s",
            n, video)

    log.commit()
```

### Count the writes

```
                        database writes per second, for the trailer

one update per view                 100,000
batched, 1-second windows                 1
```

**A hundred-thousandfold reduction**, and the row that was on fire is now updated once a second, which it could do in its sleep.

Notice how the saving behaves. **The hotter the video, the more views collapse into one write.** A video with 2 views this second costs one write for 2. The trailer costs one write for 100,000. The fix is strongest exactly where the problem was worst.

### The pipeline

```
viewers ──▶ collector ──▶  event log  ──▶ aggregators ──▶ counter store
            validate       partitioned    add up for      one write per
            append         by video id    1 second        video per second
            reply 204
```

Each box has one job:

- The **collector** is stateless: accept, check that the request is sane and append. Add more for more traffic
- The **log** is durable. Once an event is in it, **the view will be counted**, even if everything to the right is down
- **Aggregators** read partitions. Because events are keyed by video id, **all views of a video reach the same aggregator**, so one aggregator owns each total
- The **counter store** receives a modest, steady stream of sums

### The trailer's partition

There is one snag in that design, and it is good to spot it yourself. **If events are keyed by video id, all 100,000 views a second go to one partition**, and one partition has a throughput limit too. The hot row has become a hot partition.

Two standard answers. **Pre-aggregate in the collectors**: each of 50 collectors keeps its own tally for a second and appends *"video 8812: +2,004"*, so 100,000 events become 50. Or **salt the key** for known hot videos, spreading them over several partitions, and have a final step add the parts. Addition does not care how the events were divided.

(If raw events are needed for later auditing, as step 7 will argue they are, the second is preferable, or the raw events go to a separate, unkeyed topic.)

### What we gave up

Be explicit about the trade, because there is one:

- **The count is delayed**, by a second or a few. You watch the video, refresh and the number has not moved yet
- **The count is eventually right** and not transactionally right. Two readers a moment apart may see different numbers

For a view count, **both are completely acceptable.** Nobody has ever been harmed by a view count that was two seconds old. For a bank balance, both would be unacceptable, **and that contrast is worth saying aloud**, since it shows that the trade was chosen.

### The window is a dial

One second was not sacred:

| Window | Writes for the trailer | Number lags by |
|---:|---:|---:|
| 100 ms | 10 per second | 0.1 s |
| **1 s** | **1 per second** | **1 s** |
| 1 min | 1 per minute | **A minute. Users notice** |

A longer window saves almost nothing more, since we are already at one write a second, and costs visible freshness. A second or a few is the natural choice.

### Reading the diagram

New boxes: **event log** and **aggregators**, with the change marked **+ log and windowed aggregation.** Follow one view from the left and notice **where the viewer's request ends**: at the collector, before any counting has happened. Then stop the aggregators for five minutes and say what viewers see, and what is lost.

### What an interviewer will push on

*"A video gets 100k views a second. How do you count them?"* Don't update per view. Append view events to a partitioned log and have consumers aggregate per video over a second or so, writing one increment per window. State the trade, counts lag slightly, and handle the hot partition with pre-aggregation or key salting.

> **New words**
> - **Windowed aggregation:** combining the events that arrive within a time window into a single result.
> - **Write batching:** replacing many small writes with one larger one.

### Check yourself

**1. A video receives 40,000 views in one second and the aggregation window is one second. How many updates to its counter row result?**
One, adding 40,000.

**2. The aggregators are down for ten minutes and then restart. Are the views during that time lost?**
No. The events are in the log and are processed when the aggregators return.

## 3
### The crash between two lines

Look at the aggregator from the previous step, and put a crash in it.

```python
for video, n in totals.items():
    db.execute("UPDATE videos SET views = views + %s ...", n, video)

# ◀── the process is killed here

log.commit()      # "I have processed up to offset 58,000"
```

The database has been updated: **the trailer got its +100,214.** But the offset was never committed. So when the aggregator restarts, it asks the log where it got to, is told "57,000", **reads the same events again and adds 100,214 a second time.**

The video now shows 100,214 views that never happened.

### Try swapping the lines

Commit the offset first, then write:

```python
log.commit()
# ◀── killed here
db.execute("UPDATE videos SET views = views + %s ...")
```

On restart, the log says those events are done. **They are never counted. 100,214 views are lost.**

| Order | A crash in between causes |
|---|---|
| Write, then commit offset | **Double counting** |
| Commit offset, then write | **Lost counts** |

There is no ordering of two separate operations that is safe. **You have seen this problem**: it is the dual write, the same one as cache invalidation and as publishing an event after a database write.

### Why this one is especially nasty

With many operations, a retry is harmless. Setting a user's city to *Pune* twice leaves it as *Pune.* That is **idempotent.**

**`views = views + n` is not idempotent.** Each execution changes the result. Increments are the classic operation that cannot be safely repeated, **and in a distributed system, everything is eventually repeated.** Aggregators crash, deploys restart them and consumer groups rebalance.

### Make the write remember what it has applied

The fix is to store, **in the same row and the same transaction as the count, how far into the log that count reflects.**

```sql
CREATE TABLE video_counts (
  video_id     bigint  PRIMARY KEY,
  views        bigint  NOT NULL,
  last_offset  bigint  NOT NULL      -- events up to here are included
);
```

```sql
UPDATE video_counts
SET    views       = views + :n,
       last_offset = :batch_end
WHERE  video_id    = :video
AND    last_offset < :batch_end;
```

Read the last line. **The increment happens only if this batch has not already been applied.** And the count and the offset change together, in one atomic statement, because they are in one row.

### Replay the crash

```
                                 views      last_offset

before                          500,000       57,000

apply batch ending 58,000       600,214       58,000     ✓ 1 row updated
   ── crash, before log.commit() ──

restart. re-read the same events
apply batch ending 58,000       600,214       58,000     ✓ 0 rows: already done
log.commit()                                             ✓
```

The second attempt **matched no rows and changed nothing.** However many times the batch is retried, the trailer gains its 100,214 views exactly once.

### The batch must be the same batch

One detail that this depends on. On restart, the aggregator must form **the same batch**, with the same end offset. If the first attempt covered 57,000 to 58,000 and the retry covers 57,000 to 58,500, then the check `58,000 < 58,500` passes, **and the first thousand events are counted again.**

So batch boundaries must be deterministic: **cut at fixed offsets**, or start each new batch strictly after `last_offset` as read from the database.

```python
start = db.last_offset(video, partition)
events = log.read(partition, from_offset=start + 1, to_offset=boundary)
```

And with several partitions feeding one video, `last_offset` is kept **per partition**, since offsets from different partitions are unrelated.

### The general pattern

This is worth extracting, because it appears everywhere that a stream feeds a database:

> **Delivery is at-least-once. Make the effect exactly-once by storing the position you have applied in the same transaction as the effect.**

You will see it in ledgers fed by events, in search indexers and in materialised views.

### And the other source of duplicates

For completeness: a duplicate can also enter **before** the log, when a phone on a bad network retries the view request itself. That is handled by an id generated on the client for each viewing session, and de-duplicated. For view counts, many systems accept a small amount of this. **Know that there are two places, and that they need different fixes.**

### Reading the diagram

No new boxes: the fix is a column. Put a crash on the arrow between **aggregators** and **counter store**, immediately after it fires once. Narrate the restart **and say what the counter store replies the second time.**

### What an interviewer will push on

*"Your aggregator crashes after writing the count and before committing its offset. What happens?"* It reprocesses the batch and, naively, double counts, since increments aren't idempotent. Store the last applied offset in the same row and update count and offset atomically, conditional on the offset being newer. Batches need deterministic boundaries.

> **New words**
> - **Idempotent:** an operation that has the same effect whether it is performed once or several times.
> - **Applied offset:** the position in the input log up to which events are already reflected in the stored result.

### Check yourself

**1. A row has views=900 and last_offset=40. A batch of +50 ending at offset 40 arrives. What is the row afterwards?**
Unchanged: 900 and 40. The batch was already applied.

**2. Why must the count and the applied offset be updated in the same transaction?**
If they were written separately, a crash between the two writes would leave them disagreeing, and a retry would either double count or skip events.

## 4
### A like is not a view

The product team asks for a like count, next to the views. **It looks like the same feature.** It is a number that goes up. Reuse the pipeline.

Then think about what people do with a heart button.

```
10:42:01   Asha taps ♥
10:42:03   Asha taps ♥ again      (unlike. it was an accident)
10:42:04   Asha taps ♥ again      (like. she did mean it)
10:42:04   the network stutters, and her phone retries the request
```

How many likes should the video have gained? **One.**

What would the view pipeline say? Four events arrived, **so it adds four.** Or it adds +1, −1, +1, +1 and says two. Both are wrong.

### See the difference

The two features have different truths underneath.

- **A view is an event.** It happened, at a time. Asha watching twice is two views. **The count is how many events there were**
- **A like is a state.** At any moment, **Asha either likes this video or does not.** There is no such thing as liking it twice. **The count is how many people are currently in the liked state**

That distinction decides the design. **For a view, the events are the source of truth. For a like, a row per person is.**

### Store the state

```sql
CREATE TABLE likes (
  user_id   bigint      NOT NULL,
  video_id  bigint      NOT NULL,
  liked_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, video_id)
);
```

The primary key enforces the rule in the database itself: **one row per person per video, at most.**

- **Liking** is: insert the row, *if it is not already there*
- **Unliking** is: delete the row, *if it is there*

And each tells you **whether anything actually changed.**

```python
def like(user, video) -> None:
    changed = db.execute("""
        INSERT INTO likes (user_id, video_id) VALUES (%s, %s)
        ON CONFLICT DO NOTHING""", user, video).rowcount
    if changed:
        outbox.emit(video=video, delta=+1)

def unlike(user, video) -> None:
    changed = db.execute("""
        DELETE FROM likes WHERE user_id = %s AND video_id = %s""",
        user, video).rowcount
    if changed:
        outbox.emit(video=video, delta=-1)
```

The `if changed` is the heart of it. **A counter event is emitted only for a real transition**, from not-liked to liked or back.

### Replay Asha

| Action | Row before | Statement does | Row after | Emits | Count |
|---|:---:|---|:---:|:---:|---:|
| tap ♥ | absent | inserts | present | **+1** | 1 |
| tap ♥ again, unlike | present | deletes | absent | **−1** | 0 |
| tap ♥ again, like | absent | inserts | present | **+1** | 1 |
| **retry of the like** | present | **nothing** | present | **nothing** | **1** |

One. **The retry was absorbed by the primary key**, with no special retry handling at all. A double tap, two devices and a replayed request all behave correctly for the same reason.

### Ask for the state, and not for a toggle

A small API decision that matters. It is tempting to have one endpoint, `POST /toggle-like`. **A retried toggle undoes itself.** Asha taps once, the response is lost, her phone retries **and she has unliked the video.**

So the API names the desired state:

```
PUT    /videos/8812/like      "I like this"         safe to repeat
DELETE /videos/8812/like      "I don't like this"   safe to repeat
```

`PUT` and `DELETE` are idempotent by definition, which is exactly what is wanted.

### The count is derived

The number displayed is, by definition, `SELECT count(*) FROM likes WHERE video_id = 8812`. That is too slow to run for a video with two million likes, so the count is **maintained**, by feeding the +1 and −1 events through the same batching pipeline as views, with the same applied-offset protection.

And because the rows exist, **the count can always be checked and repaired**: a background job recounts occasionally and corrects any drift. (The `outbox` in the code is what ensures that the row change and its event are recorded together.)

### Other things the rows give you

The table also answers questions that a bare counter never could: **has Asha liked this?**, to draw her heart red, *videos Asha has liked* and *remove all likes from this banned account*, which decrements the right videos. That is a good sign that the model is right.

### Is a row per like too expensive?

A fair challenge. A billion likes at around 50 bytes each is **50 GB**, sharded by user or video. That is a small table by the standards of such a company. **And the write rate for likes is a small fraction of the rate for views**, since most viewers never tap anything.

### Reading the diagram

A new box: **likes table**, with an arrow from the collector labelled *like · unlike.* Send one view and one like into the diagram **and note that they take different first steps.** The view goes straight to the log. The like must ask the table whether anything changed before there is anything to count.

### What an interviewer will push on

*"Can you use the same pipeline for likes as for views?"* Not directly. A like is state: one row per user and item with a unique key is the truth, and +1 or −1 is emitted only when an insert or delete actually changes a row. That handles unlikes, double taps and retries. The displayed count is a derived aggregate.

> **New words**
> - **State / event:** a fact about how things currently are / a record that something happened.
> - **State transition:** a change from one state to another, here from not liked to liked.

### Check yourself

**1. A user already likes a video and their client sends "like" again. What is emitted to the counter pipeline?**
Nothing. The insert changes no rows.

**2. Why is a "toggle" endpoint dangerous for a like button?**
If the response is lost and the client retries, the second toggle reverses the first. An endpoint that sets the desired state is safe to repeat.

## 5
### The other direction

We have made writing the count cheap. Now look at reading it.

Every time anybody sees the trailer's page, its thumbnail in a feed or a search result containing it, **the number is displayed.**

```
views of the trailer's page        100,000 per second
appearances in feeds and search    400,000 per second
                                   ───────
reads of ONE number                500,000 per second
```

Half a million reads a second, **of a single row in the counter store.** We have fixed the hot write key and are about to discover the hot read key.

### Cache it for a second

The number changes once a second anyway, since that is how often the aggregator writes it. **So there is no reason to read it from the database more than once a second.**

```python
def view_count(video_id: int) -> int:
    key = f"views:{video_id}"
    n = cache.get(key)
    if n is None:
        n = db.fetch_views(video_id)
        cache.set(key, n, ttl=1)
    return n
```

```
without a cache     500,000 database reads per second
with a 1 s cache          1 database read per second
```

And what was given up? **At most one second of freshness, on a number that is already a second or two behind by design.** It is as close to free as these things get.

Two refinements for a key this hot, both of which you have met in other lessons:

- **A single cache server cannot answer 500,000 reads a second for one key either.** Keep a copy **in each web server's memory** for a second. With a few hundred web servers, the shared cache sees a few hundred reads
- **When the entry expires, let one request refill it** while the others use the old value, so that expiry does not send a thousand readers to the database at once

### Push it along with other data

A design point that removes many reads altogether. **A feed of 30 videos should not make 30 calls for 30 counts.** Fetch them in one batched call, or better, include the count in the video's cached metadata, which the feed is already loading.

```python
counts = cache.get_many([f"views:{v.id}" for v in videos])
```

### Now look at what is displayed

Here is what actually appears on the screen:

```
   on the page        1,284,551 views
   in a feed          1.2M views
   on a thumbnail     1.2M
```

**"1.2M" is the same string for every value from 1,200,000 to 1,299,999.** A hundred thousand views can arrive without that text changing by one pixel.

So in most of the places where the count appears, **precision is being discarded before anybody sees it.** That has useful consequences:

- A cached value that is **ten seconds** old renders identically
- Counts can be **rounded before caching**, so the cached value changes rarely and can be given a much longer life, or served from a CDN with the rest of the page
- A feed **does not need the live number at all**

```python
def display(n: int) -> str:
    if n < 1_000:
        return str(n)
    for size, unit in [(1e9, "B"), (1e6, "M"), (1e3, "K")]:
        if n >= size:
            return f"{math.floor(n / size * 10) / 10:g}{unit}"
```

### The exception: small numbers and your own action

Rounding and staleness are invisible at a million. **They are very visible at three.**

Asha uploads her first video and sends it to two friends. It has **2 views.** She refreshes to see whether her friends have watched it. **Here, every single increment matters to her**, and a number stuck for a minute reads as broken.

Happily, the two cases do not conflict. **A video with 2 views has no load problem.** So the policy can follow the size:

| Count | Cache for | Display |
|---:|---:|---|
| Under 1,000 | 1 s or not at all | Exact |
| 1,000 to 100,000 | 5 s | `12.4K` |
| Over 100,000 | 30 s | `1.2M` |

And for likes there is one more special case, **the person's own tap.** When Asha presses the heart, her app shows it red **and adds one to the displayed number immediately, on the device**, without waiting for the pipeline. That is an **optimistic update.** She sees her action take effect, and the server's number catches up in a second or two.

### Where exactness is needed

Name the exceptions, so that "approximate" is not applied thoughtlessly. **A creator's analytics page** can show precise figures, read from the aggregated store, for one person and at a low rate. **A payout calculation** needs validated numbers, which is the next step. Those are different reads, with different paths.

### Reading the diagram

A new box: **count cache**, fed by the counter store, with an arrow back to the **viewers.** The diagram now has two loops: writes flow left to right and reads come back from the cache. **Half a million reads a second arrive. How many reach the counter store?**

### What an interviewer will push on

*"How do you serve the view count of a viral video to millions of viewers?"* Cache it for about a second, with per-server in-memory copies for very hot keys, since the source only changes once per aggregation window. Display rounding means even longer caching is invisible at large counts. Keep small counts fresh and update optimistically for the user's own like.

> **New words**
> - **Optimistic update:** showing the expected result of a user's action immediately, before the server confirms it.
> - **Hot read key:** a single item that receives a very large share of read traffic.

### Check yourself

**1. A count is read 200,000 times a second and cached for one second in a single shared entry. Roughly how many reads reach the database?**
About one a second, assuming only one request refills the entry on expiry.

**2. Why can a count of 3,412,887 be cached far longer than a count of 4?**
It is displayed as 3.4M, which doesn't change for thousands of increments. A change from 4 to 5 is visible immediately.

## 6
### Refresh, refresh, refresh

A music label wants its new video to open with ten million views in 24 hours, because that is a headline. They hire a company with a room full of phones, **and each phone loads the video, plays two seconds and reloads. All night.**

The pipeline we have built will count every one of those, **quickly, durably and exactly once.** It is doing its job perfectly. The number is meaningless.

### What counts as a view?

The first defence is a definition. *The page was loaded* is far too weak. Something like:

- **The video actually played**, for at least 30 seconds, or most of a short video
- **The player was visible**, and not a muted frame at the bottom of a background tab
- **The same person in the same hour counts a limited number of times**

Then the signals that separate people from scripts:

| Signal | A person | A view farm |
|---|---|---|
| Watch duration | Varies a great deal | **2.1 seconds, every time** |
| Views per device per hour | A few | **400** |
| Source addresses | Spread over ISPs | **One data centre's IP range** |
| What they do next | Scroll, watch something else, leave | **Reload the same video** |
| Time of day | Follows waking hours | **Flat, all night** |

### The timing problem

So validate views before counting them. But look at what validation needs: **most of those signals are only visible in aggregate, over hours.** Whether a device has watched 400 times this hour is not knowable when the third view arrives. Catching a farm of 5,000 phones means looking at all of them together.

There are two bad answers here:

- **Validate before showing anything.** The count would sit at zero for hours after upload. Creators would think the product was broken
- **Show the raw count and never correct it.** Buying views works

### Two numbers

The way through is to notice that the two needs are different, **and to compute two numbers.**

```
                          ┌──▶  fast path            PROVISIONAL COUNT
                          │     simple checks,       what the page shows
view events ──▶ event log ┤     seconds              "1.4M views"
                          │
                          └──▶  slow path            VALIDATED COUNT
                                full analysis,       what creators are paid on
                                hours later          "1,104,882 views"
```

- The **provisional count** applies only cheap rules, such as dropping known bots and obvious repeats, and is updated within seconds. **It is for display**
- The **validated count** is computed later, from the raw events, with the full set of checks, including the ones that need hours of context. **It is for anything that matters**

```sql
-- hourly job, over events from 6 hours ago
INSERT INTO validated_views (video_id, hour, views)
SELECT video_id, date_trunc('hour', ts), count(*)
FROM   view_events e
WHERE  e.ts >= :from AND e.ts < :to
AND    e.watched_seconds >= least(30, e.video_length * 0.8)
AND    NOT EXISTS (SELECT 1 FROM flagged_devices f
                   WHERE  f.device_id = e.device_id)
GROUP  BY 1, 2
ON CONFLICT (video_id, hour) DO UPDATE SET views = excluded.views;
```

(`DO UPDATE SET views = excluded.views` **replaces** the hour's figure. Running the job again is safe, and running it again with better rules is the point.)

### Follow the label's video

| Time | Provisional, on the page | Validated |
|---|---:|---:|
| 1 hour after release | 2.1M | not yet |
| 8 hours | 7.9M | 1.9M |
| 24 hours | **10.2M** | **3.1M** |
| After the correction is applied to the page | **3.1M** | 3.1M |

The displayed number can be **adjusted downward once the analysis is in.** You may have seen a public view count drop overnight. This is why.

### Say which number pays creators

That is the callout, and it is a very good sentence to volunteer in an interview. **A view count has at least three consumers, and they need different things:**

| Consumer | Uses | Because |
|---|---|---|
| The viewer's screen | **Provisional** | Speed matters, small errors don't |
| Trending and recommendations | Provisional, with damping | Must react in minutes, and must not be easily gamed |
| **Creator payouts and advertiser bills** | **Validated only** | **It is money.** It must be auditable and defensible |

Paying out on the provisional number would create a machine that converts bot traffic into cash. **Asking "what decisions are made using this number?" early on is what leads to this split**, and it is a habit that transfers to many designs.

### Don't tell the attacker

One operational note. **A view that is judged invalid is usually accepted silently**, with the same response as a valid one. An error saying "bot detected" would give the view farm a free tool for working out how to avoid detection.

### Reading the diagram

A new box: **raw events**, fed from the event log. It is a second path out of the same log. Send one view from a person and one from a phone in the farm, **and follow each to both numbers.** They should agree on the first and disagree on the second.

### What an interviewer will push on

*"How do you handle fake views?"* Keep two counts. A provisional count with cheap filtering powers the display in near real time, and a validated count computed later from raw events, with fraud analysis over hours of context, is what payouts and billing use. The displayed count can be corrected down.

> **New words**
> - **Provisional count:** a quickly computed count that may still change.
> - **Validated count:** a count computed after fraud checks, suitable for decisions with financial consequences.

### Check yourself

**1. Why can't all fraud detection happen at the moment a view arrives?**
Many signals, such as one device repeating hundreds of times or thousands of devices acting together, only become visible when events over hours are analysed together.

**2. Which count should be used to calculate a creator's ad revenue share?**
The validated count.

## 7
### The six-hour bug

On a Thursday, a deploy goes out to the aggregators with a small mistake: **events from the Android app are counted twice.** It is noticed six hours later, when a creator writes in to ask why their views have doubled.

The fix to the code takes ten minutes. **Now what about the numbers?**

### If all you have is the counter

Suppose the design had been "increment a column". The database says:

```
video 8812   views  4,881,204
video 4471   views     39,118
video 9930   views    812,551
... 40 million videos touched in those six hours
```

**Which part of 4,881,204 is wrong?** There is no way to tell. The correct views, the duplicated views and every view from the previous three years have been added into one integer. **Addition destroyed the information.** You could subtract an estimate, and the numbers would then be wrong in a new way, for ever.

### If you kept the events

Now suppose that, alongside the counters, **every raw view event was stored**: cheap, compressed files in object storage, partitioned by day.

```
s3://view-events/dt=2026-12-17/hour=09/part-000.parquet
s3://view-events/dt=2026-12-17/hour=10/part-000.parquet
...
```

Then the repair is an ordinary job:

1. **Fix the code**
2. **Re-read the events** for the six affected hours
3. **Recompute the hourly totals** with the fixed code
4. **Replace** the wrong totals with the new ones

```sql
INSERT INTO hourly_views (video_id, hour, views)
SELECT video_id, date_trunc('hour', ts), count(DISTINCT event_id)
FROM   view_events
WHERE  ts >= '2026-12-17 09:00' AND ts < '2026-12-17 15:00'
GROUP  BY 1, 2
ON CONFLICT (video_id, hour)
DO UPDATE SET views = excluded.views;      -- replace. don't add
```

By evening, **every number is exactly right**, as if the bug had never shipped. That is the sentence in the step: **any counting bug becomes a recomputation and not a permanent error.**

### Two design decisions make it work

Look at what that query relied on, because both have to be true from the start.

**1. Keep counts by period, and not only as a lifetime total.** There is a row per video per hour. **The displayed total is the sum of the rows.** That is what makes it possible to replace six hours without touching three years.

```
video 8812
  … 2026-12-17 08:00   41,201
    2026-12-17 09:00  102,884   ◀── wrong. replace this
    2026-12-17 10:00   98,117   ◀── and this
  … 
  total = sum of the rows
```

(Old hours are rolled up into days and months, so the number of rows stays manageable.)

**2. Make writes replace a period's value where possible.** `SET views = excluded.views` can be run once or five times with the same result. `SET views = views + excluded.views` would have made the repair job itself a double-counting risk.

### What it costs

```
views per day          5 billion
event size, compressed ~40 bytes
storage                200 GB per day     ≈ 73 TB per year
at ~₹2 per GB-month                       ≈ ₹1.5 lakh a month per year kept
```

For a company serving five billion views a day, **that is a rounding error**, and the same events feed fraud analysis, recommendations and creator analytics. Retention can be tiered: full detail for a year, and hourly aggregates for ever. One caution: these events contain user ids, **so they are personal data**, with deletion and access obligations to honour.

### And now, when not to build any of this

The last callout matters as much as anything in the lesson. **Look at what we have assembled**: a collector, a partitioned log, aggregators with offset tracking, a counter store, a cache, a likes table, a raw event lake and a validation job. **That is a team's worth of infrastructure, to display a number.**

Match it to the problem:

| Your situation | Build |
|---|---|
| A blog, views on posts, a few per second | **`UPDATE posts SET views = views + 1`.** Done |
| A product with some popular items, hundreds of writes a second | **A sharded counter**, or batch in Redis and flush every few seconds |
| Likes, at any scale | **A row per user and item.** You want that from day one |
| Tens of thousands of events a second, or money depends on the count | **The design in this lesson** |

In an interview, saying *"below a few thousand increments a second I would use a sharded counter and none of this"* **is a strong signal.** It shows that the architecture was a response to numbers, and that you can also decline it.

### The whole answer, in one minute

> "A single row can't take 100k increments a second, so views are appended to a log and aggregated in one-second windows, with the applied offset stored alongside the count so retries don't double count. Likes are different: they're state, so a unique row per user and video is the truth and only real transitions emit a delta. Reads are served from a short cache and rounded for display. There's a provisional count for the page and a validated one for payouts, and raw events are kept with per-hour totals so a counting bug can be recomputed. At small scale I'd use a sharded counter."

### Reading the diagram

The complete system. Introduce the Android bug into the **aggregators** box and leave it for six hours. **Point to the box that lets you undo it.** Then erase that box and describe the conversation with the creator.

### What an interviewer will push on

*"You discover a bug double-counted views for six hours. How do you fix the data?"* Keep raw events in cheap storage and store counts per hour and not only as a lifetime total, so I can recompute the affected hours with fixed code and replace those rows idempotently. Without raw events, the error is permanent.

> **New words**
> - **Recomputation (backfill):** rebuilding derived values from the original data.
> - **Roll-up:** combining fine-grained aggregates, such as hours, into coarser ones, such as days.

### Check yourself

**1. Why does storing only a lifetime total make a six-hour counting bug hard to repair?**
The wrong increments are mixed into the same number as all the correct ones, so there is no way to separate them.

**2. A repair job may be run more than once. Should it add to the hourly total or set it?**
Set it. Replacing the value is idempotent, while adding would double count on a second run.

**3. An internal dashboard shows page views for 200 articles, at about 5 views a second in total. What would you build?**
A counter column incremented in the database. Nothing more is justified.
