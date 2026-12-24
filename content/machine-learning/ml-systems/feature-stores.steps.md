## 1
### It was 94% accurate on Friday

A payments company in Bengaluru builds a model to catch fraudulent UPI transactions. A data scientist spends two months on it, in Python, against the data warehouse. **It catches 94% of fraud in testing.**

A backend team then integrates it into the payments service, which is in Java. They deploy it behind a flag, turn it on and compare. **In production, it catches 61%.**

Same model file. Same weights. Nobody made an obvious mistake, and finding the cause takes three weeks. This lesson is about that cause, which is one of the most common serious bugs in production ML, and the piece of infrastructure built to prevent it.

### What a feature is

First, the term. A model doesn't see a transaction. **It sees a list of numbers that somebody computed about the transaction**, and each of those is a **feature.** For this model:

```
a payment of ₹48,000 at 01:12 from Rohit to a new payee

        │  feature computation
        ▼

amount                        48000
hour_of_day                   1
txns_last_1h                  7
avg_amount_last_30d           1250
payee_first_seen_days         0
device_age_days               2
                              ─────
model output                  0.91  probably fraud
```

`txns_last_1h` isn't stored anywhere as such. **Somebody wrote code that counts it.** And that is where the story is.

### Somebody wrote it twice

To train the model, the data scientist needed `txns_last_1h` for 40 million past transactions. They wrote SQL, against the warehouse:

```sql
SELECT t.id,
       COUNT(p.id) AS txns_last_1h
FROM   txns t
LEFT JOIN txns p
  ON  p.user_id = t.user_id
  AND p.created_at >= t.created_at - INTERVAL '1 hour'
  AND p.created_at <  t.created_at
GROUP BY t.id
```

To serve the model, a backend engineer needed `txns_last_1h` for the transaction happening now. They wrote Java, against Redis:

```java
long txnsLastHour = redis.zcount(
    "txns:" + userId,
    startOfCurrentHour(), now());
```

Read them side by side, slowly. **They don't compute the same thing.**

### Find the difference

The SQL counts transactions **in the sixty minutes before this one.** The Java counts transactions **since the top of the clock hour.**

At 01:12, for Rohit, who had a burst of payments starting at 00:20:

```
00:20  00:31  00:44  00:52  00:58  01:05  01:09   01:12
  │      │      │      │      │      │      │       ▲
  ●──────●──────●──────●──────●──────●──────●       now

SQL   "in the last 60 minutes"        →  7
Java  "since 01:00"                   →  2
```

**The model learned that 7 payments in an hour is a strong sign of fraud. In production it is told 2**, which looks perfectly normal, and it lets the ₹48,000 through.

And there were others. The SQL excluded failed transactions and the Java counted them. `avg_amount_last_30d` was in rupees in one and in paise in the other for one merchant category. **Three small differences, and a third of the fraud walked through.**

### This has a name

It is **training–serving skew**: **the features a model is trained on are computed differently from the features it is given in production.** Google's *Rules of Machine Learning*, a document by Martin Zinkevich that is well worth reading, gives it several rules of its own.

What makes it so expensive is how it presents:

| | An ordinary bug | **Skew** |
|---|---|---|
| Exception? | Often | **Never** |
| Tests fail? | Often | **No.** Each implementation passes its own |
| Dashboards? | Errors rise | **All green** |
| Symptom | Something is broken | **The model is "just worse than we hoped"** |
| Time to find | Hours | **Weeks** |

The usual first reaction is to suspect the model, and retrain it. **Retraining fixes nothing**, because the model was never the problem.

### Why it keeps happening

It isn't carelessness, and understanding why tells you what the fix must look like. **The two computations have genuinely different requirements:**

```
TRAINING                          SERVING

40 million rows at once           one user, right now
values as they were last March    values as of this second
hours are fine                    10 milliseconds
SQL on a warehouse                a key lookup
written by a data scientist       written by a backend engineer
```

So it is natural for them to become two programs, by two people, in two languages. **As long as a feature is defined twice, the two definitions will eventually differ.**

