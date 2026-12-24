## 1
### An auction that lasts 100 milliseconds

Divya opens a cricket scores app in Pune. Between the scorecard and the commentary there is a space for one ad. **In the time it takes the page to render, a few thousand advertisers compete for that space, a winner is chosen and a price is set.** It happens perhaps 200,000 times a second across the app's users.

This lesson designs the model at the centre of that. It is a classic ML system design question, asked constantly at companies with ads, and it has one idea that makes it different from every ranking problem you may have seen. We'll get to that idea in this step.

### How the money works

You need one piece of business knowledge. **Most advertisers pay per click.** They say: *I'll pay ₹12 if someone taps my ad.* If nobody taps it, the app earns nothing.

Now two advertisers want Divya's ad slot:

```
                     bid per click
A  luxury car            ₹90
B  cricket bats          ₹12
```

Who should get it? The obvious answer is A, who bids far more. **But Divya is a college student reading a cricket app.** The chance that they tap a luxury car ad is perhaps 1 in 2,000. The chance they tap the bat is 1 in 40.

```
expected earnings = bid × probability of a click

A   ₹90  ×  0.0005   =  ₹0.045
B   ₹12  ×  0.025    =  ₹0.300     ◀── wins, by 6×
```

**B wins, earning the app nearly seven times as much, and showing Divya something they might want.** So the auction ranks ads by `bid × p(click)`, and the bid is known. **The only unknown is the probability.** Predicting it is the whole ML problem.

That probability has a name, **click-through rate**, CTR, and the model is called a CTR model, or pCTR for *predicted*.

### The idea that makes this problem different

In most recommendation systems, you sort by the model's score and only the order matters. If every score were doubled, nothing would change.

**Here the score is multiplied by money, so the actual value matters.** Suppose the model ranks ads in the right order and says the bat's click probability is 0.05 when it is really 0.025:

- The auction believes the bat is worth ₹0.60 when it is worth ₹0.30, **and it beats ads that would really have earned more**
- An advertiser who pays per impression based on that estimate is **charged double**
- The revenue forecast that finance is using is wrong by the same factor

So the requirement is stronger than good ranking: **when the model says 2.5%, about 2.5% of such impressions must actually be clicked.** That property is called **calibration**, and it will come back in four of the eight steps. Say it in the first five minutes of the interview.

### Clarify

```
"How many ad requests?"           200k per second at peak
"How many ads in the system?"     2 million active
"Latency?"                        100 ms for the whole auction,
                                  about 20 ms for model scoring
"Priced how?"                     per click
"How common is a click?"          ~1% of impressions
"How fast does the world change?" new campaigns every minute
```

Each answer has a consequence:

| Answer | So |
|---|---|
| 2 million ads, 20 ms | **Can't score them all.** Narrow first. Step 2 |
| Money multiplies the score | **Calibration is a requirement.** Steps 3, 6, 8 |
| 1% click rate | Heavily imbalanced data. Negatives will be sampled. Step 5 |
| Clicks arrive after impressions | **Labels are delayed.** Steps 4 and 7 |
| New campaigns every minute | Features and model must update continuously. Step 5 |

That table is a good thing to have on the whiteboard. It is the outline of the rest of the interview, derived from the requirements.

### The auction does a little more

Ranking by `bid × p(click)` is the core. Two things sit beside it, and naming them shows you know the model has a consumer:

- **Pricing.** The winner usually doesn't pay their full bid. In a second-price style auction they pay just enough to have beaten the runner-up
- **Pacing.** An advertiser with ₹50,000 for the day shouldn't spend it all by 9 am, so their participation is throttled to spread the budget

```python
def run_auction(ads, p_click, pacer):
    ready = [a for a in ads if pacer.allows(a.campaign)]
    ranked = sorted(ready,
                    key=lambda a: a.bid * p_click[a.id],
                    reverse=True)
    if not ranked:
        return None
    win = ranked[0]
    if len(ranked) == 1:
        return win, win.floor_price
    second = ranked[1]
    price = second.bid * p_click[second.id] / p_click[win.id]
    return win, min(price, win.bid)
```

Look at the price line. **The predicted probabilities appear in what the advertiser is charged.** A model error is a billing error.

### The budget

```
whole auction                    100 ms
────────────────────────────────────────
targeting and candidate fetch     20 ms
feature lookups                   15 ms
CTR model, few hundred ads        20 ms
auction, pacing, pricing           5 ms
network and headroom              40 ms
```

### Reading the diagram

Two boxes: an **ad request**, and an **auction, bid × p(click) · pacing.** Read the label on the auction aloud and say which parts of it are already known when the request arrives and which part isn't. **The rest of the diagram will be built to produce that one missing number.**

### What an interviewer will push on

*"What makes click prediction for ads different from ranking a content feed?"* The prediction is multiplied by a bid to rank ads and to set prices, so the absolute probability must be correct, and calibration is a first-class requirement in addition to ranking quality. It also runs under a tight latency budget at very high throughput, with rare positives, delayed labels and a catalogue that changes by the minute.

> **New words**
> - **CTR (click-through rate):** the share of ad impressions that are clicked.
> - **Calibration:** the property that predicted probabilities match observed frequencies.
> - **Impression:** one display of an ad to a user.
> - **Pacing:** controlling how quickly a campaign spends its budget over time.

### Check yourself

**1. Ad X bids ₹40 with a predicted CTR of 1%. Ad Y bids ₹10 with a predicted CTR of 5%. Which wins?**
Y. Its expected value is ₹0.50 against X's ₹0.40.

**2. A model's predictions are all exactly twice the true probabilities. Its AUC is excellent. Is there a problem?**
Yes. Ranking among ads scored by the same model may survive, but prices, forecasts and comparisons with floors or other demand sources are all wrong by a factor of two.

## 2
### Two million ads, twenty milliseconds

Divya's ad request has arrived. **There are two million active ads and 20 milliseconds of model time.** At even 10 microseconds an ad, scoring them all would take 20 seconds, a thousand times over budget.

So before any machine learning, we throw almost all of them away. And the pleasant thing about ads is that **most of the elimination needs no intelligence at all, because the advertisers have told us who they want.**

### Advertisers say who to show it to

Every campaign comes with **targeting** rules. A few real-looking ones:

```
cricket bats        India · age 16–45 · interest: cricket
luxury car          Mumbai, Pune · age 35+ · income: high
Telugu film trailer Andhra Pradesh, Telangana · language: te
baby products       parents of children under 2
JEE coaching        age 15–19 · India
```

Divya's request says: **Pune, 20, English and Marathi, Android, cricket app, 8 pm.** Run down the list. The bats are eligible. The car isn't, on age. The trailer isn't, on state. Baby products, no. JEE coaching, no, by a year.

**This is a filter, and filters are cheap.** Typically it takes two million ads down to a few thousand.

### Do it with an inverted index

The naive implementation checks all two million campaigns' rules on every request, which is again too slow at 200,000 requests a second. **Turn it around, the way a search engine does.** Instead of asking each ad *do you want this user?*, keep a map from each attribute to the ads that accept it:

```
geo:pune          →  {ads 14, 88, 203, 5512, ...}
age:18-24         →  {ads 14, 41, 88, 9031, ...}
interest:cricket  →  {ads 14, 88, 767, ...}
device:android    →  {ads 14, 41, 88, 203, ...}
```

Now a request is a handful of set intersections:

```python
from pyroaring import BitMap

def eligible(req, index):
    result = None
    for dimension, values in req.attributes.items():
        ok = BitMap(index[dimension].get("any", BitMap()))
        for v in values:
            ok |= index[dimension].get(v, BitMap())
        result = ok if result is None else result & ok
        if not result:
            break
    return result
```

Read the two operators. **Within a dimension it is OR** (Pune *or* all of India will do) **and across dimensions it is AND** (right place *and* right age). The `"any"` entry holds ads that don't care about that dimension.

With compressed bitmaps, intersecting sets of millions of ids takes **well under a millisecond.** The whole index fits in memory on every serving machine and is updated as campaigns change.

### Then the other hard filters

A few more cheap checks on what survives:

| Filter | Why here |
|---|---|
| **Budget exhausted** | No point scoring an ad that can't pay |
| **Frequency cap** | Divya has already seen the bat ad five times today |
| **Blocked by the publisher** | The cricket app doesn't run betting ads |
| **Policy** | Age-restricted categories, ads pending review |
| **Format** | A video ad doesn't fit a banner slot |

These are rules, and several are legal or contractual. **They must be exact**, which is another reason they don't belong in the model.

### From thousands to hundreds

After targeting and filters, perhaps 4,000 ads remain. Still too many for the full model in 20 ms. So a **light pre-ranking** step cuts to a few hundred, using something crude and fast:

```python
def shortlist(ads, stats, k=300, explore=20):
    def rough(a):
        return a.bid * stats.smoothed_ctr(a.id)

    top = heapq.nlargest(k - explore, ads, key=rough)
    fresh = [a for a in ads if stats.impressions(a.id) < 1000]
    return top + random.sample(fresh, min(explore, len(fresh)))
```

The score is the same formula as the auction, with **the ad's historical click rate standing in for the personalised prediction.** It costs nothing: a lookup and a multiplication.

And notice `explore`. **A campaign created ten minutes ago has no history**, so on historical CTR alone it would never make the cut, never be shown and never acquire a history. Reserving a few places for new ads is how they get in.

(Larger systems use a small two-tower model here. The rough formula is a perfectly good interview answer, with that mentioned as the upgrade.)

### The funnel, with numbers

```
2,000,000  active ads
     │  targeting: bitmap intersection          < 1 ms
     ▼
    4,000  eligible for Divya
     │  budget, frequency, policy, format         2 ms
     ▼
    2,500
     │  pre-rank: bid × historical CTR            3 ms
     ▼
      300  to the CTR model                      20 ms
     │
     ▼
        1  winner
```

### What can go wrong here

Retrieval bugs are quiet and expensive, since an ad that is wrongly filtered produces no error. It simply earns nothing. Two things to monitor:

- **Fill rate**: the share of requests for which at least one ad survived. A drop means a filter or the index is broken
- **Index freshness**: how long from an advertiser pressing Pause to their ad no longer being served. **If it is an hour, you are spending a paused advertiser's money, and refunding it**

### Why not let the model learn the targeting?

A reasonable question. The model sees Divya's age and would learn that students don't click luxury car ads. Two reasons to keep targeting as rules: **it is a promise to the advertiser**, who is entitled to *never show this outside Maharashtra* with no probability attached, **and it is what makes the model affordable**, by removing 99.8% of the work before it starts.

### Reading the diagram

A new box between the request and the auction: **targeting, millions → 1,000s.** Take Divya's request and name two ads that leave at this box and why. Then answer: **if an advertiser rings to say their new campaign has had zero impressions in three hours, list the places in this box where it could have been dropped.**

### What an interviewer will push on

*"You have millions of ads and a 20 ms model budget. How do you choose what to score?"* Apply advertiser targeting first using an in-memory inverted index with bitmap intersections, then hard filters for budget, frequency caps and policy, then a cheap pre-ranker such as bid times smoothed historical CTR to keep a few hundred, with some slots reserved for new ads. I'd monitor fill rate and index freshness.

> **New words**
> - **Targeting:** the advertiser's rules for which users and contexts an ad may be shown to.
> - **Inverted index:** a map from each attribute value to the set of items that have it.
> - **Frequency cap:** a limit on how many times one user is shown the same ad in a period.

### Check yourself

**1. In the eligibility function, why are values within one dimension combined with OR and dimensions combined with AND?**
An ad targeting Pune or Mumbai should match a user in either, but it must also satisfy the age and interest requirements. Alternatives are OR and separate requirements are AND.

**2. Why reserve some shortlist places for ads with few impressions?**
They have no reliable click history, so a pre-ranker based on history would always exclude them and they would never gather the data needed to compete.

## 3
### Now predict

Three hundred ads have survived, and there are 20 milliseconds. **For each one, the model must answer: what is the probability that Divya taps this ad, here, now?**

### What would you want to know?

Before any model names, think about what information would help a sensible person guess. Take the bat ad and Divya:

| You'd want to know | Feature | Changes |
|---|---|---|
| Is this ad any good? | The ad's CTR over the last hour and last week | **Minutes** |
| Is Divya a clicker? | Their clicks in the last 30 days, by category | Hours |
| Has Divya seen it already? | **Times shown this ad today** | **Seconds** |
| Does it suit this place? | This ad category's CTR in cricket apps | Hours |
| What is the context? | Hour, device, slot position, connection type | Now |
| What is it, exactly? | Ad id, advertiser id, creative id, app id | Never |

