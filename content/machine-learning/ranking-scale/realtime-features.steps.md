## 1
### 2:14 am

At 2:14 am, somebody in Surat tries to pay ₹48,000 for gift vouchers with Kavya's debit card. The payments company has about 80 milliseconds to decide whether to let it through, and a fraud model to help.

**What would you want to know?** Think about it as a person for a moment. You would want things like:

- *How many times has this card been tried in the last five minutes?*
- *How much does Kavya usually spend?*
- *Has this phone ever used this card before?*
- *How many different cards has this phone tried today?*

Those four answers settle it. If the card has been tried nine times in five minutes, on a phone that has tried 31 cards today, against a usual spend of ₹900, **nobody needs a neural network to be suspicious.**

### These are features

Each of those is a **feature**: a number, computed from data, that is handed to a model as input. The model itself is often fairly ordinary. **The features are where most of the intelligence is**, and supplying them is a serious infrastructure problem. A system that does it for a company's models is called a **feature platform**, and it is what this lesson builds.

What the fraud model receives for that one payment:

```json
{
  "card_attempts_5m": 9,
  "card_avg_amount_90d": 912.40,
  "device_seen_with_card": false,
  "device_distinct_cards_24h": 31,
  "amount": 48000
}
```

```
model:  P(fraud) = 0.987   →  decline, text Kavya
```

### They go stale at different speeds

Look at the four again and ask, for each, **how old the answer is allowed to be.**

| Feature | If it is a day old | Needs to be fresh within |
|---|---|---|
| Kavya's average spend over 90 days | Practically identical | **A day** |
| Has this phone used this card before? | Occasionally wrong | An hour |
| Cards tried by this phone today | **Useless.** The attack started at 1:50 | **Seconds** |
| Attempts on this card in the last five minutes | **Meaningless** | **Seconds** |

The last one is the summary of this step. *Clicks in the last five minutes*, or in our case attempts, **is a number that does not exist unless something is computing it continuously.** A nightly job would report zero, at 2:14 am, for a card that is under attack right now.

### The tempting solution

For the first model, an engineer does the obvious thing. **They query the production database from the fraud service:**

```python
def features_for(payment):
    return {
        "card_attempts_5m": db.scalar(
            "SELECT count(*) FROM attempts "
            "WHERE card = %s AND ts > now() - interval '5 minutes'",
            payment.card),
        "card_avg_amount_90d": db.scalar(
            "SELECT avg(amount) FROM payments "
            "WHERE card = %s AND ts > now() - interval '90 days'",
            payment.card),
        # ... 120 more
    }
```

It works in the demo. Then:

- **122 queries per payment**, at 4,000 payments a second, is half a million queries a second against the database that takes payments
- **The 80 ms budget is gone** before the model is called
- **The second team**, building a credit model, writes their own version of `card_attempts_5m`, and it counts successful attempts only
- And worst of all, **to train the model you need to know what these values were last March.** `now() - interval '5 minutes'` can't tell you

### The second requirement

That last point is easy to read past and it shapes everything. **A model is trained on history and then used live.** To learn that nine attempts in five minutes means fraud, it must be shown millions of past payments, each with *the value this feature had at the moment of that payment.*

```
TRAINING                               SERVING

payment on 3 March, 11:42              payment right now
attempts_5m AS IT WAS at 11:42         attempts_5m AS IT IS now
         │                                      │
         └────────── must be computed ──────────┘
                     THE SAME WAY
```

If the two are computed even slightly differently, the model learns one thing and is asked another. So the requirement, in the words of the step: **the model wants fresh numbers, identical in training and serving.**

*Fresh* and *identical* are the two words to remember. Steps 2 and 3 deliver fresh. Steps 3 to 5 deliver identical. Steps 6 and 7 are about running it.

### Clarify

```
"How many predictions?"      4,000 a second, peaks of 15,000
"Features per prediction?"   ~150
"Latency for fetching them?" p99 under 10 ms
"Freshest feature?"          seconds
"How many events?"           60,000 a second
"How many models and teams?" 40 models, 12 teams
"Training history needed?"   18 months
```

The sixth line is why it's a *platform.* **With one model, you could hand-build all of this inside the fraud service.** With forty, the same features are needed again and again, and the value is in defining each once.

### The interface we are aiming for

It helps to write down what using it should feel like, before designing how it works:

```python
# a data scientist defines a feature, once
@feature(entity="card", freshness="seconds")
def attempts_5m(events):
    return events.of_type("attempt").count(window="5m")

# the fraud service asks for it, live
f = features.get(card=c, device=d, names=FRAUD_V7)          # ~4 ms

# the training job asks for the same thing, historically
X = features.history(payments_2026, names=FRAUD_V7)         # as of each row
```

One definition, two ways to read it. **Everything in the lesson exists to make those last two lines return the same numbers.**

### Reading the diagram

Two boxes: **events** on one side and a **model server** on the other, with nothing connecting them yet. **The lesson is the middle.** Before reading on, take `card_attempts_5m` and write down what would have to happen between a tap on a phone in Surat and that number reading 9. Then write what would have to happen to know that it read 2 on 3 March at 11:42.

### What an interviewer will push on

*"What problem does a feature store solve?"* It computes model inputs once and serves them consistently in two places: at low latency for live predictions and as point-in-time-correct history for training. That addresses freshness, since some features must reflect the last few seconds, training-serving skew, since two implementations drift apart, and reuse, since many models need the same features.

> **New words**
> - **Feature:** an input value given to a model, often computed from raw data.
> - **Feature platform (feature store):** infrastructure that defines, computes, stores and serves features for training and inference.
> - **Freshness:** how soon after an event the features that depend on it reflect it.

