## 1
### "Design restaurant recommendations"

You are in an interview at a food delivery company. The interviewer writes one line on the whiteboard:

> Design the restaurant recommendations on our home screen.

A very common next five minutes goes like this: *"So I'd use a two-tower model with a transformer encoder, store embeddings in a vector database..."* **It sounds knowledgeable and it is already going badly**, because nobody has said what the system is supposed to do.

This lesson is a structure for answering any ML design question, in seven stages. We'll take this one question all the way through, so that by the end you have both the structure and a worked answer. The first stage is **framing**: turning a business wish into something a model can learn.

### The problem with "recommend good restaurants"

A supervised ML model does one thing. **It takes some inputs and predicts a number or a category, having been shown many past examples where the right value is known.**

*Recommend good restaurants* isn't that. Good for whom? Predict what? Framing is getting from that sentence to one that is, and it takes three questions.

### Question 1: what decision is being made?

Start from the screen. Ananya opens the app in Koramangala at 8:40 on a Friday night. **The system has to decide which 20 restaurants to show them, in what order.** There are 1,800 that could deliver to them.

That is the decision: **rank the eligible restaurants for this user, at this moment.** Saying it this precisely has already told you things. It is personal, it depends on time and place and it happens while someone waits.

### Question 2: what would we predict, to make that decision?

To rank them, we need a score for each. **The natural score is the probability of something we want happening:**

```
for each restaurant r:

    score(r) = P(Ananya orders from r
                 | Ananya sees r now)

sort by score. show the top 20
```

So the ML task is: **predict the probability of an order, given a user, a restaurant and a context.** That is binary classification, used for ranking.

### Question 3: what is the label?

The **label** is the known right answer on each training example. Where does it come from?

```
training example

  user        Ananya
  restaurant  Meghana Foods
  context     Fri 20:40, raining, 2.1 km
  shown?      yes, position 3
  ─────────────────────────────
  label       1   ordered within 30 minutes of seeing it
```

And every restaurant they were shown and didn't order from is a 0. **The app has been generating these, by the million, for years.** A label that already exists in your logs is worth a great deal.

### The label is a choice, with consequences

This is where strong candidates slow down, because **there were several reasonable labels and they build different products:**

| If the label is | The model learns to show | Which leads to |
|---|---|---|
| **Clicked** | Whatever people tap | Great photos, disappointing food. **Clickbait** |
| **Ordered** | Whatever people buy | Sensible. Ignores whether it went well |
| **Ordered, and rated 4+** | What people were happy with | Better, and most orders are never rated |
| **Ordered again within 30 days** | What people come back to | Excellent signal, **and you wait 30 days to learn it** |
| **Order value** | Whatever is expensive | A home screen of ₹900 biryanis |

A good answer picks one and says what it gives up: *I'd start with orders, because it's plentiful and close to the business goal, and keep cancellations and repeat rate as guardrails, because orders alone would reward places that sell once and disappoint.*

### Ask, before you design

The first five minutes of the interview should therefore be questions, and they are cheap to ask:

```
"What is the home screen trying to achieve? More orders
 today, or retention?"

"How many restaurants are eligible for a typical user?"

"How many users, and how many app opens per second
 at peak?"

"What's the latency budget for the screen?"

"Is there a ranking today? Sorted by distance?"
```

The last one is a favourite. **There is nearly always something today, and it is your baseline.**

### And ask whether it needs ML

Worth one sentence out loud. **If there were 12 restaurants in the town, sorting by distance and rating would be the right design.** With 1,800 per user and strong personal taste, a model is justified. Saying why you need ML is part of framing.

### The seven stages

Here is the whole structure, which the rest of the lesson walks:

```
1. FRAME       decision → prediction → label
2. METRICS     how we'll know it works
3. DATA        where examples and labels come from
4. FEATURES    what the model is allowed to know
5. MODEL       baseline first, then up
6. SERVING     how a prediction happens in 100 ms
7. ITERATE     launch, measure, monitor, retrain
```

In a 45-minute interview, **framing, data and serving deserve the most time, and the model often deserves less than people give it.**

### Reading the diagram