### The shape of the fix

Which suggests the answer before any product is named. **Define each feature once, compute it in a way that can feed both uses and serve it from one place.** A system that does this is called a **feature store**, and the rest of the lesson builds one in four pieces: a fast store for serving, a historical store for training, a single definition feeding both and a way to join history without cheating.

### Reading the diagram

Two boxes: a **model service**, and **training, point-in-time join.** They are not connected to anything yet, **and not to each other.** That is the problem, drawn: two consumers of the same features with nothing shared between them. Say which of the two got 7 for Rohit and which got 2.

### What an interviewer will push on

*"A model performs much worse in production than offline. What do you check first?"* Training–serving skew. I'd log the feature vectors at serving time and compare them with what the training pipeline computes for the same events, looking for different windows, filters, units, defaults for nulls and stale values. The structural fix is computing features from one shared definition.

> **New words**
> - **Feature:** a value computed from raw data and given to a model as input.
> - **Training–serving skew:** a difference between how features are computed for training and for production inference.
> - **Feature store:** a system that computes, stores and serves features consistently for training and inference.

### Check yourself

**1. In training, a missing device age was filled with the median, 400 days. In production, it is filled with 0. What will happen?**
Skew. Every device with unknown age looks brand new to the model in production, which for a fraud model may wrongly raise scores.

**2. Would better unit tests of each implementation have caught the clock-hour bug?**
Probably not. Each implementation can be correct by its author's reading. The check that catches it compares the two on the same events, or removes the second implementation.

## 2
### Twelve milliseconds

Start with the serving side, because its constraint is the harshest. A UPI payment is waiting for an answer. **The fraud check has, in total, 50 milliseconds, and fetching the features gets perhaps 12 of them.**

### What can't be done in 12 ms

The obvious implementation is to compute the features when asked:

```sql
SELECT COUNT(*), AVG(amount)
FROM   txns
WHERE  user_id = 8812
  AND  created_at > now() - INTERVAL '30 days';
```

For most users, on a good day, with a good index, this takes 15 ms. **For a tea stall that receives 900 payments a day, it scans 27,000 rows.** And there are six features like it, at 4,000 payments a second, against the database that is also processing the payments.

It doesn't fit, and it would take the primary database down trying.

### So compute before you're asked

The idea is one you use constantly: **move the work from read time to write time.** When a payment happens, update the numbers that depend on it. When the fraud check asks, **the answer is already sitting there.**

```
READ-TIME                      WRITE-TIME

request arrives                payment happens
   │                              │
   ▼                              ▼
scan 30 days of rows           update user 8812's counters
aggregate                      (in the background)
   │                              
   ▼                           request arrives
answer   15–400 ms                │
                                  ▼
                               one GET   ~1 ms
```

### The online store

The place those values sit is called the **online store**, and it is deliberately unsophisticated. **A key-value store, holding the latest value of each feature for each entity.** Redis, DynamoDB or something similar.

```
key                  value
───────────────────  ─────────────────────────────────
user:8812            txns_last_1h          7
                     avg_amount_last_30d   1250
                     distinct_payees_7d    14
                     updated_at            01:11:58

device:f4c9          age_days              2
                     users_seen_on_it      5

payee:merchant@okx   first_seen_days       0
                     reports_last_24h      3
```

Note how it is keyed. **A payment involves a user, a device and a payee, and each is an entity with its own features.** Scoring Rohit's payment is three keys, fetched in one round trip.

### The read path

```python
async def feature_vector(payment):
    pipe = redis.pipeline()
    pipe.hgetall(f"user:{payment.user_id}")
    pipe.hgetall(f"device:{payment.device_id}")
    pipe.hgetall(f"payee:{payment.payee}")
    user, device, payee = await pipe.execute()

    return {
        **user, **device, **payee,
        "amount": payment.amount,            # from the request
        "hour_of_day": payment.at.hour,      # from the request
    }
```

**One pipelined call, about 2 ms.** Notice the last two lines: some features are in the request itself and need no store at all.

### Who fills it