### Check yourself

**1. For a food delivery ETA model, name one feature that can be a day old and one that must be seconds old.**
A restaurant's average preparation time over the last month can be a day old. The number of orders currently waiting at that restaurant must be seconds old.

**2. Why is querying the production database for features at prediction time a problem, besides latency?**
It puts heavy analytical load on the system serving customers, each team reimplements features differently and it can't reproduce what the values were at past moments for training.

## 2
### Two kinds of question

Ask a shopkeeper two questions. *How much did you sell last year?* and *how many customers are in the shop right now?*

**For the first, they open the accounts. It takes a while and it doesn't matter.** For the second, the accounts are useless. They keep a tally: someone comes in, add one. Someone leaves, subtract one. The answer is always ready.

Features divide the same way, and so does the machinery for computing them. That is this step: **slow features daily, fast ones from the event stream.**

### Start with the events

Everything begins as a fact that happened. A payment attempt, a login, a new device:

```json
{"type": "attempt", "card": "c_8812", "device": "d_4471",
 "amount": 48000, "result": "pending",
 "ts": "2026-12-18T02:14:07.212+05:30"}
```

The first thing that happens to it is that it is **written to a durable, ordered log**, Kafka or similar. That is the second box in the diagram. Both kinds of computation read from it, at their own pace, **and because the log keeps events, either of them can be re-run over the past.**

### Batch: once a day

*Kavya's average spend over 90 days.* A scheduled job reads the last 90 days of events at 1 am and computes it for every card at once:

```sql
-- runs nightly, for all 40 million cards
INSERT INTO features.card_daily
SELECT card,
       :run_date                AS as_of,
       avg(amount)              AS avg_amount_90d,
       count(DISTINCT merchant) AS merchants_90d
FROM   events
WHERE  type = 'payment'
  AND  ts >= :run_date - interval '90 days'
  AND  ts <  :run_date
GROUP  BY card;
```

It is SQL, a data scientist can write it, it can be re-run if it was wrong and **it costs very little per feature.** Its one weakness is in the name. At 2:14 am, its newest information is from midnight.

### Streaming: all the time

*Attempts on this card in the last five minutes.* This needs a program that is always running, **reading each event as it arrives and updating a number.**

The naive version keeps every event and counts them on demand. The standard version keeps **small counters per time bucket**, and it is easy to picture:

```
card c_8812, one bucket per minute

02:09   02:10   02:11   02:12   02:13   02:14
┌────┐  ┌────┐  ┌────┐  ┌────┐  ┌────┐  ┌────┐
│  0 │  │  1 │  │  2 │  │  1 │  │  3 │  │  2 │
└────┘  └────┘  └────┘  └────┘  └────┘  └────┘
   ▲    └────────────────────────────────────┘
   │              last 5 buckets = 9
   └── fell out of the window. dropped
```

An event arrives: add one to its minute. Time moves on: the oldest bucket drops off. **The answer is the sum of five small integers**, however many events there have been.

```python
class Windowed:
    def __init__(self, minutes: int = 5):
        self.minutes = minutes
        self.buckets: dict[int, int] = {}

    def add(self, ts: float) -> None:
        m = int(ts // 60)
        self.buckets[m] = self.buckets.get(m, 0) + 1

    def value(self, now: float) -> int:
        oldest = int(now // 60) - self.minutes + 1
        self.buckets = {m: n for m, n in self.buckets.items() if m >= oldest}
        return sum(self.buckets.values())
```

In production this runs in a stream processor such as Flink, which supplies the hard parts: partitioning by card so each counter has one owner, checkpointing state so a crash doesn't lose it and handling late events. The same feature in Flink SQL:

```sql
SELECT card, count(*) AS attempts_5m, window_end
FROM TABLE(
  HOP(TABLE attempts, DESCRIPTOR(ts),
      INTERVAL '10' SECOND, INTERVAL '5' MINUTE))
GROUP BY card, window_start, window_end;
```

*A five-minute window that moves forward every ten seconds.*

### Late events

One complication deserves a picture, because it will matter again in step 4. **Events don't arrive in the order they happened.** A phone loses signal in a lift:

```
happened   02:11:50   attempt on c_8812
arrived    02:13:05   75 seconds later

which minute does it count in?
what did attempts_5m say at 02:12?  one too few
```

The processor counts it in 02:11, by its **event time.** And it has to decide how long to wait for stragglers before treating a window as finished, a setting called the **watermark.** Wait longer and the numbers are more complete and less fresh. For fraud, a few seconds.

### Comparing the two

| | **Batch** | **Streaming** |
|---|---|---|
| Runs | On a schedule | Continuously |
| Freshness | Hours to a day | **Seconds** |
| Good for | Long windows, heavy joins | Short windows, counts, last values |
| If it breaks | Re-run it in the morning | **Features are wrong right now.** Someone is paged |
| Fixing a bug in the past | Re-run over history | Replay the log. Harder |
| Cost per feature | **Low** | High: always-on machines and state |
| Who can write one | Anyone who knows SQL | Takes more care |

### Choosing

The rule that follows from the table: **batch by default, and streaming when the feature loses its value without it.** A useful question to ask of a proposed feature: *if this number were six hours old, would the model's decision change?*

For `merchants_90d`, no. For `attempts_5m`, completely.

### Combining the two

Some features want both, and the pattern is worth knowing. *Total spent by this card in the last 30 days, up to this second.* **Compute days 1 to 29 in batch, today in the stream and add them at read time:**