One box: **1 · frame, objective → task → label.** Say the three for this problem, aloud, in one breath. Then do it for a different product: **spam detection in an email app.** What is the decision, what is predicted and where does the label come from?

### What an interviewer will push on

*"How do you start an ML system design problem?"* By framing it: what decision the system makes, what quantity to predict to make that decision and what label I can get for it. I'd ask about the business goal, scale, latency and the current baseline, compare a couple of candidate labels for what behaviour they'd reward and only then talk about models.

> **New words**
> - **Framing:** translating a business objective into a prediction task with a defined label.
> - **Label:** the known target value of a training example.
> - **Binary classification:** predicting which of two outcomes occurs, usually as a probability.

### Check yourself

**1. A news app uses "clicked" as the label for its feed ranking. What problem do you predict?**
It will learn to favour sensational headlines, since they get clicked whether or not the article is any good. A label closer to satisfaction, such as time spent reading, or a guardrail on it, is needed.

**2. Frame "reduce food delivery cancellations" as an ML task.**
For example: at the time an order is placed, predict the probability that it will be cancelled, with the label taken from whether it was, so the system can intervene on high-risk orders.

## 2
### How will we know?

We have framed it: predict the probability of an order and rank by it. **Before touching data or models, decide how the result will be judged**, because otherwise whatever gets built will be declared a success.

There are three kinds of metric, they answer different questions and a good design has all three.

### 1. Offline: is the model good at predicting?

Measured on historical data, before any user sees anything. **It is fast, so it is what you iterate against.**

For a ranking problem, the question is whether the restaurant that was actually ordered from was placed near the top:

```
Ananya, last Friday. They ordered from Meghana.

model A ranked:  1. Truffles   2. Empire   3. Meghana  ...
model B ranked:  1. Meghana    2. Empire   3. Truffles ...

B is better on this example
```

Averaged over a few million sessions, that becomes a number. The common ones, in words:

| Metric | Plain meaning |
|---|---|
| **AUC** | If I pick one ordered and one not-ordered restaurant at random, how often does the model score the ordered one higher? 0.5 is a coin toss |
| **Recall@10** | How often is the chosen restaurant in the model's top 10? |
| **NDCG** | Like recall, with more credit for being nearer the top |
| **Log loss** | Are the probabilities themselves right? |

You don't need to recite formulas. **You need to pick one and say why it matches the decision.** Here, NDCG or recall@10, because position on the screen is the point.

### 2. Online: did the product get better?

Measured on real users, in an A/B test. **This is the only metric that decides whether to launch.**

```
                     control    new model
orders per session    0.312      0.329     +5.4%
time to order         3m 10s     2m 41s    -15%
```

The two kinds regularly disagree, and you should expect that. **A model can improve AUC and do nothing for orders**, for instance by getting better at ranking restaurants that are on the fourth screen, which nobody scrolls to. Offline metrics choose which candidates deserve a test. Online metrics choose what ships.

### 3. Guardrails: what must not get worse?

This is the set that distinguishes a senior answer. **A model optimises what you asked for, including in ways you wouldn't like.** So name the things that would make you refuse to launch even if orders rose:

| Guardrail | The failure it catches |
|---|---|
| **Cancellation rate** | It learned to push kitchens that are overwhelmed |
| **Delivery time, p90** | It learned to push places 7 km away |
| **Orders for new restaurants** | It only ever shows the established ones, and new ones die |
| **Repeat orders in 30 days** | It wins today's order and loses the customer |
| **Page load, p95** | The model is good and the screen takes two seconds |

The third row is worth dwelling on in an interview, because a delivery app is a **marketplace.** It has to work for the restaurants too, and a ranking that concentrates all demand on fifty of them is bad for the business even while orders go up.

### Write the launch rule before the experiment

Put the three together into one sentence, agreed in advance:

> Ship if orders per session improve by at least 2%, with cancellation rate and p90 delivery time no worse than 1% relative and p95 page load under 400 ms.

**Deciding this before seeing results is what stops a team talking itself into a launch.** After the numbers are in, every metric that went up will suddenly seem like the important one.

### Accuracy is usually the wrong word

A trap worth naming, since it comes up. Only about 3% of restaurants shown get ordered from. **So a model that predicts "no order" for everything is 97% accurate**, and completely useless.

