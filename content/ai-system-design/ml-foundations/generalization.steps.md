## 1
### The student with a perfect score

Rohan is preparing for a maths exam. He has 200 past questions with solutions, and he goes through them until he can answer every one. On a mock test made of those questions, he scores 100%.

On the day, the paper says *a train leaves Pune at 70 km/h.* The practice question said **60.** He writes down the answer for 60.

Rohan didn't learn how to solve train problems. **He learned the answers to 200 particular questions.** Models do exactly this, and it is the central risk in machine learning.

### The same thing, with money

A payments company trains a model to flag fraudulent card transactions. It is trained on 200,000 past transactions, each marked fraud or genuine.

The team evaluates it on those transactions: **99.8% correct.** There is a celebration and it goes live.

A month later, the fraud losses have hardly moved. When someone measures it on last month's transactions, which it had never seen, **it is right 81% of the time.**

### What did it learn?

An engineer digs into what the model is using, and finds rules like these inside it:

```
card ending 4471               → fraud
amount exactly ₹48,213         → fraud
merchant id 889102, at 03:17   → fraud
```

Each of these is **true in the training data.** Card 4471 was stolen in March and used for six fraudulent purchases. ₹48,213 was the price of a particular phone that one gang kept buying.

And each is **useless next month.** That card was cancelled. The gang buys something else now.

What the team wanted it to learn was more like this:

```
a card used in two cities 900 km apart within an hour
five failed attempts, then a large success
a new device, a new address and a high amount together
```

**These are true of fraud in general, so they keep being true.**

The model had both kinds of pattern available. **Memorising specifics was an easier way to get the training examples right, so it took that route.**

### This has a name

When a model fits the particulars of its training data at the expense of patterns that carry over, it is **overfitting.** The opposite property, working well on data it has never seen, is **generalisation**, and it is the only thing anyone actually wants from a model.

It is worth stating plainly:

> **The goal is never to do well on the training data.** You already know the answers for the training data. The goal is to do well on tomorrow's.

### Signal and noise

A useful way to think about why it happens. Any dataset contains two things mixed together:

- **Signal**: patterns produced by how the world works. They will be there next month
- **Noise**: accidents of this particular sample. Which cards happened to be stolen. A typo. A festival week

```
what's in the data  =   signal         +   noise
                        "two cities        "card 4471"
                         in an hour"

what a model fits   =   signal         +   as much noise as
                                           it has room for
```

**The model cannot tell them apart.** Both reduce the training loss. A model with millions of weights has plenty of room to store noise, and if you keep training, it will.

### Three conditions that make it likely

You can often predict overfitting before you see it:

| Condition | Why | Example |
|---|---|---|
| **Little data** | A coincidence in 500 rows looks like a law | A churn model for a startup with 500 customers |
| **A very flexible model** | More weights, more room to store specifics | A deep network on a small table |
| **Training for too long** | Signal is learned first and noise later | Epoch 40 when validation peaked at 6 |

And one more that catches experienced people: **many features relative to examples.** With 5,000 columns and 2,000 rows, some column will correlate with the label by pure chance, and the model will find it.

### A sense of the chance

That last claim is easy to underrate, so here it is concretely. Generate **1,000 columns of random numbers** and 100 rows with random yes/no labels. Nothing is related to anything.

```python
import numpy as np
rng = np.random.default_rng(0)

X = rng.normal(size=(100, 1000))
y = rng.integers(0, 2, size=100)

best = max(abs(np.corrcoef(X[:, i], y)[0, 1])
           for i in range(1000))
print(best)     # ~0.33
```

**The best column has a correlation of about 0.33 with the label**, which would look like a real finding in a meeting. It is pure noise. Search enough places and coincidences are guaranteed.

### How you find out

Notice how the fraud team could have known before launch. **They evaluated on the same transactions they had trained on.** Had they held back even one month and measured on that, the 81% would have appeared on the first day, for free.

So the first discipline is non-negotiable: **always measure on examples the model did not learn from.** The rest of the lesson refines it.

### Reading the diagram

A **big model**, marked *memorised*, with two inputs: **training data** and **new data.** Then look at the three metrics beside it: **train 99.8, validation 81 and a gap of 18.8.** Of the three numbers, the gap is the one that diagnoses the problem.

### What an interviewer will push on

