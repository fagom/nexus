## 1
### ₹48,000 at 1:12 am

At 1:12 in the morning, a payment arrives at an Indian payments company:

```
from      Lakshmi Iyer, account since 2019
to        quickfix.services@okbank     first ever payment to them
amount    ₹48,000
device    Android phone, first seen 40 minutes ago
usually   ₹300–₹4,000, to the same dozen places
```

Is it fraud? **It might be Lakshmi, on a new phone, paying a plumber for an emergency at night.** It might be someone who talked them into reading out an OTP an hour ago and is now emptying their account.

The system has **about 100 milliseconds** to decide, and both mistakes are bad. This lesson designs that system. It is a very common interview question, and it rewards thinking about consequences more than knowing models.

### Three answers, not two

The first design insight is that the output isn't yes or no. **There is a useful action in between.**

| Decision | What happens | If Lakshmi was honest | If it was a thief |
|---|---|---|---|
| **Approve** | Money moves | Nothing. Perfect | **₹48,000 gone** |
| **Challenge** | *Confirm with your UPI PIN on your registered phone*, or a cooling-off delay | 15 seconds of annoyance | **Usually stopped** |
| **Block** | Payment refused | **Plumber unpaid at 1 am. A furious call** | Stopped |

For this payment, **challenge is obviously the right answer**, and it is only available if the system was designed to offer it. Say this early in an interview.

### Clarify

```
"How many payments?"           3,000/s average, 12,000/s peak
"Latency?"                     decision in 100 ms, p99
"How common is fraud?"         about 1 in 1,000
"How do we learn the truth?"   customer disputes. days to weeks
"Is money reversible?"         usually not. UPI settles at once
"Is there a review team?"      yes. 60 analysts
"Explainability?"              required. we must be able to say
                               why a payment was stopped
```

Each answer constrains the design:

| Answer | Consequence |
|---|---|
| 100 ms | Features must be precomputed. Step 2 |
| 1 in 1,000 | **Accuracy is a useless metric.** Step 7 |
| Truth arrives in weeks | Delayed labels, and no labels at all for blocked payments. Steps 5, 6, 8 |
| Irreversible | **The decision has to be before the money moves.** No async checking |
| Explainable | Reasons are part of the output. Step 3 |

### The number that shapes everything

Look hard at *1 in 1,000.* Run a day's traffic with it:

```
payments per day                 260,000,000
fraudulent, at 1 in 1,000            260,000
genuine                          259,740,000
```

Now suppose we build a system that sounds excellent: **it catches 95% of fraud, and wrongly flags only 1% of genuine payments.**

```
fraud caught             95% of     260,000  =    247,000
genuine people flagged    1% of 259,740,000  =  2,597,400
```

**For every fraudster stopped, ten honest people are interrupted.** 2.6 million a day. If "flagged" meant "blocked", the company would not survive the week.

This is the **base rate problem**, and it is the most important idea in the lesson. When the thing you're looking for is very rare, **even a small false positive rate produces a flood of false alarms.** It is why challenge exists as an option, why thresholds get so much attention and why a human team of 60 can only ever look at a tiny slice.

### An adversary

One more property that separates this from most ML problems. **The thing being predicted is trying not to be predicted.**

A click-through model doesn't have users studying it and changing their behaviour to fool it. A fraud model does. Block payments over ₹50,000 to new payees and next week the payments are ₹49,000. So the design needs parts that can change **in minutes** as well as parts that generalise, which is the argument for combining rules with a model in step 3.

### The budget

```
p99 budget                        100 ms
────────────────────────────────────────
fetch features                     15 ms
rules                               5 ms
model                              20 ms
decide + log                        5 ms
                                   ─────
                                   45 ms
headroom, for a bad day            55 ms
```

Generous headroom on purpose. **This sits inside a payment that has other steps**, and p99 on payday evening is what gets tested.

### Where it sits

```
   Lakshmi taps Pay
          │
   payment service ───── "should this go ahead?" ────▶  scoring
          │                                               │
          │ ◀──── approve | challenge | block, reasons ───┘
          │
   bank / UPI switch
```

**Synchronous, and before the money moves.** The payment service asks a question and waits for one of three answers. The interface is worth writing down:

```json
{
  "decision": "challenge",
  "score": 0.34,
  "reasons": ["new_device_40m", "first_payment_to_payee",
              "amount_12x_usual"],
  "model": "fraud-v31",
  "decision_id": "d_8c41"
}
```

Note that reasons, the model version and an id are there from the start. **In six months a regulator or an angry customer will ask why, and this is the answer.**

### Reading the diagram

Two boxes: the **payment service**, and **scoring, < 100 ms.** One arrow between them. Before going on, **write down what you would want the scoring box to know about Lakshmi's payment in order to decide well.** List five things. The next step is about how each could possibly be available in 15 ms.

### What an interviewer will push on

*"Design a system to detect fraudulent payments in real time."* A synchronous scoring service on the payment path, returning approve, challenge or block within 100 ms. Precomputed streaming features, rules plus a model, thresholds set by expected cost, analyst review for uncertain cases and careful handling of delayed and missing labels. I'd raise the base rate early: at 1 in 1,000, a 1% false positive rate means ten honest users flagged per fraud.

> **New words**
> - **Challenge:** an extra verification step required before a payment proceeds.
> - **Base rate:** how common the outcome is in the population overall.
> - **False positive:** a legitimate case flagged as fraudulent.

### Check yourself

**1. Fraud is 1 in 10,000 and a detector has a 1% false positive rate and catches everything. Out of every 101 or so flagged payments, how many are fraud?**
About one. Per 10,000 payments there is 1 fraud and about 100 false alarms.

**2. Why must the check be synchronous, instead of analysing payments a minute after they are made?**
UPI payments settle immediately and are hard to reverse. A verdict after the money has moved can't prevent the loss.

## 2
### One payment tells you almost nothing

Look again at the raw request that reaches the scoring service:

```json
{"amount": 48000, "payer": "lakshmi.i", "payee": "quickfix.services",
 "device": "f4c9", "time": "01:12"}
```

**Is ₹48,000 suspicious?** For a student, extremely. For a jeweller, it is a quiet afternoon. **Is 1:12 am suspicious?** For a nurse on nights, no. Nothing in the message answers the question, because **fraud is a deviation from history, and the message has no history in it.**

### What an analyst would ask

Hand this to an experienced fraud analyst and listen to their questions. Each one is a feature:

| They ask | Feature | For Lakshmi |
|---|---|---|
| *What do they normally spend?* | Amount ÷ median of last 90 days | **40×** |
| *How many payments in the last hour?* | Count, last 60 min | 6 |
| *Is this their usual phone?* | Minutes since device first seen on this account | **40** |
| *Have they paid this person before?* | Prior payments to payee | **0** |
| *How old is the receiving account?* | Payee account age, days | **3** |
| *Is anyone else paying this account?* | Distinct payers to payee, last 24 h | **31** |

Read the right-hand column as a story. **A new phone, six payments in an hour, far above their normal amount, to a three-day-old account that 31 different people have paid today.** That last number is the giveaway: it looks like a mule account collecting from many victims.

The message was ambiguous. **With history, it isn't.**

### Velocity

The second, fourth and sixth rows share a shape: **how many of something, in a recent window.** These are called **velocity features**, and they are the backbone of fraud detection:

```
payments by this card        in the last  1 min, 1 h, 24 h
failed PIN attempts          in the last  10 min
new payees added             in the last  1 h
distinct accounts on device  in the last  24 h
distinct payers to payee     in the last  1 h, 24 h
```

Notice that they are kept **per entity**: per account, per card, per device and per payee. A thief who spreads payments over five victims' accounts looks fine per account **and obvious per device.**

### They can't be computed at request time

*Distinct payers to this payee in the last 24 hours* is, as SQL, a scan over a day of payments. **At 12,000 payments a second with a 15 ms budget, that isn't happening.**

So they are maintained continuously, **as payments happen, by a stream processor**, and read with a key lookup:

```
payment events
      │
      ▼
   Kafka
      │
      ▼
 stream aggregator  ──  updates counters  ──▶  Redis
 (Flink)                                         │
                                                 │  GET, ~2 ms
                                                 ▼
                                              scoring
```

The work is done at write time, so that the read is trivial.

### Keeping a count over a sliding window

It is worth knowing how, since it is a natural follow-up. **Keep small time buckets and add up the recent ones.** A count for the last hour is the sum of 60 one-minute buckets:

```python
async def record(entity, key, now):
    minute = int(now // 60)
    k = f"v:{entity}:{key}:{minute}"
    pipe = redis.pipeline()
    pipe.incr(k)
    pipe.expire(k, 3700)        # outlives the window slightly
    await pipe.execute()

async def count_last_hour(entity, key, now):
    minute = int(now // 60)
    keys = [f"v:{entity}:{key}:{m}" for m in range(minute - 59, minute + 1)]
    values = await redis.mget(keys)
    return sum(int(v) for v in values if v)
```

For longer windows, use hourly buckets. For *distinct* counts, such as payers to a payee, use a Redis **HyperLogLog**, which estimates the number of unique values in about 12 KB.

### Freshness is the whole point

How stale can these be? Watch an attack at human speed:

```
01:09:10   thief pays ₹5,000     payments in last hour: 0
01:09:40         pays ₹9,500     payments in last hour: 1
01:10:15         pays ₹20,000                           2
01:10:58         pays ₹35,000                           3
01:11:30         pays ₹45,000                           4
01:12:02         pays ₹48,000                           5  ◀── alarming
```

**Six payments in three minutes. If the counter updated every five minutes, every one of them would have been scored with a count of zero.** Velocity features need to be updated within about a second.

Slower features can be slower. *Median spend over 90 days* comes from a nightly batch job, and nobody is harmed.

### The race

One subtlety for a staff-level answer. Two of those payments can arrive **within 50 ms of each other**, faster than the stream processor's loop through Kafka. Both read a count of 4.

For the handful of counters where this matters most, **increment synchronously in the scoring path, with an atomic `INCR`**, and leave the rest to the stream. It costs a millisecond and closes the gap that automated attacks aim for.

### The read

At scoring time, everything is fetched in one round trip:

```python
async def features(p):
    acct, device, payee = await fetch_many([
        f"acct:{p.payer}", f"device:{p.device}", f"payee:{p.payee}"])

    return {
        "amount_vs_median": p.amount / max(acct.median_90d, 100),
        "txns_1h":          acct.txns_1h,
        "device_age_min":   device.age_minutes(p.payer),
        "paid_before":      p.payee in acct.known_payees,
        "payee_age_days":   payee.age_days,
        "payee_payers_24h": payee.distinct_payers_24h,
    }
```

Missing values need thought: **a brand-new account has no median.** Use an explicit default and an `is_new` flag, and use the same ones in training.

### Log them with the decision

Last thing. **Write the feature values that were used into the decision log.** In six weeks, when this payment is confirmed as fraud and becomes a training example, we need what was known at 01:12. By then `payee_payers_24h` will say something completely different, partly because of this fraud.

### Reading the diagram

Three boxes have appeared: **transaction events** feeding a **stream aggregator**, which maintains **velocity features**, which feed **scoring.** There are two paths here with different jobs. **Trace the write path for the 01:11:30 payment and the read path for the 01:12:02 one**, and say how the first changed the answer for the second.

### What an interviewer will push on

*"What features would you use, and how are they available within 15 ms?"* Deviation from the user's history, velocity counts per account, card, device and payee over several windows and payee-side signals like account age and distinct payers. A stream processor maintains them in a low-latency store as events arrive, with atomic updates in the request path for the few counters that must be exact, and served values are logged for training.

> **New words**
> - **Velocity feature:** a count or sum of events for an entity over a recent time window.
> - **Mule account:** an account used to receive and pass on stolen money.
> - **HyperLogLog:** a compact structure that estimates the number of distinct values in a set.

### Check yourself

**1. A thief uses one phone to pay from eight different stolen accounts, once each. Which velocity feature catches it, and which misses it?**
Distinct accounts per device in the last day catches it. Payments per account in the last hour misses it, since each account shows one payment.

**2. Why update velocity counters in seconds, when spending medians can be updated nightly?**
Attacks unfold in minutes, so a count that lags reads as zero throughout the attack. A 90-day median barely changes in a day.

## 3
### A rule by lunchtime

At 10:40 on a Wednesday, the fraud team spots something. **Since 9 am, eleven victims have each been talked into paying exactly ₹4,999 to payees whose names contain "electricity-board".**

How should the system learn to stop this?

One answer: collect labels, retrain the model, evaluate it, shadow it and ship it. **That is one to three weeks, and the scam will run all afternoon.** Another answer: somebody writes three lines and they are live by 11.

Both answers are needed, which is why this system has two kinds of brain.