That is most of a good answer about features. **Three families: counts of past behaviour, context from the request and ids.**

### Counters carry a lot of the signal

The first four rows are all *counts over a time window*, and in ad systems these are among the strongest features there are. They are maintained by a stream job from impression and click events, and served from a key-value store:

```
key                          value
ad:5512:1h                   impressions 48,210   clicks 1,307
ad:5512:7d                   impressions 6.1M     clicks 141k
user:99031:seen:5512:today   2
cat:sports|app:cricscore:1d  ctr 0.031
```

A click rate from a counter needs **smoothing**, or an ad with one impression and one click claims a CTR of 100%:

```python
def ctr(clicks, imps, prior=0.01, strength=500):
    return (clicks + prior * strength) / (imps + strength)

ctr(1, 1)          # 0.012   one lucky click: ignored
ctr(1307, 48210)   # 0.027   real evidence: believed
```

### Ids, and how a model uses them

The last row is interesting. **`ad_id = 5512` is just a label, yet it is very informative**, since some ads are simply better. There are millions of distinct ids, so the model learns an **embedding** for each: a short vector of numbers, adjusted during training, that comes to summarise how that id behaves.

And because there are more ids than you want rows in a table, and new ones every minute, a common trick is **feature hashing**: hash the id into a fixed number of buckets.

```python
bucket = xxhash.xxh64(f"ad:{ad_id}").intdigest() % 2**22
```

Some ids share a bucket. In practice that costs little and it means memory is bounded.

### Choosing the model

Climb the usual ladder, and say what each rung is for:

```
logistic regression on hashed features
    very fast. naturally well calibrated. the classic
    baseline, and it ran large ad systems for years
         │
gradient-boosted trees
    learns interactions by itself. awkward with
    millions of ids
         │
a neural network with embeddings      ◀── the usual answer today
    DLRM or DCN style. handles ids and interactions.
    needs care with latency and calibration
```

*Interactions* is the word to be able to explain. A cricket bat ad isn't generally clickable and a cricket app isn't generally clicky, **but the two together are.** A plain logistic regression only learns that if someone builds the combined feature by hand. A network with a crossing layer learns it itself.

### The shape of the network

```
 ids                          counts + context
 ad, advertiser, app, user    ctr_1h, seen_today, hour...
         │                            │
   embedding tables              normalise
         │                            │
         └────────────┬───────────────┘
                      ▼
               cross features
              (which pairs matter)
                      │
                   MLP, small
                      │
                   sigmoid
                      ▼
                 p(click) = 0.027
```

The **sigmoid** at the end squeezes the output into the range 0 to 1, so it can be read as a probability.

### Train it on log loss

One choice here follows directly from step 1. **The loss function should reward honest probabilities.** Log loss does: it is minimised when a model that sees a 2.7% situation says 2.7%.

See what it punishes:

```python
import math

def log_loss(p, clicked):
    return -math.log(p if clicked else 1 - p)

def average(p, true_rate=0.027):
    return (true_rate * log_loss(p, True)
            + (1 - true_rate) * log_loss(p, False))

for p in (0.010, 0.027, 0.060):
    print(p, round(average(p), 4))

# 0.01   0.1342
# 0.027  0.1241   ◀── lowest when p is the true rate
# 0.06   0.1361
```

Saying too little costs, saying too much costs and **the minimum is at the truth.** A loss that only rewarded ranking the clicked ad higher would be indifferent between 0.027 and 0.27.

### Fitting 300 ads into 20 ms

Three techniques, all standard:

- **One batched forward pass** for all 300 candidates
- **Compute the user and context part once**, since it is identical for all 300 and only the ad part differs
- **Keep the model small.** A few layers, embeddings in memory, possibly int8 weights. At 200,000 requests a second, every millisecond of model time is a row of servers

```python
def score(req, ads):
    u = model.user_tower(req.user, req.context)       # once
    a = feature_cache.get_many([ad.id for ad in ads]) # one read
    logits = model.head(u.expand(len(ads), -1), a)    # one batch
    return calibrator(torch.sigmoid(logits))
```

Note the last line. **A calibration step is applied after the model**, and steps 5 and 8 explain why it is needed.

### If the model is slow

Ads still have to be served. **On timeout, fall back to the pre-ranker's estimate**, smoothed historical CTR times bid. Revenue per request dips a little, nothing breaks and a counter records how often it happens.

### Reading the diagram

Two boxes have appeared: the **CTR model, calibrated · 20 ms**, and **features + counters** feeding it. Run Divya and the bat ad through them: **name four features fetched, say which one might be only seconds old and give the number that leaves the model and where it goes next.**

### What an interviewer will push on

*"Which model and features would you use for CTR prediction?"* Features are time-windowed smoothed counters for ad, user and context, request context and high-cardinality ids through hashed embeddings. I'd baseline with logistic regression and serve a small neural network with feature crosses, trained on log loss because I need probabilities, batched over a few hundred candidates with shared user computation and a calibration step after it.

> **New words**
> - **Log loss:** a training loss that is minimised by predicting the true probability of each outcome.
> - **Feature hashing:** mapping high-cardinality values into a fixed number of buckets with a hash function.
> - **Feature interaction:** an effect that depends on two or more features jointly.

### Check yourself

**1. An ad has been shown 4 times and clicked twice. With a prior of 1% and a strength of 500, what is its smoothed CTR, roughly?**
(2 + 5) / 504, about 1.4%. The raw 50% is ignored because there is almost no evidence.

**2. Why is log loss a better training objective here than a pure ranking loss?**
The auction multiplies the output by money, so the absolute probability must be right. A ranking loss only constrains the order.

## 4
### Where do the answers come from?

The model was trained on millions of examples like this:

```
(Divya, bat ad, cricket app, 8 pm, seen twice today)  →  clicked
(Divya, phone ad, cricket app, 8 pm, never seen)      →  not clicked
```

**Nobody typed those labels in. They have to be assembled, from two event streams that arrive separately**, and the assembly has more in it than it first appears.

### Two streams

When the auction picks the bat ad, an **impression** event is logged. If Divya taps it, their phone sends a **click** event, later, through a different endpoint.