*"A model has 99% training accuracy and does badly in production. What happened?"* The first hypothesis is overfitting: it memorised specifics of the training set. I'd compare against a held-out set from a later period to confirm. I'd also check for leakage and for training-serving skew, since both produce the same symptom.

> **New words**
> - **Generalisation:** a model's ability to perform well on data it was not trained on.
> - **Overfitting:** fitting noise and specifics of the training data, so performance on new data suffers.
> - **Signal / noise:** patterns that hold in general / accidental patterns of a particular sample.

### Check yourself

**1. A house price model learned that houses at "14 Lake View Road" cost ₹2.1 crore. Is that signal or noise?**
Noise. It is a fact about one training example. Signal would be something like price rising with area and locality.

**2. Why does adding thousands of extra features increase the risk of overfitting on a small dataset?**
With many features and few rows, some features will correlate with the label by chance, and the model will rely on them.

## 2
### Too simple, too clever and about right

Overfitting is one of two ways to fail. It helps a great deal to see both at once, **because the fix for one makes the other worse.**

### One dataset, three models

Suppose we want to predict a flat's monthly rent from its distance to the metro. We have a handful of flats. In reality rent falls quickly with distance and then levels off, and there is some randomness: a renovated kitchen here, a generous landlord there.

**Model 1: a straight line.**

```
 rent │ ●
      │╲  ●
      │ ╲
      │  ╲ ●
      │   ╲  
      │    ╲  ●      ●
      │     ╲            ●
      │      ╲               ●
      └───────╲────────────────▶ distance
               ╲
```

It can't bend, so it can't follow the levelling off. It overprices flats in the middle, underprices the far ones and eventually predicts **negative rent.** It is wrong on the flats it was trained on, and wrong on new ones. **This is underfitting.**

**Model 2: a gentle curve.**

```
 rent │ ●
      │╲  ●
      │ ╲
      │  ╲ ●
      │   ╲__
      │      ╲__●      ●
      │         ╲____    ●
      │              ╲_______●
      └────────────────────────▶ distance
```

It follows the shape and passes **near** the points without insisting on hitting them. It misses the renovated kitchen, as it should. **This is a good fit.**

**Model 3: a curve that hits every point.**

```
 rent │ ●
      │ │╲ ●
      │ │ ╲╱╲
      │ │    ╲●╮
      │ │      │ ╭╮
      │ │      ╰●╯│  ╭●╮
      │ │         ╰╮╭╯ │ ╭╮
      │            ╰╯  ╰─╯╰●
      └────────────────────────▶ distance
```

Zero error on every training flat. It has worked the generous landlord and the nice kitchen into the shape of the city. **Ask it about a flat at a distance that falls between two wiggles and it says something absurd. This is overfitting.**

### The same thing in numbers

Now measure each on its training flats and on 1,000 flats it has never seen. Average error, in rupees:

| Model | Error on training flats | Error on new flats | Gap | Diagnosis |
|---|---:|---:|---:|---|
| Straight line | ₹6,400 | ₹6,600 | ₹200 | **Underfit** |
| Gentle curve | ₹2,100 | **₹2,400** | ₹300 | **Good** |
| Wiggly curve | **₹0** | ₹9,800 | **₹9,800** | **Overfit** |

Spend a moment on this table. **If you only looked at the first column, you would pick the worst model.** The one with a perfect training score is the one you must not ship.

### The U-shape

Plot both errors as the model is allowed to get more flexible, and you get the most important picture in applied ML:

```
 error
   │ ╲                                  ╱
   │  ╲                               ╱    on new data
   │   ╲                            ╱
   │    ╲╲                       ╱╱
   │     ╲ ╲                  ╱╱
   │      ╲  ╲____     ____╱╱
   │       ╲      ╲_●_╱
   │        ╲       ▲
   │         ╲    best
   │          ╲______
   │                 ╲_______________      on training data
   └────────────────────────────────────▶  flexibility
     underfit      good          overfit
```

**Training error only ever goes down.** Error on new data goes down, reaches a minimum and comes back up. You want the bottom of that curve.

And the horizontal axis can be several things: the number of weights, the depth of a tree or **the number of epochs you train for.** The shape is the same for all of them.

### Bias and variance

These two failures have textbook names that interviewers use.

- **High bias** is underfitting. The model has a strong built-in assumption, *rent is a straight line*, and can't see past it
- **High variance** is overfitting. The model is so sensitive to its particular training data that **if you trained it on a different handful of flats, you'd get a completely different curve**

