## 1
### The best fraud model in the world

I have built a fraud detector for your payments company. **It is 99.9% accurate.** I would like a bonus. Here is the entire source code:

```python
def is_fraud(transaction):
    return False
```

It says that nothing is ever fraud. And the claim about its accuracy is true. Check it.

### Counting

Last month you processed a million transactions. **One in a thousand was fraudulent.**

```
genuine transactions    999,000
fraudulent                1,000
                      ─────────
total                 1,000,000
```

My function says *genuine* for all of them.

```
genuine, called genuine     999,000   correct
fraud,   called genuine       1,000   wrong
                          ─────────
correct            999,000 / 1,000,000  =  99.9%
```

**99.9% accurate, and it has caught exactly zero frauds.** At ₹30,000 a fraud, it has just cost you ₹3 crore while reporting an excellent score.

### What happened

Nothing was miscalculated. **Accuracy answered the question it was asked: what share of predictions were right?** It was the wrong question.

Accuracy gives every transaction one equal vote. So when 999 out of every 1,000 votes belong to genuine transactions, **the score is almost entirely about them.** The 1,000 cases that the whole system exists for are a rounding error.

This situation, where one class is far rarer than the other, is called **class imbalance**, and it is the normal state of affairs for the problems people most want to solve:

| Problem | How rare is the interesting case | Accuracy of always saying "no" |
|---|---:|---:|
| Card fraud | 1 in 1,000 | **99.9%** |
| An ad being clicked | 1 in 100 | **99%** |
| A serious disease in a screening | 1 in 500 | **99.8%** |
| A machine failing tomorrow | 1 in 10,000 | **99.99%** |
| A spam email | 1 in 2 | 50% |

Look at the last row for contrast. When the classes are balanced, accuracy is a perfectly reasonable number. **The more lopsided the data, the less it means.**

### It can point the wrong way

It is worse than uninformative. Accuracy can actively **prefer the useless model.** Suppose someone builds a real detector:

```
model B
  catches 800 of the 1,000 frauds
  wrongly flags 4,000 genuine transactions

  correct = 995,000 + 800 = 995,800
  accuracy = 99.58%
```

Compare:

| | Accuracy | Frauds caught | Money lost to fraud |
|---|---:|---:|---:|
| `return False` | **99.90%** | 0 | ₹3.0 crore |
| Model B | 99.58% | **800** | **₹60 lakh** |

**If you chose between them by accuracy, you would ship the function that does nothing.** And a training process tuned to maximise accuracy would drift toward it for the same reason.

### The habit

Two questions to ask whenever someone quotes a score at you, and they will save you repeatedly:

1. **"What would I get by always predicting the most common answer?"** This is the baseline. 99.9% is unimpressive if doing nothing scores 99.9%
2. **"How did it do on the cases we care about?"** Of the frauds, how many did it catch?

The second question is the start of a better set of numbers, and the next step builds them.

### It hides inside averages too

The same trap appears without any rare class at all. A voice assistant is **95% accurate** overall. Broken down:

```
speakers with a Delhi accent     98%   (70% of test audio)
speakers with a Tamil accent     94%   (25%)
speakers with a Manipuri accent  61%   ( 5%)
```

For one group of customers, the product does not work, **and the headline number is excellent.** So a second habit: **break the metric down by the segments that matter before believing it.**

### Reading the diagram

Three boxes in a row: **1,000,000 transactions** go into a model that **always says OK**, and out come **1,000 frauds missed.** Then read the metrics beside it: **accuracy 99.9, recall 0.** Those two numbers are about the same model at the same time. By the end of the next step you'll know exactly what the second one is.

### What an interviewer will push on

*"Our fraud model is 99.5% accurate. Is that good?"* I can't tell. If fraud is 0.1% of traffic, predicting "not fraud" always scores 99.9%, so this could be worse than nothing. I'd want the base rate, then precision and recall on the fraud class and the performance on important segments.