```python
def spend_30d(card: str) -> float:
    past = online.get(f"card:{card}:spend_29d_to_midnight")   # batch
    today = online.get(f"card:{card}:spend_today")            # stream
    return past + today
```

The expensive long window is computed cheaply, and the answer is still current. The subtle part is the boundary: **both sides must agree on when "midnight" is**, in which timezone, or a day is counted twice or not at all.

### Reading the diagram

Three boxes have appeared: an **event log**, a **stream job** and a **batch job**, with the log feeding both. **Send the 2:14 am attempt in from the left. Say which job changes a number because of it within ten seconds, and which job first notices it at 1 am tomorrow.** Then crash the stream job and say what the log makes possible.

### What an interviewer will push on

*"How would you compute features like 'transactions in the last five minutes' and 'average spend over 90 days'?"* Differently. The first needs a stream processor maintaining bucketed windowed counts from an event log, with event-time semantics and checkpointed state. The second is a nightly batch aggregation, which is much cheaper and easier to fix. Features that need both long history and current values combine a batch base with a streaming increment at read time.

> **New words**
> - **Stream processing:** computing results continuously as events arrive.
> - **Window:** a span of time over which events are aggregated.
> - **Watermark:** a stream processor's estimate of how far event time has progressed, used to decide when to stop waiting for late events.

### Check yourself

**1. A counter of "orders in the last 10 minutes" is kept in one-minute buckets for a million restaurants. How much work is one read?**
Summing ten integers for one restaurant, regardless of how many orders there have been.

**2. A team wants "customer's favourite cuisine over the last year" computed by a streaming job. What would you suggest?**
A daily batch job. The value barely changes within a day, so real-time computation would add cost and operational risk for no benefit.

## 3
### Where do the numbers go?

The batch job has produced averages for 40 million cards. The stream job is updating counters every few seconds. **Now two completely different customers want them.**

**The fraud service, at 2:14 am:** *give me 150 features for card c_8812, right now. I have 10 milliseconds. I don't care what any of them was yesterday.*

**A data scientist, the following week:** *give me those 150 features for each of 200 million payments from the last 18 months, each as it was at the moment of that payment. I don't care if it takes an hour.*

Try to imagine one database that is excellent at both. **One wants a single row by key in a millisecond, with only the latest value. The other wants to scan billions of rows, with every value there has ever been.** These are close to opposite requests.

### So, two stores

The answer is to stop looking and use two:

```
                  ONLINE STORE               OFFLINE HISTORY

holds             the LATEST value           EVERY value, with its time
asked             "attempts_5m for           "attempts_5m for c_8812
                   c_8812?"                   as of 3 March, 11:42?"
access            get by key                 scan and join
latency           ~2 ms                      minutes
size              300 GB                     400 TB
technology        Redis, DynamoDB            Parquet on object storage
used by           the model server           training jobs
```

It is the difference between **the departures board at a station and the railway's records.** The board shows what is true now and is overwritten all day. The records can tell you which platform a train left from in March.

### The online store

Modelled as one hash per entity. **All of a card's features live under one key, so fetching them is one round trip:**

```python
async def get(card: str, device: str, names: list[str]) -> dict:
    pipe = redis.pipeline()
    pipe.hgetall(f"card:{card}")
    pipe.hgetall(f"device:{device}")
    card_f, device_f = await pipe.execute()      # one network round trip
    merged = {**card_f, **device_f}
    return {n: merged.get(n) for n in names}
```

Writes come from both jobs. The stream job updates `attempts_5m` as it changes. The batch job bulk-loads `avg_amount_90d` each morning. **Each value carries the time it was computed**, which step 7 will use:

```
card:c_8812
  attempts_5m         9        @ 02:14:08
  avg_amount_90d      912.40   @ 01:37:55
  merchants_90d       14       @ 01:37:55
```

### The offline history

Append-only, and partitioned by date. **Nothing is ever overwritten.** When `attempts_5m` for a card goes from 8 to 9, a new row is added:

```
card    feature      value  valid_from
──────  ───────────  ─────  ─────────────
c_8812  attempts_5m      6  02:13:11
c_8812  attempts_5m      7  02:13:38
c_8812  attempts_5m      8  02:14:01
c_8812  attempts_5m      9  02:14:08
```

And now the training question is answerable. *What was it at 02:14:03?* **Find the latest row at or before that moment: 8.** Done for millions of payments at once, it is called a **point-in-time join:**

```sql
SELECT p.payment_id, p.is_fraud, f.value AS attempts_5m
FROM   payments p
ASOF LEFT JOIN feature_history f
  ON   f.card = p.card
 AND   f.feature = 'attempts_5m'
 AND   f.valid_from <= p.ts;
```

The `<=` is the most important character in the query. **Join on the latest value instead and every training row gets information from the future**, including the flurry of attempts that happened after the fraud, and the model will look brilliant and be worthless.

### Served values go back

Look at the diagram and there is an arrow that may be surprising: **from the model server to the offline history, labelled "served values".** Whatever the fraud service was actually given at 2:14 is written back to history. Step 5 explains why that turns out to be the most reliable source of all.

### One definition

Now the change line in the diagram: **one definition, two stores.** Two stores is fine. **Two definitions is the disaster.** Watch how it happens without anyone being careless:

```python
# written for TRAINING, in Spark, by a data scientist in April
attempts_5m = count(attempts where ts > t - 5min)

# written for SERVING, in Java, by an engineer in June
attempts_5m = count(attempts where ts >= t - 5min and result != "cancelled")
```

Same name. Different boundary, and one excludes cancelled attempts. **The model is trained on the first and fed the second, and no test anywhere fails.**