```python
import numpy as np

y = np.array([1]*3 + [0]*97)
always_no = np.zeros(100)

(always_no == y).mean()      # 0.97
```

With imbalanced outcomes, which is most of production ML, **accuracy tells you nothing.** Use ranking metrics, or precision and recall.

### How long it takes to know

One practical question to raise: **when does each number become available?**

```
offline AUC           minutes after training
orders per session    1–2 weeks of A/B test
cancellation rate     same
30-day repeat rate    6 weeks or more
```

It shapes the process. You iterate daily on the first, launch on the second and third and keep a small **holdout group** on the old system for a few months to check the fourth.

### Reading the diagram

A second box: **2 · metrics, offline · online · guardrail.** For the restaurant ranker, name one of each without looking up. Then do the harder half: **describe a model that scores well on your offline metric and that you would refuse to launch**, and check that one of your guardrails catches it.

### What an interviewer will push on

*"How would you evaluate a recommendation model?"* Offline with a ranking metric such as NDCG or recall@k on time-split data, to choose candidates. Online with an A/B test on the business metric, such as orders per session, which decides the launch. And guardrails such as cancellations, delivery time, supply-side fairness and latency, with a launch rule agreed before the test.

> **New words**
> - **Offline metric:** a measure of model quality computed on historical data.
> - **Online metric:** a measure of product outcome computed on live traffic, usually in an experiment.
> - **Guardrail metric:** a measure that must not deteriorate for a change to be acceptable.

### Check yourself

**1. A new model improves AUC from 0.78 to 0.81, and an A/B test shows no change in orders. Do you ship?**
Not on that evidence. The offline gain didn't translate into the outcome that matters. Find out why, for example whether the improvement is in positions users never see.

**2. Name a guardrail for a loan-approval model whose primary metric is approval volume.**
The default rate on approved loans, measured once loans have had time to go bad, and approval fairness across protected groups.

## 3
### Where do the examples come from?

Framing gave us a label, and metrics gave us a scoreboard. **Now the data**, which is where most real ML projects are won or lost, and where interviewers learn the most about a candidate.

There is a pleasant starting fact. **The app has been logging for three years.** Every home screen shown, every restaurant on it and every order that followed. We appear to have billions of labelled examples for free.

There are three problems with them.

### Problem 1: we only know about what we showed

Look at what a log line can tell you:

```
Friday 20:40, Ananya

  shown at 1   Truffles        no order
  shown at 2   Empire          no order
  shown at 3   Meghana         ORDERED
  ...
  not shown    Chetty's Corner     ???
```

Would Ananya have loved Chetty's Corner? **There is no label and there never will be.** The old ranking decided it wasn't worth showing, so no evidence about it was collected.

Now train on this and deploy. The new model has seen plenty of evidence that the old favourites get orders and none about the rest, **so it shows the old favourites, which generates more evidence that they get orders.** This is a **feedback loop**, and the underlying issue is **selection bias**: your data was chosen by the previous system.

The standard remedy is **exploration.** Reserve a small share of slots, say 3 to 5%, for restaurants the model is unsure about or wouldn't have picked. It costs a little today and it is the only way to learn anything new.

### Problem 2: position is doing some of the work

In the log, the restaurant at position 1 gets ordered from far more than the one at position 12. **Partly because it is better. Partly because it is at position 1**, where people look.

```
same restaurant, shown in different positions

  position 1    order rate  6.1%
  position 5    order rate  2.4%
  position 12   order rate  0.7%
```

A model trained naively concludes that things shown first are good, which is circular. This is **position bias.** The common fixes: **include position as a feature during training and set it to a constant when predicting**, or weight examples by how likely that position was to be seen. Naming this unprompted is a strong signal in an interview.

### Problem 3: the label arrives late

Ananya sees the screen at 20:40. They put the phone down, argue with a flatmate about biryani and order at 20:58.

**At 20:41, what is the label for this example?** If your pipeline builds training data every minute, it says 0, and it is wrong.

So the label needs a **window**: *ordered within 30 minutes*, finalised 30 minutes later. It is mild here and severe elsewhere:

| Problem | Label | Arrives after |
|---|---|---|
| Restaurant ranking | Ordered | **Minutes** |
| Cancellation prediction | Cancelled | An hour |
| Ad conversion | Purchased | **Days** |
| Card fraud | Chargeback filed | **1 to 3 months** |
| Loan default | Missed repayments | **A year or more** |

**Label delay sets how fresh your model can be and how quickly you can know it has broken.** Ask about it for any problem you are given.

### Splitting it honestly

One more decision, with a right answer. To evaluate, you hold some data out. **The instinct is a random split, and for this kind of problem a random split lies.**

```
RANDOM                         BY TIME

train ▓░▓▓░▓▓▓░▓▓░▓▓▓          train ▓▓▓▓▓▓▓▓▓▓▓▓░░░
test  ░▓░░▓░░░▓░░▓░░░          test  ░░░░░░░░░░░░▓▓▓
      Jan ──────▶ Dec                Jan ──────▶ Dec

model learns about             model predicts a week
Diwali week from               it has never seen,
Diwali week                    as it will in production
```

**Train on the past and test on what came after.** In production the model always predicts the future, so evaluate it that way.

```python
cutoff = "2026-11-15"
train = df[df.shown_at <  cutoff]
test  = df[df.shown_at >= cutoff]
```

### How much data, and which

You won't train on three years of everything. A reasonable answer: **the last 8 to 12 weeks, with negatives downsampled**, since 97% of rows are non-orders and most of them add little. Keep every positive, keep perhaps one negative in ten and remember to correct the predicted probabilities afterwards if anything uses them as probabilities.

And mention **personal data**: what is being used, whether users consented to it and how a deletion request reaches the training set.

### Reading the diagram

Two boxes have appeared: **3 · data, labels · delays · bias**, and **4 · features, point-in-time.** The three words in the third box are this step. For each, **give the sentence you would say in an interview about the restaurant ranker.** The fourth box is covered with serving, and its odd label, *point-in-time*, has a lesson of its own next.

### What an interviewer will push on

*"You'll train on historical logs. What could be wrong with them?"* They're biased by the previous ranking, since we only observe outcomes for items it chose to show, so I'd add exploration. Position confounds the label, so I'd model it explicitly. Labels arrive with a delay, so examples need an attribution window. And evaluation must split by time to avoid training on the future.

> **New words**
> - **Selection bias:** a distortion caused by how examples came to be in the dataset.
> - **Position bias:** higher interaction with items because of where they were displayed.
> - **Exploration:** deliberately showing some items the model wouldn't choose, to gather data about them.
> - **Label delay:** the time between a prediction and the moment its true outcome is known.

### Check yourself

**1. A new restaurant joined last week and the model never shows it. Why, and what helps?**
It has no interaction history, so the model scores it low, so it gets no impressions and no history. Reserve exploration traffic for new restaurants and use features that don't depend on history.

**2. A fraud model is evaluated with a random split and scores far better offline than in production. What would you change?**
Split by time. A random split lets it learn from transactions that happened after, and alongside, the ones it is tested on, including the same fraud campaigns.

## 4
### Now, and only now, a model

Three stages in, and no model has been mentioned. **That is deliberate.** This stage is where candidates most often spend twenty minutes they didn't need to, so the guiding rule is worth stating first:

> **Start with the simplest thing that could work, measure it and make each step up earn its place.**

### Rung 0: no ML at all

Before any model, a rule:

```python
def baseline(restaurants):
    return sorted(
        restaurants,
        key=lambda r: (r.orders_last_7d_in_area / (1 + r.distance_km)),
        reverse=True,
    )
```

*Popular nearby.* It takes an afternoon and it will be surprisingly hard to beat by a lot. **It gives you a number that every later model has to justify itself against, and it becomes the fallback when the fancy system is down.**

### Rung 1: a model you can explain

**Logistic regression** on a handful of features. It learns one weight per feature and outputs a probability.

```python
features = [
    "distance_km",
    "restaurant_rating",
    "user_orders_from_it_90d",
    "cuisine_match",
    "est_delivery_min",
]

model = LogisticRegression().fit(train[features], train.ordered)

dict(zip(features, model.coef_[0].round(2)))
# {'distance_km': -0.41, 'restaurant_rating': 0.28,
#  'user_orders_from_it_90d': 1.37, ...}
```