> **New words**
> - **Class imbalance:** a dataset in which one outcome is much rarer than the other.
> - **Base rate:** how common the positive outcome is overall.
> - **Segment:** a subset of the data, such as one region or device type, on which a metric is computed separately.

### Check yourself

**1. 2% of emails to a company are phishing. What accuracy does a model get by marking every email as safe?**
98%.

**2. A model's overall accuracy is 96% and it serves ten cities. What would you check before launching?**
Its performance in each city separately, since a large failure in a small city can be invisible in the average.

## 2
### Four things can happen

If accuracy is one blurred number, the fix is to look at what it is blurring together. For a yes-or-no prediction, **there are only four possible outcomes**, and everything else in this lesson is arithmetic on them.

### The four

A transaction is either fraud or it isn't. The model either flags it or it doesn't. Two times two:

| | **Really fraud** | **Really genuine** |
|---|---|---|
| **Model flags it** | **True positive.** Caught a thief | **False positive.** Blocked Meera buying a fridge |
| **Model lets it through** | **False negative.** A thief got away | **True negative.** Nothing happened, correctly |

The names decode mechanically, which is worth learning once:

- The **second word** is what the model said: *positive* means it flagged
- The **first word** is whether it was right: *true* means yes

So a *false positive* is: the model said positive, and that was false. **A false alarm.** A *false negative*: it said negative, and that was false. **A miss.**

This grid is called a **confusion matrix.**

### Fill it in

Run model B over last month's million transactions:

```
                     really fraud   really genuine
                    ┌────────────┬────────────────┐
  flagged           │  TP   800  │   FP    4,000  │    4,800 flagged
                    ├────────────┼────────────────┤
  let through       │  FN   200  │   TN  995,000  │  995,200 let through
                    └────────────┴────────────────┘
                       1,000          999,000
```

Four numbers, and you can now see the model. **It caught 800 thieves, missed 200 and annoyed 4,000 honest people.** None of that was visible in "99.58% accurate".

### Two questions, two metrics

From this grid come the two numbers you will use for the rest of your career. Each is the answer to a question a real person would ask.

**The head of fraud asks: "Of all the fraud that happened, how much did we catch?"**

Look down the *really fraud* column. 1,000 frauds, 800 caught.

```
recall  =  TP / (TP + FN)  =  800 / 1,000  =  80%
```

That is **recall.** It is about **not missing things.**

**The head of customer support asks: "When we block someone, how often are we right?"**

Look along the *flagged* row. 4,800 blocked, 800 of them fraud.

```
precision  =  TP / (TP + FP)  =  800 / 4,800  =  17%
```

That is **precision.** It is about **not raising false alarms.** At 17%, **five out of every six people we block have done nothing wrong.**

### A way to never mix them up

They are easy to confuse under pressure. One picture fixes it. Think of fishing with a net in a lake that contains fish and old boots.

- **Recall**: of all the fish in the lake, how many are in your net?
- **Precision**: of everything in your net, how much is fish?

A gigantic net gets every fish and every boot: **high recall, terrible precision.** A single careful hook gets one fish and no boots: **perfect precision, terrible recall.**

### In code

```python
def precision_recall(y_true, y_pred):
    pairs = list(zip(y_true, y_pred))
    tp = sum(t and p for t, p in pairs)
    fp = sum(p and not t for t, p in pairs)
    fn = sum(t and not p for t, p in pairs)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall    = tp / (tp + fn) if tp + fn else 0.0
    return precision, recall
```

Notice what appears in neither formula: **TN.** The 995,000 uneventful transactions, the ones that made accuracy meaningless, **are not in either.** That is precisely why these two work on imbalanced data.

### Now re-score the useless model

Put `return False` through the same grid:

```
                really fraud   really genuine
  flagged            0               0
  let through    1,000         999,000

recall     = 0 / 1,000 = 0%
precision  = 0 / 0     = undefined. it never flagged anything
```

