## 1
### A firehose of small facts

You work at a ride-hailing company. Think about what the apps are telling you, this second:

```json
{"type": "ride_requested", "zone": "koramangala",
 "rider": 88121, "at": "18:04:11.302"}

{"type": "driver_location", "driver": 3307,
 "lat": 12.935, "lng": 77.624, "at": "18:04:11.318"}

{"type": "ride_completed", "driver": 911,
 "fare": 243, "at": "18:04:11.344"}
```

Three **events**: small records saying that something happened, and when. In a large city at 6 pm there are perhaps **100,000 of them a second**, most of them drivers' phones reporting their position every few seconds.

### Different people want different things from the same events

- **The pricing team** wants to know: *is demand in Koramangala outstripping drivers, right now?* If so, raise the price in that area to bring more drivers in. **An answer that is ten minutes old is useless.**
- **The finance team** wants to know: *exactly how much does each driver get paid for yesterday?* **An answer at 6 am tomorrow is fine. An answer that is 0.1% wrong is not.**
- **The maps team** wants to know: *which roads were slow over the last three months?* **They do not care when the job runs.**

Look at what differs. It is not the data. **It is how fresh the answer must be, and how exact.** Those two questions will choose the architecture.

### Two ways to compute over events

**Batch processing**: collect events for a while, then run a job over all of them at once. *At 2 am, read everything from yesterday and compute driver earnings.*

**Stream processing**: keep a program running that handles each event as it arrives and maintains a continuously updated answer. *As each ride request comes in, update the count of requests in that zone.*

An everyday pair: **reading your bank statement at the end of the month** is batch, and **getting an SMS each time your card is used** is stream. You want both, for different reasons.

### First, put the events somewhere sensible

Before choosing either, there is a foundation that serves both. The apps do not send events to the pricing system, then to finance, then to maps. **They append them to a durable log**, such as Kafka, and each consumer reads from it independently. This is the pub/sub lesson.

```
rider app  ─┐
driver app ─┼──▶  event log  ──▶ pricing   (reads now)
backend    ─┘     (Kafka)     ──▶ finance   (reads tonight)
                              ──▶ maps      (reads monthly)
```

This buys three things that matter for the rest of the lesson:

- Each consumer works **at its own speed**
- A new use of the data **does not touch the apps**
- **You can read the same events again.** When the earnings calculation turns out to have a bug, the raw facts are still there

That last one suggests a principle worth stating: **keep the raw events, unmodified.** Anything computed from them can be recomputed. An event you summarised and threw away cannot be.

### Put a timestamp of when it happened in every event

One detail to get right on day one, because step 3 depends on it. Each event above carries `at`: **the time on which it happened**, set by the device. That is different from the time it reached your servers, and on mobile networks the two can be minutes apart.

### Reading the diagram

Two boxes: rider and driver apps on the left, emitting and the event log on the right, receiving. Nothing has been computed yet. The next three steps hang different consumers off that log.

### What an interviewer will push on

*"How do you decide between batch and streaming for a feature?"* Ask one question back: how stale may the answer be before it loses its value? Seconds points to streaming, hours points to batch. Then note that batch is substantially simpler to build and to rerun, so it is the default unless freshness is required.

> **New words**
> - **Event:** a record of something that happened, with the time it happened.
> - **Batch processing:** computing over a bounded set of accumulated data, usually on a schedule.
> - **Stream processing:** computing continuously over events as they arrive.

### Check yourself

**1. "Detect a stolen card being used in two countries within five minutes." Batch or stream?**
Stream. The answer is valuable only if it arrives in seconds or minutes.

**2. "Produce the monthly invoice for each business customer." Batch or stream?**
Batch. It is computed once over a closed period and needs completeness more than freshness.

## 2
### Surge pricing, built

It is 6:04 pm and it has started raining over Koramangala. Ride requests there are about to triple and there are not enough drivers. **The price needs to rise within a minute or so, or riders will stare at "no cars available".** A job that runs at 2 am is no help. This is a stream.

### What we need to compute

For each zone, continuously:

> ride requests in the last few minutes ÷ available drivers in the zone

If the ratio is 1, all is well. If it is 3, apply a multiplier.

### "In the last few minutes" is a window

A stream never ends, so "count the requests" has no answer by itself. You have to say **over what period.** That period is a **window**, and there are two shapes worth knowing.

**Tumbling windows** are back-to-back and do not overlap:

```
│ 18:00–18:01 │ 18:01–18:02 │ 18:02–18:03 │
     41 req        44 req        139 req
```

Simple. But a new number appears only once a minute, and a burst that straddles a boundary is split in two.

**Sliding windows** overlap. Every 30 seconds, look at the last 2 minutes:

```
at 18:03:00   │◀──── 18:01:00 to 18:03:00 ────▶│    183
at 18:03:30       │◀─── 18:01:30 to 18:03:30 ───▶│  241
at 18:04:00           │◀── 18:02:00 to 18:04:00 ──▶│ 322
```

A fresh answer every 30 seconds, smoothed over two minutes. **For surge, this is the right shape**: responsive, without the price jumping about because of one noisy minute.

### Watch the job run

The stream job reads events from the log and keeps a small amount of **state** per zone.

1. `ride_requested, koramangala, 18:04:11` → increment that zone's request count for the windows containing 18:04:11
2. `driver_location, driver 3307, koramangala` → mark driver 3307 as available in that zone
3. Every 30 seconds, for each zone: divide, decide a multiplier and **write the result out**

```
surge:koramangala  →  {"multiplier": 1.8, "at": "18:04:30"}
surge:indiranagar  →  {"multiplier": 1.0, "at": "18:04:30"}
```

In a framework such as Flink, the shape of the code is close to the sentence:

```python
requests \
  .key_by(lambda e: e.zone) \
  .window(Sliding(size="2m", every="30s")) \
  .count() \
  .join(available_drivers) \
  .map(to_multiplier) \
  .sink(redis)
```

*Group by zone, window it, count, combine with drivers, turn into a price, write it to Redis.*

### The result goes somewhere fast

The last line matters for the system design. When a rider opens the app, the pricing API needs the multiplier for their zone **in a millisecond.** It does not compute anything. It reads `surge:koramangala` from a key-value store, where the stream job left it.

This separation appears constantly: **the stream job does the computation continuously, and serving is a cheap lookup of its latest output.**

### What makes streaming harder than it looks

Everything above took a page. Running it is where the work is:

- **The job holds state.** Counts for every zone and window are in its memory. If it crashes, that must be recovered, which is the job of **checkpoints**: periodic snapshots of its state plus its position in the log.
- **It must keep up.** If events arrive at 100k a second and it processes 90k, it falls behind for ever, and the surge price is for twenty minutes ago. **Alert on consumer lag.**
- **It is parallel.** Events are partitioned by zone over many workers, and one enormous zone can become a hot partition.
- **Events arrive late and out of order.** This one is subtle enough to get the next step.

### And it can be somewhat wrong, on purpose

Note what we are willing to accept here. If the job misses a handful of events, the multiplier is 1.7 and not 1.8. **Nobody is harmed.** For surge pricing, fresh and approximate beats exact and late. Keep that in mind for step 4, where the opposite is true.

### Reading the diagram

The log feeds a stream job labelled "30 s windows · watermark", and the job writes to "surge by zone". Trace one rider's request at 6:04: their tap produces an event on the left and, within half a minute, it has changed a number on the right.

### What an interviewer will push on

*"Design a 'trending now' list for the last hour, updated every minute."* It is the same shape: events into a log, a stream job with a one-hour window sliding every minute keyed by item, top-K per window and the result written to a key-value store that the API reads. Say the window, the key and where the output goes.

> **New words**
> - **Window:** a bounded period of time over which a streaming computation aggregates events.
> - **Tumbling / sliding window:** consecutive windows that do not overlap / overlapping windows that advance in smaller steps.
> - **Checkpoint:** a saved snapshot of a stream job's state and position, used to recover after a failure.

### Check yourself

**1. You want "orders in the last 10 minutes", refreshed every minute. Which window?**
A sliding window of 10 minutes that advances every minute.

**2. Where does the pricing API get the current multiplier from: the stream job or a store?**
A fast key-value store that the stream job writes to. The API only does a lookup.

## 3
### The driver in the underpass

At **18:02:50**, a driver completes a ride in an underpass with no signal. Their phone records the event and cannot send it. At **18:04:20** they drive out and the phone uploads it.

The event happened at 18:02:50. **It reached your servers at 18:04:20**, ninety seconds later.

**Which minute does it belong to?**

### Two different clocks

There are two times attached to every event, and confusing them is the classic streaming bug:

- **Event time**: when it happened. 18:02:50.
- **Processing time**: when your system saw it. 18:04:20.

If the job counts completed rides per minute using **processing time**, this ride is counted in 18:04. The 18:02 figure is too low and the 18:04 figure is too high.

One ride hardly matters. Now imagine the city's mobile network hiccups for two minutes and then recovers. **Two minutes of events arrive at once.** By processing time, your graph shows demand collapsing to zero and then exploding to triple, and **your surge pricing triples prices in response to a network blip.** Nothing of the kind happened on the roads.

So: **window by event time.** That is why we put `at` into every event in step 1.

### Which raises a new question

If events can arrive late, **when is the 18:02 window finished?**

At 18:03:00 it might still be missing rides stuck in underpasses. At 18:04:20 another one arrived. A phone that was switched off could deliver one tomorrow. **There is no moment at which you can know that you have them all.**

And you must produce an answer at some point. So you make a decision.

### The watermark

A **watermark** is the job's running statement of the form:

> "I believe I have now seen essentially all events up to time **T**."

A common rule is: T = the newest event time seen so far, minus an allowed lateness. With 60 seconds of allowed lateness:

| Now processing events from | Watermark | The 18:02 window (ends 18:03:00) |
|---|---|---|
| 18:03:10 | 18:02:10 | Still open |
| 18:03:45 | 18:02:45 | Still open |
| **18:04:00** | **18:03:00** | **Closed. Emit the result** |

When the watermark passes the end of a window, the window is closed and its result is published.

It is a teacher saying *"I'll accept homework until Friday"*. Most of it is in by then. Some will not be, and there is a rule for that.

### The trade you are setting

Allowed lateness is a dial between two things you want:

| Allowed lateness | Results appear | Events that miss their window |
|---|---|---|
| 5 seconds | **Very fresh** | Many |
| 1 minute | Fresh enough | Few |
| 30 minutes | **Half an hour stale** | Very few |

For surge pricing, seconds. For an hourly operations report, many minutes. **It is a product decision**, expressed as a configuration value.

### And the ones that miss anyway

The underpass event had a window of 18:02 and arrived at 18:04:20, after that window closed at 18:04:00. There are three standard things to do with it:

- **Drop it**, and count how many you drop. Fine for surge
- **Update the result**: re-emit a corrected figure for 18:02. Fine if consumers can handle a number changing
- **Send it to a side output** for separate handling, or leave it to the nightly batch job to get right

For anything involving money, the third: **the stream gives the fast estimate and the batch job gives the true figure.**

### The other correctness problem: restarts

While we are being careful. The job has counted 4,182 rides in the current window and its machine dies. On restart, if it re-reads events it had already counted, the figure is **double.** If it skips ahead, the figure is short.

This is why checkpoints store **the state and the log position together**, atomically. On recovery, the job loads the counts as of the checkpoint and resumes reading from exactly the matching offset. Events after the checkpoint are reprocessed into state that had not yet included them. Flink does this for you. You should be able to say what it is doing.

### Reading the diagram

The boxes are unchanged from the previous step. Read the stream job's label again: "30 s windows · watermark". The second word is this entire step.

### What an interviewer will push on

*"Our hourly revenue dashboard is always a bit lower than the number finance reports."* Late events. The dashboard's windows close before all events have arrived, especially from mobile clients, and finance's batch job runs later over complete data. Options: increase allowed lateness, emit corrections for late events or label the dashboard as provisional until the batch run.

> **New words**
> - **Event time / processing time:** when an event occurred / when the system processed it.
> - **Watermark:** a stream processor's estimate that all events up to a given event time have arrived, used to close windows.
> - **Allowed lateness:** how long the system waits for events belonging to a window.

### Check yourself

**1. A phone was offline for an hour and then uploads 40 events. By processing time, what does a per-minute chart show?**
A false spike in the minute they arrived and missing activity in the minutes they actually happened.

**2. What do you trade by increasing allowed lateness from 10 seconds to 10 minutes?**
More complete results against staler ones. Each window's answer appears about 10 minutes later.

## 4
### Now pay the drivers

It is the other end of the spectrum. Every driver is owed money for yesterday: their fares, minus commission, plus incentives such as "₹500 extra for completing 15 rides before midnight". There are 80,000 drivers.

Run the requirements:

- How fresh? **Tomorrow morning is fine.**
- How exact? **To the rupee.** A driver who is underpaid will notice and will be right to be angry.
- Can it be recomputed? **It must be**, when the incentive rule turns out to have been coded wrongly.