Look at what you can do with that output. **You can read it.** Having ordered there before matters most, distance hurts. If a sign were wrong, you would suspect a bug in the pipeline, **which is half the value of this rung: it shakes out the data.**

### Rung 2: the workhorse

**Gradient-boosted trees**, with LightGBM or XGBoost. They learn interactions on their own, such as *distance matters much more when it is raining*, they need little feature preparation and **on tabular data they remain extremely hard to beat.**

```python
model = lgb.train(
    {"objective": "binary", "learning_rate": 0.05},
    lgb.Dataset(train[features], label=train.ordered),
    num_boost_round=500,
)
```

For most ranking problems at most companies, **this is the right first production model.**

### Rung 3: deep models, when there's a reason

Neural networks earn their complexity when you have **things trees handle badly**: millions of distinct users and items that want learned embeddings, sequences such as *the last 50 things this person looked at*, or text and images. At large scale, a recommender typically becomes a two-tower retrieval model followed by a deep ranker, which has its own lessons.

### The ladder, with prices

| | **Rule** | **Logistic** | **Boosted trees** | **Deep** |
|---|---:|---:|---:|---:|
| NDCG@10 (illustrative) | 0.41 | 0.48 | **0.55** | 0.57 |
| Time to build | A day | A week | **A few weeks** | Months |
| Latency, 300 items | < 1 ms | 1 ms | **8 ms** | 40 ms, GPU |
| Can you debug it? | Trivially | Easily | **Reasonably** | With effort |
| Team to run it | — | 1 | **1–2** | Several |

Read the last two columns of the first row. **The step from trees to deep buys two points and multiplies everything below it.** At 50 million orders a day, two points may be worth a great deal. At 50,000, it isn't. **That sentence is what a staff-level answer sounds like.**

### Features usually beat architecture

An observation that holds up across a surprising amount of applied ML: **adding one good feature often helps more than changing the model.** For this problem, going from the basic list to include these would likely beat any change of algorithm:

```
is it raining right now?
current kitchen wait at this restaurant
has this user ordered biryani in the last 3 days?
time since this user last ordered from here
this restaurant's cancellation rate in the last hour
```

Each comes from thinking about how a person decides what to eat. **In an interview, brainstorm features by category: user, item, context and user-with-item.**

And for each, ask one question that matters enormously: **will I know this value at the moment of prediction?** *Actual delivery time of this order* would be a wonderful feature, and it doesn't exist at 20:40. Using it in training gives a model that is brilliant offline and broken live. That is **leakage**, and the feature store lesson is largely about preventing it.

### How to say it in an interview

The whole stage can be delivered in about ninety seconds:

> "I'd baseline with popular-nearby, since it's also our fallback. Then logistic regression on a dozen features to validate the pipeline, and gradient-boosted trees as the first production model, because this is mostly tabular and we need to score a few hundred candidates in tens of milliseconds. I'd only move to a deep ranker if we need learned embeddings or behaviour sequences and the measured gain justifies the serving cost."

### Reading the diagram

A fifth box: **5 · model, baseline first.** Notice where it sits: **fifth of seven, with four boxes of thinking before it.** For a problem of your choosing, say the rung 0 baseline in one sentence. If you can't think of one, that usually means the framing isn't finished.

### What an interviewer will push on

*"What model would you use?"* I'd climb: a heuristic baseline, a simple model to validate data and features, gradient-boosted trees as the usual production choice for tabular ranking and a deep model only where embeddings or sequences justify it. I'd decide each step on measured gain against latency, cost and operational burden, and expect feature work to matter more than architecture.

> **New words**
> - **Baseline:** the simple reference system that more complex approaches are compared against.
> - **Gradient-boosted trees:** a model made of many small decision trees, each correcting the errors of the previous ones.
> - **Leakage:** using information in training that won't be available at prediction time.

### Check yourself

**1. A candidate's cancellation model includes the feature "refund amount". What is wrong?**
A refund is issued after the cancellation. It isn't known at prediction time and it reveals the label. It is leakage.