**Recall 0%.** It is exposed immediately.

### One number, if you must

Sometimes you need a single figure to rank models. **F1** combines the two:

```
F1  =  2 × precision × recall / (precision + recall)
```

It is the harmonic mean, and the reason for that choice is that **it stays low if either one is low.**

| Precision | Recall | Ordinary average | **F1** |
|---:|---:|---:|---:|
| 80% | 80% | 80% | **80%** |
| 17% | 80% | 48% | **28%** |
| 100% | 1% | 50% | **2%** |

Look at the last row. A model that catches one fraud in a hundred would score a respectable-looking 50% on an ordinary average. **F1 calls it what it is.**

F1 has a hidden assumption, though: **that a miss and a false alarm matter about equally.** They usually don't, which is the next step.

### Which one matters more?

It depends on what each mistake does to a human being. Decide by asking that:

| Product | A miss means | A false alarm means | **Lean toward** |
|---|---|---|---|
| Cancer screening, first pass | Someone isn't treated | An extra scan | **Recall** |
| Spam folder | A spam in your inbox | **Your job offer is hidden** | **Precision** |
| Auto-banning accounts | A troll stays a day | **An innocent person loses their account** | **Precision** |
| Flagging posts for human review | Harm stays up | A moderator spends 10 seconds | **Recall** |

Compare the last two. **The same classifier might run at high recall when it feeds a human queue and at high precision when it bans automatically.** The metric follows the action.

### Reading the diagram

Four boxes: **true positive, false negative, false positive, true negative.** Point to each and say what happened to a real customer in it. Then check the metrics beside them, **accuracy 99.6, precision 17, recall 80**, and see whether you can reproduce the last two from the counts.

### What an interviewer will push on

*"Define precision and recall, and tell me which you'd optimise for fraud."* Precision is the share of flagged transactions that are really fraud, and recall is the share of fraud that we flag. Which to favour depends on the action: if a flag hard-blocks a payment I need high precision, and if it triggers a one-time password or a review I can run at much higher recall.

> **New words**
> - **Confusion matrix:** the table of true positives, false positives, false negatives and true negatives.
> - **Precision:** of the items predicted positive, the share that really are.
> - **Recall:** of the items that really are positive, the share the model found.
> - **F1:** the harmonic mean of precision and recall.

### Check yourself

**1. A model flags 50 emails as phishing and 40 of them are. There were 100 phishing emails in total. What are precision and recall?**
Precision is 40/50 = 80%. Recall is 40/100 = 40%.

**2. How could you trivially get 100% recall, and why is that useless?**
Flag everything. No positives are missed, and precision collapses to the base rate, so every customer is blocked.

## 3
### The model doesn't say yes or no

There is something we glossed over. A classifier doesn't output *fraud.* **It outputs a score**, such as this:

```
transaction        fraud score
chai, ₹40             0.02
groceries, ₹1,800     0.11
phone, ₹48,000        0.63
jewellery, ₹2 lakh    0.91
```

Somebody then draws a line. **Above it, flag. Below it, let through.** That line is the **threshold**, and until it is chosen, the model doesn't have a precision or a recall at all.

### Slide the line

Here are ten transactions, sorted by score. ● is really fraud and ○ is genuine.

```
score  0.95 0.91 0.84 0.72 0.63 0.55 0.41 0.28 0.11 0.02
         ●    ●    ○    ●    ○    ○    ●    ○    ○    ○

                       4 frauds in total
```

**Put the threshold at 0.90.** Flag only the top two.

```
         ●    ● │  ○    ●    ○    ○    ●    ○    ○    ○
        flagged │  let through

precision  2/2 = 100%     never wrong
recall     2/4 =  50%     missed half
```

**Put it at 0.60.** Flag the top five.

```
         ●    ●    ○    ●    ○ │  ○    ●    ○    ○    ○

precision  3/5 = 60%
recall     3/4 = 75%
```

**Put it at 0.40.** Flag the top seven.