Fresh does not matter, exact matters completely. **This is a batch job**, and it would be a mistake to build it as a stream.

### Think how awkward it would be as a stream

"Complete 15 rides before midnight" cannot be evaluated until midnight. A ride can be disputed and cancelled hours after it ended. A late event can push a driver from 14 rides to 15 after the fact. You would be building windows, lateness and corrections to approximate something that is **trivial once the day is over and all the data is in.**

### How it works

**Step one: land the events in cheap storage.** A consumer reads the event log continuously and writes the raw events as files into object storage, partitioned by date. This store is the **data lake.**

```
s3://events/ride_completed/date=2026-12-16/part-0001.parquet
s3://events/ride_completed/date=2026-12-16/part-0002.parquet
...
```

(Parquet is a columnar file format: a job that needs only `driver` and `fare` reads only those two columns, which makes scanning billions of rows affordable.)

**Step two: at 3 am, run the job.** After waiting a few hours for stragglers from underpasses and dead phones. In essence it is a query:

```sql
SELECT driver_id,
       count(*)        AS rides,
       sum(fare) * 0.8 AS fares_after_commission
FROM   ride_completed
WHERE  date = '2026-12-16'
AND    status = 'completed'
GROUP  BY driver_id;
```

At scale it is run by an engine such as Spark, which splits the files over many machines, computes partial results in parallel and combines them. Billions of rows in minutes.

**Step three: write the result to the warehouse**, where finance, the payout system and analysts read it.

### Why batch is so pleasant

The properties are worth listing, because they are the argument for defaulting to it:

- **The input is finished.** No watermarks. Yesterday is yesterday.
- **A failure is boring.** The job died at 3:40? **Run it again.** It reads the same files.
- **A bug is recoverable.** The commission was 0.8 and should have been 0.82 since November? Fix the line and **rerun the last 45 days.** The raw events never changed.
- **It is easy to test.** Point it at last Tuesday and compare with last Tuesday's output.
- **It is cheap.** Machines exist for twenty minutes a night.

### Make it safe to rerun

That second point has a condition. If the job **appends** its output, running it twice pays every driver twice. So write it to **replace** the output for that date:

```sql
INSERT OVERWRITE driver_earnings
PARTITION (date = '2026-12-16')
SELECT ...
```

Running it once or five times gives the same table. **An idempotent batch job is one you can rerun at 9 am while half asleep**, which is exactly when you will need to. And keep the actual payment as a separate step, with its own idempotency key per driver and date.

### The same events, two paths

Step back and look at what the company now has. `ride_completed` events feed **both**:

- the stream job, which gives operations a live view, **approximately**, within seconds
- the batch job, which gives finance the payout, **exactly**, tomorrow

That is normal and healthy. The mistake would be to force one of the two consumers to use the other's method.

### Reading the diagram

A second path has appeared below the first. From the same log: into the data lake as Parquet, into the nightly batch for earnings and into the warehouse. Two arrows leave the log, and they differ by hours and by guarantees.

### What an interviewer will push on

*"The nightly job takes 7 hours now and finance needs the result by 6 am."* Options in order: read less, by partitioning by date and using a columnar format so it scans only yesterday and only needed columns. Compute incrementally and not over all history. Check for skew, one driver or city making one task take 6 of the 7 hours. Then add parallelism.

> **New words**
> - **Data lake:** cheap storage, usually object storage, holding large volumes of raw data.
> - **Parquet:** a columnar file format suited to analytical queries.
> - **Warehouse:** a database optimised for analytical queries over processed data.
> - **Backfill:** rerunning a job over past periods, for example after fixing a bug.

### Check yourself

**1. Your daily job crashed halfway and was rerun. Revenue for that day is now 1.5× reality. What was wrong?**
The job appended its output, so the first partial run's rows were counted again. It should overwrite the partition for that date.

**2. Why keep raw events in the lake when you already have the computed earnings?**
So that the earnings can be recomputed when a rule or a bug changes, and so that new questions can be answered from the original facts.

## 5
### You have both tools. Now choose.

The last skill is deciding, for a new requirement, which way to build it, and avoiding a well-known trap on the way.

### One question first

> **How old can the answer be before it stops being useful?**

Ask it of the person who wants the feature, and push for a number, because the first answer is always "real time". Then ask what they would do differently if it were five minutes old. Very often the answer is "nothing".