A process consuming the stream of events. **Every completed payment is published to Kafka, and a streaming job updates the affected keys**, typically within a second or two.

```
payment completed
      │
      ▼
   Kafka  ──▶  streaming job  ──▶  online store
                (Flink, or a        user:8812
                 consumer)          txns_last_1h: 6 → 7
```

### How fresh does it need to be?

This is the question that sets the cost, **and the answer is different for each feature.** Ask of each: how wrong does the decision get if this value is stale?

| Feature | If it's a day old | So compute it | Cost |
|---|---|---|---|
| Account age in days | **No effect** | Nightly batch | Low |
| Average amount, 30 days | Negligible | Nightly batch | Low |
| Distinct payees, 7 days | Small | Hourly | Medium |
| **Transactions in the last hour** | **Useless.** The burst is the signal | **Streaming, seconds** | Higher |
| Reports against this payee today | Bad | Streaming, seconds | Higher |

**Streaming everything is expensive and unnecessary.** Most features are fine daily, and a few are worthless unless they are seconds old.

### Operational questions

Once this store is on the path of every payment, it needs the usual answers:

- **What if a key is missing?** A new user has no history. Return an agreed default, **the same default that training uses**, and ideally a flag such as `is_new_user`
- **What if the streaming job falls behind?** Alert on consumer lag, and on the age of `updated_at`. **Stale features produce confident wrong scores with no error**
- **What if Redis is down?** Decide in advance: score with request-only features and a stricter rule set, perhaps. Payments must not stop
- **How big is it?** 50 million users × ~500 bytes is **25 GB.** It fits comfortably in a modest cluster

### It only knows now

Finally, notice what this store is incapable of. Ask it: **what was Rohit's `txns_last_1h` at 01:12 on 3 March?** It has no idea. It holds the current value and overwrote the old one.

That is fine for serving, **and it makes it useless for training.** Which is why there is a second store.

### Reading the diagram

The left side has grown: an **event stream** feeds **streaming jobs, seconds fresh**, which write to an **online store, latest value · ms**, which gives a **feature vector** to the **model service.** Follow one payment of Rohit's from the moment it completes to the moment it changes a fraud score on his *next* payment, and **put a rough time on each arrow.**

### What an interviewer will push on

*"How does a model get its features in 10 ms at serving time?"* They're precomputed and held in a low-latency key-value store keyed by entity, such as user, device and merchant. Streaming jobs update features that need second-level freshness and batch jobs refresh the slow ones. The request does one pipelined read, adds request-time features and uses agreed defaults for missing keys.

> **New words**
> - **Online store:** a low-latency store holding the latest feature values for serving.
> - **Entity:** the thing a feature describes and is keyed by, such as a user or a device.
> - **Freshness:** how recently a feature value was updated relative to when it is used.

### Check yourself

**1. Would you compute "city the user signed up in" with a streaming job?**
No. It essentially never changes. A batch job, or writing it once at signup, is enough.

**2. Fraud catch rate dropped for an hour last night and recovered by itself. The streaming consumer had a lag spike. Explain the link.**
The online store wasn't being updated, so features like transactions in the last hour were stale and looked normal while fraudsters made bursts of payments.

## 3
### The other question

The online store answers *what is true now?* **Training asks a completely different question**, and it is worth hearing it said out loud:

> For each of 40 million past payments: **what were the feature values at the moment that payment happened?**

### Why that is the question

Recall what a training example is. **An input the model would have seen, and the outcome that followed.** If we want the model to learn from the fraud against Rohit on 3 March, we have to show it what the system knew at 01:12 on 3 March.

```
the example we need

  payment     ₹48,000, 3 March 01:12, to a new payee
  features    txns_last_1h          7      ◀── as of 01:12
              avg_amount_last_30d   1250   ◀── as of 01:12
              payee_reports_24h     0      ◀── as of 01:12
  label       FRAUD   (learned 6 weeks later)
```

Look at the third feature. **At 01:12, nobody had reported this payee. By breakfast, forty people had.** If the training row said 40, we would be teaching the model to use information that doesn't exist at decision time.