```
         ●    ●    ○    ●    ○    ○    ● │  ○    ○    ○

precision  4/7 = 57%
recall     4/4 = 100%     caught everyone, blocked 3 innocents
```

**Same model. Same scores. Three completely different products.** And there is a pattern that always holds in broad strokes: **move the line down and recall rises while precision tends to fall.** To catch the fraud hiding at 0.41, you have to accept the genuine purchases sitting above it.

### At real scale

The same dial on the million transactions:

| Threshold | Flagged | Frauds caught | Precision | Recall | Honest people blocked |
|---:|---:|---:|---:|---:|---:|
| 0.3 | 25,000 | 930 | 4% | 93% | **24,070** |
| 0.5 | 4,800 | 800 | 17% | 80% | 4,000 |
| 0.8 | 1,510 | 680 | 45% | 68% | 830 |
| 0.9 | 917 | 550 | **60%** | 55% | 367 |

Read the rows as policies. The first is *"catch nearly everything and have a call centre the size of a town".* The last is *"bother almost nobody and let 450 thieves through".*

### So which line?

There is no mathematically best threshold. **There is a cheapest one, once you say what each mistake costs.**

Suppose:

- A missed fraud costs **₹30,000**
- A blocked honest customer costs **₹1,200** in support time and lost sales

Now price each row:

| Threshold | Misses × ₹30,000 | False alarms × ₹1,200 | **Total** |
|---:|---:|---:|---:|
| 0.3 | 70 → ₹21 lakh | 24,070 → ₹289 lakh | ₹310 lakh |
| **0.5** | 200 → ₹60 lakh | 4,000 → ₹48 lakh | **₹108 lakh** |
| 0.8 | 320 → ₹96 lakh | 830 → ₹10 lakh | **₹106 lakh** |
| 0.9 | 450 → ₹135 lakh | 367 → ₹4 lakh | ₹139 lakh |

**The minimum is around 0.8.** A conversation that could have been an argument between two departments has become a multiplication.

```python
def best_threshold(scores, labels, fn_cost, fp_cost):
    def cost(t):
        flagged = scores >= t
        fn = (~flagged &  labels).sum()
        fp = ( flagged & ~labels).sum()
        return fn * fn_cost + fp * fp_cost
    return min(np.linspace(0, 1, 101), key=cost)
```

And if the costs change, for instance because blocking becomes a gentle OTP prompt that costs ₹50 in place of ₹1,200, **the best threshold drops substantially without retraining anything.**

### You can have more than one line

A design move that is often better than agonising over a single threshold: **use two, and do different things.**

```
score
 1.0 ┤
     │  BLOCK            very likely fraud
 0.9 ┼──────────────
     │  ASK FOR AN OTP   unsure. cheap to check
 0.5 ┼──────────────
     │  ALLOW            very likely fine
 0.0 ┤
```

The harsh action gets a high-precision threshold and the cheap action gets a high-recall one. **Most real fraud and moderation systems look like this.**

### Comparing models before choosing a line

One problem remains. You have model B and model C. **Which is better, if you haven't picked a threshold yet?** B might look better at 0.5 and worse at 0.8.

The answer is to plot precision against recall **at every threshold.** That is a **precision-recall curve.**

```
 precision
  100% │●●●╮
       │   ╰──╮   model C
   75% │ ●    ╰───╮
       │  ╲       ╰──╮
   50% │   ╲         ╰───╮
       │    ╲            ╰──╮
   25% │     ╲ model B      ╰──
       │      ╲_______
    0% └──────────────────────▶ recall
       0%    25%   50%   75%  100%
```

C's curve is above B's everywhere: **at any recall you choose, C gives better precision.** The area under the curve, **PR-AUC**, summarises that in one number, and is a good headline metric for imbalanced problems.

(You will also hear **ROC-AUC**, which plots recall against the false positive *rate.* It is common and fine for balanced problems. **With rare positives it can look flattering**, because 4,000 false alarms out of 999,000 genuine transactions is a tiny rate. Prefer PR-AUC there.)