The second phrasing is worth keeping. *Variance* is literally how much the model would change with a different sample.

### Diagnose from two numbers

In practice you don't draw curves. You look at two scores and read them like a doctor:

| Training | Validation | Diagnosis | Do this |
|---:|---:|---|---|
| 68% | 66% | **Underfitting** | A bigger model, better features, train longer |
| 99% | 78% | **Overfitting** | More data, regularisation, a simpler model |
| 94% | 92% | **Healthy** | Ship it, or look for more signal |
| 70% | 45% | **Both** | Check the data first. Something may be broken |
| 80% | 93% | **Suspicious** | Validation is easier than training, or something leaked |

The callout for this step is the rule behind the table:

> **The tell is the gap between training and validation scores, and not the training score.**

### But the level matters too

A small gap alone is not success. The straight line had the smallest gap of the three models and was bad. So ask two questions, **in this order**:

1. **Is the training score good enough?** If not, it is underfitting. Give it more capacity or better features
2. **Is validation close to training?** If not, it is overfitting. Constrain it or feed it more data

### "Good enough" compared with what?

One more reference point sharpens question 1: **how well does a person do on this task?**

If doctors agree with each other on a diagnosis 85% of the time, a model at 83% on training data is not underfitting in any interesting sense. **There isn't 99% to be had**, because the labels themselves are uncertain. A model reporting 99% on that task should make you suspicious.

### Reading the diagram

Three boxes side by side: **underfit, good fit, overfit.** For each, say aloud what the training and validation scores would roughly look like. Then place the fraud model from step 1, at 99.8 and 81, in the right box.

### What an interviewer will push on

*"Explain the bias-variance trade-off."* A model that is too simple has high bias and misses real patterns, so both training and validation error are high. One that is too flexible has high variance and fits noise, so training error is low and validation error is high. You tune flexibility, data and regularisation to minimise error on unseen data.

> **New words**
> - **Underfitting (high bias):** the model is too simple to capture the real pattern.
> - **Overfitting (high variance):** the model is so flexible that it captures noise and changes a lot with the sample.
> - **Generalisation gap:** the difference between performance on training data and on unseen data.

### Check yourself

**1. Training accuracy is 71% and validation accuracy is 70%, on a task where people score 96%. What is wrong and what would you try?**
Underfitting. Try a more capable model, better features or longer training. More regularisation would make it worse.

**2. A colleague says their model is best because it has the lowest training error of the five candidates. What do you ask?**
What the error is on held-out data. Training error keeps falling with flexibility and says nothing about generalisation.

## 3
### Closing the gap

You have diagnosed it: training 99.8%, validation 81%. The model is overfitting. **What do you actually do on Monday morning?**

There is a short list of tools, and they have a natural order. It helps to know why each one works, because then you can choose.

### 1. More data

**The most reliable fix there is.** Think about why. Memorising works when the dataset is small enough to memorise, and when coincidences are frequent.

The rule *card 4471 means fraud* gets six examples right in a dataset of 200,000. **In a dataset of 5 million transactions over two years, card 4471 is irrelevant**, and the only way to get many examples right is to learn something general.

```
training rows     train acc   val acc   gap
    20,000          99.9%      71%      29
   200,000          99.8%      81%      19
   600,000          97.1%      88%       9
 2,000,000          95.2%      92%       3
```

Notice that training accuracy **falls** as data grows. That is healthy. It can no longer memorise.

**Variety counts as much as volume.** A million more transactions from the same week in Mumbai will not teach it what fraud looks like in Guwahati in December.

### 2. Make more from what you have

When new data is expensive, you can often create variety from existing examples. This is **data augmentation**: change an input in a way that doesn't change its label.

| Data | Augmentation | The label stays |
|---|---|---|
| Photos of crops with disease | Rotate, crop, change the brightness | *leaf rust* |
| Support tickets | Paraphrase, introduce typos | *billing* |
| Voice commands | Add traffic noise, change the speed | *turn on the fan* |

A model that has seen the same leaf at eight angles cannot memorise pixel positions. **One care point**: the change must really preserve the label. Rotating a handwritten 6 by 180 degrees gives you a 9.

### 3. Penalise large weights

Now tools that constrain the model. Look at what memorising requires. To respond dramatically to *amount exactly ₹48,213*, the model needs **a very large weight on a very specific feature.** General patterns tend to be expressible with moderate weights.