**2. A deep model beats boosted trees by 0.5% NDCG and needs GPUs and a second team. The product has 20,000 orders a day. Which do you ship?**
The trees. The gain is too small at that scale to pay for the added cost and operational burden.

## 5
### 8:40 pm, 300 milliseconds

We have a trained model that ranks well on historical data. **Now Ananya opens the app, and the ranking has to happen while they look at a loading spinner.** This stage is the systems design, and for a backend engineer it is home ground.

### Start from the budget

The product wants the home screen in under 300 ms. Allocate it, out loud:

```
p95 budget                              300 ms
─────────────────────────────────────────────
network, both ways                       80 ms
auth, address, serviceability            30 ms
get candidates                           40 ms
fetch features                           30 ms
score with the model                     40 ms
business rules, assemble response        30 ms
                                        ──────
                                        250 ms
headroom                                 50 ms
```

With that written down, most design questions answer themselves. **A feature that takes 120 ms to compute can't be computed now.** A model that needs 400 ms can't be called here.

### Don't score everything

1,800 restaurants can deliver to Ananya. Running the full model on each, with features for each, won't fit. **So do it in stages**, and this shape appears in nearly every large recommender and search system:

```
1,800 eligible
   │  RETRIEVE      cheap. open now, deliverable, plus
   ▼                popular-nearby, ordered-before, similar taste
  300 candidates
   │  RANK          the model, on features
   ▼
   60
   │  RE-RANK       rules. diversity, new-restaurant slots,
   ▼                no five pizza places in a row
   20 shown
```

**Cheap and broad first, expensive and precise last.**

### Batch or online?

The central serving decision. **When is the prediction computed?**

| | **Batch** | **Online** |
|---|---|---|
| How | Precompute rankings on a schedule, store them by user | Compute when the request arrives |
| Request-time work | **A key lookup, ~5 ms** | Features + model, ~100 ms |
| Knows it's raining now? | **No** | **Yes** |
| Knows the kitchen is closed? | No | Yes |
| Compute | For all users, including those who never open the app | Only for requests |
| Good for | Weekly email: *places you might like* | **The home screen** |

Ask what the prediction depends on. **If it depends on things that change minute to minute, it has to be online.** For food at 8:40 pm, it does.

### Not every feature is computed now

Online prediction doesn't mean online everything. **Sort the features by how fresh they need to be**, and compute each as early as you can:

```
feature                         freshness   computed
──────────────────────────────  ─────────   ────────────────
user's favourite cuisines       a day       nightly batch
restaurant's 7-day rating       a day       nightly batch
kitchen wait right now          a minute    stream job
orders placed here, last 15m    a minute    stream job
distance from Ananya            now         at request time
is it raining                   10 min      cached API call
```

At request time, most features are **one read from a fast key-value store**, keyed by user and restaurant. That store, and keeping it consistent with what training saw, is the feature store lesson.

### Design the failure path

At 8:40 pm on New Year's Eve, the feature store gets slow. **The home screen must still load.** So decide the ladder of fallbacks in advance:

```python
async def home(user, loc):
    candidates = await retrieve(user, loc)
    try:
        async with asyncio.timeout(0.12):
            feats = await features.get(user, candidates)
            ranked = model.rank(candidates, feats)
    except Exception:
        metrics.increment("ranker.fallback")
        ranked = popular_nearby(candidates)   # cached, rung 0
    return apply_rules(ranked)[:20]
```

There is the baseline from the previous stage, earning its keep. **A slightly worse ranking is a minor event. An empty home screen on New Year's Eve is an incident.** And the counter matters: if 30% of traffic is silently on the fallback, you want to know.

### Log as you serve

The last part of serving is easy to skip and expensive to add later. **For every request, log what was shown, in what positions, with which model version and with the feature values that were used.**

```json
{"request": "r_81c2", "user": 40118, "model": "ranker-v17",
 "shown": [
   {"id": 9912, "pos": 1, "score": 0.081,
    "features": {"distance_km": 2.1, "kitchen_wait": 14}},
   {"id": 4471, "pos": 2, "score": 0.064,
    "features": {"distance_km": 0.9, "kitchen_wait": 31}}
 ],
 "explore": false}
```