### Rules

A rule is a condition that a person wrote:

```yaml
- id: R-2291
  description: electricity board impersonation, Dec 2026
  when:
    payee_name_matches: "(?i)electricity.?board"
    payee_age_days: { lt: 30 }
    amount: { between: [4000, 6000] }
  then: challenge
  owner: fraud-ops
  expires: 2027-01-31
```

**Stored as data, loaded by the scoring service without a deploy.** Note the last two fields. Every rule has an owner and **an expiry date**, because the alternative is a system with 4,000 rules in five years that nobody dares touch.

What rules are good at, and not:

- **Immediate.** Minutes from noticing to enforcing
- **Explainable.** *It matched R-2291* is a complete answer to a customer complaint
- **Certain.** Sanctioned accounts and legal limits must be blocked every time
- **Narrow.** It catches this scam. When the scammers switch to "water-board", it catches nothing
- **Brittle together.** Hundreds of rules interact in ways nobody predicted

### A model

Now consider Lakshmi's payment from step 1. **What rule catches it?** New device *and* 40 times the usual amount *and* a three-day-old payee *and* 31 other payers *and* 1 am. Change the thresholds a little and it's a different rule. There are thousands of such combinations.

That is what a model is for. **It learns, from millions of past payments, how dozens of weak signals combine into one probability.**

```
amount_vs_median      40     ┐
txns_1h                6     │
device_age_min        40     │
paid_before        false     ├──▶  model  ──▶  0.87
payee_age_days         3     │
payee_payers_24h      31     │
hour                   1     ┘
```

- **Generalises** to combinations no one wrote down
- **Graded.** A probability, so it can drive three different actions
- **Slow to change.** Needs labels, training and validation
- **Harder to explain**, though not impossible

### Which model?

For this problem the standard answer is **gradient-boosted trees**, with LightGBM or XGBoost, and the reasons are worth giving:

| Requirement | Boosted trees |
|---|---|
| Features are tabular counts and ratios | **Their home ground** |
| 20 ms on CPU | A few hundred trees score in about **1 ms** |
| Missing values are common | Handled natively |
| Reasons required | **Per-prediction feature attributions (SHAP) are cheap** |
| Retrain weekly | Minutes to an hour |

A deep sequence model over the user's payment history can add something at large scale. **Start with trees.**

```python
import lightgbm as lgb

model = lgb.train(
    {"objective": "binary", "learning_rate": 0.05,
     "num_leaves": 63, "min_data_in_leaf": 500},
    lgb.Dataset(train[FEATURES], label=train.is_fraud),
    num_boost_round=400,
)
```

### Reasons from a model

*Explainable* was a requirement, so here is how. **SHAP values say how much each feature pushed this particular score up or down.** The top three, mapped to sentences, become the reasons:

```
score 0.87

+0.31  payee_payers_24h = 31   "receiving account was paid by
                                31 different people today"
+0.24  amount_vs_median = 40   "amount is 40× the usual"
+0.19  device_age_min   = 40   "device added 40 minutes ago"
```

An analyst can act on that in seconds, and support can explain it to Lakshmi.

### How the two combine

Run both on every payment, and be explicit about precedence:

```python
def evaluate(payment, f):
    hits = rules.matching(payment, f)

    hard = [r for r in hits if r.then == "block"]
    if hard:
        return Decision("block", reasons=[r.id for r in hard])

    score = model.predict(f)
    action = threshold(score, payment.amount)

    if any(r.then == "challenge" for r in hits) and action == "approve":
        action = "challenge"

    return Decision(action, score=score,
                    reasons=[r.id for r in hits] + explain(f))
```

Read it as three sentences. **A blocking rule wins outright. Otherwise the model proposes an action. A challenge rule can make that stricter, never looser.** Rules that loosen, such as allowlists, exist too and deserve much tighter control, since an allowlist is exactly what an insider would add.

### Rules are code, so treat them like it

A rule that says `amount > 500` where someone meant `50000` will challenge half the country, **in minutes, which is the same speed that made rules attractive.** So the fast path has guardrails:

- **Backtest before enabling**: run it over yesterday's payments and show what it would have done
- **Cap the blast radius**: a rule that would fire on more than 0.5% of traffic needs a second approver
- **One click to disable**
- **A dashboard per rule**: how often it fires and how often it was right

```
R-2291 backtest, last 24 h
  would have matched      214 payments
  later disputed          191            89% precision
  share of all traffic    0.00008%       ✓ safe to enable
```

### They feed each other

The relationship over time is the nice part:

```
new scam appears
      │
  analyst writes a rule              day 0
      │
  rule catches cases, which
  get reviewed and labelled          weeks
      │
  model retrains on those labels
  and learns the general pattern     month 2
      │
  rule expires, no longer needed     month 3
```

**Rules are the fast response and the model is the lasting one.**

### Reading the diagram

Two boxes have split out of scoring: **rules** and **boosted trees.** They run side by side on the same features. **Send the ₹4,999 electricity-board payment and Lakshmi's ₹48,000 payment through, and say which of the two boxes catches each.** Then say how long it would have taken the other box to learn to.

### What an interviewer will push on

*"Why have rules if you have a model?"* Different response times and guarantees. A rule can stop a new scam within minutes, encode legal requirements deterministically and be explained trivially. The model combines many weak signals and generalises, but takes weeks to learn a new pattern. I'd run both, let rules block or tighten, and govern rules with backtests, blast-radius limits, owners and expiry dates.

> **New words**
> - **Gradient-boosted trees:** an ensemble of small decision trees trained in sequence, each correcting the previous ones.
> - **SHAP values:** per-prediction estimates of how much each feature contributed to a model's output.
> - **Backtest:** running a rule or model over historical data to see what it would have done.

### Check yourself

**1. A new scam started this morning. Would you retrain the model today?**
No. There are few or no labels yet and a safe retrain takes time. Write a backtested rule now and let the confirmed cases feed the next retrain.

**2. Why give every rule an expiry date?**
Rules are written for patterns that fade, and they accumulate. An expiry forces someone to confirm a rule is still useful and keeps the rule set understandable.

## 4
### 0.34. Now what?

The model has looked at a payment and said **0.34.** A 34% chance of fraud. That is a measurement. **It isn't a decision, and turning one into the other is a separate design problem**, which many candidates skip.

### The naive threshold

The instinct is: above 0.5 is fraud, below is fine. Ask where 0.5 came from. **Nowhere. It is the middle of the range.** It takes no account of the fact that the two mistakes cost completely different amounts.