```
impressions                          clicks

20:00:03  imp_a81  bats   Divya      20:00:41  imp_a81
20:00:09  imp_a82  phone  Divya
20:00:12  imp_a83  loans  Rahul      20:14:55  imp_a83
20:00:15  imp_a84  bats   Sneha
```

Building labels means **joining them on the impression id.** `imp_a81` has a click 38 seconds later: positive. `imp_a83` has one nearly 15 minutes later: positive. `imp_a82` and `imp_a84` have none.

### When is "no click" true?

Here is the question that makes this a streaming problem. **At 20:00:20, what is the label for `imp_a81`?**

No click has arrived. If we wrote *not clicked* now, **we would be wrong, by 21 seconds.** And `imp_a83` would have been wrong for a quarter of an hour.

A negative label is never observed. **It is inferred from a click failing to arrive**, so someone must decide how long to wait. That is the **attribution window.** Look at the data to choose it:

```
clicks received within ... of the impression

 1 minute    ████████████████         81%
 5 minutes   ██████████████████       92%
30 minutes   ████████████████████     99.0%
 6 hours     ████████████████████     99.7%
```

**Thirty minutes catches 99% of clicks.** Waiting six hours buys 0.7% more and makes the training data six hours older. So: *no click within 30 minutes is a negative.*

### The join, as a stream job

```sql
CREATE VIEW labelled AS
SELECT i.imp_id,
       i.features,
       CASE WHEN c.imp_id IS NULL THEN 0 ELSE 1 END AS clicked
FROM   impressions i
LEFT JOIN clicks c
  ON   c.imp_id = i.imp_id
 AND   c.event_time BETWEEN i.event_time
                        AND i.event_time + INTERVAL '30' MINUTE;
```

In Flink or a similar engine this is an **interval join.** It holds each impression in state for 30 minutes, emits a positive if the click turns up and emits a negative when the window closes without one.

How much state is that?

```
200k impressions/s × 1,800 s × ~1 KB  ≈  360 GB
```

Substantial and manageable, partitioned by impression id across a cluster. It is a nice number to be able to produce, and it also argues against a six-hour window, which would be **4 TB.**

### Log the features with the impression

Look again at the query: `i.features`. **The impression event carries the feature values that the model used at auction time.** This is important enough to say explicitly.

The alternative is to join the label first and look up features later, at training time. But by then `ad:5512:1h clicks` **has changed, and includes the very click we are trying to predict.** The model would learn from the answer. That is leakage, and logging features as served rules it out.

### Messy clicks

Real click streams need cleaning before they become labels:

| Problem | Example | Handling |
|---|---|---|
| **Duplicates** | The phone retried and sent the click three times | Deduplicate on impression id |
| **Accidental taps** | Click, and back in 400 ms | Count only clicks with a minimum dwell |
| **Bots** | 9,000 clicks from one data centre IP | **Filter with the invalid-traffic system, before training and before billing** |
| **Never rendered** | The ad was won and the user left before it drew | Count impressions only when viewable |
| **Out of order** | The click event arrives before the impression event | The join must tolerate either order |

The bot row deserves a sentence in an interview. **If fraudulent clicks become positive labels, the model learns that bot-heavy inventory is excellent and bids the company into it.** A label pipeline is an attack surface.

### Position, again

One more subtlety. An ad at the top of the screen is clicked more than the same ad below the fold, because people see it. **So slot position is logged with the impression and used as a training feature**, and at prediction time it is set to the slot actually being auctioned. Otherwise the model credits the ad for what the placement did.

### Keep the raw events

Finally, write both raw streams to cheap storage, untouched, in addition to the joined output. **One day the window will change, or a bot filter will improve or the join will have had a bug for a week**, and the only way to rebuild correct labels is from the originals.

### Reading the diagram

Two boxes have appeared along the bottom: **impressions + clicks**, fed by the auction, and **label join, 30 min window.** Put `imp_a84`, Sneha's bat ad at 20:00:15, through them. **At what clock time does that impression become a training example, and with what label?** Then say what would be emitted if the click stream were down from 20:00 to 21:00. Keep that answer for step 7.

### What an interviewer will push on

*"How do you generate training labels for a click model?"* Join click events to impression events on impression id in a streaming interval join, with an attribution window chosen from the click delay distribution, say 30 minutes. A click in the window is a positive and its absence is a negative. Features are logged with the impression to avoid leakage, and clicks are deduplicated and filtered for bots and accidental taps first.

> **New words**
> - **Attribution window:** how long after an impression a click is still counted against it.
> - **Interval join:** a streaming join that matches events from two streams whose timestamps fall within a bounded interval.
> - **Invalid traffic:** clicks or impressions generated by bots or fraud.

### Check yourself

**1. A team shortens the window from 30 minutes to 1 minute to get fresher training data. What systematic error appears?**
About a fifth of real clicks arrive after one minute and would be labelled as negatives, so the model would under-predict click probability.

**2. Why log feature values in the impression event instead of looking them up when building the training set?**
Counters change after the impression, including because of its own click. Looking them up later leaks the outcome into the features.

## 5
### The model is stale by lunchtime

At 2 pm, India unexpectedly wins a Test match that looked lost. **Within twenty minutes, click rates on anything to do with cricket have doubled.** A jersey seller launches a campaign at 2:25. It has never existed before.

A model trained last Sunday knows about none of it. It under-predicts every cricket ad, the auction undervalues them and the jersey campaign has no embedding at all. **In ads, freshness is worth real money**, and this step is how the model keeps up.

### How fast does it decay?

Teams measure this, by taking one model and scoring it on each following hour's data without updating it:

```
revenue relative to a freshly trained model

trained 1 hour ago     ████████████████████  100.0%
trained 6 hours ago    ███████████████████▌   99.1%
trained 1 day ago      ███████████████████    97.8%
trained 1 week ago     ██████████████████     93.0%
```

The numbers are illustrative and the shape is typical. **On a business earning ₹10 crore a day, the gap between a one-hour-old and a one-day-old model is ₹20 lakh a day.** That pays for the infrastructure below.

### Three things update at different speeds

It helps to separate them, because *retrain the model* is only one of three answers:

```
COUNTERS        seconds     stream job
"this ad's CTR in the       no training at all. the cricket
last hour"                  surge shows up here first
        │
        ▼
WEIGHTS         ~1 hour     incremental training
embeddings and network      new campaigns get embeddings.
                            new patterns are learned
        │
        ▼
ARCHITECTURE    weeks       full retrain
new features, new layers    an engineer's project
```

**The counters do a surprising amount of the work.** When the match ends, `cat:sports:1h` rises within a minute and the existing model, which has learned *trust the recent category CTR*, raises its predictions with no update at all.

### Incremental training

For the weights, you don't train from scratch every hour on a year of data. **You take the current model and continue training it on the newest labelled examples.**

```python
def hourly():
    model = registry.load("ctr", stage="production")
    data = labelled.read(since=model.trained_through)

    model.fit(downsample(data), epochs=1, lr=1e-4)

    cal = fit_calibrator(model, holdout(last="2h"))
    candidate = registry.register(model, calibrator=cal,
                                  trained_through=data.max_time)
    if gates.pass_(candidate):
        rollout(candidate)
```

It takes minutes instead of a day. Three details are doing work: **a low learning rate**, so one strange hour can't move the model far, **a calibrator refitted every time** and **gates before rollout**, which step 6 describes.

Incremental models can drift in odd ways over weeks, so **a full retrain from scratch still runs periodically** as a reset.

### Most of the data is boring

Now look at what `data` contains. At a 1% click rate, an hour of traffic is:

```
impressions   500,000,000
  clicked       5,000,000     1%
  not clicked 495,000,000    99%
```

Training on half a billion rows an hour is expensive, **and the 495 millionth example of somebody not clicking teaches the model almost nothing.** So the standard move is to **keep every click and only a fraction of the non-clicks**:

```python
def downsample(df, keep=0.05):
    pos = df[df.clicked == 1]
    neg = df[df.clicked == 0].sample(frac=keep)
    return concat(pos, neg).shuffle()
```

Keeping 5% of negatives takes 500 million rows to about 30 million. **Training gets roughly 17 times cheaper with very little loss in ranking quality.** This is **negative downsampling.**

### And it breaks the probabilities

Read what we just did. In the original world, 1 impression in 100 was a click. **In the training data, about 1 in 6 is.**

```
before    5M clicks / 500M rows     =  1.0%
after     5M clicks /  29.75M rows  = 16.8%
```

The model faithfully learns the world it is shown. **It will now predict that a typical ad has a 17% chance of a click**, and if that reached the auction, every price would be wrong by an order of magnitude.

Because we know exactly what we did, we can undo it exactly. If a fraction `w` of negatives was kept:

```python
def undo_sampling(p, w):
    return p / (p + (1 - p) / w)

undo_sampling(0.168, w=0.05)   # 0.010
```

**17% becomes 1% again.** The reasoning: we made non-clicks 20 times rarer, so we multiply the non-click side back up by 20. Step 8 works through it slowly. For now the rule to remember: **downsample, then correct, and never one without the other.**

### New campaigns

The jersey seller at 2:25 has no history and no embedding. How is it scored at 2:26?

- **Its advertiser and category are known**, and they have embeddings and counters
- **Its creative can be embedded from content**, the image and text, by a pretrained model
- **Its counters start at the prior** because of smoothing, and move as evidence arrives
- **The exploration slots from step 2** get it its first few thousand impressions

By 3:30, the hourly update has seen real clicks on it.

### Getting a new model into serving

The last arrow in the diagram says *new weights*, and there are a couple of hundred serving machines. **Weights are published as an immutable version, machines load it in the background and switch atomically**, a few machines first. Each prediction is logged with the model version that made it. Rolling back is pointing at the previous version, which is still in memory.

### Reading the diagram

The loop has closed: **label join** feeds **incremental training, recalibrate**, and an arrow labelled **new weights** returns to the CTR model. **Trace the jersey campaign around it: at 2:26, which boxes make its prediction possible, and by 3:30, which boxes have improved it?** Then say why the word *recalibrate* is inside the training box.

### What an interviewer will push on

*"How do you keep a CTR model fresh, and how do you train on so much data?"* Time-windowed counters update in seconds and absorb most sudden shifts. Weights are updated incrementally every hour or so from the labelled stream, with periodic full retrains. I downsample negatives heavily to make this affordable and correct the predicted probabilities for the sampling rate, with a calibrator refitted and checked before each rollout.

> **New words**
> - **Incremental training:** continuing to train an existing model on newly arrived data.
> - **Negative downsampling:** keeping all positive examples and a random fraction of negatives to reduce training cost.

### Check yourself

**1. A model is trained keeping 10% of negatives and outputs 0.20 for an impression. What is the corrected probability?**
0.20 / (0.20 + 0.80 / 0.10) = 0.20 / 8.2, about 2.4%.

**2. Click rates on a category double in fifteen minutes and the model hasn't been retrained. Why might its predictions still move?**
Its inputs include recent CTR counters, which the stream job updates in seconds. The weights are unchanged and the features have changed.

## 6
### Everything is green and you're losing money

A Tuesday morning. An hourly model update has shipped, as one does every hour. The model dashboard shows:

```
CTR model   v2026-12-15-10

AUC                 0.791   (yesterday 0.790)   ✓
serving p99         17 ms                        ✓
error rate          0.00%                        ✓
```

At 11:40, someone in finance messages: **revenue for the last hour is down 14%.** Nothing on the model dashboard has moved. This step is about how both of those can be true.

### What AUC measures, exactly

AUC asks one question: **take one clicked impression and one unclicked impression at random. How often did the model give the clicked one the higher score?**

It is purely about order. So consider two models scoring the same four ads:

```
ad      truth    model X    model Y
bats    2.5%      2.5%       7.5%
phone   1.5%      1.5%       4.5%
loans   1.0%      1.0%       3.0%
car     0.2%      0.2%       0.6%
```

**Model Y is exactly three times too high on everything. It ranks them identically, so its AUC is identical to X's, to the last decimal.** AUC cannot see that anything is wrong.

The auction can. It multiplies by these numbers, compares the results with floor prices, charges advertisers from them and paces budgets by them. **For the auction, Y is a disaster.**

That is the callout on this step: **AUC can stay flat while calibration breaks the auction.**

### Measure calibration directly

The check is almost embarrassingly simple. **Add up what the model predicted and compare it with what happened.**