So add a cost for large weights to the loss:

```
loss  =  how wrong the predictions are
         +  λ × (sum of the squares of all weights)
```

The model now has to justify every big weight by a big improvement in predictions. A weight that only helps with six transactions isn't worth its cost, and shrinks toward zero. This is **L2 regularisation**, or **weight decay**, and in code it is usually one argument:

```python
opt = torch.optim.AdamW(
    model.parameters(), lr=3e-4, weight_decay=0.01)
```

`λ` is the dial. Too small does nothing. **Too large and the model can't learn anything, and you have manufactured underfitting.**

(Its cousin **L1** penalises the absolute value instead, and tends to push weights to exactly zero, which doubles as feature selection.)

### 4. Dropout

This one sounds as though it shouldn't work. **During training, randomly switch off a fraction of the units in the network on every step.**

```
step 1        step 2        step 3
  ● ○ ● ●       ● ● ○ ●       ○ ● ● ●      ○ = switched off
  ○ ● ● ●       ● ○ ● ●       ● ● ● ○
```

The intuition is a team where, on any given day, a fifth of the people are randomly off sick. **You cannot run that team in a way that depends on one person knowing one thing.** Knowledge has to be spread out. In the same way, the network can't build a fragile route where one unit recognises card 4471, because that unit keeps disappearing. It is pushed toward patterns that many units support.

```python
nn.Sequential(
    nn.Linear(128, 256),
    nn.ReLU(),
    nn.Dropout(0.2),     # drop 20% of units, training only
    nn.Linear(256, 1),
)
```

At prediction time it is switched off and the full network is used. In PyTorch that is what `model.eval()` does, **and forgetting to call it is a classic bug.**

### 5. Stop earlier

You met this in the training loop lesson. Signal is learned in the early epochs and noise in the later ones, **so stopping when validation performance peaks is itself a regulariser.** It costs nothing, saves compute and should essentially always be on.

### 6. Simplify

Finally, give the model less room. Fewer layers, shallower trees, fewer features. **And remove features that can only be memorised**: a raw card number or a user id has no business being an input to a fraud model. Replace *user id* with *how many transactions this user made in the last hour* and you have swapped noise for signal.

That last move, turning an identifier into a behaviour, is often worth more than everything above it.

### The order to try them in

| | Fix | Effort | Watch out for |
|:---:|---|---|---|
| 1 | **Early stopping** | Minutes | Nothing. Do it |
| 2 | **Remove memorisable features** | Hours | Also check them for leakage |
| 3 | Weight decay, dropout | Hours | Too much causes underfitting |
| 4 | Simpler model | Hours | Same |
| 5 | Augmentation | Days | Changes that alter the label |
| 6 | **More real, varied data** | **Weeks** | Often the largest gain, and the slowest |

### What it looks like when it works

The fraud team does three things: triples the data, adds dropout of 0.2 and turns on early stopping.

| | Before | After |
|---|---:|---:|
| Training | 99.8% | **94%** |
| Validation | 81% | **92%** |
| Gap | 18.8 | **2** |

**The training score got worse and the model got much better.** If that sentence feels natural to you, you have understood this lesson.

### Change one thing at a time

A closing practical point. If you apply five fixes together and validation improves, you don't know which helped, and one of them may be hurting. **Change one, measure, keep or revert.** And fix the random seed, so that a difference of half a point isn't just luck.

### Reading the diagram

**More data** and **regularisation**, with its three members listed, L2, dropout and early stopping, both feed the **model.** The change list beside it names what was done, and the metrics show the result: **94, 92, gap 2.** For each item on the change list, say in one sentence *why* it reduces memorising.

### What an interviewer will push on

*"Your model is overfitting. What do you do?"* Turn on early stopping, look for identifier-like or leaky features, then add regularisation such as weight decay or dropout or reduce model capacity. Longer term, the strongest fix is more and more varied data. I'd change one thing at a time and judge it on validation.

> **New words**
> - **Regularisation:** any technique that constrains a model so that it prefers simpler, more general solutions.
> - **Weight decay (L2):** adding a penalty proportional to the squared size of the weights.
> - **Dropout:** randomly disabling units during training.
> - **Data augmentation:** creating additional training examples by label-preserving changes to existing ones.

### Check yourself

**1. A model is underfitting. A colleague suggests increasing dropout from 0.2 to 0.5. Good idea?**
No. Dropout restricts the model further and will make underfitting worse.