So a feature is defined once, in one place, and the platform generates both paths from it:

```python
@feature(
    name="attempts_5m",
    entity="card",
    source="events.attempt",
    owner="risk-platform",
    default=0,
)
def attempts_5m(events):
    return (events
            .where(lambda e: e.result != "cancelled")
            .count(window=minutes(5)))
```

From this declaration come the streaming job that fills the online store **and** the backfill that fills the history. There is nowhere for a second opinion to live.

### What goes in the definition

A few fields that look like paperwork and aren't:

- **`owner`**: who is paged when it breaks
- **`default`**: what is returned when there is no value. A brand-new card has no `attempts_5m`, and *0* and *null* mean different things to a model. **The default must be the same online and offline**
- **`entity`**: what it is keyed by
- A **version**: changing the logic creates `attempts_5m_v2`, alongside v1, because models in production are still expecting the old meaning

### Sizing

```
online   40M cards × 150 features × ~50 B         ≈ 300 GB in Redis
         60k reads a second at peak, each 1 pipeline

offline  18 months of every value change
         compressed Parquet on object storage     ≈ 400 TB
         ≈ ₹7 lakh a month, against ~₹90 lakh
         if it had to live in the online store
```

The price gap is the other argument for two stores.

### Reading the diagram

Two boxes have appeared: the **online store** and the **offline history.** **For each arrow into them, name the writer. For each arrow out, name the reader and how long that reader is willing to wait.** Then find the arrow that goes from the model server back into offline history, and keep it in mind for step 5.

### What an interviewer will push on

*"Why does a feature store have an online and an offline store?"* Their access patterns are opposite. Inference needs the latest values for one entity in a couple of milliseconds, which suits a key-value store. Training needs every historical value to do point-in-time joins over millions of rows, which suits columnar files on object storage. Both are populated from a single feature definition so that they agree.

> **New words**
> - **Online store:** a low-latency store holding the current value of each feature for each entity.
> - **Offline store:** a historical store holding timestamped feature values for building training data.
> - **Point-in-time join:** attaching to each training example the feature values that were current at that example's timestamp.

### Check yourself

**1. A feature changed from 3 to 7 at 10:00. A training example is timestamped 09:58. Which value should it get?**
3, the value that was current at 09:58. Using 7 would leak information from the future.

**2. Why should the default value of a missing feature be part of the feature's definition?**
If serving substitutes 0 and the training pipeline leaves a null, the model sees different inputs for the same situation. Defining it once keeps both paths the same.

## 4
### The model that was 96% accurate

The fraud team retrains their model with the new features. On last year's data, **it catches 96% of fraud.** They launch it.

In production, it catches 61%.

Nobody changed the model between the notebook and the server. The weights are byte-identical. **What changed is what it is being fed.** This gap has a name, **training–serving skew**, and it is the central failure of this kind of system, so the whole step is given to it.

### A detective story

It takes an engineer named Imran four days. What they find is instructive, because it is three separate things and each is small.

They start by taking one missed fraud, a payment from 9 December, and printing the features twice: **as the training pipeline computes them for that payment, and as production computed them at the time.**

```
payment p_99120, 9 Dec 02:14:07

feature                     training   production
──────────────────────────  ────────   ──────────
attempts_5m                     9           6        ✗
device_distinct_cards_24h      31          31        ✓
account_age_days              null          0        ✗
spend_today                  1,200      49,200        ✗
```

Three disagreements. Take them one at a time.

### Cause 1: late events

`attempts_5m` is 9 in training and was 6 in production.

They look at the three missing attempts. **They happened before 02:14:07 and arrived at the event log at 02:14:40.** The attacker was using a phone on a bad connection.

```
                    02:14:07            02:14:40
                        │                   │
happened   ● ● ● ● ● ● ● ● ●                │
arrived    ● ● ● ● ● ●                  ● ● ●
                        │
                  production decides here. it can see SIX

a week later, training asks "how many had happened by 02:14:07?"
it can see all NINE
```

Both numbers are "correct". **But the model learned that fraud looks like 9, and at the moment it has to act, fraud looks like 6.** Training was done with hindsight that production will never have.

The fix is for the historical computation to filter on **when the event arrived**, as well as when it happened:

```sql
WHERE e.event_time  <= p.ts
  AND e.received_at <= p.ts     -- could we have known it then?
```

### Cause 2: different defaults

`account_age_days` is null in training and 0 in production.

This customer signed up four minutes before the payment, and the accounts table hadn't synced. **The Python training code left the value missing. The Java serving code did this:**

```java
int ageDays = features.getOrDefault("account_age_days", 0);
```

To the gradient-boosted model, **missing and zero are completely different inputs.** It had learned a sensible rule for missing and a different one for zero, and in production it never once saw missing.

One line, written by someone being careful. The fix is from step 3: **the default belongs in the feature definition, and both paths take it from there.**

### Cause 3: two clocks

`spend_today` is ₹1,200 in training and ₹49,200 in production.

The payment was at 02:14 in India. **The training job ran in Spark with the session timezone set to UTC**, where it was 20:44 on the previous day, and "today" meant a different 24 hours. The serving code used IST.

```
IST   8 Dec ────────────────┃ 9 Dec  02:14  ← payment
UTC   8 Dec  20:44  ← payment ┃ 9 Dec
```

Every payment between midnight and 5:30 am IST had the wrong value in training. **Which is when most of the fraud happens.**

### The pattern

Put the three side by side and they have one shape, which is the summary of the step: **two code paths disagree**, and late events and different defaults teach the model things it never sees.

And none of them produces an error. **That is what makes skew dangerous.** There is no exception, no failed test and no alert. There is a number that is a bit different, and a model that is quietly worse.

