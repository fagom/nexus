## 1
### A counter that sends invoices

A furniture shop in Pune pays to show an ad for its sofas. The arrangement is **pay per click**: nothing when the ad is shown, and **₹20 every time somebody taps it.**

At the end of the month, the ad platform sends the shop a bill:

```
Campaign: monsoon sofas
  clicks     14,212
  rate          ₹20
  total  ₹2,84,240
```

Look at where that number came from. **Somebody counted.** And now consider the two ways of counting wrongly:

- **Lose a click**, and the platform did the work and is not paid for it
- **Count a click twice**, and **the shop is charged for something that did not happen.** Do that systematically and it is a refund programme, a lawsuit or a regulator

This is what makes the problem different from the view counter. A view count that is 0.5% high is unnoticeable. **A bill that is 0.5% high, on ₹5,000 crore of revenue, is ₹25 crore taken from customers by mistake.**

### Numbers

```
ad impressions (ad was shown)     2,000,000 per second
clicks                              200,000 per second at peak
clicks per day                        ~8 billion
event size                            ~500 bytes
```

### Three different consumers

The same clicks are needed by three parties, and **their requirements conflict.** Laying this out early organises the whole answer.

| Who | Question | Needs it | How exact |
|---|---|---|---|
| **The advertiser's dashboard** | "How is my campaign doing today?" | Within a minute | Close is fine |
| **Budget pacing** | "The shop set a ₹10,000 daily limit. **Should we stop showing the ad?**" | **Within seconds** | Close is fine |
| **Billing** | "What do we invoice?" | Tomorrow | **Exact, and provable a year later** |

The second is easy to overlook and is a good one to raise. If it takes an hour to notice that the daily budget is spent, **the platform shows the ad for another hour and gets clicks it cannot charge for.**

No single computation is good at all three. Fast ones are a little approximate. Exact ones are slow. **So the design will have two paths**, and you can predict that from this table.

### The difficulties, in order

A click looks like a very simple event:

```json
{ "click_id": "c_91ab", "impression_id": "i_77f2",
  "ad_id": 5512, "ts": "2026-12-17T10:42:07Z" }
```

Each field hides a problem, and they are the steps of the lesson:

| Problem | Step |
|---|---|
| Counting 200,000 a second, continuously | 2 |
| **The same click arrives twice**, from a retry | 3 |
| Was this ad ever actually **shown** to this person? | 4 |
| **The click arrives 20 minutes late**, from a phone that was offline | 5 |
| Proving the bill is right | 6 |
| One ad gets 30% of all clicks during a cricket match | 7 |
| A bug ran for two days | 8 |

### The first decision: keep everything

One choice can be made immediately, and it makes several later steps possible. **Every raw click is appended to a durable log and stored, unmodified, before anything is computed from it.**

```
tap ──▶ collector ──▶ event log ──▶ (everything else)
        check, stamp     durable
        the time,
        append
```

Counts are **derived.** The events are the **record.** If a computation is wrong, it can be run again. If an event was never stored, nothing can recover it. In an interview, say this in the first five minutes.

### Reading the diagram

Three boxes: **collectors**, an **event log** and an **aggregate store.** Only one arrow exists so far, from the first to the second, and that is deliberate: **the only thing that must happen when somebody taps the ad is that the tap is durably written down.**

### What an interviewer will push on

*"Design ad click aggregation."* Establish the three consumers, dashboards, pacing and billing, and their different needs for freshness and exactness. Then propose durable raw events first, a streaming path for near-real-time aggregates and a batch path that recomputes from raw events for billing.

> **New words**
> - **Impression:** one occasion of an ad being shown to someone.
> - **Pay per click:** a pricing model in which the advertiser is charged for each click on the ad.
> - **Budget pacing:** controlling how often an ad is shown so that its spend stays within the advertiser's limit.

### Check yourself

**1. A system overcounts clicks by 1% on ₹200 crore of click revenue. How much are advertisers overcharged?**
₹2 crore.

**2. Why does budget pacing need fresher numbers than billing?**
It decides whether to keep showing the ad right now. A delay means spending past the advertiser's limit, while an invoice can wait until the next day.

## 2
### Numbers for now

The shop owner opens their dashboard at 10:45 and wants to see this:

```
monsoon sofas, today

 10:41  ████████  31 clicks
 10:42  ███████████  44 clicks
 10:43  █████████  36 clicks
 10:44  ████████████  48 clicks
```

**Clicks per ad, per minute, updated as they happen.** This step produces those rows.

### The query you wish you could run

If the clicks were in a database table, it would be trivial:

```sql
SELECT ad_id,
       date_trunc('minute', ts) AS minute,
       count(*)                 AS clicks
FROM   clicks
GROUP  BY 1, 2;
```

With 8 billion rows a day, and a million advertisers refreshing dashboards, running that on demand is out of the question. **So compute it continuously, as the events arrive, and store the answer.**