So price them.

### What does each mistake cost?

Take a ₹48,000 payment with a fraud probability of 0.34, and work out the expected cost of each action. We need a few numbers, **which come from the business and can be estimated:**

```
if we lose money to fraud             the amount, + ₹500 handling
if we block an honest customer        ₹800   (support, anger, churn)
if we challenge an honest customer    ₹40    (friction, some give up)
a challenge stops a fraudster         90% of the time
```

Now each action, one at a time:

```
APPROVE
  34% chance it's fraud     0.34 × ₹48,500           = ₹16,490
  66% chance it's fine      0.66 × ₹0                = ₹     0
                                                       ───────
                                                       ₹16,490

BLOCK
  34% chance it's fraud     0.34 × ₹0                = ₹     0
  66% chance it's fine      0.66 × ₹800              = ₹   528
                                                       ───────
                                                       ₹   528

CHALLENGE
  34% fraud, 10% get past   0.34 × 0.10 × ₹48,500    = ₹ 1,649
  66% fine, mild friction   0.66 × ₹40               = ₹    26
                                                       ───────
                                                       ₹ 1,675
```

For this payment, **block is cheapest**, at only 34% probability. That surprises people, and it is correct: the downside of approving is enormous.

### Same score, different amount

Now keep the probability at exactly 0.34 and change the amount to **₹300**, a payment to a tea stall:

```
APPROVE      0.34 × ₹800                            = ₹272
BLOCK        0.66 × ₹800                            = ₹528
CHALLENGE    0.34 × 0.10 × ₹800  +  0.66 × ₹40      = ₹ 38   ◀── cheapest
```

**Challenge.** Same score, different right answer, because the money at risk changed. This is the central point of the step: **the threshold depends on the amount.**

And at a score of 0.002 on a ₹300 payment, approving costs ₹1.60 in expectation and a challenge costs ₹40. **Approve, obviously**, as for the overwhelming majority of payments.

### In code

The whole policy is small:

```python
def decide(p, amount, c=COSTS):
    loss = amount + c.handling
    cost = {
        "approve":   p * loss,
        "challenge": p * (1 - c.challenge_stops) * loss
                     + (1 - p) * c.friction,
        "block":     (1 - p) * c.false_block,
    }
    return min(cost, key=cost.get)

decide(0.34, 48_000)   # 'block'
decide(0.34, 300)      # 'challenge'
decide(0.002, 300)     # 'approve'
```

Plot what it does across scores and amounts and you get a map:

```
amount
         │ challenge   challenge     block        block
 ₹50,000 │
         │ approve     challenge     challenge    block
  ₹5,000 │
         │ approve     challenge     challenge    block
    ₹300 │
         └──────────────────────────────────────────────▶ score
           0.001        0.05          0.34         0.95
```

**Big payments get stopped on less suspicion. Small ones are allowed more.** That is how an experienced human would behave, and it fell out of writing down the costs.

### This requires the score to be a probability

Notice that `p` was multiplied by rupees. **If the model says 0.34 when the true rate for such payments is 0.05, every line of that arithmetic is wrong.** So the model's outputs must be **calibrated**, checked by comparing predicted against observed rates, and recalibrated after each retrain.

This matters particularly here because fraud models are often trained with non-fraud downsampled or fraud up-weighted, **both of which distort the probabilities** until corrected.

### Keep policy out of the model

A structural choice worth pointing out. **The model estimates a probability. A separate, small policy decides what to do about it.** They change for different reasons:

| Change | What you touch |
|---|---|
| New kind of fraud appears | The model |
| Support says challenges are driving customers away | **The policy: raise `friction`** |
| Diwali week, more large genuine purchases | The policy |
| A new, better challenge method stops 98% | **The policy: `challenge_stops`** |

None of the last three needs a retrain. **They are config changes, made by the risk team, with a backtest.**

### Other constraints on the policy

The pure cost minimum is the starting point, and real systems add:

- **Review capacity.** 60 analysts can look at perhaps 15,000 cases a day, so the band that goes to a human is sized to that. Step 5
- **Customer history.** `false_block` isn't ₹800 for everyone. Blocking a merchant who does ₹2 crore a month with you costs far more
- **Regulation.** Some payments require additional authentication regardless of score
- **A ceiling on challenge rate**, as a safety net: if it jumps from 2% to 20% in an hour, something is broken and someone should be paged

### Reading the diagram

A new box where the two brains meet: **decision, approve · challenge · block.** It has inputs from the rules and from the trees. **Do the arithmetic for one payment of your own choosing: pick an amount and a probability and compute all three costs.** If you can do that on a whiteboard in ninety seconds, you have this step.

### What an interviewer will push on

*"Your model outputs a fraud probability. How do you decide what to do with it?"* By expected cost. I estimate the cost of a missed fraud, which scales with the amount, the cost of blocking a good customer and the cost and effectiveness of a challenge, then pick the action with the lowest expected cost per payment. That makes thresholds amount-dependent, requires calibrated probabilities and keeps policy tunable separately from the model.

> **New words**
> - **Expected cost:** the sum of each possible outcome's cost weighted by its probability.
> - **Decision policy:** the logic that maps a model's score and context to an action.

### Check yourself

**1. A payment of ₹2,000 has p = 0.60. With the costs above (handling ₹500, false block ₹800, friction ₹40, challenge stops 90%), which action is cheapest?**
Approve costs 0.6 × 2,500 = ₹1,500. Block costs 0.4 × 800 = ₹320. Challenge costs 0.6 × 0.1 × 2,500 + 0.4 × 40 = ₹166. Challenge.

**2. The company adopts a challenge method that stops 99% of fraudsters instead of 90%. What has to change?**
Only the policy parameter. More payments will be routed to challenge instead of block. The model is unaffected.

## 5
### The ones nobody is sure about

The policy handles most payments by itself. **There remains a band where the score is middling, the amount is large and both automatic answers feel wrong.** A ₹3.2 lakh payment from a small textile business to a new supplier, scored 0.22. Blocking it could cost a client their Diwali stock. Approving it could cost ₹3.2 lakh.

That is what the review team is for.

### What reviewing looks like

A case opens on an analyst's screen. **The quality of this screen decides how good the humans can be**, so it is part of the design:

```
┌──────────────────────────────────────────────────┐
│ ₹3,20,000 → Surat Silk Traders          held 4m  │
│ from  Meenakshi Textiles, customer since 2020    │
│                                                  │
│ why it's here                        score 0.22  │
│  + first payment to this payee                   │
│  + 6× their largest payment in 90 days           │
│  − usual device, usual city, usual hours         │
│  − payee account is 4 years old, GST verified    │
│                                                  │
│ their history   412 payments, 0 disputes         │
│ linked          no flagged devices or payees     │
│                                                  │
│ [ approve ]  [ call customer ]  [ block ]        │
│ reason: ____________________                     │
└──────────────────────────────────────────────────┘
```

Everything needed for the decision is on one screen: **the reasons for and against, the history and the links to known bad things.** An analyst decides this in under a minute. Without it, they would spend ten minutes across five tools.

### You can't review much

Do the capacity arithmetic early, because it constrains the whole design:

```
60 analysts × 6 productive hours × 40 cases an hour
                                  = 14,400 cases a day

payments a day                    = 260,000,000

share that can be reviewed        = 0.0055%
                                    1 in 18,000
```

**Human review is a very scarce resource.** So the question is never *should uncertain cases go to a person?* It is **which 14,400, out of the millions that are somewhat uncertain?**

### Choosing what they see

Sort by **how much a human decision is worth.** A simple and good proxy is expected loss, with a queue that is sized to capacity:

```python
def review_priority(p, amount):
    uncertainty = 4 * p * (1 - p)        # highest near p = 0.5
    return amount * uncertainty

def route(payment, p, queue):
    value = review_priority(p, payment.amount)
    if value > queue.admission_threshold():
        return Hold(minutes=15)
    return policy.decide(p, payment.amount)
```

`admission_threshold` rises when the queue is long and falls when analysts are idle. **On a quiet night they see more cases, and during an attack only the largest.**

### A held payment needs a deadline

While a case is queued, a customer is waiting. **So every hold has a timeout and a default.** If no analyst has decided in 15 minutes, the policy's automatic answer applies.

This also changes the interface from step 1: the payment service must handle a **pending** state, with a message to the customer, *We're checking this payment. It usually takes a few minutes*, and a callback when it resolves. For instant retail payments, holding is usually impossible and a challenge is used instead. **Review fits large or business payments, and after-the-fact investigation of the rest.**

### The second product of review: labels

Here is the part that makes the team much more valuable than the cases it decides. **Every verdict is a labelled example, produced in minutes.** Compare the alternatives:

| Label source | Arrives after | Reliability |
|---|---|---|
| Customer dispute | **Days to months** | Good, and many victims never report |
| Bank chargeback or police complaint | Months | High, partial |
| **Analyst verdict** | **Minutes** | **Good, with some disagreement** |

When a new scam appears, **the analysts' labels from the first afternoon are what the rule is validated on and what the model eventually learns from.** So the reason field on that screen isn't bureaucracy. It is data.

```sql
CREATE TABLE verdicts (
  decision_id  uuid        PRIMARY KEY,
  analyst_id   int         NOT NULL,
  verdict      text        NOT NULL,   -- fraud | genuine | unsure
  pattern      text,                   -- mule, sim_swap, impersonation
  decided_at   timestamptz NOT NULL,
  seconds      int         NOT NULL
);
```

`unsure` is a deliberate option. **Forcing a choice on an unknowable case puts noise into the training data.**

### Careful: these labels are not a random sample

A trap to name. **Analysts see cases the system found uncertain and valuable.** They never see the payment that scored 0.001 and was in fact fraud. A model trained only on reviewed cases learns about the middle of the distribution and nothing about its own blind spots.

So a small slice of the queue, say 3%, is **drawn at random from all payments**, including confidently approved ones. Most are boring. **The occasional one that isn't is the most valuable case of the week.** Step 8 returns to this.

### Humans need monitoring too

Briefly, because it is realistic:

- **Agreement**: send some cases to two analysts and measure how often they agree
- **Outcomes**: compare verdicts with disputes that arrive later
- **Fatigue**: approval rates often drift upward towards the end of a shift
- **Insiders**: an analyst who approves every payment to one payee is a fraud signal of their own. **Cases are assigned randomly and large approvals need two people**

### Clusters, not cases

One multiplier worth mentioning. When an analyst confirms that `quickfix.services` is a mule account, **the valuable action is rarely about that one payment.** It is: freeze the payee, list the other 30 people who paid it today and contact them. So the tool needs a *show everything linked* button, over shared devices, payees and phone numbers. **One verdict can resolve fifty cases.**

### Reading the diagram

A new box hangs off the decision, on an arrow labelled **unsure**: **analyst review.** The arrow's label is doing work. **Say what makes a payment "unsure enough" to travel along it, given 14,400 slots a day.** Then trace where an analyst's verdict goes afterwards, and name two boxes it eventually changes.

### What an interviewer will push on

*"You have a team of 60 analysts. How do you use them?"* They can see roughly 1 in 18,000 payments, so I prioritise by amount and uncertainty with an admission threshold that adapts to queue length, give holds a deadline with an automatic default and show reasons and history on one screen. Their verdicts are fast labels for rules and retraining, with a random slice added because the queue is otherwise a biased sample.

> **New words**
> - **Review queue:** the set of cases routed to human analysts for a decision.
> - **Verdict:** an analyst's recorded judgement on a case, reused as a training label.

### Check yourself

**1. Analysts can handle 10,000 cases a day and the policy would send them 90,000. What gives?**
The admission threshold. Only the highest-value uncertain cases are held, and the rest get the policy's automatic action, usually a challenge.

**2. Why include randomly chosen, confidently approved payments in the review queue?**
They are the only way to discover fraud the model scores as safe. A queue built only from the model's uncertain cases can't reveal its blind spots.

## 6
### The scoring service is down

8:40 pm on the first of the month. Salaries have landed and the whole country is paying rent. **The Redis cluster that holds the velocity features fails over, and for ninety seconds every feature read times out.**

12,000 payments a second are arriving, each waiting for an answer from a system that doesn't have one. **What should it say?**

### The two easy answers are both terrible

**Approve everything**, known as failing open. Customers are happy. And fraudsters, who probe systems continuously, **notice within minutes that nothing is being stopped.** Ninety seconds of no checks, on a system processing ₹200 crore an hour, can be an extremely expensive ninety seconds.

**Block everything**, known as failing closed. No fraud. And **a million people can't pay rent, buy medicine or settle a hospital bill**, at 8:40 pm, because a cache restarted. It is on the news by nine.

The right design is neither, and it has to be decided long before 8:40.

### A ladder