```
last hour

sum of predicted p(click)    1,412,000 clicks expected
clicks that occurred           983,000

ratio  1.44                  ◀── predicting 44% too high
```

One division. A ratio of 1.00 is perfect. **This number would have paged someone at 10:35.**

A fuller view groups impressions by predicted probability and checks each group, which is a **calibration curve**:

```
the model said   actually clicked
     ~0.5%            0.34%
     ~1.0%            0.70%
     ~2.0%            1.39%
     ~5.0%            3.45%
                 consistently ~1.44× too high
```

### Always by segment

An overall ratio of 1.00 can hide two errors that cancel:

```
segment         predicted / observed
overall               1.01     looks perfect
─────────────────────────────────────
Android               1.38     ◀── over
iOS                   0.64     ◀── under
```

The auction on Android is overpaying and on iOS is leaving money on the table, **and the average says all is well.** So calibration is computed per segment: platform, country, app, ad format, advertiser size, new against established campaigns.

```sql
SELECT platform,
       SUM(p_click)                        AS predicted,
       SUM(clicked)                        AS observed,
       SUM(p_click) / NULLIF(SUM(clicked), 0) AS ratio,
       COUNT(*)                            AS impressions
FROM   labelled
WHERE  imp_time > now() - INTERVAL '1 hour'
GROUP  BY platform
HAVING COUNT(*) > 100000
ORDER  BY ABS(SUM(p_click) / NULLIF(SUM(clicked), 0) - 1) DESC;
```

The `HAVING` matters. **A segment with 40 impressions will look miscalibrated by chance**, and alerting on it teaches people to ignore the alert.

### So what happened on Tuesday?

With a calibration ratio by segment, the diagnosis took ten minutes. **An app update had changed the event name for impressions on Android.** For an hour, a share of Android impressions weren't logged while their clicks were. The training data for that hour showed an implausibly high click rate, the incremental update learned it and the new model over-predicted.

Every component worked. **The data was wrong, the model believed it and the only metric that could see it wasn't on the dashboard.**

### Gates before a model ships

So the checks move in front of the rollout. An hourly model is promoted only if it passes all of them:

```python
def gates_pass(new, current, holdout):
    checks = {
        "log loss not worse":
            log_loss(new, holdout) <= log_loss(current, holdout) * 1.01,
        "overall calibration":
            0.97 < calibration(new, holdout) < 1.03,
        "every large segment":
            all(0.90 < r < 1.10
                for r in calibration_by_segment(new, holdout).values()),
        "click rate in data is plausible":
            0.7 < holdout.ctr / same_hour_last_week().ctr < 1.5,
    }
    failed = [k for k, ok in checks.items() if not ok]
    if failed:
        alert(f"model not promoted: {failed}")
    return not failed
```

The last check is aimed squarely at Tuesday. **It doesn't test the model at all. It tests whether the data is sane.** When a gate fails, the previous hour's model keeps serving, which is a perfectly good outcome.

### And roll back without waiting for a person

Some problems only appear on live traffic. **So a new model takes 5% of requests first, and is compared with the old one on the other 95% for twenty minutes.** If revenue per thousand requests or live calibration moves beyond a threshold, it is withdrawn automatically.

```
10:00  v11 to 5% of traffic
10:20  revenue per 1k requests   v10 ₹142   v11 ₹121   -15%
10:20  automatic rollback to v10. on-call notified
```

**The same bad model, costing 5% of traffic for twenty minutes instead of all of it for an hour and a half.** An hourly release cycle is only safe if rollback needs no human.

### The dashboard, after

| Watch | Question it answers | Alert when |
|---|---|---|
| **Calibration ratio, by segment** | Are the probabilities right? | Outside 0.9–1.1 |
| **Revenue per 1,000 requests** | Is the business healthy? | Against same hour last week |
| Log loss | Is prediction quality holding? | Above baseline |
| AUC | Is ranking holding? | Large drop only |
| Fill rate | Are ads being served at all? | Drop |
| Event volumes | **Is the data arriving?** | Impressions or clicks off by 20% |

### Reading the diagram

No new boxes. This step is about what you'd attach to the existing ones. **Point to the arrow where a bad model enters serving and place the gate on it. Then point to the arrow where bad data enters training and place the other check there.** On Tuesday, which of the two would have fired first?

### What an interviewer will push on

*"Offline AUC is unchanged after a model update, but revenue dropped. What's your hypothesis?"* Calibration. AUC is invariant to any monotonic change in the scores, so predictions can be systematically too high or low with no change in AUC, while the auction and pricing depend on the absolute values. I'd check predicted over observed clicks by segment, then the training data for logging changes, and gate future rollouts on calibration with automatic rollback.

> **New words**
> - **AUC:** the probability that a model scores a random positive example above a random negative one. It measures ordering only.
> - **Calibration ratio:** total predicted probability divided by the number of observed positives.
> - **Canary:** serving a new version to a small share of traffic first and comparing it with the current one.

### Check yourself

**1. A model predicts a total of 12,000 clicks over an hour in which 10,000 occurred. What is its calibration ratio, and what does it mean for the auction?**
1.2. It over-predicts by 20%, so ads' expected values are overstated by 20% in ranking against floors, in pacing and in prices derived from the predictions.

**2. Overall calibration is 1.00. Why still compute it per segment?**
Over-prediction in one segment can cancel under-prediction in another. Both lose money and neither shows in the total.

## 7
### The click that hasn't happened yet

Step 4 settled labels with a rule: wait 30 minutes, and no click means negative. Step 5 asked for a model that is as fresh as possible. **Those two are in tension, and this step is about the tension**, which is one of the better discussions available in this interview.

### The trade

A campaign launches at 14:25. Its first impression is at 14:26. **When can the model first learn anything from it?**

```
14:26   impression
14:27   Divya clicks
        ...
14:56   window closes. example emitted        ◀── 30 min later
15:00   hourly training run picks it up
15:12   new model live                        ◀── 46 min after the click
```

We knew the answer at 14:27 and used it at 15:12. **For a campaign that runs for three hours during a match, that is a quarter of its life.** And for conversions, where the label is *did they buy*, the window might be seven days.

There are three ways to handle it, and each has a characteristic cost.

### Option 1: wait

What we have. **Emit nothing until the window has closed.**