### Stream processing

A **stream job** is a program that runs for ever, reading events from the log and maintaining results. For this query it keeps a counter for each `(ad, minute)` it is currently seeing.

```
events arriving                     state inside the job

10:44:01  ad 5512  click            (5512, 10:44) → 1
10:44:01  ad 8120  click            (5512, 10:44) → 1   (8120, 10:44) → 1
10:44:02  ad 5512  click            (5512, 10:44) → 2   (8120, 10:44) → 1
...
10:45:00  the minute is over  ────▶ write out:  5512, 10:44, 48 clicks
                                                8120, 10:44, 12 clicks
```

That time bucket is called a **window**, here a **tumbling window** of one minute: fixed-size and non-overlapping.

In a framework such as Flink, the program is close to the SQL:

```python
(clicks
   .key_by(lambda e: e.ad_id)
   .window(Tumbling(minutes=1))
   .aggregate(count)
   .sink(aggregate_store))
```

### Why it scales

`key_by(ad_id)` is doing important work. **All clicks for one ad go to the same worker**, so that worker can count them alone, without talking to any other. Twenty workers each handle a twentieth of the ads. It is the partition-by-key idea from the trending lesson.

### Look at the reduction

```
in      200,000 click events per second
out     one row per active ad per minute
        ≈ 500,000 ads × 1 row / 60 s  ≈  8,000 small writes per second
```

And the rows are tiny. **A year of per-minute history for an ad is a few megabytes**, where the raw events might be gigabytes.

### Where the results go

An **aggregate store** built for this access pattern: *give me ad 5512, per minute, for today.* A time-series or columnar database such as ClickHouse or Druid suits it, keyed by ad and time.

```sql
CREATE TABLE ad_minutes (
  ad_id   bigint,
  minute  timestamp,
  clicks  bigint,
  PRIMARY KEY (ad_id, minute)
);
```

The dashboard reads 1,440 rows at most for a day. **It never touches a raw event.** For longer ranges, roll minutes up into hours and days.

### The second consumer: pacing

The same stream feeds budget control. A second small aggregation keeps **spend so far today, per campaign**, and publishes it every few seconds to the servers that choose which ads to show.

```python
if spend_today[campaign] >= campaign.daily_budget:
    pause(campaign)
```

There will be some overshoot: clicks on ads that were already on people's screens when the campaign was paused. **The usual policy is that the platform absorbs it and bills no more than the budget**, which is another reason to make the delay short.

### What this version gets wrong

It is worth listing the problems with the pipeline as it stands, because each is a later step and naming them shows that you see them:

- **If a click is delivered twice**, the counter goes up twice
- **If the worker crashes**, its in-memory counters are gone
- **It counts any click**, including one for an ad that was never shown
- **It assumes a click for 10:44 arrives during 10:44.** Some arrive at 11:10
- **It decides which minute a click belongs to** without saying whose clock

### Reading the diagram

New boxes: a **stream job** marked *dedupe · join · window*, and **dashboards** reading from the aggregate store. The three words on the job are a table of contents: *window* is this step, *dedupe* is the next and *join* is the one after. Follow one tap from the collector to a bar on the shop owner's screen.

### What an interviewer will push on

*"How do you produce per-ad per-minute click counts in near real time?"* A stream processor reading the log, keyed by ad id, counting in one-minute tumbling windows and writing each window's result to a time-series or OLAP store that dashboards read. The same stream drives budget pacing.

> **New words**
> - **Stream processing:** computing results continuously over events as they arrive.
> - **Tumbling window:** a fixed-length, non-overlapping time interval over which events are aggregated.

### Check yourself

**1. An ad received clicks at 10:44:10, 10:44:59 and 10:45:01. With one-minute tumbling windows, what are the counts?**
Two for 10:44 and one for 10:45.

**2. Why key the stream by ad id?**
All events for an ad then reach the same worker, which can maintain that ad's count without coordinating with others.

## 3
### One tap, two events

Ravi taps the sofa ad on a train. His phone sends the click to the collector. The collector writes it to the log and replies. **The train enters a tunnel, and the reply never arrives.**

His phone does what well-written software does. It waits, and **sends the click again.**

The log now contains:

```
offset 9901   { click_id: c_91ab, ad: 5512, ts: 10:44:07 }
offset 9958   { click_id: c_91ab, ad: 5512, ts: 10:44:07 }   ← the retry
```

**One tap. Two events. The shop is about to be charged ₹40.**

### Give the click a name before it travels

The fix begins on the phone. **The click id is generated once, at the moment of the tap, and reused for every retry of that tap.**

So the two events above are recognisably the same event, because they carry the same `click_id`. If the server had assigned the id on arrival, they would have received two different ones and nobody could ever tell.

### Remember what has been seen

The stream job keeps a set of click ids it has already counted, and drops repeats.