The usual suspects, as a checklist:

| Source of skew | Example |
|---|---|
| **Late data** | Training includes events that hadn't arrived at prediction time |
| **Defaults** | Null in one path, 0 in the other |
| **Time** | UTC against IST. `>` against `>=` on a window |
| **Reimplementation** | SQL for training, Java for serving |
| **Joins to current state** | Training uses the merchant's category today. It was different in March |
| **Rounding and units** | Paise in one path, rupees in the other |
| **Stale values** | The stream job was 20 minutes behind in production. History shows no lag at all |

The last one is particularly sneaky, **because the history was written correctly and production was still wrong.**

### How to find it on purpose

Imran's technique, printing both values for the same event, shouldn't require an incident. **Automate it.** Sample production predictions, recompute their features through the training path a day later and compare:

```python
async def skew_report(day: date, n=50_000):
    served = await log.sample_predictions(day, n)
    offline = await features.history(served.rows, names=served.names)

    for f in served.names:
        a, b = served.col(f), offline.col(f)
        bad = (~isclose(a, b, equal_nan=True)).mean()
        metrics.gauge("feature.skew", bad, feature=f)
        if bad > 0.01:
            alert(f"{f}: {bad:.1%} of values differ between paths")
```

```
skew report, 17 Dec

account_age_days    4.2%   ██████  ◀── alert
attempts_5m         2.9%   ████    ◀── alert
merchants_90d       0.1%   ▏
avg_amount_90d      0.0%
```

With that running daily, **the four days of detective work become a morning.**

### But there is a better answer

Everything in this step has been about making two computations agree. **Step 5 asks a more radical question: what if there weren't two?**

### Reading the diagram

One box has appeared: **training**, reading from offline history. **Put your finger on the two different paths by which a value of `attempts_5m` can reach a model: one that ends at the model server and one that ends at training.** Skew is any way in which those two journeys can produce different numbers. Name one for each cause in this step.

### What an interviewer will push on

*"A model performs well offline and much worse in production. How do you debug it?"* I'd check for training-serving skew first: take real predictions, recompute their features with the training pipeline and diff against what was served. Common causes are events that arrived late, different defaults for missing values, timezone or window boundary differences and joins to current instead of historical state. Then I'd make that comparison a daily automated check.

> **New words**
> - **Training–serving skew:** a difference between the feature values a model is trained on and those it receives in production.
> - **Late-arriving data:** events that reach the system some time after they occurred.

### Check yourself

**1. A feature is "orders in the last hour". An order placed at 10:58 reached the server at 11:05. What value should a training example at 11:00 see?**
A count that excludes it. At 11:00 the system didn't know about the order, so a prediction made then couldn't have used it.

**2. A model's offline and online accuracy diverged only for predictions made between midnight and 5:30 am IST. What would you suspect?**
A timezone mismatch between the two feature paths, such as UTC in training and IST in serving, affecting features that depend on the calendar date.

## 5
### Stop reconstructing

Look back at what step 4 was trying to do. A week after a payment happened, **we were working very hard to calculate what the features must have been at that moment.** Filter by arrival time, match the defaults, get the timezone right, hope the stream job wasn't lagging.

But there was a moment when nobody had to calculate anything. **At 02:14:07 on 9 December, the exact values were sitting in memory in the fraud service, about to be passed to the model.**

So write them down.

### The whole idea

```python
async def score(payment: Payment) -> Decision:
    x = await features.get(payment, names=FRAUD_V7)
    p = model.predict(x)

    log.write_async({
        "prediction_id": payment.id,
        "ts": now(),
        "model": "fraud-v7",
        "features": x,            # ◀── exactly what the model saw
        "score": p,
    })

    return decide(p)
```

Six added lines. **And then train the next model on that log.**

Go through the three bugs from step 4 and see what happens to each:

| Bug | With reconstruction | With logging |
|---|---|---|
| Late events, so production saw 6 and history says 9 | Must model arrival times | **The log says 6.** Because it was 6 |
| Null in training, 0 in serving | Must align two defaults | **The log says 0.** The model will learn from 0 |
| UTC against IST | Must find and fix | **The log says ₹49,200.** Whatever clock was used |
| The stream job was 20 minutes behind | **Essentially unrecoverable** | **The log has the stale value** |

That is the callout on this step: **logged values cannot disagree with production.** They *are* production. Even the bugs are faithfully reproduced, which sounds odd and is exactly right: a model trained on what it will actually receive performs as predicted.

### It is like a CCTV recording

You can reconstruct what happened in a shop on Tuesday from receipts, stock levels and the staff's memories. It takes skill and you will get details wrong. **Or you can watch the recording.** Logging served features is installing the camera.

### Join the outcome later

There is one more piece. **A training example needs a label: was it fraud?** At 02:14, nobody knows. Kavya disputes the charge eleven days later.

So the two halves are written at different times and joined by id:

```
9 Dec 02:14   log   p_99120   features {...}   score 0.31
                                                  │
20 Dec        dispute filed for p_99120           │
              label  p_99120   is_fraud = true    │
                                                  ▼
training row         p_99120   features {...}   is_fraud = true
```

```sql
SELECT l.features,
       coalesce(d.is_fraud, false) AS label
FROM   prediction_log l
LEFT JOIN disputes d ON d.payment_id = l.prediction_id
WHERE  l.ts < now() - interval '60 days';   -- give labels time to arrive
```

The `WHERE` clause matters. **A payment from yesterday with no dispute isn't a legitimate payment yet. It is an unknown.** Training on recent rows as negatives teaches the model that new kinds of fraud are fine. Wait out the dispute window.