**2. After adding regularisation, training accuracy fell from 99% to 94% and validation rose from 80% to 91%. Is this a regression?**
No, it is the intended result. The model gave up memorised specifics and generalises much better.

## 4
### How do you know, before your customers do?

Everything so far has relied on measuring the model "on data it hasn't seen". This step is about doing that properly, **because it is surprisingly easy to fool yourself.**

### Three piles

Divide your labelled data into three parts, **before you do anything else**:

```
all labelled data
│
├── TRAIN         ~80%   fit the weights on this
├── VALIDATION    ~10%   make decisions with this
└── TEST          ~10%   look at it once, at the end
```

Each has one job, and the analogy of a student is exact:

- **Train** is the textbook. Study it as much as you like
- **Validation** is the mock exams. Use them to decide what to revise and whether your method is working
- **Test** is the real exam. **You sit it once**

### Why can't validation do both jobs?

This is the part people resist, because the model never trains on the validation set. So how could it be contaminated?

**Because you train on it, through your decisions.**

Imagine you try 200 configurations: different learning rates, depths, dropout values. You evaluate each on validation and keep the best one. Now consider what happens **even if all 200 are equally good in reality.** Each gets a slightly different validation score by luck. **You picked the luckiest.**

Here is that effect, simulated. Every "model" below is truly 80% accurate:

```python
import numpy as np
rng = np.random.default_rng(0)

n = 1000                        # validation examples
scores = rng.binomial(n, 0.80, size=200) / n

print(scores.mean())   # 0.800   what they really are
print(scores.max())    # 0.835   what you would report
```

**Three and a half points of improvement, manufactured from nothing but choosing.** You would have written "83.5%" in the slide and delivered 80 in production.

The general rule, which is the sentence to remember:

> **Every time you look at a set in order to make a decision, it stops being an unbiased estimate of performance.**

So the test set is locked away. Nothing is decided by it. **Its only job is to produce one honest number at the end.**

### What the discipline looks like

```
week 1   split the data. put test away
week 2   try model A   → validation 84
week 3   try model B   → validation 88
week 4   tune B        → validation 91
week 5   choose B-tuned. freeze everything
         NOW open test → 89.6        ◀── this is the number you report
```

If you see 89.6, think *"I wanted 91"*, go back, tune some more and test again, **you have turned the test set into a second validation set**, and you no longer have an honest number. When that has to happen, the remedy is fresh test data.

### How you split matters as much as whether

A random shuffle into three piles is the textbook method. **In real products it is often wrong**, in two specific ways.

#### Time

The fraud model will be trained on the past and used on the future. Now look at what a random split does with a year of data:

```
random split
  Jan  Feb  Mar  Apr  May  Jun  Jul  Aug  Sep  Oct  Nov  Dec
  T V  T T  V T  T e  T T  e T  T V  T T  V T  T T  e T  T e
                                T = train, V = val, e = test
```

The model trains on December and is validated on March. **It gets to learn about a fraud ring that started in June, and is then tested on catching that ring in July.** In production it would have had no idea.

So split by time, the way reality does:

```
time split
  Jan ────────────────── Aug │ Sep ─── Oct │ Nov ─── Dec
           TRAIN             │ VALIDATION  │    TEST
  "everything we knew"       │  "the next  │  "and then
                             │  two months"│   the future"
```

The score will usually be **lower.** That is because it is now true. **A random split of time-ordered data lets the model peek at the future**, which is the callout on this step.

#### Groups

The second trap. You are detecting pneumonia from chest X-rays, and you have 30,000 images **from 4,000 patients**, several per patient.

Shuffle the images and Mrs Iyer's scan from Monday is in training and her scan from Wednesday is in test. **The model can recognise her ribcage, remember that it had pneumonia and be "right".** It will fail on a patient it has never seen, which is every real patient.

So split **by patient.** All of a person's images go into the same pile.

```python
from sklearn.model_selection import GroupShuffleSplit

split = GroupShuffleSplit(test_size=0.1, random_state=0)
train_idx, test_idx = next(
    split.split(X, y, groups=patient_id))
```

### The question that decides the split

Both traps are answered by asking one thing:

> **In production, what will be new?**

| What will be new | Split by | Examples |
|---|---|---|
| Nothing special, just more examples | Random | Classifying product photos from a stable catalogue |
| **The time** | **Date** | Fraud, demand, prices |
| **The person or entity** | **User, patient, device** | Medical scans, speech recognition |
| Both | Both | Credit scoring for new applicants next year |