```python
def process(click):
    if state.seen.contains(click.id):
        metrics.incr("clicks.duplicate")
        return
    state.seen.add(click.id, ttl=hours(24))
    state.counts[(click.ad_id, minute_of(click))] += 1
```

Two practical details:

- **The stream is re-keyed so that both copies reach the same worker**, for example by click id for this stage. Otherwise each worker would see one copy and believe it was new
- **Ids are kept for a limited time**, here a day. Retries arrive within seconds or hours, and keeping 8 billion ids a day for ever is impossible. Anything older is caught by the batch job in step 6

### Now crash the worker

The `seen` set and the counts are **in the worker's memory.** At 10:44:40 the machine dies. Its replacement starts empty. It has forgotten that it saw `c_91ab`, **and it has forgotten the 30 clicks it had counted so far this minute.**

Stream processors solve this with **checkpoints.** Every so often, say every 30 seconds, the framework saves a consistent snapshot to durable storage, containing two things together:

```
checkpoint 417, taken at 10:44:30
  ├── the state:     seen ids, counts so far
  └── the position:  "I have processed the log up to offset 9,940"
```

After a crash, the replacement **loads both**: the state as it was, and the offset to resume from. It re-reads from 9,941 and ends up exactly where the old worker would have been. **Because state and position were saved as one unit, nothing is counted twice and nothing is missed.**

### And the last gap: the output

One place remains. The job closes the 10:44 window and **writes "48 clicks" to the aggregate store. Then it crashes, before its next checkpoint.** On restart it replays, reaches the end of 10:44 again **and writes "48 clicks" again.**

Whether that is a disaster depends on **how the write is phrased.**

```sql
-- add to what is there
UPDATE ad_minutes SET clicks = clicks + 48
WHERE  ad_id = 5512 AND minute = '10:44';
-- run twice: 96 ✗

-- set what is there
INSERT INTO ad_minutes (ad_id, minute, clicks)
VALUES (5512, '10:44', 48)
ON CONFLICT (ad_id, minute) DO UPDATE SET clicks = excluded.clicks;
-- run twice: 48 ✓
```

The first is an increment and is not safe to repeat. **The second states the complete answer for a key, so writing it twice changes nothing.** This is an idempotent, or **replace**, write, and it is the reason results are keyed by `(ad, minute)`.

### The three layers together

That is the whole step, and it is worth being able to recite as three sentences:

| Duplicate comes from | Stopped by |
|---|---|
| The phone retrying | **A client-generated click id**, and a seen set |
| The worker crashing and replaying input | **Checkpoints** that save state and offset together |
| The worker crashing after writing output | **Replace-writes**, keyed by ad and window |

The result is described as **exactly-once results**, which is the label on the diagram's change. Note the wording. **Events may be delivered and processed more than once. The numbers come out as if each was processed once.**

### Reading the diagram

No new boxes, and the change is marked **+ exactly-once results.** Point to three places on the diagram where a duplicate could be introduced: on the way into the collectors, between the log and the job and between the job and the store. **Name the defence at each.**

### What an interviewer will push on

*"How do you make sure a click isn't counted twice?"* Three layers: a client-generated id deduplicated in the stream job's state, checkpoints that snapshot state together with input offsets so replays after a crash are consistent and idempotent output that replaces the value for an ad and window instead of incrementing it.

> **New words**
> - **Checkpoint:** a durable snapshot of a stream job's state and its input position, used to recover after failure.
> - **Replace-write (upsert):** a write that sets the value for a key, so that repeating it has no further effect.

### Check yourself

**1. Why must the click id be generated on the client?**
A retry has to carry the same id as the original. An id assigned by the server on arrival would differ between the two.

**2. A job writes window results with `clicks = clicks + n`. What goes wrong if it crashes after the write and before its checkpoint?**
On recovery it recomputes the window and adds n again, so the window is double counted.

## 4
### A click on what?

This event arrives from the internet:

```json
{ "click_id": "c_55ee", "impression_id": "i_00000", "ad_id": 5512 }
```

It claims that somebody tapped the sofa ad. **Should the shop be charged ₹20?**

Anybody who can send an HTTP request can produce that JSON. A competitor with a script could send a million of them **and empty the shop's advertising budget by lunchtime.**

### Every click must trace back to a showing

A genuine click has a history. A moment earlier, **the platform chose to show that ad to that person**, and recorded it. That record is an **impression.**

```
10:43:51   IMPRESSION  i_77f2
           ad 5512 shown to user 8812, on the home feed,
           position 3, price ₹20
                │
                │  16 seconds later
                ▼
10:44:07   CLICK       c_91ab
           impression_id: i_77f2
```

When the ad was rendered, **the impression id was embedded in it.** The click carries that id back. So processing a click includes **looking up its impression.**

### What the lookup gives you

Three things, and each is important:

1. **Proof that it happened.** No impression with that id: **the click is not billable.** The script's `i_00000` matches nothing
2. **The facts to bill with.** Which campaign, **what price was agreed at that moment**, where it was shown. These come from the impression, **and never from the click request**, which a client could edit
3. **A rule against reuse.** One impression can produce at most one billable click. A real id replayed a thousand times earns ₹20 once

(In practice the id is also **signed** by the server, so that a forged one can be rejected before any lookup.)

### In the stream job

Matching records from two streams by a shared key is called a **join.**

```python
def process(click):
    imp = impressions.get(click.impression_id)

    if imp is None:
        return retry_later(click)

    if click.ts - imp.ts > hours(24):
        return reject(click, "impression too old")
    if not state.claim(imp.id, click.id):
        return reject(click, "impression already clicked")

    emit(BillableClick(
        click_id=click.id,
        ad_id=imp.ad_id,            # from the impression
        campaign=imp.campaign,
        price=imp.price,
        ts=click.ts,
    ))
```

### The store being joined against

Impressions outnumber clicks ten to one, or more: **2 million a second.** The lookup store therefore has to take a very heavy write load and answer point reads by id quickly, and **it only needs to keep them for the attribution window**, say 24 hours.

```
2,000,000 /s × 86,400 s      ≈  170 billion impressions a day
× 200 bytes                  ≈  35 TB held at any time
```

A partitioned key-value store with a TTL fits, such as Cassandra, Bigtable or RocksDB state inside the stream job partitioned by impression id.

### "Retry shortly"

Look back at the branch for `imp is None`. It does not reject, **and this is the second half of the step's summary.**

Impressions and clicks travel by different routes, through different collectors and partitions. **It is entirely possible for a click to arrive before its own impression has been processed.** Someone taps within 300 ms, while the impression is still sitting in a batch on the phone.

Rejecting it would throw away real revenue, systematically, and worst of all for the fastest taps. So a click with no impression is **put aside and tried again**, on a schedule:

```
attempt 1    now         not found
attempt 2    + 5 s       not found
attempt 3    + 1 min     found ✓  → bill
─────────────────────────────────────
after 24 h, still not found      → dead-letter. not billable
```

The count of clicks ending up in the last line is a useful metric. **A sudden rise means either fraud or a broken impression pipeline**, and both need someone to look.

### This is not all of fraud detection

A scoping note. The join proves that the ad was shown. **It does not prove that a human tapped it.** A bot that loads real pages generates real impressions and real clicks on them. Catching that, from timing, devices and patterns across many clicks, is a separate system that marks clicks as invalid before billing. In an interview, name it and draw the boundary.

### Reading the diagram

A new box: **impression store**, with an arrow from the stream job. Send three clicks into the diagram: a genuine one, one with a made-up impression id and a genuine one that arrives 2 seconds before its impression. **Give the fate of each.**

### What an interviewer will push on

*"How do you know a click is legitimate enough to bill?"* Join it to the impression by a signed impression id. No matching impression means no charge, price and campaign come from the impression and each impression bills at most once. Clicks can beat their impressions, so unmatched ones are retried before being dropped.

> **New words**
> - **Join:** combining records from two sources that share a key.
> - **Attribution window:** the period after an impression during which a click can still be credited to it.

### Check yourself

**1. A click request says the price is ₹2 and its impression says ₹20. Which is billed?**
₹20. Billing facts come from the server's impression record, since the click comes from a client.

**2. A click arrives and no impression is found. Should it be discarded immediately?**
No. The impression may simply not have been processed yet. Retry for a while and discard only after the attribution window.

## 5
### The click from the metro

Meera taps the sofa ad at **10:44:07**, walking into an underground station. Her phone has no signal for the next twenty minutes. At **11:04:31**, on the street again, it delivers the click.

**Which minute does that click belong to, 10:44 or 11:04?**

### There are two clocks

- **Event time**: when it happened. 10:44:07
- **Processing time**: when our system saw it. 11:04:31

Count by processing time and the consequences are bad in an ordinary way. The dashboard shows a click at 11:04 that happened at 10:44. **A click at 11:58 pm on 31 December that arrives at 12:03 am is billed to next year.** And if the pipeline is down for an hour and then catches up, every chart shows a flat line followed by an enormous spike.

So: **window by event time.** Meera's click belongs to 10:44.

### Which raises a new question

If a click for 10:44 can arrive at 11:04, **when is the 10:44 window finished?** When may we write "48 clicks" and move on?

Strictly, never. Some phone may come back online next week. But results must be published, so there has to be a rule for **believing that a window is probably complete.**

### Watermarks

That rule is called a **watermark.** It is a moving statement by the system:

> *"I believe that I have now seen almost all events with a time before X."*

A simple and common one: **X = the newest event time seen so far, minus an allowance for lateness**, say two minutes.