- **For:** labels are about 99% correct. Simple to reason about
- **Against:** the model is always at least a window behind

For clicks with a 30-minute window, **this is a perfectly good default.** Say so before reaching for anything cleverer.

### Option 2: don't wait at all

Emit every impression immediately as a negative. **If a click arrives later, emit it again as a positive.** This is sometimes called *fake negative* training.

```
14:26:00  impression a81   →  emit  (a81, clicked = 0)
14:27:10  click      a81   →  emit  (a81, clicked = 1)
```

- **For:** maximally fresh. No join state held for 30 minutes
- **Against:** **every clicked impression appears twice, once wrong**

That duplication biases the model, in a way that can be worked out. If the true click rate is `p`, then per 100 impressions the model sees `100 × p` positives among `100 + 100 × p` rows. So it learns:

```python
def observed(p):
    return p / (1 + p)

def corrected(q):
    return q / (1 - q)

observed(0.10)     # 0.0909   what the model learns
corrected(0.0909)  # 0.100    what we serve
```

At a 1% click rate the bias is small, and at 10% it isn't. **Like downsampling, it is a known distortion with a known inverse**, and it must actually be applied.

### Option 3: in between

Use a **short window for the fast model and a long one to correct it.** Emit negatives after 5 minutes, which catches 92% of clicks, and when a late click arrives, emit a correction.

```
                     ┌── 5 min window ──▶  fast examples  ──▶ hourly
impressions+clicks ──┤                                        updates
                     └── 6 h window  ───▶  final examples ──▶ daily
                                                              retrain
```

Fresh signal through the day, and the daily retrain sees correct labels.

### The three side by side

| | **Wait 30 min** | **Don't wait** | **Two windows** |
|---|---|---|---|
| Time to learn from a click | 30–90 min | **Minutes** | 5–60 min |
| Label accuracy at emit | **99%** | Biased by design | 92%, corrected later |
| Join state | 360 GB | **Almost none** | ~60 GB, plus a batch job |
| Extra correction needed | No | **Yes** | Partly |
| Complexity | **Low** | Medium | High |
| Good for | Most systems | Very fast-moving inventory | Large systems, or conversions |

A good interview answer picks one for the stated problem. **For click prediction with 99% of clicks inside 30 minutes, I would wait, and keep option 3 in reserve.** For purchase prediction with a week-long delay, waiting is untenable and option 3 or a model of the delay itself is needed.

### The dangerous version of "no click yet"

Now the callout on this step, which is an operational point and a very good one: **a stalled click stream looks exactly like a bad ad.**

Think it through. At 16:00, the service that receives click events fails. Impressions keep flowing. The label join keeps running, and it is doing exactly what it was told:

```
16:00   click collector down
16:30   windows start closing with no clicks
        →  every impression is emitted as a NEGATIVE
17:00   hourly training: "the click rate on everything is 0%"
17:12   new model live, predicting almost zero for every ad
17:13   every bid × p(click) collapses below the floor price
        →  no ads are served. revenue stops.
```

**A small outage in a logging endpoint has turned off the company's revenue, about an hour later, by way of a machine learning model.** And nothing raised an exception. *No click arrived* and *clicks aren't being collected* are the same observation to the join.

### Guard against it

The fix is to make absence of data distinguishable from data showing absence. **Check that the click stream is healthy before believing a negative:**

```python
def safe_to_emit(window):
    clicks = click_stream.count(window)
    usual = baseline.count(window.same_time_last_week())

    if click_stream.watermark < window.end:
        return Hold("click stream is behind")
    if clicks < 0.5 * usual:
        return Halt(f"clicks {clicks:,}, usually {usual:,}")
    return Emit()
```

Two conditions. **The watermark**: has the click stream actually been processed up to the end of this window? If it is merely lagging, hold the examples. **The volume**: are clicks arriving at roughly the usual rate? If they have halved, stop emitting, freeze training and page someone.

With the guard, the same outage goes:

```
16:00   click collector down
16:06   watermark stalled. label emission held. page sent
17:00   training skipped: no new examples. v15 keeps serving
17:40   collector fixed, events replayed, labels emitted correctly
```

A slightly stale model for two hours, and no incident.

### Generalise it

This is worth stating as a principle, because it applies far beyond ads. **Wherever a label is inferred from the absence of an event, the health of that event's pipeline is an input to your model's correctness.** Churn inferred from no logins, delivery failure inferred from no confirmation, a device marked offline from no heartbeat. All have this failure.

### Reading the diagram

Look at the **label join, 30 min window** box again. It has one job that is now visibly dangerous. **Trace the 16:00 outage through the diagram, box by box, without the guard, until you reach the auction.** Count how many components behaved correctly on the way. Then draw the guard in.

### What an interviewer will push on

*"Clicks arrive after impressions. How does that affect training, and what can go wrong?"* Negatives are inferred when a window expires, so window length trades label accuracy against freshness. I'd wait 30 minutes by default, or emit early and correct for late positives where freshness matters more. The main operational risk is a stalled click stream being read as no clicks, so I'd gate label emission on the stream's watermark and volume and halt training if either is off.

> **New words**
> - **Delayed feedback:** the outcome used as a label arriving some time after the prediction.
> - **Watermark:** in stream processing, the point in event time up to which a stream is believed to be complete.

### Check yourself

**1. A model trained with "emit negative immediately, add a positive later" learns a rate of 4.76%. What is the true click rate?**
0.0476 / (1 − 0.0476), about 5%.

**2. Predicted CTR for all ads fell to near zero overnight and ad serving stopped. There were no model code changes. What would you check first?**
Whether click events were being collected. Missing clicks make every impression a negative, and incremental training will learn a click rate of zero.

## 8
### One formula, slowly

The last step comes back to the requirement from step 1: **the number must be a true probability.** We broke that on purpose in step 5 by downsampling negatives, and repaired it with a one-line formula. An interviewer may well ask you to derive that formula, **and it is much easier than it looks if you do it by counting.**

### Count people

Forget probabilities for a moment. Take **10,000 impressions of one kind**, say the bat ad shown to students in a cricket app. In reality, 1% are clicked:

```
REAL WORLD

clicked         ■                           100
not clicked     ■■■■■■■■■■■■■■■■■■■■      9,900
                                         ──────
                                         10,000

click rate   100 / 10,000  =  1.0%
```