As with most good failure handling, there are **several rungs, each using less and risking a little more:**

```
everything healthy
   rules + model + velocity features              full service
        │
        │  feature store slow or down
        ▼
   rules + model on request-only features         degraded
   + conservative limits
        │
        │  model also unavailable
        ▼
   rules + static limits only                     minimal
        │
        │  scoring service unreachable
        ▼
   payment service's own fallback limits          last resort
```

### What "conservative limits" means

The middle rungs are simple enough to write down, and writing them down is the answer:

```python
def degraded_decision(p):
    if p.payee_on_blocklist:
        return "block"
    if p.amount <= 2_000:
        return "approve"           # rent for a chai stall: let it go
    if p.amount <= 25_000 and p.payee_known_to_payer:
        return "approve"
    if p.amount <= 100_000:
        return "challenge"         # PIN again, on registered device
    return "block"
```

Read it as a risk statement. **Small payments and payments to people you've paid before go through. Medium ones get a challenge. Large ones wait.** The maximum loss per payment is bounded by construction, and the overwhelming majority of customers notice nothing.

These thresholds are **agreed with the risk team in advance, in config.** Nobody invents them during an incident.

### In the request path

```python
async def score(payment):
    try:
        async with asyncio.timeout(0.060):
            f = await features.get(payment)
            return decide(rules.run(payment, f), model.predict(f))
    except (TimeoutError, FeatureStoreError) as e:
        metrics.increment("fraud.degraded", reason=type(e).__name__)
        d = degraded_decision(payment)
        return Decision(d, degraded=True)
```

Three details. **The timeout is 60 ms**, inside the 100 ms budget, so there is time left to produce the fallback answer. **The decision is marked `degraded`**, so these payments can be re-examined afterwards. And **there is a counter**, because a system quietly running on its fallback for a week is a classic way to lose a lot of money.

### Stop asking a dead thing

At 12,000 requests a second, if every request waits 60 ms to discover that Redis is down, the scoring servers fill with waiting requests. **A circuit breaker fixes this**: after the failure rate crosses a threshold, stop calling the feature store entirely, go straight to the fallback and let a trickle of requests through to detect recovery.

```
closed     calls go through
   │  >20% failing over 5 s
   ▼
open       no calls. fallback immediately, in ~1 ms
   │  after 10 s
   ▼
half-open  1% of calls go through
   │  they succeed
   ▼
closed
```

### After the incident

When Redis is back, two jobs remain. **Rebuild the counters** by replaying the last day of events from Kafka, since a velocity counter that restarted at zero will call a thief's sixth payment their first. And **re-score the payments that were approved in degraded mode**, asynchronously, with full features, sending anything alarming to the analysts. You can't unsend money, and you can freeze a mule account before it is emptied.

### Test it on purpose

A fallback that has never run is a guess. **Once a month, route 1% of traffic through the degraded path deliberately**, and once a quarter take the feature store away in a game day. The first time this code runs shouldn't be at 8:40 on the first.

### Now the callout: the labels you never get

This step carries one more idea, and it is an important one: **blocked payments never get a true label. Say how you measure that bias.**

Think about what happens after a block. **The payment didn't occur.** Nobody's money was stolen, nobody files a dispute. So was it fraud? **You will never know.**

```
approved payments   ──▶  some are disputed   ──▶  labelled fraud
                    ──▶  most aren't         ──▶  labelled genuine

blocked payments    ──▶  nothing happens     ──▶  ??????
```

This corrupts two things:

1. **You can't measure precision on blocks.** If the system blocks a million payments a month and 400,000 of them were honest, **no dashboard will say so**
2. **Retraining learns from a filtered world.** If blocked payments are labelled fraud by default, the model is taught that its own suspicions were right, and becomes more certain each cycle. If they are dropped, the model stops seeing the fraud it is good at catching

The classic example: a model starts blocking payments from a small town for a bad reason. **Every block confirms nothing and contradicts nothing, so the error can persist for years.**

### How to measure it

Three answers, strongest last:

- **Challenge instead of block where possible.** A customer who completes a PIN challenge and never disputes is evidence of a genuine payment
- **Contact a sample of blocked customers.** An analyst rings 200 a week: *was this you?*
- **A small random holdout.** Let a tiny, random share of payments that *would* have been blocked go through, **restricted to small amounts**, and observe what happens

```python
def maybe_holdout(payment, decision):
    if (decision == "block" and payment.amount < 2_000
            and random.random() < 0.002):
        return "approve", {"holdout": True}
    return decision, {}
```

It costs a known, budgeted amount of fraud, **and it is the only unbiased estimate of how often the blocks are wrong.**

### Reading the diagram

The boxes are unchanged, and this step is about removing them. **Cross out velocity features and say what the system does. Cross out the boosted trees as well and say it again. Cross out scoring altogether.** You should have an answer at each stage, and a bound on the loss. Then point to the arrow out of the decision box along which no label ever comes back.

### What an interviewer will push on

*"What happens if your fraud service times out, and how do you know your blocks are correct?"* It degrades in steps to rules and pre-agreed limits by amount and payee familiarity, behind a circuit breaker, with degraded decisions marked and re-scored later. On blocks: they produce no natural labels, so I'd prefer challenges where possible, sample blocked cases for outreach and keep a small random holdout on low-value payments to estimate the false block rate.

> **New words**
> - **Fail open / fail closed:** on failure of a check, allowing everything or refusing everything.
> - **Circuit breaker:** a mechanism that stops calling a failing dependency for a period and uses a fallback instead.
> - **Selective labels:** the problem that outcomes are observed only for cases the system chose to allow.

### Check yourself

**1. After a feature store outage, fraud losses stay elevated for two hours although everything has recovered. What might explain it?**
The velocity counters restarted empty, so bursts of payments look like first payments until the counters refill. They should be rebuilt from the event log.

**2. A dashboard shows that 100% of blocked payments had no dispute filed, and a manager concludes blocking is working perfectly. What is wrong?**
Blocked payments didn't happen, so nothing could be disputed. The figure says nothing about whether they were fraudulent or honest.

## 7
### 99.9% accurate

A vendor pitches the company a fraud model. The slide says:

> **99.9% accuracy**

Somebody on the risk team asks to see the code. It is:

```python
def is_fraud(payment):
    return False
```

**It is 99.9% accurate.** Fraud is one payment in a thousand, so a function that says "not fraud" to everything is right 999 times out of 1,000. It catches nothing whatsoever.