```
newest event seen    watermark     what happens to the 10:44 window
─────────────────    ─────────     ────────────────────────────────
     10:44:50          10:42:50    open. counting
     10:45:30          10:43:30    open. counting
     10:46:10          10:44:10    open. counting
     10:47:00          10:45:00    watermark reached 10:45
                                   → CLOSE. write "48 clicks"
```

The window for 10:44 closes when the watermark passes its end. A click for 10:44 that is 90 seconds late is included. **The allowance is a dial**: longer means more complete and slower to publish.

### And the ones that are later still

Meera's click arrives at 11:04, seventeen minutes after the 10:44 window closed and was published. It is a real click. **It must not be dropped.**

So it is handled as a **correction**: the window's result is recomputed and re-published.

```
10:47:00   publish   5512, 10:44  →  48 clicks
11:04:31   late click for 10:44 arrives
11:04:32   publish   5512, 10:44  →  49 clicks      (replaces 48)
```

This is painless because of the decision in step 3: **results are replace-writes keyed by ad and minute.** A correction is the same operation as the original write.

```python
def on_click(click):
    key = (click.ad_id, minute_of(click.event_ts))
    state.counts[key] += 1
    if key in state.closed:
        sink.upsert(key, state.counts[key])      # late: correct it now
```

State for closed windows is kept for some hours to make this possible. **Anything later than that goes only to the raw event store, and is picked up by the nightly recomputation** in the next step.

So there are three tiers of lateness:

| Arrives | Handled by |
|---|---|
| Within the allowance, ~2 min | **Counted normally** |
| Within some hours | **A correction** to the published window |
| Later than that | **The nightly batch job** |

### Whose clock stamped the click?

Now the callout, which is a trap inside the solution. We said "event time is 10:44:07". **Who says so? Meera's phone.**

A phone's clock is whatever its owner set it to. It can be wrong by hours. **And it can be set on purpose**: if clicks are billed by their client timestamp, then clicks can be moved into yesterday, outside a budget limit, or into a month with a different price.

> **Don't bill on the client's clock.**

The usual construction keeps both facts and trusts each for what it can be trusted for:

- The **server stamps the time of receipt**, on arrival at the collector. This is the trusted one
- The client also reports **how long ago the tap happened**, a duration measured on the device: *"this was 1,224 seconds ago."* A duration survives a wrong wall clock
- **Event time = receipt time − reported delay, clamped to sane bounds**: not in the future, not before the impression and not more than a day ago

```python
def event_time(click, received, imp):
    t = received - timedelta(seconds=click.seconds_since_tap)
    return min(max(t, imp.ts), received)
```

The impression's timestamp, which our own server recorded, gives a hard lower bound.

### Reading the diagram

The diagram has grown a second half: **raw events**, a **batch recompute** and a **billing ledger**, which are the next step. For this one, stay on the top path. Send Meera's click in at 11:04 **and say which row in the aggregate store changes.**

### What an interviewer will push on

*"Events arrive late and out of order. How do you produce correct per-minute counts?"* Window on event time, close windows when a watermark passes them, emit corrections as upserts for stragglers and leave very late events to a batch recomputation. Derive event time from server receipt time, since client clocks can be wrong or manipulated.

> **New words**
> - **Event time / processing time:** when an event occurred / when the system processed it.
> - **Watermark:** an estimate of the point in event time before which nearly all events have arrived.

### Check yourself

**1. The watermark is the newest event time minus 2 minutes. The newest event seen is 14:10:30. Is the window 14:07 to 14:08 closed?**
Yes. The watermark is 14:08:30, which is past the end of the window.

**2. Why is it risky to bill using the timestamp supplied by the user's device?**
Device clocks can be wrong, and they can be set deliberately to move clicks into a different day, budget period or price.

## 6
### Would you sign this invoice?

The stream says that the sofa campaign had **14,212 clicks in November.** We are about to charge a business ₹2,84,240 on the strength of it.

Think about what that number has been through: a month of continuous processing, hundreds of deploys, worker crashes and recoveries, watermarks, late corrections and a retry queue. **Are you certain that no bug touched it?**

### A second opinion, computed the boring way

Since the raw events were kept from the start, there is a straightforward way to be sure. **Every night, a batch job recomputes the previous day from scratch.**

It reads the raw clicks and impressions for the day, which are now all sitting still in storage, and does the obvious thing:

```sql
WITH unique_clicks AS (
  SELECT DISTINCT ON (click_id) *
  FROM   raw_clicks
  WHERE  day = '2026-11-30'
),
billable AS (
  SELECT DISTINCT ON (c.impression_id)
         c.click_id, i.campaign, i.price
  FROM   unique_clicks c
  JOIN   raw_impressions i ON i.id = c.impression_id
  WHERE  NOT c.flagged_invalid
  ORDER  BY c.impression_id, c.received_at
)
SELECT campaign, count(*) AS clicks, sum(price) AS amount
FROM   billable
GROUP  BY campaign;
```