Now downsample, keeping all clicks and **one non-click in twenty**:

```
TRAINING DATA     keep w = 0.05 of negatives

clicked         ■                           100    unchanged
not clicked     ■                           495    9,900 × 0.05
                                         ──────
                                            595

click rate   100 / 595  =  16.8%
```

A model trained on this looks at students, bats and a cricket app, **and correctly reports 16.8%. That is the true rate in the world it was shown.**

### Undo it, by counting

Now go backwards. The model says 16.8%. In other words, **for every 16.8 clicks it saw, it saw 83.2 non-clicks.** But we hid nineteen of every twenty non-clicks from it. Put them back:

```
clicks        16.8                     leave alone
non-clicks    83.2 ÷ 0.05  =  1,664    multiply back up

real rate     16.8 / (16.8 + 1,664)  =  1.0%
```

**That is the entire derivation.** Write it with letters, `p` for what the model said and `w` for the fraction of negatives kept, and you have the formula:

```
                  p
corrected  =  ───────────
              p + (1 − p)/w
```

In an interview, do it with the counts first and write the formula second. It is far more convincing than recalling it.

### In code, with a test

```python
def undo_downsampling(p: float, w: float) -> float:
    return p / (p + (1 - p) / w)

assert abs(undo_downsampling(100 / 595, w=0.05) - 0.01) < 1e-9
assert undo_downsampling(0.3, w=1.0) == 0.3   # no sampling, no change
assert undo_downsampling(0.0, w=0.05) == 0.0
```

### What if you forget?

Put it through the auction, because the callout on this step is **tie calibration error to money.**

```
bat ad, bid ₹12 per click

                 p(click)   value per impression
correct            1.0%          ₹0.12
forgot to undo    16.8%          ₹2.02      17× too high
```

At ₹2.02 it outbids ads genuinely worth ten times as much. An advertiser buying on predicted value pays for **seventeen clicks and receives one.** Across 200,000 auctions a second, that is the kind of bug that produces refunds with many zeros.

And the subtler version, a model that is merely 10% high after some drift:

```
daily ad revenue                         ₹10,00,00,000
share of auctions where a 10% error
changes the winner or the price, say              15%
average loss on those                              8%
                                         ─────────────
                                         ~₹12 lakh a day
```

The percentages are assumptions and you would say so. **The point is that you can walk from a calibration error to rupees per day**, and interviewers for ads teams are listening for exactly that.

### The formula fixes one thing

The correction undoes the sampling exactly. **It doesn't fix a model that is miscalibrated for other reasons**, and there are several: neural networks are often overconfident, incremental training drifts and feedback loops skew which impressions exist at all.

So a second layer sits after the formula: **a calibrator fitted on recent, unsampled data.** The common choice is **isotonic regression**, and the idea is easy. Learn a lookup from *what the model says* to *what actually happens*, constrained so that a higher score never maps to a lower probability.

```
model says   what happened in the last 2 hours   so serve
   0.5%                  0.42%                     0.42%
   1.0%                  0.91%                     0.91%
   2.0%                  2.05%                     2.05%
   5.0%                  5.90%                     5.90%
```

```python
from sklearn.isotonic import IsotonicRegression

p_raw = undo_downsampling(model.predict(X_recent), w=0.05)
calibrator = IsotonicRegression(out_of_bounds="clip")
calibrator.fit(p_raw, clicked_recent)

def serve(x):
    p = undo_downsampling(model.predict(x), w=0.05)
    return calibrator.predict(p)
```

It is monotonic, so **it doesn't change the ranking at all, and AUC is untouched.** It only fixes the values. It is refitted with every hourly model, on data that was not downsampled.

### Order of operations

The full path from features to the number the auction uses:

```
features
   │
model                    16.8%   in the sampled world
   │
undo downsampling         1.0%   back in the real world
   │
calibrator                0.91%  matched to the last two hours
   │
auction     ₹12 × 0.0091 = ₹0.109
```

### And keep watching it

A calibrator fitted two hours ago can be wrong now. So the monitor from step 6 runs on the *served* probability, continuously, by segment, **and it is the alert with the highest priority in the system.**

One practical wrinkle for new or small segments: **a new advertiser with 300 impressions can't be calibrated on its own.** Calibrate at the level where there is enough data, category or app, and let the segment inherit from it until it has its own.

### The whole answer, in one minute

> "Ads are ranked by bid times predicted click probability, so I need calibrated probabilities within about 20 ms. Targeting and a pre-ranker cut millions of ads to a few hundred, which a small neural network scores using hashed ids and time-windowed counters. Labels come from joining clicks to impressions in a 30-minute window, guarded against a stalled click stream. The model updates hourly on downsampled negatives, with the sampling undone and an isotonic calibrator on top. Rollouts are gated on calibration by segment and roll back automatically on revenue."

### Reading the diagram

The finished system. **Say what the word "calibrated" on the model box actually consists of**: there are two operations behind it. Then close the loop once more, out loud, from Divya's tap on the bat ad to a changed probability in an auction an hour later, naming every box it passes through.

### What an interviewer will push on

*"You keep 5% of negatives in training. The model outputs 0.168. What probability do you give the auction, and why?"* About 1%. Removing negatives inflated the odds by a factor of 20, so I divide the odds by 20: p / (p + (1 − p)/w). Then I apply an isotonic calibrator fitted on recent unsampled traffic for residual error, and monitor predicted over observed clicks by segment, since any error flows directly into ranking and prices.

> **New words**
> - **Isotonic regression:** fitting a non-decreasing function, used to map model scores to calibrated probabilities without changing their order.
> - **Odds:** the ratio of the probability of an event to the probability of it not happening.

### Check yourself

**1. In a dataset with a true click rate of 2%, you keep all clicks and 10% of non-clicks. What click rate does the training data show?**
Per 1,000 impressions: 20 clicks and 98 kept non-clicks, so 20 / 118, about 17%.

**2. Does adding an isotonic calibrator change the model's AUC?**
Essentially no. It is monotonic, so it preserves the order of the scores apart from possible ties. It changes the probability values.

**3. An interviewer asks why you care about 5% miscalibration on a model that ranks well. Give the answer in one sentence.**
Because the prediction is multiplied by a bid to choose the winner and set the price, a 5% error in probability is a 5% error in money, on every auction, hundreds of thousands of times a second.