### Thresholds go stale

One operational note. The threshold was chosen on last quarter's data. In October, a festival sale triples the number of large, unusual and perfectly genuine purchases. **The scores shift and the same 0.8 now blocks far more honest people.** So monitor the flag rate in production and alert when it moves, and re-derive the threshold when the model is retrained.

### Reading the diagram

Three boxes: **threshold 0.3, 0.5 and 0.9.** For each, say who is unhappy. Then look at the change line, **threshold 0.5 → 0.9**, and its effect in the metrics: precision from 17 to 60 and recall from 80 to 55. **Nothing about the model changed.**

### What an interviewer will push on

*"How do you pick the classification threshold?"* From the costs of the two errors. I'd estimate what a false negative and a false positive cost, sweep the threshold on validation data and take the one with the lowest expected cost. Often I'd use two thresholds with different actions, and I'd compare candidate models beforehand using PR-AUC.

> **New words**
> - **Threshold:** the score above which a prediction is treated as positive.
> - **Precision-recall curve:** precision plotted against recall over all thresholds.
> - **PR-AUC / ROC-AUC:** the area under the precision-recall curve / under the curve of recall against false positive rate.

### Check yourself

**1. Missing a defective aircraft part costs ₹50 lakh and a false alarm costs ₹2,000 for a re-inspection. Should the threshold be high or low?**
Low. Misses are vastly more expensive, so favour recall and accept many false alarms.

**2. Two models have the same precision and recall at threshold 0.5. Can one still be clearly better?**
Yes. They may differ greatly at other thresholds, including the one you will actually use. Compare their precision-recall curves.

## 4
### Not everything is yes or no

Precision and recall assume a model that makes a binary call. Three very common kinds of model don't, and each needs its own measure.

### 1. When the output is a list

You search a recipe app for **paneer.** The model returns ten dishes. Most of them involve paneer, so by a yes-or-no measure it did well. But consider two results pages:

```
page A                      page B
 1. palak paneer    ✓        1. chicken 65       ✗
 2. paneer tikka    ✓        2. gulab jamun      ✗
 3. matar paneer    ✓        3. lemon rice       ✗
 4. chicken 65      ✗        4. palak paneer     ✓
 5. gulab jamun     ✗        5. paneer tikka     ✓
 6. lemon rice      ✗        6. matar paneer     ✓
```

**Same six dishes. Same three relevant ones.** Page A is good and page B is broken, because **people look at the top.** For ranking, the order is the product.

Three metrics, each a different answer to *how good is this order?*

**Precision@k: how many of the top k are relevant?** Choose k to match what is visible on the screen.

```
page A   precision@3 = 3/3 = 100%
page B   precision@3 = 0/3 =   0%
```

**MRR, mean reciprocal rank: how far down is the first good result?** Score 1 divided by its position, and average over many queries.

```
page A   first ✓ at position 1   →  1/1 = 1.00
page B   first ✓ at position 4   →  1/4 = 0.25
```

Right when the user wants **one** answer, such as looking up a contact.

**NDCG: are the best results nearest the top?** It allows degrees of relevance, *perfect, decent, irrelevant*, and discounts each result by how far down it appears. Then it divides by the score of the ideal ordering, so **1.0 means the best possible order.**

```python
from math import log2

def dcg(rels):
    return sum(r / log2(i + 2)
               for i, r in enumerate(rels))

def ndcg(rels):
    ideal = dcg(sorted(rels, reverse=True))
    return dcg(rels) / ideal if ideal else 0

ndcg([1, 1, 1, 0, 0, 0])   # 1.00   page A
ndcg([0, 0, 0, 1, 1, 1])   # 0.62   page B
```

This is the usual headline metric for search and recommendation ranking.

### 2. When the output is a number