Three reasons. **This is next month's training data**, with features exactly as they were at prediction time. The positions are needed for position bias. And when someone asks *why was I shown this?*, it is the only way to answer.

### Size it, briefly

If there is time, one line of capacity arithmetic goes a long way:

```
3 million opens/day, peak hour 15%   →  ~125 requests/s
peak minute, ×3                      →  ~400 requests/s
× 300 candidates scored              →  120,000 scorings/s
boosted trees, ~25 µs each           →  ~3 cores busy
```

**The model is not the expensive part.** Feature reads are. That is a useful thing to discover on a whiteboard.

### Reading the diagram

A sixth box: **6 · serving, latency · fallback · logging.** For each of the three words, give the number or the mechanism you would state in the interview for this product. **If you can say *300 ms, popular-nearby and features-as-served*, you have the stage.**

### What an interviewer will push on

*"How would you serve this model at 500 requests per second with a 300 ms budget?"* A multi-stage path: cheap candidate retrieval to a few hundred items, batched feature reads from an online store with slow features precomputed, model scoring and then business rules. A timeout with a cached heuristic fallback, and logging of shown items, positions and feature values for training and debugging.

> **New words**
> - **Candidate retrieval:** a cheap first stage that selects a manageable set of items for the model to score.
> - **Batch / online inference:** computing predictions ahead of time, or at request time.

### Check yourself

**1. Would you use batch or online inference for a "credit limit increase offer" shown in a banking app?**
Batch. It depends on slowly changing data and doesn't need to react within seconds, so precomputing daily is simpler and cheaper.

**2. Why log the feature values used at serving time, when they could be recomputed later?**
Recomputing later can give different values, since data changes. Logging them gives training examples that match exactly what the model saw.

## 6
### Launch day is the middle

The model is built and served. Many whiteboard answers stop here. **The last stage is what turns it from a project into a system that is still right in a year**, and it has four parts.

### 1. Don't launch it. Release it gradually

Each step risks a little more and teaches something the previous one couldn't:

```
OFFLINE     test on last month                  risk: none
   │        "does it rank better on paper?"
   ▼
SHADOW      score live traffic, show nothing    risk: none
   │        "does it run? latency? sane scores?"
   ▼
A/B at 5%   real users                          risk: small
   │        "do orders go up? guardrails hold?"
   ▼
RAMP        25% → 50% → 95%                     risk: bounded
   │        "does it hold at scale?"
   ▼
HOLDOUT     keep 5% on the old model            risk: none
            "is it still helping in March?"
```

**Shadow mode** is the underrated one. Most of the embarrassing failures, a feature that is always null in production or a model that scores everything 0.5, are found there, for free.

### 2. Read the experiment properly

Two weeks at 5% produces this:

```
                    control   treatment   change
orders / session     0.312     0.329      +5.4%   ✓
cancellation rate    4.1%      4.0%       -0.1    ✓
p90 delivery time    41 min    47 min     +15%    ✗
p95 page load        280 ms    291 ms     ok      ✓
```

Orders are up, **and a guardrail is broken.** Looking closer, the model has learned that people order more from famous restaurants, which are further away. In month one, that reads as growth. In month six, it is cold food and churn.

**So it doesn't ship**, and because the launch rule was written in stage 2, that isn't a debate. The team adds expected delivery time to the objective and tests again.

### 3. Watch for it going stale

It ships in February. In June the monsoon arrives, and in October a competitor launches. **The model was trained on a world that keeps changing**, and nothing will throw an exception when it stops fitting. This is **drift**, and it has a lesson of its own. For the design answer, name what you would watch:

| Watch | Catches | Available |
|---|---|---|
| **Feature distributions** and null rates | A broken pipeline, an app release that stopped sending a field | **Minutes** |
| **Prediction distribution** | The model doing something strange | Minutes |
| **Orders per session**, against the holdout | It no longer helps | Days |
| **Offline metric on last week's data** | Gradual decay | Weekly |

Note the order: **the cheap signals that need no labels come first and fire fastest.**

### 4. Retrain, with the same gates