And today, the online store says that payee has been blocked and has 212 reports. **It can't help us at all.**

### So keep the history

The second store is the **offline store**, and its defining property is that **it never overwrites.** Every value a feature has had, with the time at which it became true:

```
payee_reports_24h  for  merchant@okx

valid_from            value
────────────────────  ─────
2026-02-28 00:00        0
2026-03-03 01:40        3      ◀── first reports, 28 min after
2026-03-03 07:55       41          Rohit's payment
2026-03-04 00:00      118
2026-03-09 10:12      212
```

Now *what was it at 01:12 on 3 March?* has an answer: **0.** You find the latest row at or before that time.

### It looks like an audit table

For a backend engineer, this is a familiar shape. **The online store is the `accounts` table with a balance column. The offline store is the ledger.**

```sql
CREATE TABLE payee_features (
  payee        text        NOT NULL,
  valid_from   timestamptz NOT NULL,
  reports_24h  int         NOT NULL,
  first_seen   date        NOT NULL
);
```

In practice it lives in cheap columnar storage, Parquet files on S3 or tables in BigQuery, Snowflake or a lakehouse, partitioned by date. **It is large and it is read in big scans, which is what those systems are good at.**

### The two, side by side

| | **Online store** | **Offline store** |
|---|---|---|
| Question it answers | What is true **now**? | What was true **then**? |
| Holds | Latest value per key | **Every value, with timestamps** |
| Read pattern | One key, thousands of times a second | **Millions of rows, a few times a day** |
| Latency | ~1 ms | Minutes |
| Size | 25 GB | **Terabytes** |
| Built on | Redis, DynamoDB | Parquet, BigQuery, a lakehouse |
| Used by | The model service | **Training** |
| If it's lost | Rebuild it from the offline store | **A serious problem.** History can't always be recreated |

### What feeds each

Both are written by the same upstream jobs, along two paths:

```
event stream ──▶ streaming jobs ──┬──▶ online store    overwrite
                                  └──▶ offline store   append

warehouse    ──▶ batch jobs     ──┬──▶ online store    overwrite
                                  └──▶ offline store   append
```

**The same computed value goes to both places**, at roughly the same time. In one it replaces the old value and in the other it is added after it. That symmetry is the core of the design, and the next step leans on it.

### Backfilling

A practical situation that will come up in the first month. **A data scientist invents a new feature today**: *number of distinct devices used by this user in the last week.* The offline store has no history for it, and they want to train on a year of data.

So someone runs a **backfill**: compute the feature over the past year from raw events, producing the value it *would have had* at each point in time.

```python
for day in dates(start="2025-12-01", end="2026-12-01"):
    events = warehouse.events(before=day)   # nothing after!
    values = distinct_devices_7d(events, as_of=day)
    offline.append("user_devices_7d", values, valid_from=day)
```

The comment is the dangerous part. **A backfill that accidentally includes events from after `day` manufactures knowledge of the future**, and the model trained on it will look wonderful and fail. You can also only backfill from raw events you kept, **which is a good argument for keeping them.**

### There's a free alternative

Worth knowing, because many teams start here. **Log the feature vector at serving time**, every time the model scores something. Those logs are, by construction, *what the system knew at that moment*, and they are perfect training data with no join at all.

The limitation is the obvious one: **you only have history for features that were already being served.** A new feature starts with none. Mature systems use both: logged features where they exist and backfills for new ones.

### Reading the diagram

The right half of the data layer has appeared: a **warehouse** feeding **batch jobs, daily**, and an **offline store, full history**, sending a **training set** to **training.** Both kinds of job now have arrows into both stores. Trace `payee_reports_24h` changing from 0 to 3 at 01:40 on 3 March: **what happens in the online store, and what happens in the offline one?**

### What an interviewer will push on

*"Why does a feature store have two stores?"* Serving and training ask different questions. Serving needs the latest value for one entity in milliseconds, so an online key-value store. Training needs the values as they were at millions of past moments, so an offline store that keeps every value with a timestamp on cheap columnar storage. The same pipelines write both.