### What to log

More than the features, since this record will answer questions for years:

```json
{
  "prediction_id": "p_99120",
  "ts": "2026-12-09T02:14:07.212+05:30",
  "model": "fraud-v7",
  "feature_set": "FRAUD_V7",
  "features": {"attempts_5m": 6, "account_age_days": 0},
  "feature_ages_ms": {"attempts_5m": 4100},
  "defaulted": ["account_age_days"],
  "score": 0.31,
  "decision": "approve"
}
```

`feature_ages_ms` says how stale each value was. `defaulted` distinguishes *this was really 0* from *we had nothing and used 0.* And when Kavya's bank asks why a payment was approved, **this row is the answer.**

### Without slowing anything down

The write must not be on the critical path. **It is handed to a local buffer and shipped asynchronously**, through the event log to object storage:

```python
class AsyncLog:
    def __init__(self, maxsize=100_000):
        self.q: asyncio.Queue = asyncio.Queue(maxsize)

    def write_async(self, row: dict) -> None:
        try:
            self.q.put_nowait(row)
        except asyncio.QueueFull:
            metrics.increment("feature_log.dropped")   # never block a payment
```

If the logging pipeline is down, **payments keep flowing and a counter goes up.**

### What it costs

```
4,000 predictions/s × 150 features × ~15 B  ≈  9 MB/s
                                            ≈  780 GB a day raw
compressed, columnar                        ≈  90 GB a day
18 months on object storage                 ≈  50 TB ≈ ₹90,000 a month
```

For high-volume systems such as ad ranking, where a single request scores hundreds of items, teams log a **sample**, a few per cent, which is still millions of rows a day.

### What it doesn't solve

This is a strong answer, and an interviewer will be more impressed if you know its limits:

- **A new feature has no logged history.** You want to try `ip_distinct_cards_1h` today, and no prediction ever fetched it. Options: **start logging it now and wait** a few weeks, or backfill it through the offline path, with all of step 4's care
- **Logged data reflects the current system's decisions.** Declined payments never get a dispute, so you don't know whether they were fraud. That is a sampling problem, and logging doesn't fix it
- **It includes bugs.** If a feature was broken for a week, the log faithfully contains a week of broken values. Those days may need excluding

So mature platforms keep both: **point-in-time history for exploring new features, and logged values for training what ships.**

### Reading the diagram

No new boxes. **Find the arrow from the model server to offline history labelled "served values": this step is that arrow.** Trace a training example along it, and compare with the route the same example would take from the event log through the batch job. Then say which of the three bugs from step 4 can occur on each route.

### What an interviewer will push on

*"How do you eliminate training-serving skew?"* Log the feature vector at prediction time and train on it, joined later with the outcome by prediction id. The training input is then byte-identical to the serving input, including late data, defaults and staleness. I'd wait for labels to mature before using rows and keep point-in-time backfills for features that are too new to have logs.

> **New words**
> - **Feature logging:** recording the exact feature values used for each prediction at the time it is made.
> - **Label delay:** the time between a prediction and the arrival of its true outcome.

### Check yourself

**1. Why shouldn't yesterday's undisputed payments be used as negative examples?**
Disputes can take weeks to arrive, so some of those payments are fraud that hasn't been reported yet. Labelling them legitimate teaches the model the wrong thing.

**2. A data scientist wants to evaluate a feature that has never been computed in production. Can logged features help?**
Not directly, since it was never served. Either backfill it with a point-in-time computation or start computing and logging it and wait.

## 6
### The bill

A year in, the platform is a success. **Every team wants their features in real time.** There are 640 streaming features. Then finance forwards a number: the feature platform costs ₹2.3 crore a month, and it has tripled.

Meera, who runs the platform, does something simple and slightly unpopular. **For each streaming feature, they ask: what happens to the model if this is computed once a day instead?**

### A real-time feature is expensive

It helps to see why the cost differs so much. Take one feature each way:

```
merchants_90d, BATCH
  a job that runs 25 minutes a day on shared machines
  if it fails at 1 am, it is re-run at 7 am
  ≈ ₹4,000 a month

merchant_txns_10s, STREAMING
  machines running 24 hours, sized for the peak
  state for 2 million merchants in memory, checkpointed
  a write to the online store on every change: 60,000 a second
  an engineer on call for it, at night
  ≈ ₹1,60,000 a month
```

**Forty times the price**, before counting the engineer's sleep.

### Measure what it buys

The question *does freshness help?* has an empirical answer. **Train the model twice: once with the feature as it is, and once with the feature artificially made a day old.** Compare.

The logged data from step 5 makes this cheap, since you can replace a column with its stale version and retrain:

```python
def freshness_value(feature: str, data, delay: timedelta) -> float:
    fresh = evaluate(train(data.train), data.test)

    stale = data.with_column(
        feature, data.value_as_of(feature, lag=delay))
    aged = evaluate(train(stale.train), stale.test)

    return fresh.recall_at_fpr(0.01) - aged.recall_at_fpr(0.01)
```

Meera runs it on the twenty most expensive streaming features for the fraud model:

```
fraud caught at a 1% false alarm rate

feature                     fresh   1 hour   1 day   cost/month
──────────────────────────  ─────   ──────   ─────   ──────────
attempts_5m                 91.2%   78.4%    74.1%   ₹1.4 lakh   keep
device_distinct_cards_24h   91.2%   84.9%    80.3%   ₹1.9 lakh   keep
merchant_txns_10s           91.2%   91.1%    90.8%   ₹1.6 lakh   ✗
card_avg_amount_30d         91.2%   91.2%    91.1%   ₹2.2 lakh   ✗ → batch
user_city_changes_1h        91.2%   90.1%    88.7%   ₹0.9 lakh   keep
ip_first_seen               91.2%   91.0%    89.9%   ₹0.7 lakh   → hourly
```