Read how much has become easy. **De-duplication is `DISTINCT`. The join is a `JOIN`. Late events are not late**, because by 4 am they have arrived. There are no watermarks, no state, no checkpoints and no ordering problems. It is a query that **a finance person could be walked through, and an auditor could re-run.**

It takes an hour on a cluster. Nobody is waiting.

### Two paths

So the system has two, from the same log:

```
                      ┌──▶  stream job  ──▶  aggregate store  ──▶  dashboards
                      │     seconds          "about 14,200"        and pacing
clicks ──▶ event log ─┤
                      │
                      └──▶  raw events  ──▶  nightly batch    ──▶  BILLING
                            hours            "exactly 14,187"      LEDGER
```

- **The stream answers "how are we doing right now?"**
- **The batch answers "what do we charge?"**

**Invoices are produced only from the batch result**, which is written to a **billing ledger**: an append-only record of what each campaign owes for each day. A later correction is a new line, a credit or an adjustment, and never an edit to an old one. It is the same discipline as the ledger in the payments lesson.

This arrangement is known as the **lambda architecture.** Its cost is that there are two implementations of similar logic to maintain, and that cost is easily justified when one of them produces invoices.

### The comparison is free, and valuable

Now the callout. Both paths have computed yesterday. **So compare them.**

```
reconciliation, 30 Nov

campaign            stream     batch     difference
monsoon sofas          473       471        -0.42%    ✓
diwali lamps         2,918     2,911        -0.24%    ✓
chennai tyres        1,204       602       -50.00%    ✗ ALERT
```

The first two rows are normal: a handful of duplicates that arrived outside the stream's window, a few late clicks. **The third row is a bug.** A factor of exactly two suggests that something is double counting, in one partition or one client version.

No unit test would have found it. **The disagreement between two independent computations found it, by breakfast.**

```python
def reconcile(day):
    for c in campaigns:
        s, b = stream_total(c, day), batch_total(c, day)
        if abs(s - b) > max(0.02 * b, 20):
            alert(f"{c}: stream {s:,} vs batch {b:,} on {day}")
```

> **The stream-versus-batch difference is your correctness alarm.**

Track it as a permanent metric. It is typically a small fraction of a percent, **and any change in it means something changed in the system**, whether or not anybody meant it to.

### What the advertiser sees

A product detail that follows. The dashboard showed 473 and the invoice says 471. That needs to be explained before it is asked about: **today's numbers on the dashboard are labelled as estimates, and are replaced by the final figures once the day is closed.** Advertisers accept this readily. They do not accept discovering it.

### Couldn't one path do both?

A fair challenge, and there is a known position, called the **kappa architecture**: keep only the stream job, and recompute history by replaying the log through the same code. It removes the duplicated logic. **It loses something too**: if the same code computes both numbers, then a bug in that code produces two numbers that agree. **For money, an independent second implementation is a feature.** Saying both sides of that is a strong answer.

### Reading the diagram

The lower half of the diagram is this step: **raw events** into **batch recompute** into the **billing ledger**, with one more arrow from the batch back to the aggregate store labelled *compare.* Introduce a bug into the stream job that doubles one campaign's clicks. **Does the advertiser get a wrong invoice? Who notices, and when?**

### What an interviewer will push on

*"Would you bill advertisers from the streaming counts?"* No. The stream powers dashboards and pacing. A nightly batch recomputes from raw events with exact deduplication and joins and writes the billing ledger. I'd reconcile the two daily and alert on divergence, since that difference is the best detector of bugs in either path.

> **New words**
> - **Reconciliation:** comparing two independently produced records of the same facts and investigating differences.
> - **Lambda / kappa architecture:** running separate streaming and batch paths / using only a streaming path and replaying it for history.

### Check yourself

**1. The stream job has a bug that drops 3% of clicks. Which of dashboards and invoices are affected?**
Dashboards. Invoices come from the batch recomputation over raw events, and reconciliation would flag the gap.

**2. Why is a nightly batch so much simpler than the stream job?**
The day's data is complete and static, so there are no late events, watermarks or in-memory state to manage. Deduplication and joins are ordinary queries.

## 7
### India need six off the last over

A food delivery company buys the ad slot for the final of a cricket tournament: **one ad, shown to a hundred million people at once**, with a button that says *Order now, 50% off.*

At the innings break, ad 9001 is receiving **60,000 clicks a second.** All other ads together are receiving 140,000.

### What happens to the pipeline

Recall from step 2 how work is divided: `key_by(ad_id)`, so that all clicks for an ad reach the same worker.

```
clicks per second, by worker

  worker 1   ██                   7,400
  worker 2   ██                   7,100
  worker 3   ████████████████████ 67,200   ◀── owns ad 9001
  worker 4   ██                   6,900
  ...
  worker 20  ██                   7,300
```