A food app predicts delivery time. It said 30 minutes and it took 34. **That isn't right or wrong. It is off by 4.** So measure how far off.

Five orders:

```
predicted   actual   error
   30         34       4
   25         23       2
   40         41       1
   35         32       3
   30         75      45    ◀── the rider's bike broke down
```

**MAE, mean absolute error**: average the sizes of the errors.

```
(4 + 2 + 1 + 3 + 45) / 5  =  11 minutes
```

**RMSE, root mean squared error**: square them first, average, then take the square root.

```
√((16 + 4 + 1 + 9 + 2025) / 5)  =  ~20 minutes
```

Same predictions, very different numbers. **Squaring makes the one 45-minute miss dominate.** That is the whole difference, and it tells you when to use each:

| | **MAE** | **RMSE** |
|---|---|---|
| Says | "We're typically off by X" | "We're off by X, **counting big misses heavily**" |
| One freak case | Moves it a little | **Moves it a lot** |
| Use when | An error of 40 is about twice as bad as 20 | **An error of 40 is much more than twice as bad** |
| Example | Forecasting daily page views | **Forecasting load on a power grid** |

Both are in the units of the thing predicted, minutes here, **which makes them easy to explain to anybody.** It is often worth adding a percentile too: *"90% of estimates are within 8 minutes"* is what a product manager really wants to know.

### 3. When the output is a probability you will act on

The third case is subtle and matters a lot in production. An ad system predicts the chance that you click an ad, **and then uses that number as a number**:

```
value of showing this ad  =  P(click) × ₹20
```

Now suppose that the model is excellent at **ordering** ads, always scoring the likelier click higher, **but all its probabilities are twice as big as they should be.** Precision@k is perfect. NDCG is perfect. **And every bid the system makes is double what it should be.**

The property that was missing is **calibration**:

> **Of all the cases where the model says 0.8, about 80% should really turn out positive.**

The classic example is a weather forecaster. If it rains on 7 out of every 10 days they call "70% chance of rain", they are calibrated.

To check it, group predictions into buckets and compare each bucket with what happened:

```
model said   cases   actually clicked   verdict
  0.0–0.1    80,000        4%           ✓
  0.1–0.2    12,000       14%           ✓
  0.4–0.5     5,000       23%           ✗ overconfident
  0.8–0.9     1,200       51%           ✗ badly overconfident
```

```python
def calibration(probs, labels, bins=10):
    edges = np.linspace(0, 1, bins + 1)
    for lo, hi in zip(edges, edges[1:]):
        m = (probs >= lo) & (probs < hi)
        if m.any():
            print(f"{probs[m].mean():.2f} "
                  f"{labels[m].mean():.2f} {m.sum()}")
```

The fix is often cheap: fit a small second function that maps the raw scores to honest probabilities, using held-out data. **Platt scaling** and **isotonic regression** are the two standard ones.

Calibration matters whenever a probability is **multiplied, compared with a price or shown to a person**: bidding, credit limits, *"92% match"*, expected revenue. It matters much less if all you do is sort.

### Choosing

One question picks the family: **what does the product do with the output?**

| The product | So measure |
|---|---|
| Blocks or allows | Precision and recall |
| **Shows a ranked list** | **NDCG, precision@k** |
| Shows one best answer | MRR, or precision@1 |
| **Displays an estimate** | **MAE, or "% within X"** |
| Plans capacity against a forecast | RMSE, and the worst cases |
| **Multiplies the probability by money** | **Calibration**, plus a ranking metric |

### Reading the diagram

Two boxes: **ranking**, and **regression / probability.** Put each of these in one and name a metric for it before reading the answers: an Uber fare estimate, a YouTube home page and a credit risk score. *(Fare: regression, MAE. Home page: ranking, NDCG. Credit risk: probability, calibration.)*

### What an interviewer will push on

*"How would you evaluate a search ranking model, and a click-probability model for ads?"* Search by NDCG or precision@k, because order near the top is what users experience. The ads model needs calibration as well as ranking quality, because its probability is multiplied by a bid, so a model that orders perfectly and is off by 2× would misprice every auction.