That is the callout on this step, *"accuracy" is the wrong metric here, and say why*, and now you can say why: **when one class is very rare, accuracy is dominated by the common class and tells you nothing about the rare one.**

### Four boxes

To talk about this properly you need a small table that is worth being completely fluent in. Every decision lands in one of four boxes. **Take one million payments, of which 1,000 are fraud**, and a model that flags some of them:

```
                      actually FRAUD     actually GENUINE
                   ┌──────────────────┬───────────────────┐
  model FLAGGED    │       800        │      4,200        │   5,000 flagged
                   │    caught        │   false alarms    │
                   ├──────────────────┼───────────────────┤
  model PASSED     │       200        │     994,800       │
                   │    missed        │   correctly left  │
                   └──────────────────┴───────────────────┘
                        1,000              999,000
```

From these four numbers come the two metrics that matter.

### Recall: how much did we catch?

Look down the fraud column. **Of the 1,000 frauds, we caught 800.**

```
recall = 800 / 1,000 = 80%
```

### Precision: when we raised a flag, were we right?

Look across the flagged row. **Of the 5,000 payments we flagged, 800 were fraud.**

```
precision = 800 / 5,000 = 16%
```

So roughly **five honest people interrupted for every fraudster caught.** Whether that is acceptable depends entirely on what "flagged" does. For a PIN challenge, probably. For a block, certainly not.

And for completeness, this model's accuracy is 99.56%, **which is worse than the function that does nothing.** That should settle any remaining attachment to accuracy.

### They trade against each other

The model outputs a score, and where you draw the line decides both. **Lower the threshold and you catch more and annoy more.**

```
threshold   flagged   recall   precision   honest people interrupted
   0.90        600      42%       70%                 180
   0.50      5,000      80%       16%               4,200
   0.20     30,000      93%        3%              29,070
   0.05    180,000      98%       0.5%            179,020
```

Read the last column downward. **The last five points of recall cost 150,000 interruptions.** There is no correct row in this table. There is a row that is correct *for a given set of costs.*

### So price it

Which brings the expected-cost thinking from step 4 back, now as the way to evaluate a model. **Convert both errors to rupees and add them up:**

```
assume   average missed fraud     ₹15,000
         one challenge, honest    ₹40

threshold   missed   cost of misses   cost of friction    TOTAL
   0.90      580        ₹87.0 L           ₹0.1 L         ₹87.1 L
   0.50      200        ₹30.0 L           ₹1.7 L         ₹31.7 L
   0.20       70        ₹10.5 L          ₹11.6 L         ₹22.1 L   ◀── best
   0.05       20        ₹ 3.0 L          ₹71.6 L         ₹74.6 L
```

With these costs, **0.20 is the best operating point**, at a precision of 3%, which sounded terrible two tables ago. Change the friction cost to ₹400, say because the action is a phone call, and the answer moves to 0.50.

This is the thing to show an interviewer: **the threshold is an output of the costs, and you can compute it.**

```python
def total_cost(y, p, amounts, t, friction=40, stop=0.9):
    flagged = p >= t
    fraud = y == 1
    missed  = (amounts * (fraud & ~flagged)).sum()
    leaked  = (amounts * (fraud & flagged)).sum() * (1 - stop)
    bother  = (~fraud & flagged).sum() * friction
    return missed + leaked + bother

best = min(np.linspace(0.01, 0.99, 99),
           key=lambda t: total_cost(y, p, amounts, t))
```

### By amount

The title of this step in the outline is *price both mistakes*, **by amount**. A missed ₹300 fraud and a missed ₹3 lakh fraud are the same cell in the four-box table and a thousandfold different in reality. So two refinements:

- **Report value-weighted recall** alongside count recall: *we stopped 80% of fraudulent payments and 93% of fraudulent rupees*
- **Choose thresholds per amount band**, which the per-payment expected-cost policy from step 4 does automatically

It is common, and healthy, for these to diverge. **A model can have mediocre count recall and excellent value recall**, because it is strict where the money is.

### What to report

A reasonable dashboard for this system, and who each number is for:

| Metric | Answers | Audience |
|---|---|---|
| **Fraud loss, basis points of volume** | How much are we losing? | **Leadership** |
| Value-weighted recall | What share of fraudulent money do we stop? | Risk team |
| **Challenge rate and block rate on all traffic** | How much are we bothering customers? | **Product** |
| Precision of blocks, from the holdout | When we refuse, are we right? | Risk, compliance |
| PR-AUC | Is model v32 better than v31, across thresholds? | ML team |

A note on the last. **ROC-AUC, the more familiar curve, looks flattering on imbalanced data**, because its false positive rate has 999,000 in the denominator and barely moves. The **precision–recall curve** shows the trade-off you actually face.

### And check who is being bothered

One more cut. **Compute the false alarm rate by segment: region, language, age band, new against established customers.** A model can have a fine overall rate and be challenging elderly users in one state at five times the average, because of some proxy it has learned. That is a product problem, and potentially a regulatory one.

### Reading the diagram

No new boxes. **Everything in this step lives inside the one labelled decision.** Draw the four-box table next to it and fill it in for a hypothetical day. Then answer the question an interviewer likes: *which of the four cells does a PIN challenge make cheaper, and which does it do nothing for?*

### What an interviewer will push on

*"How would you evaluate a fraud model?"* Not with accuracy, since predicting "not fraud" scores 99.9%. I'd look at precision and recall, the PR curve for comparing models and then choose the operating point by expected cost, with missed fraud valued by amount and false alarms by the cost of the action taken. I'd report value-weighted recall, challenge and block rates and false alarm rates by customer segment.

> **New words**
> - **Precision:** of the cases flagged, the share that are truly positive.
> - **Recall:** of the truly positive cases, the share that were flagged.
> - **PR-AUC:** the area under the precision–recall curve, a summary of model quality suited to rare positives.
> - **Basis point:** one hundredth of one per cent.

### Check yourself

**1. Out of 100,000 payments, 100 are fraud. A model flags 1,000 and 70 of those are fraud. What are precision and recall?**
Precision is 70 / 1,000 = 7%. Recall is 70 / 100 = 70%.

**2. Why can a threshold with 3% precision be the right choice?**
If a false alarm costs ₹40 of friction and a miss costs ₹15,000, about 375 false alarms cost as much as one missed fraud. Low precision can minimise total cost.

## 8
### The first day of a new model

A new model, v32, has been trained. **On last quarter's data it catches 9% more fraudulent rupees at the same challenge rate.** On a business losing ₹4 crore a month to fraud, that is real money, and there is pressure to switch it on today.