Your test set should be **a rehearsal for production.**

### When data is small

With 2,000 examples, a 10% validation set is 200 rows, and a score measured on 200 rows bounces around by several points. **Cross-validation** helps: split the training data into five parts, train five times, each time validating on a different part and average the five scores.

```
fold 1   [ val ][ train ][ train ][ train ][ train ]   84
fold 2   [train][  val  ][ train ][ train ][ train ]   79
fold 3   [train][ train ][  val  ][ train ][ train ]   86
fold 4   [train][ train ][ train ][  val  ][ train ]   82
fold 5   [train][ train ][ train ][ train ][  val  ]   84
                                              mean     83
```

You also learn how much the score varies, **here 79 to 86**, which tells you not to get excited about a one-point improvement. It costs five training runs, so it suits small models. The test set still stays separate.

### Reading the diagram

Three boxes on a timeline: **train, January to August**, **validation, September and October**, and **test, November and December**, with an arrow labelled *time.* Try to draw an arrow from any box back to an earlier one. **Every such arrow is information from the future, and this layout exists to prevent it.**

### What an interviewer will push on

*"How would you split the data for a fraud model?"* By time: train on older months, validate on the following ones and test on the most recent, because production means predicting the future and fraud patterns change. I'd also make sure features are computed only from information available at the time of each transaction.

> **New words**
> - **Test set:** data held out from all training and all decisions, used once for a final estimate.
> - **Hyper-parameter:** a setting chosen by the engineer and not learned, such as the learning rate or tree depth.
> - **Cross-validation:** training and validating several times on different partitions of the data and averaging the results.

### Check yourself

**1. You tried 50 models and report the best validation score as the expected production accuracy. What is wrong with that?**
Selecting the best of 50 on the same set picks up favourable noise, so the score is optimistic. Report the score on a test set that played no part in the selection.

**2. A speech recogniser is trained on recordings from 500 speakers. How should the test set be chosen?**
Split by speaker, so test recordings come from people the model has never heard.

## 5
### Too good to be true

A data scientist at a telecom company builds a model to predict which customers will cancel next month. They run it on the validation set.

**99% accuracy.** On the first attempt. On a problem the company has struggled with for years.

What is the correct emotional response?

**Suspicion.** Churn depends on things nobody records: a cousin recommending another network, a move to a town with bad coverage. 99% is not available. When a result is far better than it has any right to be, **the likeliest explanation is that the answer is somewhere in the input.** That is called **leakage.**

### Finding it

They look at which features the model relies on most:

```
feature                     importance
account_closed_reason          0.91   ◀──
monthly_bill                   0.03
support_calls_90d              0.02
data_used_gb                   0.01
...
```

One feature is doing everything. Look at the rows:

```
customer   account_closed_reason   churned?
A          "moved city"            yes
B          (empty)                 no
C          "price"                 yes
D          (empty)                 no
```

**The field is only filled in after a customer has cancelled.** The model discovered a perfect rule: *if there is a reason for closing the account, the account was closed.*

In the historical data, it works. **In production, for a customer who is still with you today, the field is empty for every single person.** The model will predict that nobody will ever leave.

### Why this is worse than overfitting

Overfitting shows itself: there is a gap between training and validation. **Leakage inflates both.** Training is 99.5% and validation is 99%, the gap is half a point and every check from the previous steps says the model is healthy.

It passes review, gets deployed and fails on the first day. Which is why it needs its own habits.

### The one question

Nearly all leakage is caught by asking this of every feature:

> **At the moment we will make this prediction, in production, would we know this value?**

Draw a timeline. It helps enormously:

```
                        prediction
                         is made
                            │
  ────────────────────────● │ ●──────────────────▶ time
   bill, usage, calls       │   account_closed_reason
   KNOWN. safe to use       │   refund_issued
                            │   final_bill_amount
                            │   NOT KNOWN YET. leakage
```

**Anything to the right of the line is forbidden**, however useful it looks. Especially if it looks useful.

### The common forms

Five, in roughly the order you will meet them.

**1. A field that is a consequence of the outcome.** The example above. Others: `chargeback_filed` in a fraud model, `discharge_medication` in a model predicting diagnosis.