Read the first row and the fourth together. **`attempts_5m` loses seventeen points when it is a day old.** It is the reason the streaming platform exists. **`card_avg_amount_30d` loses a tenth of a point**, and costs more. Somebody made it real-time because real-time sounded better.

That is the summary of the step: **keep the fresh path for features that measurably help.**

### Turn it into money

For the ones in between, the decision is arithmetic. `user_city_changes_1h` adds 2.5 points over a daily version:

```
fraud attempted per month           ₹40 crore
2.5 points of it                    ₹1 crore caught
cost of keeping it streaming        ₹90,000

keep it, without a second thought
```

And for a recommendation model in the same company, a feature that adds 0.02% to click-through at the same price would be cut. **The same freshness can be essential for one model and waste for another.**

### There are more than two speeds

The choice isn't binary, and the table already hinted at it:

| Tier | Freshness | Mechanism | Relative cost | For example |
|---|---|---|---:|---|
| **Request** | Instant | Computed from the request itself | ~0 | Amount, hour of day |
| **Streaming** | Seconds | Always-on processor | 40× | Attempts in 5 minutes |
| **Micro-batch** | Minutes | A job every 15 minutes | 6× | First time this IP was seen |
| **Daily** | A day | Nightly job | 1× | Average spend over 90 days |
| **Static** | Months | Loaded occasionally | ~0 | Merchant category |

The first row is worth remembering in a design discussion. **Some "real-time features" need no platform at all.** *Is the amount more than ten times this card's average?* is a daily feature divided into a number that arrived with the request.

```python
x["amount_vs_usual"] = payment.amount / max(f["avg_amount_90d"], 1.0)
```

### On-demand, sometimes

A related lever. **A feature that is needed for only 2% of predictions shouldn't be maintained continuously for 40 million cards.** Compute it when it is asked for, for example only for payments above ₹25,000, and cache it briefly. The trade is latency on those requests against the cost of keeping it warm for everyone.

### Make the cost visible

The lasting fix is organisational. **Features became expensive because asking for real time was free for the person asking.** So the platform shows each team its own bill, next to what it gets for it:

```
team: growth            this month

streaming features   112    ₹41 lakh
  used by a live model  38
  used by NOTHING       74    ₹26 lakh   ◀──
batch features       203    ₹ 6 lakh
```

**Seventy-four features that no model reads**, left behind by experiments that ended. They are deleted that week, which is possible only because the platform knows who reads what. Step 7 returns to that.

After the review, the bill is ₹95 lakh a month, and fraud recall hasn't moved.

### Reading the diagram

The boxes are unchanged, and now read them as a price list. **Which box would you guess is most expensive per feature, and which cheapest?** Then take `card_avg_amount_30d` and move it: say which box it leaves, which it enters and what Kavya's payment at 2:14 am notices about the change.

### What an interviewer will push on

*"Should all features be computed in real time?"* No. Streaming is often tens of times more expensive and much harder to operate. I'd measure the value of freshness by evaluating the model with the feature artificially delayed, keep real-time only where that costs meaningful accuracy and use micro-batch, daily or request-time computation otherwise. I'd also attribute cost to owning teams and delete features no model reads.

> **New words**
> - **Micro-batch:** processing data in small scheduled batches, typically every few minutes.
> - **On-demand feature:** a feature computed at request time instead of being maintained in advance.
> - **Ablation:** measuring a component's contribution by removing or degrading it.

### Check yourself

**1. A streaming feature costs ₹2 lakh a month. Making it an hour stale changes model accuracy by nothing measurable. What do you do?**
Move it to a micro-batch or daily job and reclaim most of the cost, confirming with an experiment if the model is important.

**2. A model needs "distance between the delivery address and the current GPS location". Does it need a streaming pipeline?**
No. It can be computed from values that arrive with the request and a stored address.

## 7
### Everything is green

On a Wednesday, the fraud model starts declining one payment in nine. Normal is one in two hundred. **Support has 4,000 calls by lunchtime.**

The dashboards say: stream job running. No errors. No lag. Online store healthy. Model server p99, 31 ms. **Every system is fine.**

The cause took three hours to find. On Tuesday night, the payments team shipped a change to their events: **`amount` is now in paise instead of rupees.** The stream job read it without complaint, and `spend_today` for every customer in the country became a hundred times larger.

That is the summary of this last step: **a healthy job can emit nonsense.**

### Monitor the values

Ordinary monitoring watches whether programs are running. **A feature platform must also watch whether its numbers make sense**, because a wrong number looks exactly like a right one to every piece of software that touches it. There are three things to alert on, and the summary names them.

### 1. Staleness

*Is this value as recent as it should be?* A stream consumer gets stuck on one partition, and **for an eighth of all cards, `attempts_5m` stops changing.** It still returns a number. The number is from four hours ago.

Every value in the online store carries the time it was computed, from step 3, so this is checkable on read:

```python
def check_freshness(name: str, computed_at: float) -> None:
    age = now() - computed_at
    metrics.histogram("feature.age_s", age, feature=name)
    if age > defs[name].max_age_s:
        metrics.increment("feature.stale", feature=name)
```

Each feature declares its own limit, because four hours is catastrophic for one and unremarkable for another.

### 2. Missing rate

*How often did we have no value and use the default?*