> **New words**
> - **Offline store:** a store of historical feature values with timestamps, used to build training sets.
> - **Backfill:** computing values of a feature for past periods from historical data.

### Check yourself

**1. A team builds training data by joining past payments to the current values in Redis. What is wrong?**
The current values reflect everything that happened since, including the consequences of the fraud. Training needs the values as of each payment's time, from the offline store.

**2. Which store would you be more worried about losing?**
The offline store. The online store can be rebuilt from recent values, while history may be impossible to reconstruct.

## 4
### Write it once

We have two stores and jobs feeding both. **But look back at the original bug and check whether we have actually fixed it.** The data scientist could still write `txns_last_1h` in SQL for the batch job, and the backend engineer could still write it in Java for the streaming job. **We would have two beautiful stores, filled with two different numbers.**

So this step is the one that makes the whole thing work, and it is less about infrastructure than about where a definition lives.

### One definition

**A feature is declared once, in one file, in version control. Everything that computes it is derived from that declaration.**

Here is what that looks like, in the style of tools such as Feast, Tecton or Chronon:

```python
txns_last_1h = Feature(
    name="txns_last_1h",
    entity="user",
    source="payments.completed",
    where="status = 'SUCCESS'",
    aggregate=Count(),
    window=Sliding(hours=1),
    default=0,
    owner="risk-ml",
    description="Successful payments by this user in the "
                "60 minutes before the event.",
)
```

Read it against the three bugs from step 1:

- *Clock hour or sliding?* **`window=Sliding(hours=1)`.** Decided, once
- *Count failed payments or not?* **`where="status = 'SUCCESS'"`.** Decided, once
- *What if there's no history?* **`default=0`.** Decided, once, for training and serving alike

### Three things are generated from it

From that declaration, the platform produces:

```
                    txns_last_1h
                     (one file)
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
  streaming job      batch job       training join
  live events        backfills       historical
        │                │           lookups
        ▼                ▼                │
   online store     offline store    ◀────┘
```

**Nobody reimplements it.** The data scientist asks for `txns_last_1h` by name when building a training set. The payments service asks for it by name at serving time. Both get the output of the same definition.

### What using it looks like

For the data scientist:

```python
training_set = store.historical(
    events=labelled_payments,
    features=["txns_last_1h", "avg_amount_last_30d",
              "payee_reports_24h"],
)
```

For the service:

```python
vector = store.online(
    keys={"user": 8812},
    features=["txns_last_1h", "avg_amount_last_30d"],
)
```

**Same names, same values.** And notice that the backend engineer no longer writes any feature logic at all.

### Batch and streaming still differ underneath

An honest complication. **Even from one definition, the streaming engine and the batch engine are different code paths**, and they can disagree at the edges: an event that arrives 40 seconds late is in the batch count and was missing from the streaming one at the time.

So **test the equivalence continuously.** It is a small job and it is the best monitoring a feature platform has:

```python
def check_skew(feature, sample=10_000):
    events = serving_log.sample(sample, last="24h")
    served  = [e.features[feature] for e in events]
    offline = store.historical(events, features=[feature])

    mismatched = mean(
        abs(s - o) > TOLERANCE
        for s, o in zip(served, offline[feature]))
    if mismatched > 0.01:
        alert(f"{feature}: {mismatched:.1%} of served values "
              "differ from offline")
```

**Compare what was served with what training would compute for the same moment.** Had this existed, the fraud team's three weeks would have been an alert on day one.

### What else falls out

Once definitions live in one place, some organisational problems get easier:

| Before | After |
|---|---|
| Five teams each compute *user's average spend*, five ways | **One feature, reused.** The second model that needs it gets it free |
| *"What does `risk_score_2_final` mean?"* | A description and an owner in the file |
| Someone changes a filter and three models shift | **A pull request**, reviewed, with the models that use it listed |
| *"Which models use the device fingerprint? Legal is asking"* | A query |