A worker can process about 20,000 a second. **Worker 3 is receiving more than three times that.** Its input backs up by 47,000 events every second. After ten minutes it is twenty minutes behind.

And the consequences land on the most important customer of the year:

- **Their dashboard is frozen**, during the event they paid for
- **Budget pacing for ad 9001 is twenty minutes stale**, so their campaign blows straight through its daily limit
- Every other ad that happens to live on worker 3 is frozen with it
- **The watermark stops advancing**, because it waits for the slowest input, so windows for *all* ads may stop closing

Adding workers changes nothing. **Ad 9001 still hashes to one of them.**

### Aggregate in two stages

Look at what worker 3 is doing with those 60,000 events. **It is adding up ones.** Addition can be split.

**Stage one**: key the clicks by ad **and a sub-bucket number**, so that the hot ad is spread over many workers. Each counts its share.

**Stage two**: key the partial counts by ad alone, and add them up.

```
stage 1   key = (ad, hash(click_id) % 16)

  (9001, 0)   ──▶  worker 7    3,741 clicks
  (9001, 1)   ──▶  worker 12   3,768
  (9001, 2)   ──▶  worker 3    3,729
  ...
  (9001, 15)  ──▶  worker 19   3,755

                      │  16 small messages per second
                      ▼

stage 2   key = ad

  9001        ──▶  worker 3    3,741 + 3,768 + … + 3,755  =  60,012
```

In code, it is one extra window:

```python
(clicks
   # stage 1: spread, count per sub-bucket
   .key_by(lambda e: (e.ad_id, hash(e.click_id) % 16))
   .window(Tumbling(seconds=1)).aggregate(count)
   # stage 2: combine per ad
   .key_by(lambda r: r.ad_id)
   .window(Tumbling(minutes=1)).aggregate(sum_counts)
   .sink(aggregate_store))
```

The load on any one worker from this ad has fallen from 60,000 a second to about 3,750. **The final worker receives sixteen numbers a second.** And the answer is exactly the same, because it does not matter in what groups you add.

### Why the sub-bucket is a hash of the click id

A detail that is easy to get wrong and links back to step 3. **A random sub-bucket would break de-duplication.** Ravi's click and its retry could land in different sub-buckets, on different workers, and each would see it for the first time and count it.

Hashing the **click id** sends both copies to the same place. **The split must keep together whatever a later check needs together.** (For the join in step 4, which needs *all clicks for one impression* together, hash the impression id.)

### What can be split like this

The technique works for results that can be computed in parts and combined, and it is worth knowing where its edges are:

| Result | Split and combine? |
|---|---|
| Count of clicks | **Yes.** Add the counts |
| Total spend | **Yes.** Add the sums |
| Max | Yes |
| **Average** price | Yes, **if each part returns sum and count**. Averaging the averages is wrong |
| **Distinct users** who clicked | **Not by adding.** A user may appear in several parts. Split by user id, or merge HyperLogLogs |
| **Median** | No, not exactly |

### Detecting it

You can prepare for the cricket final, since it is on a calendar. You cannot prepare for the ad that goes viral on a Wednesday. So in practice **the two-stage aggregation is simply always on**, since for a quiet ad it costs almost nothing, or hot keys are detected from per-key rates and split automatically.

### Reading the diagram

The boxes do not change. Open up the **stream job** and draw it as two layers: sixteen small counters feeding one adder. **Pour 60,000 clicks a second for one ad in at the top, and write the number that arrives at the adder.**

### What an interviewer will push on

*"One ad gets a third of all clicks. What happens?"* The partition owning that ad id becomes the bottleneck, and can hold back watermarks for everyone. I'd aggregate in two stages: key by ad plus a sub-bucket derived from the click id so deduplication still works, count, then re-key by ad and sum.

> **New words**
> - **Two-stage aggregation:** computing partial results on subdivided keys and combining them in a second step.
> - **Data skew:** a very uneven distribution of records over keys.

### Check yourself

**1. A hot ad's 80,000 clicks a second are split into 20 sub-buckets. Roughly what rate does each first-stage key see?**
4,000 a second.

**2. Why split by a hash of the click id and not randomly?**
A retried click has the same id, so both copies reach the same worker and can be deduplicated. Random assignment would let both be counted.

## 8
### Two days of wrong numbers

On a Tuesday, a release of the iOS app changes how a field is encoded. **For 48 hours, the stream job fails to parse the campaign on clicks from iPhones, and silently skips them.**

Reconciliation flags it on Wednesday morning: stream totals are 31% below batch, on campaigns with mostly iOS traffic. By noon the parser is fixed.

**Now repair the past.** Dashboards are wrong for two days, for thousands of advertisers. And Tuesday's figures have already gone to the billing ledger.

### Everything needed is already there

This is the moment for which several earlier decisions were made. Count them:

1. **Raw events were kept**, unmodified. The iPhone clicks are all in storage. The bug was in reading them
2. **Results are keyed** by ad and minute, so each wrong row has an address
3. **Writes replace** and do not increment, so computing a row again and writing it again is safe
4. **The ledger is append-only**, so a bill can be corrected without rewriting history

### The repair

**Step 1: recompute the affected range, to a scratch location.** Run the fixed code over the raw events for Monday night to Wednesday noon. Write the results to a new table, beside the live one.

**Step 2: compare before touching anything.**

```
recompute check, 15–17 Dec

rows that change            1,204,881
total clicks, before      311,204,118
total clicks, after       402,880,551     +29.5%
campaigns up                   41,203
campaigns down                      0     ◀── expected. the bug only dropped
```

A repair is code, run at scale, against money. **Look at its effect first.** If campaigns had gone *down*, when the bug could only have dropped clicks, you would stop and find out why.

**Step 3: publish the corrected aggregates**, by the same replace-write as always.

```sql
INSERT INTO ad_minutes (ad_id, minute, clicks)
SELECT ad_id, minute, clicks FROM recomputed_ad_minutes
ON CONFLICT (ad_id, minute) DO UPDATE SET clicks = excluded.clicks;
```

If the job dies halfway, **run it again.** Rows already replaced are replaced with the same values. That is what idempotent buys you at 3 pm on a bad Wednesday.

**Step 4: correct the money, by adding entries.**

```
billing ledger, campaign "monsoon sofas"

  15 Dec   clicks, 471 × ₹20                        ₹9,420   (original)
  17 Dec   adjustment for 15 Dec, ref INC-2291,
           +138 clicks omitted by parsing fault     ₹2,760   (new)
```

The original line is untouched. Anyone reading this a year later can see **what was billed, what was wrong, when it was corrected and why.** Had the figure simply been overwritten, the invoice the shop received on the 16th would no longer match any record in the system.

Whether to actually charge for under-billed clicks, or to absorb them, is a business decision. **Over-billing is always refunded.**

### What makes a system repairable

It is worth abstracting, because it applies to any pipeline, and it is a good way to close an interview answer:

| Property | Without it |
|---|---|
| Raw inputs are kept | The correct answer cannot be computed at all |
| Outputs have stable keys | You cannot find the rows to replace |
| Writes are idempotent | **Every repair attempt risks a new error** |
| Code is deterministic for a given input | Re-running gives a third answer |
| Financial records are append-only | The history of what you told customers is destroyed |

The fourth is subtle. If the job looked up *today's* campaign price while recomputing *last month*, a replay would produce different money. **Everything the calculation depends on must come from the data as it was**, which is one more reason the price was stored on the impression.

### Say what is allowed to be approximate

The final callout. A strong answer draws the line explicitly, for each number the system produces:

| Number | May be approximate? | May be late? | **What an auditor checks** |
|---|:---:|:---:|---|
| Live dashboard | Yes, labelled as an estimate | Seconds | Nothing |
| Budget pacing | Yes, the platform absorbs overshoot | **No** | That no advertiser was charged over budget |
| Daily invoice amounts | **No** | A day | **That every charge traces to a click, and that click to an impression** |
| Adjustments | **No** | Days | Who made each one, when and why |

### The whole answer, in one minute

> "Collectors append raw clicks to a durable log. A stream job deduplicates by client-generated click id, joins to the impression to validate and price the click and aggregates per ad and minute on event time, with watermarks, two-stage aggregation for hot ads and replace-writes. That serves dashboards and pacing. A nightly batch recomputes from raw events and is the only source for billing, which goes to an append-only ledger, and we alert on stream-versus-batch differences. Bugs are repaired by recomputing and posting adjustments."

### Reading the diagram

The complete system. Start at the **raw events** box and draw the repair: which arrows fire, in which order, to fix a dashboard? Which additional box is involved to fix an invoice? **And which box does the repair never edit, only append to?**

### What an interviewer will push on

*"A bug miscounted clicks for two days and invoices have gone out. What do you do?"* Fix the code, recompute the range from raw events into a scratch table, verify the diff, replace the aggregates idempotently and post adjustment entries to the append-only ledger. Never edit what was billed. Over-charges get credited.

> **New words**
> - **Adjustment entry:** a new ledger record that corrects an earlier one without modifying it.
> - **Deterministic:** producing the same output every time it is run on the same input.

### Check yourself

**1. A repair job crashed after replacing 60% of the affected rows. What should you do?**
Run it again. The writes are idempotent, so the rows already replaced are unaffected and the rest get fixed.

**2. An invoice was too high by ₹4,000. How is that recorded?**
With a new credit entry of ₹4,000 in the ledger, referencing the original charge and the reason. The original entry stays.

**3. Why should the price of a click be stored on the impression and not looked up during recomputation?**
Prices change. Looking up the current price would make a recomputation of last month produce different amounts from what was agreed at the time.