```
device_distinct_cards_24h, share of requests defaulted

Mon   ▏ 0.8%
Tue   ▏ 0.9%
Wed   ████████████████████ 71%   ◀── app release renamed device_id
```

An app update renamed a field, the join stopped matching **and the model was told that 71% of phones have tried zero cards today.** To a fraud model, that is very reassuring. Nothing errored, because returning the default is what the code is meant to do. **A jump in the default rate is one of the highest-value alerts you can have.**

### 3. Distribution shift

*Do the values look like they usually do?* This is the one that catches paise. **Compare the distribution of each feature now with the same hour last week.**

A common measure is the population stability index. Bucket the values and compare the shares:

```python
def psi(expected: np.ndarray, actual: np.ndarray, bins=10) -> float:
    edges = np.quantile(expected, np.linspace(0, 1, bins + 1))
    edges[0], edges[-1] = -np.inf, np.inf
    e = np.histogram(expected, edges)[0] / len(expected) + 1e-6
    a = np.histogram(actual, edges)[0] / len(actual) + 1e-6
    return float(np.sum((a - e) * np.log(a / e)))

# < 0.1 stable   0.1–0.25 look at it   > 0.25 something changed
```

On that Tuesday night, `spend_today` would have scored about **8.** An alert at 11:20 pm, to the owner, saying *spend_today: median ₹640 → ₹64,000.* **A person reads that and knows in four seconds.**

Compare against the same hour of the same weekday, or Diwali and Sunday mornings will page you for existing.

### Catch it before it is served

Alerts tell you after the fact. **For the worst cases, stop bad values at the door.** A batch job's output is validated before it is loaded into the online store, and if it fails, **yesterday's values stay:**

```python
def publish(table: str, staged: Table) -> None:
    checks = [
        rows_within(staged, previous(table), pct=0.10),
        null_rate_below(staged, 0.05),
        psi_below(staged, previous(table), 0.25),
    ]
    failed = [c for c in checks if not c.ok]
    if failed:
        alert(f"{table} not published: {failed}")
        return                       # keep serving yesterday's
    swap(table, staged)
```

Day-old correct values are far better than fresh wrong ones.

And upstream, the paise incident has a more direct defence: **a schema for each event, with the unit in it, and a change to it requires the consumers' approval.** A field called `amount_paise` could not have been misread.

### Who uses this?

Now the second callout: **know which models use a feature before anyone changes it.**

Put yourself in the position of an engineer who thinks `account_age_days` should count from verification instead of from signup, which is arguably more correct. **Is it safe to change?** They have no idea. It is read by eleven models owned by six teams, and each was trained on the old meaning.

So the platform records lineage, automatically, from the feature sets models request:

```
$ features who-uses account_age_days

account_age_days  (owner: identity, v1)
├── fraud-v7            risk          LIVE   importance: high
├── credit-limit-v3     lending       LIVE   importance: high
├── kyc-priority-v2     compliance    LIVE
├── offer-ranker-v11    growth        LIVE
└── 7 more

changing this definition would affect 11 live models in 6 teams
```

And the consequence for process: **a feature's meaning is never changed in place.** Publish `account_age_days_v2` alongside, let each model move when it has been retrained and validated, and delete v1 when the list above is empty. It is API versioning, and features are an API.

### When the platform itself fails

One last design question, which interviewers like: **the online store is unreachable for ten minutes. What does the fraud service do?**

It can't simply fail, since that means no payments. So it is decided in advance, per model:

| Situation | Behaviour |
|---|---|
| One feature missing | Use its declared default. Count it |
| Store slow | 10 ms timeout, then defaults |
| Store down | **A simpler model that uses only request-time features, plus rules**: hard limits on amount and velocity |
| Feature values clearly corrupt | A switch to pin that feature to its default, **in seconds, without a deploy** |

The last row is what would have ended Wednesday's incident at 9 am instead of noon.

### The whole answer, in one minute

> "Features are defined once and computed from an event log, in batch by default and in a stream where freshness measurably helps. An online store serves latest values in milliseconds and an offline history supports point-in-time joins. To avoid training-serving skew I log the exact vector used for each prediction and train on that. In production I alert on staleness, default rate and distribution shift, gate batch publishes, track which models read each feature and have a fallback when the store is down."

### Reading the diagram

The finished platform. **Introduce the paise bug at the leftmost box and walk it to the right. Name each box it passes through without any error being raised.** Then say where you would have put the first alarm, and what its message would have said.

### What an interviewer will push on

*"How do you know your features are correct in production?"* Monitor the data as well as the jobs: age of each value against its freshness target, the rate at which defaults are used and distribution shift against the same period last week. Validate batch outputs before publishing them, keep lineage from features to models so changes are versioned and give operators a switch to pin a bad feature to its default.

> **New words**
> - **Distribution shift:** a change in the statistical spread of a feature's values over time.
> - **Lineage:** a record of where data comes from and what depends on it.
> - **Kill switch:** a control that disables or neutralises a component quickly without a deploy.

### Check yourself

**1. A feature job shows no errors and no lag, and the share of requests receiving its default value jumped from 1% to 60%. Give a plausible cause.**
An upstream change, such as a renamed field or a changed id format, has broken the key or join, so lookups no longer match and the default is returned.

**2. You want to fix the definition of a feature used by nine live models. How?**
Publish it as a new version alongside the old one, migrate each model after retraining and validating it and retire the old version once nothing reads it.

**3. The online feature store is down. Name a reasonable behaviour for a payments fraud check.**
Fall back to a simpler model using only request-time inputs together with conservative rules, such as amount and velocity limits, with an alert. Neither approving everything nor declining everything is acceptable.