A change in meaning should be **a new version**, `txns_last_1h_v2`, served alongside the old one until the models using it have been retrained. **Silently changing a feature under a trained model is skew again, self-inflicted.**

### The simplest version of this idea

You don't need a platform to get the central benefit, and saying so is a good interview answer. **If one team has one model, a shared library with a single function that both the training job and the service call removes most skew:**

```python
def txns_last_1h(payments, as_of):
    start = as_of - timedelta(hours=1)
    return sum(1 for p in payments
               if p.status == "SUCCESS"
               and start <= p.at < as_of)
```

Note `as_of` as a parameter. **Serving passes now. Training passes the historical moment.** That small signature choice is most of the idea.

### Reading the diagram

The change line says **+ shared feature definitions**, and the boxes haven't moved. That is apt: this step added no infrastructure to the picture. **Point to the two job boxes and say what is now true of the code inside them that wasn't true before.** Then describe the alert from the skew check: which two boxes' outputs is it comparing?

### What an interviewer will push on

*"How do you guarantee training and serving use the same features?"* Define each feature once, declaratively or as shared code, and derive both the online computation and the historical one from it. Version changes, and verify continuously by comparing logged serving values with offline values for the same events. For a single model, a shared function with an as-of parameter may be all that's needed.

> **New words**
> - **Feature definition:** the single specification of how a feature is computed, including source, filters, window and defaults.
> - **Feature versioning:** publishing a changed computation under a new version so existing models keep their inputs.

### Check yourself

**1. A team wants to change `avg_amount_last_30d` to exclude refunds. Four models use it. How should this ship?**
As a new version of the feature, served alongside the old one. Each model moves to it when it has been retrained and evaluated on the new values.

**2. Why does the helper function take `as_of` instead of calling `now()` inside?**
So the same code can compute the value for a past moment during training and for the present during serving. Calling `now()` would give training the wrong window.

## 5
### The model that could see the future

One last problem, and it is the subtlest in the lesson. It produces a result that feels wonderful for about two weeks.

The fraud team builds a new model on the feature store. **It catches 99.4% of fraud in evaluation.** The previous best was 94. There is talk of a company-wide demo. It goes live and catches 58%.

### The join

Somebody built the training set with a join that looks completely reasonable:

```sql
SELECT p.*, f.reports_24h
FROM   payments p
JOIN   payee_features f
  ON   f.payee = p.payee
 AND   DATE(f.valid_from) = DATE(p.created_at)
```

*Get the payee's features from the day of the payment.* **Read it with Rohit's payment in hand.**

```
3 March
─────────────────────────────────────────────────────▶ time
     01:12              01:40           07:55
       │                  │               │
   Rohit pays         3 reports       41 reports
   the fraudster       filed           filed
       │                                  │
       └───── the join gave this row ─────┘
              reports_24h = 41
```

The payment was at 01:12. **The join matched on the date, and picked up a value from 07:55, nearly seven hours after it.** That value is 41 *because the payment was fraud*: it counts the victims reporting it.

So the model learned a superb rule: **if the payee has dozens of reports, it's fraud.** In production, at the moment of the payment, that number is 0. **The model is looking for something that won't exist for another seven hours.**

This is **leakage**: information from after the prediction moment getting into the training inputs.

### The correct join

The rule is short:

> **For each example, use the latest value of each feature from strictly before the moment of the event.**

This is called a **point-in-time join**, or an *as-of* join.

```sql
SELECT p.*, f.reports_24h
FROM   payments p
LEFT JOIN LATERAL (
    SELECT reports_24h
    FROM   payee_features
    WHERE  payee = p.payee
      AND  valid_from < p.created_at      -- before the event
    ORDER  BY valid_from DESC             -- the latest such
    LIMIT  1
) f ON true
```

For Rohit's payment this returns **0**, which is the truth as it stood at 01:12.

### By hand

It is worth doing one on paper, since this is a popular whiteboard question:

```
feature history                 events to label

time   reports                  time   which value?
00:00     0                     01:12  →  0    (00:00 row)
01:40     3                     01:50  →  3    (01:40 row)
07:55    41                     07:54  →  3    (01:40 row)
                                07:56  → 41    (07:55 row)
```