Then close the loop. A scheduled job, weekly to begin with: build the dataset from logs, train, evaluate against the current production model **and promote only if it is better, including on important slices.**

```python
def maybe_promote(candidate, production, test):
    for slice_name, rows in test.slices():
        new = ndcg(candidate, rows)
        old = ndcg(production, rows)
        if new < old - TOLERANCE[slice_name]:
            return reject(f"{slice_name}: {old:.3f} → {new:.3f}")
    return promote_to_shadow(candidate)
```

**An automated retrain without a gate is an automated way to ship a broken model at 3 am on a Sunday.**

### And it feeds back into the framing

The diagram's last arrow goes back to box 1, and it is worth taking seriously. **What you learn in production changes the problem statement.** Here: the label *ordered* was slightly wrong. What the business wants is *ordered, and arrived in reasonable time and wasn't cancelled.* The second version of the system starts with a better label.

### Where senior answers differ

The callout on this step says it: **the data and the label.** It is worth seeing the contrast on the same question:

| | **A competent answer** | **A senior answer** |
|---|---|---|
| Label | "We predict clicks" | "Clicks would reward photos. I'd use orders, with cancellations as a guardrail" |
| Data | "We have logs" | "Logs are biased by the old ranker and by position, so we need exploration" |
| Model | Fifteen minutes on architecture | **Ninety seconds: baseline, trees, and when I'd go deeper** |
| Serving | "Deploy behind an API" | "300 ms budget, split like this, with this fallback" |
| After launch | "Monitor it" | "Shadow, A/B with a pre-agreed rule, a holdout and gated retraining" |

### A clock for the interview

In 45 minutes, a reasonable allocation:

```
 0–8    clarify and frame          decision, prediction, label
 8–13   metrics                    offline, online, guardrails
13–23   data and features          bias, delay, leakage
23–28   model                      the ladder
28–38   serving                    budget, stages, fallback
38–45   launch and after           experiment, drift, retraining
```

**Say the outline at the start.** *"I'd like to frame it, agree metrics, then go through data, model, serving and launch."* It gives the interviewer a map, and lets them pull you to the part they care about.

### The whole answer, in one minute

> "I'd frame it as predicting the probability that a user orders from a restaurant shown to them now, and rank by that. Offline I'd track NDCG, online orders per session in an A/B test, with cancellations and delivery time as guardrails. Training data comes from logs, split by time, correcting for position and adding exploration for selection bias. I'd baseline with popular-nearby and ship gradient-boosted trees. Serving retrieves a few hundred candidates, reads features from an online store and scores within 100 ms, with a heuristic fallback. Then shadow, A/B, ramp, monitor for drift and retrain behind gates."

### Reading the diagram

All seven boxes, with the arrow labelled **feedback** running back to the first. **Close the lesson by redrawing it from memory on paper, with one phrase in each box for the restaurant ranker.** Then do the whole thing again for a new prompt, in ten minutes: *design fraud detection for UPI payments.* Notice which boxes change most.

### What an interviewer will push on

*"The model is live. What could go wrong in six months?"* Data drift as behaviour and supply change, a silently broken feature, feedback loops narrowing what we show and a retrain that regresses a segment. I'd monitor feature and prediction distributions, keep a holdout to measure ongoing lift, maintain exploration and gate automated retraining on per-slice evaluation with rollback.

> **New words**
> - **Holdout group:** users kept on the old system to measure the long-term effect of the new one.
> - **Drift:** a change over time in the data or relationships a model depends on.

### Check yourself

**1. An A/B test shows +6% on the primary metric and breaks an agreed guardrail. The quarter ends on Friday. Ship?**
No. The launch rule was agreed in advance for this situation. Diagnose the guardrail failure, adjust and re-test.

**2. Which would you expect to detect first: an app release that stopped sending the user's location, or a slow decline in model quality?**
The first, within minutes, from a spike in null rates on that feature. Quality decline needs labels and takes days or weeks to show.

**3. In a 45-minute interview you realise at minute 30 that you have only discussed model architectures. What do you do?**
Say so and move: state the serving budget and design, then launch and monitoring in a few minutes each. Coverage of the whole system matters more than depth on the model.