> **New words**
> - **Precision@k:** the share of the top k results that are relevant.
> - **MRR:** mean reciprocal rank, the average of 1 divided by the position of the first relevant result.
> - **NDCG:** normalised discounted cumulative gain, a ranking score that rewards placing the most relevant items highest.
> - **MAE / RMSE:** mean absolute error / root mean squared error.
> - **Calibration:** the agreement between predicted probabilities and observed frequencies.

### Check yourself

**1. For three queries, the first relevant result was at positions 1, 2 and 5. What is the MRR?**
(1 + 0.5 + 0.2) / 3 ≈ 0.57.

**2. Errors on four forecasts are 2, 2, 2 and 30. Which is larger, MAE or RMSE, and why?**
RMSE, at about 15 against an MAE of 9. Squaring gives the single large error much more weight.

## 5
### The meeting

You present the new fraud model. **"PR-AUC has improved from 0.61 to 0.68."**

The CFO looks at you for a moment and asks: **"Is that good?"**

It is a completely fair question, and this last step is about being able to answer it. **Every metric so far is a stand-in for something the business actually cares about.** The work is connecting the two, and it happens in three layers.

### Layer 1: offline

These are the metrics you compute on historical data, before anything is deployed: precision, recall, PR-AUC, NDCG.

- **Fast and free.** You can evaluate twenty models in an afternoon
- **Safe.** No customer is affected
- **A proxy.** It tells you how the model *would have* done on the past

Their job is to **choose which candidate is worth trying for real.**

### Translate it into money

Before going further, convert. You already know how, from the threshold step:

```
per month, on last quarter's traffic

                      current model   new model
frauds missed               320           240
  × ₹30,000               ₹96 lakh      ₹72 lakh
honest people blocked       830           790
  × ₹1,200                ₹10 lakh       ₹9.5 lakh
                          ─────────     ─────────
total cost                ₹106 lakh     ₹81.5 lakh
```

Now answer the CFO again: **"On last quarter's traffic it would have saved us about ₹25 lakh a month, while blocking slightly fewer genuine customers."**

Same result as *0.61 to 0.68.* **Completely different meeting.**

### Layer 2: online

Offline numbers can mislead, for reasons that are easy to list:

- **Fraudsters react.** They will probe the new model and change tactics
- **The product changes behaviour.** A customer blocked once may never come back, and the offline maths priced that at ₹1,200
- **The history is shaped by the old model.** Transactions it blocked never completed, so for many of them you don't truly know whether they were fraud
- **Latency.** The new model takes 400 ms in place of 80, and checkout feels slower. No offline metric noticed

So the second layer is **an experiment on real traffic**, an **A/B test**: a random half of transactions goes through the old model and half through the new, at the same time.

```
                 ┌── 50% ──▶  old model  ──▶  measure losses,
transactions ────┤                            conversions
   (random)      └── 50% ──▶  new model  ──▶  measure losses,
                                              conversions
```

The randomness is what makes it trustworthy. Festival season, a bank outage and the weather **hit both halves equally**, so a difference between them is caused by the model.

For something as sensitive as fraud, you'd go gently: **shadow first**, where the new model scores traffic and its decisions are only logged, then 1%, 10% and 50%.

### Layer 3: guardrails

Here is a story that happens in every company eventually.

The new model is A/B tested. **Fraud losses are down 30%.** Everyone is delighted. Three months later, someone notices that revenue growth has flattened. They dig in, and find that **checkout conversion fell from 71% to 66%**, because the new model asks far more people for an OTP and a lot of them give up.

```
saved on fraud            ₹25 lakh a month
lost in abandoned carts   ₹90 lakh a month
```

**The target metric improved and the company is worse off.** Any single metric can be improved by damaging something that isn't being watched. Block everyone and fraud goes to zero.