Look at 07:54. **One minute before the value became 41, the answer is still 3.** You always look back, never forward and never to the nearest.

In pandas, it is one function:

```python
import pandas as pd

train = pd.merge_asof(
    payments.sort_values("created_at"),
    history.sort_values("valid_from"),
    left_on="created_at", right_on="valid_from",
    by="payee",
    direction="backward",
    allow_exact_matches=False,
)
```

`direction="backward"` is the whole idea in one argument. **A feature store's `historical()` call does this for every feature, so that nobody has to remember to.**

### A second, quieter leak

One refinement that separates people who have run this in production. `valid_from` should be **when the value became available to the serving system**, and not when the event happened.

```
report filed by a victim          01:40:00
streaming job processes it        01:40:45
value visible in online store     01:40:46

a payment at 01:40:30 saw reports = 0 in production,
whatever the event timestamps say
```

If training joins on event time and serving lags by 45 seconds, **training sees slightly fresher data than production ever will.** For most features it doesn't matter. For fraud, where the first minute is everything, it can. Record the time of availability.

### How to smell leakage

You won't always spot it in SQL, so know the symptoms:

- **Results that are too good.** A jump from 94% to 99.4% from one new feature deserves suspicion before celebration
- **One feature dominates** the model's feature importances
- **A large gap between offline and online** performance from day one
- **A feature that is partly caused by the outcome**: reports, refunds, account closures, support tickets

The last is the best question to ask in review: ***could this value be different because the thing we are predicting happened?***

### Do you need a feature store at all?

The callout on this step is the judgement to finish on: **a store is worth it when many models share features. One model may not need it.**

| Situation | Reasonable choice |
|---|---|
| One model, batch predictions, nightly | **A SQL pipeline with a correct as-of join.** No store |
| One model, online, a dozen features | A shared feature function, Redis and logging of served vectors |
| **Several teams, many online models, shared entities** | **A feature store**, bought or open source |
| You're not sure yet | Log served features from day one. It keeps every option open |

A feature store is a platform with a team attached. **The ideas, one definition and point-in-time correctness, are needed at every size. The product isn't.**

### The whole answer, in one minute

> "A feature store exists mainly to prevent training–serving skew. Features are defined once. Streaming and batch jobs compute them into an online key-value store, holding the latest values for millisecond reads at inference, and an offline store, holding the full timestamped history for training. Training sets are built with point-in-time joins so each example sees only values available before the event, otherwise the model leaks the future. I'd monitor served against offline values, and I'd only introduce a full platform when several models share features."

### Reading the diagram

The complete system, and now the label on the training box makes sense: **training, point-in-time join.** For the last time, run Rohit's payment through everything: **how the features for it were served at 01:12, and how the same payment becomes a correct training row six weeks later when the fraud is confirmed.** If both halves produce the same numbers, the system works.

### What an interviewer will push on

*"What is a point-in-time join and why does it matter?"* When building a training set, each example is joined to the most recent feature values available strictly before that example's timestamp. A naive join, for instance on date, can pull in values from after the event, such as fraud reports caused by the fraud itself. The model then looks excellent offline and fails in production.

> **New words**
> - **Point-in-time (as-of) join:** a join that matches each event with the latest value recorded before the event's time.
> - **Label leakage:** information derived from the outcome appearing in the model's input features.

### Check yourself

**1. A churn model uses "number of support tickets in the month of cancellation" and scores 98% offline. What do you suspect?**
Leakage. The month includes time after the prediction point, and tickets may be raised because the customer is cancelling. Use tickets from a window that ends before the prediction time.

**2. Feature history has values at 09:00 = 5 and 12:00 = 9. What value should a training example at 11:59 receive?**
5, the latest value before 11:59, even though 12:00 is nearer.

**3. A startup with one fraud model and two engineers asks whether to adopt a feature store. Your advice?**
Not yet. Share one feature module between training and serving, build training sets with as-of joins and log served feature vectors. Revisit when more models need the same features.