| Requirement | How stale is fine? | Build it as |
|---|---|---|
| Block a fraudulent payment | Under a second | **Stream**, or inline in the request |
| Surge pricing | About 30 seconds | **Stream** |
| "Drivers online" on an ops dashboard | A minute or two | Stream, **or a query every minute** |
| Daily driver earnings | Hours | **Batch** |
| Retrain the ETA model | A day or a week | **Batch** |
| "Your year in rides" email | Weeks | **Batch** |

Notice the third row. **There is a middle option that people skip: a small batch job run every minute or five.** A scheduled query against a database is a completely respectable way to get near-real-time numbers, with none of the machinery of a stream processor.

### What each really costs

| | Batch | Stream |
|---|---|---|
| Freshness | Minutes to a day | Seconds |
| Handling late data | Wait before running | **Watermarks, lateness policies** |
| After a crash | Rerun | **State recovery from checkpoints** |
| After a bug | Rerun over history | Replay the log, carefully |
| Runs | When scheduled | **All the time. Someone is on call for it** |
| Team skill needed | SQL takes you far | Noticeably more |

The default follows: **batch, unless the value of freshness pays for the right-hand column.**

### The trap: building it twice

Here is a path many companies took. They had the nightly batch job. Then they wanted earnings "live" in the driver app, so they wrote a stream job that computes earnings too, and showed the stream's number during the day and the batch's number after.

This is called the **lambda architecture**, and its problem is easy to state: **the same business logic now exists twice, in two systems.** Six months later, someone updates the incentive rule in the batch job and not in the stream job. A driver's app says ₹2,140 all day and their payout is ₹1,890. **Which is right?** And there are now support tickets about money.

### The alternative: one code path

Since the event log can be replayed, there is another way, called the **kappa architecture**: write the logic **once, as a stream job.** For live results, run it on new events. To recompute history, **run the same code over the old events**, from the beginning of the log or from the lake.

| | Lambda | Kappa |
|---|---|---|
| Code paths | **Two** | One |
| Live numbers | Stream job | Stream job |
| Fix a bug in history | Rerun batch | **Replay through the stream job** |
| Main risk | **The two disagree** | Replaying months can be slow, and needs the history available |

You do not need to take a side in an interview. **Knowing that the problem with running both is duplicated logic**, and that replay is the way around it, is the point. In practice, engines that run the same code in batch or streaming mode have softened the distinction.

### Often the right answer is narrower

For the driver app example, there is a cheaper design than either: show **"estimated earnings today"** from a simple running sum, labelled as an estimate, and pay from the batch job. One rough number, one exact one and the word *estimated* doing a lot of work. **Changing the product requirement slightly is frequently the best architecture decision available.**

### The answer in thirty seconds

> "All ride events go to Kafka and are archived raw to object storage. Surge needs a fresh answer, so it's a stream job with two-minute windows sliding every 30 seconds, on event time, writing to Redis for the pricing API to read. Earnings need to be exact and can wait, so that's an idempotent nightly batch over the lake, partitioned by date so we can backfill. I'd avoid computing earnings in both places, and if drivers want a live figure I'd label it as an estimate."

### Reading the diagram

The full picture. Put a new requirement to it: *"warn a driver if they have been driving for 10 hours today."* Decide how stale it may be, pick a path and say where the result would be stored for the app to read. That is the lesson in one exercise.

### What an interviewer will push on

*"The CEO wants a real-time revenue dashboard. Design it."* Ask what decision it supports and how fresh it must be. If "within five minutes" is fine, propose a scheduled incremental query over the warehouse or a replica and save months. If it must be seconds, a stream job with event-time windows, clearly labelled provisional until the nightly reconciliation.

> **New words**
> - **Lambda architecture:** running a batch pipeline and a streaming pipeline side by side over the same data.
> - **Kappa architecture:** using a single streaming pipeline, and replaying the log through it to recompute history.
> - **Replay:** processing past events again.

### Check yourself

**1. What is the main long-term problem with lambda architecture?**
The same logic is implemented twice, and the two implementations drift apart and give different answers.

**2. A support dashboard should show tickets opened in the last hour, and "a few minutes behind is fine". Would you run Flink?**
No. A scheduled query every minute or two against the database or a replica is far simpler and meets the requirement.

**3. What one question do you ask before choosing between batch and stream?**
How old the answer can be before it is no longer useful.