So alongside the metric you want to move, you name in advance **the metrics that must not get worse.** These are **guardrails.**

```
experiment: fraud-model-v12

  goal        fraud loss per ₹1 crore processed    ↓ at least 15%

  guardrails  checkout conversion      must not fall more than 0.5 pts
              p99 checkout latency     must stay under 600 ms
              support tickets          must not rise more than 5%
              block rate, per region   no region up more than 2×

  decision    ship only if the goal is met
              AND every guardrail holds
```

The last guardrail is a good one to notice. **A model can be better on average and much worse for one group of customers**, which is the segment problem from step 1, now as a launch condition.

Writing this **before** the experiment matters. Decided afterwards, there is always a story in which the number that went down didn't really count.

### The chain

So the full answer to *"how will you know this model is good?"* has three parts, each justifying the next:

| Layer | Example | Question it answers | When |
|---|---|---|---|
| **Offline** | PR-AUC, cost on held-out data | Is this candidate worth trying? | Before deploy |
| **Online** | Fraud loss per ₹1 crore, in an A/B test | **Does it actually help?** | On live traffic |
| **Guardrail** | Checkout conversion, latency | **Does it hurt something else?** | On live traffic, and for ever after |

The callout on this step is the interview version:

> **Strong answers name an offline metric, an online metric and a guardrail, and explain how they connect.**

### Practise the pattern

It transfers to nearly any ML design question. Try to produce all three for each before reading across:

| System | Offline | Online | A guardrail |
|---|---|---|---|
| Video recommendations | NDCG@10 | Watch time per user | **Reports and "not interested" clicks** |
| Search for a shop | NDCG@10 | Purchases per search | Latency at p95 |
| Ticket routing | Accuracy per team | Time to resolution | **Share of tickets re-routed twice** |
| Delivery ETA | MAE in minutes | Cancellations while waiting | **Share of orders late by over 15 min** |

Look at the first row. **If you optimise watch time with no guardrail, you get a feed of rage.** The guardrail is where a lot of the judgement in ML product work lives.

### The whole answer, in one minute

> "I don't use accuracy on imbalanced problems. For a classifier I look at precision and recall, compare models on PR-AUC and choose the threshold from the cost of each error. For rankers I use NDCG, for numeric predictions MAE, and I check calibration if the probability is used as a number. Then I connect it to the business: the offline metric picks the candidate, an A/B test on the real business metric decides whether it ships and guardrails such as conversion and latency must hold."

### Reading the diagram

Three boxes: **offline, online (A/B) and guardrails.** Take any model you have worked on, or a product you use every day, and fill in one metric for each box out loud. Then look at the numbers beside the diagram: **precision 45, recall 68, threshold 0.8**, the cost-minimising point from step 3, arriving here as the candidate to take online.

### What an interviewer will push on

*"Offline metrics improved but the A/B test is flat. Why might that be?"* The offline metric may not correlate with the business outcome, the historical data is biased by what the old model showed or blocked, there may be training-serving skew or added latency or the test may be underpowered. I'd check that the served predictions match offline ones first, then look at segments.

> **New words**
> - **Proxy metric:** a measurable stand-in for an outcome that is harder or slower to measure.
> - **A/B test:** a controlled experiment that randomly assigns traffic to two variants and compares outcomes.
> - **Guardrail metric:** a metric that must not degrade beyond a set limit for a change to ship.

### Check yourself

**1. A recommender's NDCG improved by 8% offline. Is that enough to launch?**
No. It justifies an online test. The launch decision depends on the business metric in an A/B test and on the guardrails holding.

**2. Name a guardrail for a model that auto-approves refunds, where the goal is faster resolution.**
For example, refund money paid out per thousand orders, or the rate of refunds later found to be fraudulent.

**3. Why should guardrails be agreed before the experiment starts?**
Afterwards there is a strong temptation to explain away whichever metric got worse. Agreeing the limits in advance makes the decision impartial.