Consider what "switch it on" means here. **At 12,000 payments a second, if v32 has a bug that doubles the block rate, then within ten minutes tens of thousands of people have been refused**, some of them at a pharmacy counter. So it isn't switched on. It is introduced.

### Stage 1: shadow

**Every live payment is scored by both models. Only v31's answer is used.** v32's answer is written down.

```
payment ──▶ features ──┬──▶  v31  ──▶  CHALLENGE  ──▶  payment service
                       │
                       └──▶  v32  ──▶  APPROVE    ──▶  log only
```

```python
async def decide(payment):
    f = await features.get(payment)
    live = policy.decide(v31.predict(f), payment.amount)

    fire_and_forget(shadow_log, payment.id,
                    live=live,
                    shadow=policy.decide(v32.predict(f), payment.amount))
    return live
```

The shadow call is off the critical path, so **if v32 is slow or crashes, no customer knows.**

### What shadow tells you on day one

Before any labels exist, a lot:

```
shadow report, v32, first 24 h, 260M payments

scoring errors                0
p99 latency                   24 ms              ✓
would-be challenge rate       2.1%   (v31: 2.0%)  ✓
would-be block rate           0.31%  (v31: 0.12%) ◀── 2.6×
decisions that differ         0.9%
```

**The block rate line has just prevented an incident.** Investigating takes an afternoon: a feature, `device_age_min`, is in minutes in production and was in hours in the training extract. Every device looked brand new to v32.

Offline evaluation could never have found that. **Shadow found it, for free, with no customer affected.**

### Read the disagreements

Once the obvious problems are fixed, the most informative thing in the system is **the set of payments where the two models disagree.** It is under 1% of traffic, and it is precisely where v32 will change the company's behaviour.

```sql
SELECT payment_id, amount, live, shadow
FROM   shadow_log
WHERE  live <> shadow
ORDER  BY amount DESC
LIMIT  200;
```

Give those to analysts. **A few hundred reviewed disagreements answer the question that matters: when they differ, who is right?**

```
analysts reviewed 500 disagreements

v32 would stop, v31 let through     240    fraud in 198  ✓ v32 better
v32 would allow, v31 stopped        260    fraud in  31  ✓ mostly better
                                           note: 24 of the 31 are
                                           one pattern, SIM swap
```

That last note is gold. **v32 is better overall and has a specific new blind spot.** It gets a rule to cover it before it goes live.

### Stage 2: canary

Now let it decide, for 2% of accounts, chosen by hashing the account id so that **one customer gets one model consistently.** With automatic rollback:

```yaml
canary:
  model: v32
  share: 2%
  rollback_if:
    block_rate:      "> 1.5x control over 15m"
    challenge_rate:  "> 1.3x control over 15m"
    support_tickets: "> 1.5x control over 1h"
    p99_latency:     "> 80ms over 5m"
```

Note that every trigger is **something visible within minutes.** Fraud losses will take weeks to measure, so the fast proxies guard the door.

### Stage 3: ramp, and keep watching

```
week 1–2   shadow
week 3     canary 2%
week 4     25%
week 5     50%
week 6     98%     2% stays on v31 for three months
```

The 2% left on v31 is a **holdback.** When disputes for these weeks mature in March, it gives the honest comparison: **fraud losses under v32 against v31, over the same period, against the same fraudsters.**

And because fraudsters adapt, expect the advantage to shrink over months. That is normal, and it is why the pipeline that produced v32 should be able to produce v33.

### The other holdout

There are two different held-out groups in this system and interviewers sometimes probe the difference:

| | **Holdback on the old model** | **Random holdout from blocking** |
|---|---|---|
| What it is | 2% of accounts still served by v31 | A tiny share of would-be-blocked small payments, allowed through |
| Question it answers | **Is v32 better than v31?** | **How often are our blocks wrong?** |
| Duration | Months, per launch | **Permanent** |
| Cost | Slightly more fraud on 2% of traffic | A small, budgeted amount of fraud |

The callout on this step is about the second: **a small random holdout is what keeps the labels honest.** Without it, every future model is trained only on outcomes that previous models permitted, and the system gradually loses the ability to discover that it is wrong.

### What never goes through this slowly

One balancing point. Six weeks is right for a model. **It would be absurd for this morning's electricity-board scam**, which is why rules have their own path: backtest, enable in minutes, expire. The system has a fast lane and a careful lane, and knowing which change belongs in which is most of operating it.

### The whole answer, in one minute

> "It's a synchronous service that returns approve, challenge or block in under 100 ms. A stream processor maintains velocity features per account, device and payee. Rules handle known patterns and can change in minutes, boosted trees combine weak signals into a calibrated probability and a policy picks the action with the lowest expected cost for that amount. Analysts review a prioritised slice and produce fast labels. It degrades to conservative limits on failure, a random holdout counters the missing labels on blocks and new models go through shadow, canary and a holdback."

### Reading the diagram

The complete system. **For the last time, run Lakshmi's ₹48,000 payment at 1:12 am through every box**: features, rules, trees, decision. Say what the answer is and what three reasons come back with it. Then introduce v32 into the picture and draw where its output goes in week one, in week three and in week six.

### What an interviewer will push on

*"You have a new fraud model that's better offline. How do you put it into production?"* Shadow it on live traffic first to catch serving bugs and compare action rates, have analysts review the disagreements, then canary on a small share of accounts with automatic rollback on block rate, challenge rate, tickets and latency, and ramp over weeks while keeping a holdback on the old model to measure losses once labels mature.

> **New words**
> - **Shadow mode:** running a new model on live traffic and logging its decisions without acting on them.
> - **Holdback:** a share of traffic kept on the previous version after launch, for long-term comparison.

### Check yourself

**1. In shadow, a new model has the same overall flag rate as production but disagrees with it on 30% of flagged payments. Is the matching flag rate reassuring?**
Not very. It would be flagging a substantially different set of customers. Review the disagreements before letting it act.

**2. Why roll back a canary on support tickets and block rate instead of on fraud losses?**
Fraud losses are only known weeks later, when disputes arrive. Rollback needs signals that move within minutes.

**3. A director asks to remove the random holdout because "we're knowingly letting fraud through". What do you say?**
It is a small, capped cost that buys the only unbiased measure of how many honest customers we refuse and of fraud the model has stopped seeing. Without it, errors in blocking can persist indefinitely and retraining reinforces them.