**2. An aggregate that includes the future.** Subtler. The feature is `average_orders_per_month`, **computed today over the customer's whole history.** For a training row dated March, it includes orders from April to December, and a customer who left in April has a suspiciously low average.

```sql
-- wrong: uses all orders, including later ones
SELECT avg(amount) FROM orders WHERE user_id = u.id

-- right: only what had happened by then
SELECT avg(amount) FROM orders
WHERE  user_id = u.id
AND    created_at < example.prediction_time
```

This is called getting the features **point-in-time correct**, and it is a main reason feature stores exist.

**3. The same entity on both sides of the split.** Mrs Iyer's X-rays from the previous step. Also: duplicate rows, or near-duplicate product photos, falling into both train and test.

**4. Preprocessing before splitting.** Very common, and it looks completely innocent:

```python
# wrong: the scaler has seen the test data
X = StandardScaler().fit_transform(X)
X_train, X_test = train_test_split(X)

# right: split first, fit on train only
X_train, X_test = train_test_split(X)
scaler  = StandardScaler().fit(X_train)
X_train = scaler.transform(X_train)
X_test  = scaler.transform(X_test)
```

In the first version, the mean and spread used to scale the training data were computed partly from the test data. **Anything that learns from data, including a scaler, an imputer or a vocabulary, is fitted on the training set only.**

**5. An accident of how the data was collected.** The strangest ones. A model detects a disease from X-rays with great accuracy, **and is actually reading the hospital's label in the corner of the image**, because sick patients were scanned at one hospital and healthy ones at another. It learned to recognise the building.

### A detection checklist

When a score looks too good, work down this list:

| Check | How |
|---|---|
| **Is one feature doing all the work?** | Look at feature importances. Investigate anything dominant |
| **Does each top feature exist at prediction time?** | Ask the person who owns the column when it is written |
| Does the score survive **removing** that feature? | Retrain without it. A collapse from 99 to 74 is informative |
| Does it survive a **time split**? | Re-evaluate on a later month |
| Are there duplicates across the split? | Hash the rows or ids, and intersect |
| **Does it hold on live traffic?** | **Run it silently in production for two weeks and compare** |

The last is the final backstop. A **shadow deployment**, in which the model makes predictions that are logged and not used, cannot leak from the future, **because the future hasn't happened.**

### After the fix

The telecom team removes the field, makes the aggregates point-in-time correct and splits by month. The new validation accuracy is lower, and the useful measure for them turns out to be this: **of the 1,000 customers the model ranks most at risk, 310 do cancel, against 60 in a random 1,000.**

That is a real, valuable model. The retention team can call those thousand people. **It was hiding behind a fake 99%.**

### The whole answer, in one minute

> "What matters is performance on unseen data. A model that is too simple underfits and one that is too flexible overfits, which shows up as a gap between training and validation scores. I close that gap with more varied data, regularisation and early stopping. I split into train, validation and a test set I use once, splitting by time or by entity to match what will be new in production. And if a result looks too good I look for leakage, by checking that every feature is actually available at prediction time."

### Reading the diagram

**Features** feed the **churn model**, which feeds **production**, and the production box says *feature is empty.* Now look at the metrics: **99.5, 99, gap 0.5.** By every number on the left, this model is excellent. **Say aloud which question, asked of which box, would have prevented it.**

### What an interviewer will push on

*"Your model has 99% validation accuracy on a hard problem. Ship it?"* Not yet. That smells like leakage. I'd look for a dominant feature, check that every feature is known at prediction time and computed point-in-time, check for shared entities or duplicates across the split and run it in shadow on live traffic before trusting it.

> **New words**
> - **Leakage:** information that would not be available at prediction time finding its way into training or evaluation.
> - **Point-in-time correctness:** computing each training example's features using only data that existed at that example's moment.
> - **Shadow deployment:** running a model on live traffic and recording its predictions without acting on them.

### Check yourself

**1. A model predicting whether a loan will default uses the feature `number_of_collection_calls`. Is there a problem?**
Yes. Collection calls happen after a borrower starts missing payments, so the feature is a consequence of the outcome and won't be available when the loan is being approved.

**2. You normalise all your data and then split it into train and test. Why is that leakage?**
The normalisation statistics were computed using the test rows, so information from the test set has influenced the training data. Split first and fit on train only.

**3. How can overfitting and leakage be told apart from the scores?**
Overfitting shows a large gap between training and validation. Leakage typically inflates both, so the gap is small and the failure appears only in production.
