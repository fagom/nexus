## 1
### Orders are up 12%

A grocery delivery company in Hyderabad launches a new ranking model for its home screen on 20 October. At the end of the month, the slide reads:

> **New ranker: orders up 12% since launch** 🚀

The team is congratulated. **In the back of the room, an engineer is looking at a calendar.** Diwali was on 29 October that year.

This lesson is about how to know whether a change to a model made things better. It assumes no statistics beyond an average, and we'll build up the few ideas needed.

### List what else happened

Orders rose 12% between the first half of October and the second. During the second half:

- **It was Diwali.** Everyone buys ghee
- **Payday** fell on the 31st
- **Marketing** sent a ₹150 coupon to two million people
- **A competitor's app was down** for most of the 24th
- **It rained for four days**, and people don't go to the shop in the rain
- A new ranking model launched

**Which of the six produced the 12%?** You can't tell. It could be the model. It could be that the model made things 5% *worse*, and Diwali made them 17% better. **Every one of those stories fits the slide equally well.**

A before-and-after comparison compares two different periods of time, **so it measures everything that differed between them.** The model is one item on a long list.

### "But it was better offline"

The team's second piece of evidence: on historical data, the new model's AUC was 0.83 against 0.79. **That is real, and it answers a different question.**

Offline evaluation asks: *does this model predict past behaviour better?* The business question is: *do people behave differently when this model is in front of them?* They come apart for reasons that are easy to list:

| Offline says better, but | Example |
|---|---|
| The improvement is where nobody looks | It reorders items 40 to 60 beautifully. **Users see the first 8** |
| It predicts what would have happened anyway | It is excellent at surfacing milk to people who were opening the app to buy milk |
| It is slower | **300 ms more load time** loses more than the ranking gains |
| Users react to it | Fewer familiar items on screen, and people find the app disorienting |
| Serving differs from training | A feature is null in production |

None of these is visible in an offline score.

### What you would ideally do

The question you want answered has a precise form:

> What would orders have been, **in the same week, for the same people**, if we had *not* launched?

If you had two copies of the universe, you would launch in one and not the other, and compare. **Everything else, Diwali, the rain, the coupon, would be identical**, so any difference would be the model.

You don't have two universes. **But you have two million users, and you can split them.**

```
              same week. same Diwali. same rain. same coupon.

2,000,000     ┌── 1,000,000 see the OLD ranker  ──▶  orders
users    ────▶│
              └── 1,000,000 see the NEW ranker  ──▶  orders

                                         compare these two
```

Both groups live through the same festival. Both get the coupon. **The only systematic difference between them is the ranker.** That is an **A/B test**, also called a randomised controlled experiment, and it is the same logic as a drug trial with a placebo arm.

The group on the old version is the **control**, and the group on the new one is the **treatment.**

### Why random?

The word doing the work is *random.* Suppose you split them another way, and see what breaks:

| Split | Problem |
|---|---|
| New ranker for **Hyderabad**, old for Bengaluru | Different cities, weather and festivals |
| New ranker for **Android**, old for iPhone | **iPhone users spend more to begin with** |
| New ranker for **people who opt in** | Enthusiasts order more whatever you show them |
| **A coin flip per user** | **Nothing.** Both groups have the same mix of everything |

A coin flip doesn't know who is rich, who is in Hyderabad or who loves ghee. **With enough users, it balances all of those between the two groups, including the things you never thought of.** That last part is what no amount of clever analysis of the October slide can give you.

### What the Diwali team found

They ran it properly in November, half and half, for two weeks:

```
              users     orders per user
control     1,004,112        2.31
treatment   1,002,876        2.37         +2.6%
```

**The model helped, by about 2.6%.** Which is a good result, and worth a lot of money. It is also less than a quarter of what the slide claimed.

### Reading the diagram

One box: **users.** The lesson builds the machinery to its right, one piece per step: a way to split them, a way to record what happened and a way to decide what it means. Before reading on, **design the split yourself.** You have a user id and a hash function. How would you make sure Ananya sees the same ranker every time they open the app?

### What an interviewer will push on

*"A new model launched and the key metric rose 10%. Can we credit the model?"* Not from a before-and-after comparison, which is confounded by seasonality, marketing and anything else that changed. I'd want a randomised A/B test, where users are split by chance and run concurrently, so the only systematic difference between groups is the model. Offline gains alone don't establish it either.

> **New words**
> - **A/B test:** an experiment in which users are randomly assigned to one of two variants and their outcomes compared.
> - **Control / treatment:** the group receiving the existing version and the group receiving the change.
> - **Confounder:** a factor other than the change being tested that also affects the outcome.

### Check yourself

**1. A team gives the new search to users who joined this month and keeps the old one for everyone else. What is wrong?**
The groups differ systematically: new users behave differently from established ones. Assignment must be random.

**2. Why run control and treatment at the same time instead of one week each?**
So that both are exposed to the same external conditions, such as holidays, weather and campaigns.

## 2
### Heads or tails, forever

We need to assign two million people to two groups. **It sounds like one line of code, and there are three ways to get the line wrong.**

### First attempt

```python
def ranker_for(user):
    return "new" if random.random() < 0.5 else "old"
```

Follow Ananya through a day with this. **At 9 am they get the new ranker. At 1 pm, the old one. At 8 pm, the new one again.** Their home screen reshuffles itself each time, which is a bad experience. And when they order at 8 pm, something they first noticed at 1 pm, **which ranker gets the credit?** The experiment can't answer.

So the first requirement: **assignment must be stable.** The same person gets the same answer every time.

### Second attempt: remember it

Flip once and store the result in a table. That is correct. It is also a database write and then a read on every request, for every experiment, and the table needs to be available on every device and service that asks.

There is a neater way, **which stores nothing at all.**

### Third attempt: hash it

A hash function turns a string into a number that looks random and is always the same for the same input. So:

```python
import hashlib

def bucket(user_id: str, experiment: str) -> int:
    key = f"{experiment}:{user_id}".encode()
    return int(hashlib.sha256(key).hexdigest(), 16) % 100

def ranker_for(user_id):
    b = bucket(user_id, "home-ranker-v7")
    return "new" if b < 50 else "old"
```

Try it by hand:

```
bucket("ananya", "home-ranker-v7")   →  31   →  new
bucket("ananya", "home-ranker-v7")   →  31   →  new   (again)
bucket("rohit",  "home-ranker-v7")   →  78   →  old
bucket("farhan", "home-ranker-v7")   →  12   →  new
```

**Stable, evenly spread and it needs no storage, no coordination and no network call.** The app server, a batch job and the analytics pipeline can all compute it independently and agree. Nearly every experimentation system works this way underneath.

### Why the experiment name is in the hash

This detail matters more than it looks. Suppose you hashed only the user id. **Then the same half of your users would be in the treatment group of every experiment you ever run.**

```
WITHOUT the name                WITH the name

exp 1: ranker    ananya  new    exp 1: ranker    ananya  new
exp 2: checkout  ananya  new    exp 2: checkout  ananya  old
exp 3: coupons   ananya  new    exp 3: coupons   ananya  new

every test compares the same    each test gets its own
two groups of people            independent split
```

On the left, when the checkout experiment shows a lift, **you can't tell it from the effect of the ranker**, because exactly the same people received both. Including the name gives each experiment a fresh, independent coin. It is called **salting.**

### What is the unit?

The second decision: **what are we flipping the coin for?** It is called the **randomisation unit**, and it is usually the user, for the consistency reasons above. It isn't always:

| Unit | Use when | Problem |
|---|---|---|
| **User id** | **Most product and ranking changes** | Logged-out visitors need a device id |
| Device or cookie | Before login | One person on two devices sees both |
| Session | A change with no memory, like a spinner style | Same person in both groups |
| Request | Infrastructure changes users can't perceive, like a faster cache | **Never for anything visible** |
| City or store | **Changes that affect other users**, like delivery pricing | Far fewer units, so much less statistical power |

The last row comes back in step 5.

### Choose the unit and the analysis together

One rule that prevents a subtle error: **if you randomise by user, analyse by user.** Two million orders from 100,000 users are not two million independent observations, since one person's orders resemble each other. Compute *orders per user* and compare those. Treating each order as independent makes your results look far more certain than they are.

### You don't have to split 50/50 at once

Because assignment is a number from 0 to 99, **ramping is just moving the threshold**, and nobody already in treatment gets moved out:

```
day 1     b < 1      1% new     is anything on fire?
day 3     b < 10    10% new     do the guardrails hold?
day 6     b < 50    50% new     now measure the effect
```

Start small to limit the damage from a bug. **Measure the effect at the largest split**, since that is where there is the most statistical power.

### Reading the diagram

The split is drawn: **users** flow into **assignment, hash(user, exp) · 50/50**, which sends them to a **control ranker** or a **new ranker.** Read the label inside the assignment box and explain both arguments to `hash`: **what breaks if you remove `user`, and what breaks if you remove `exp`?**

### What an interviewer will push on

*"How would you implement user assignment for A/B tests?"* Hash the user id together with the experiment id and take it modulo the number of buckets, then map bucket ranges to variants. It's deterministic, needs no storage and keeps different experiments independent because of the salt. I'd randomise by user for anything visible, analyse at the same unit and ramp by widening the bucket range.

> **New words**
> - **Randomisation unit:** the entity that is assigned to a variant, such as a user or a city.
> - **Salt:** an extra value, such as the experiment name, included in a hash so that different uses produce independent results.
> - **Variant:** one of the versions being compared.

### Check yourself

**1. Two experiments hash on user id alone and both show a 4% lift in the same week. Why is this suspicious?**
The same users are in treatment for both, so each experiment's measured effect includes the other's. They need independent, salted assignment.

**2. You are testing a change to the delivery fee shown at checkout. Would you randomise by request?**
No. The same customer would see different fees on refreshes. Randomise by user at least, and consider by city if the fee affects shared delivery capacity.

## 3
### Who was actually in the experiment?

Users are split, and both rankers are serving. **Now we have to record what happened**, and there is a trap here that has ruined a great many experiments without anybody noticing.

### A change most people never see

The team's next experiment is a new ranker for the **search results page.** They assign all two million users, half and half, run it for two weeks and compare orders per user.

```
              users     orders per user
control     1,000,000        2.310
treatment   1,000,000        2.317        +0.3%
```

**No detectable effect.** The project is about to be cancelled.

Then somebody asks: what share of users searched for anything during those two weeks? **Ten per cent.**

### Dilution

Think about what was just compared. **900,000 of the million "treatment" users never saw the new ranker.** They opened the app, tapped *buy again* and left. For them, treatment and control were the identical product.

```
treatment group, 1,000,000 users

██                    100,000   saw the new search ranker   +3.0%
████████████████████  900,000   never searched               0.0%

average over everyone:  0.1 × 3.0%  =  0.3%
```

**The ranker improved orders by 3% for the people who used it**, which is excellent. Averaged with nine times as many people who couldn't have been affected, it shrank to 0.3% and vanished into the noise.

### So log exposure

The fix is to record the moment at which a user **reaches the point where the two variants differ**, and to analyse only those users. That record is called an **exposure event.**

```python
def search(user, query):
    variant = assign(user.id, "search-ranker-v3")

    log.exposure(                  # ◀── they are now in the experiment
        user=user.id,
        experiment="search-ranker-v3",
        variant=variant,
        at=now(),
    )

    ranker = new_ranker if variant == "treatment" else old_ranker
    return ranker.search(user, query)
```

Placement matters: **inside `search`, where the difference happens**, and not at app open. The analysis then joins outcomes onto exposed users:

```sql
WITH exposed AS (
  SELECT user_id, variant, MIN(at) AS first_seen
  FROM   exposures
  WHERE  experiment = 'search-ranker-v3'
  GROUP  BY user_id, variant
)
SELECT e.variant,
       COUNT(DISTINCT e.user_id)                AS users,
       COUNT(o.id) * 1.0
         / COUNT(DISTINCT e.user_id)            AS orders_per_user
FROM      exposed e
LEFT JOIN orders  o
  ON o.user_id = e.user_id
 AND o.created_at >= e.first_seen
GROUP BY e.variant;
```

Read two details. **`LEFT JOIN`**, so that exposed users who ordered nothing still count, as zeros. And **`o.created_at >= e.first_seen`**, so that orders placed before they ever saw the ranker aren't credited to it.

### The same experiment, analysed properly

```
              exposed    orders per user
control       100,214         3.41
treatment      99,887         3.51        +2.9%
```

**The effect was there all along.** Same experiment, same data, one join different.

### The trap inside the fix

There is a way to get exposure wrong that is worse than not logging it. **The decision to log must happen identically in both groups.**

Suppose the engineer had put the logging inside the new ranker's code. Then control users are never logged as exposed. Or, more subtly, suppose the event is logged *after results render*, and the new ranker times out 4% of the time. **Then the users for whom it failed, the ones having the worst experience, silently drop out of the treatment group**, and treatment looks better than it is.

The rule: **log exposure before any variant-specific code runs.** And there is a check that catches violations, which appears in the last step: the two groups should be the same size.

### What to record

Beyond exposure, decide the outcomes before launching. Three kinds, as in the framework lesson:

| Kind | For this experiment | Why |
|---|---|---|
| **Primary**: one metric that decides | Orders per exposed user | One, so nobody picks the winner afterwards |
| **Guardrails**: must not get worse | p95 search latency, cancellations, support contacts | The ways it could win by cheating |
| **Diagnostic**: explains the result | Click position, zero-result searches, add-to-cart rate | For understanding *why* |

### Test the pipes first

Before the real experiment, a cheap and valuable exercise: **run an A/A test.** Split users in two and give *both halves the same ranker.* There should be no difference. **If your pipeline reports a significant one, the bug is in the pipeline**, and you have found it before it could mislead you about a model.

### Reading the diagram

A new box collects from both rankers: **exposure + outcome logs.** Trace Ananya through it: they are assigned to treatment on Monday, first search on Wednesday and order on Wednesday and on the following Sunday. **Which rows are written, when, and which of their orders count?** What if they had ordered on the Tuesday?

### What an interviewer will push on

*"An experiment on a feature used by 5% of users shows no effect. What would you check?"* Dilution. I'd restrict the analysis to users who reached the point where the variants differ, using an exposure event logged identically in both arms before variant-specific code runs, and count outcomes from first exposure. I'd also verify the split sizes match and that the pipeline passes an A/A test.

> **New words**
> - **Exposure:** the event at which a user first encounters the part of the product that differs between variants.
> - **Dilution:** the shrinking of a measured effect by including users who couldn't have been affected.
> - **A/A test:** an experiment in which both groups receive the same variant, used to validate the system.

### Check yourself

**1. A new checkout page raises conversion by 6% among exposed users, and 20% of all users reach checkout. Roughly what lift would you expect to see measured across all users?**
About 1.2%, if the other 80% are unaffected.

**2. An A/A test shows a statistically significant 3% difference in orders. What do you conclude?**
Something in assignment, logging or analysis is wrong, or it is one of the occasional false positives. Investigate and re-run it before trusting any A/B result from the system.

## 4
### Is 2% real?

The experiment has run. Exposure is logged properly. The dashboard says:

```
control     3.41 orders per user
treatment   3.48 orders per user     +2.1%
```

A product manager asks the only question that matters: **"Great. Is that real?"** This step is what that question means and how to answer it, with no more maths than a coin.

### Flip a coin a hundred times

You know a fair coin gives 50% heads. **Flip one 100 times and you won't get 50.** You'll get 46, or 57. Do it with two identical coins and one might give 54 and the other 47.

If those two coins were called *treatment* and *control*, you would be looking at a **15% lift, produced by nothing at all.**

Users are the same. Split them at random and, by luck, one group gets a few more people who were about to throw a birthday party. **Two groups will always differ a little, even if the change does nothing.** So the question *is 2.1% real?* means:

> **Is 2.1% bigger than the differences that luck routinely produces, at this sample size?**

### You can watch luck

It is worth running this once, because it makes everything else obvious. **Simulate 10,000 experiments in which the new ranker does absolutely nothing**, and record the lift each one reports:

```python
import numpy as np
rng = np.random.default_rng(7)

def fake_experiment(n):
    a = rng.poisson(3.41, n)          # control
    b = rng.poisson(3.41, n)          # treatment: identical!
    return b.mean() / a.mean() - 1

for n in (1_000, 100_000):
    lifts = [fake_experiment(n) for _ in range(10_000)]
    lo, hi = np.percentile(lifts, [2.5, 97.5])
    print(f"{n:>7} users per arm:  {lo:+.1%} to {hi:+.1%}")

#    1000 users per arm:  -4.7% to +4.9%
#  100000 users per arm:  -0.5% to +0.5%
```

Read the output. **With 1,000 users per group, a completely useless change regularly shows a lift of 4%.** A measured +2.1% there means nothing. **With 100,000, luck rarely produces more than half a per cent**, and +2.1% is far outside it.

That is nearly all of the intuition: **more users, less noise.**

### The confidence interval

So a result should never be reported as one number. **Report it with a range that reflects the luck**, called a 95% confidence interval:

```
+2.1%   (95% CI: +1.5% to +2.7%)
```

In words: *our best estimate is 2.1%, and the data is comfortably consistent with anything from 1.5% to 2.7%.* **The useful thing to look at is whether the range includes zero.**

Four results you might get, and what each one says:

```
                     -3%      0      +3%
                      ├───────┼───────┤
A  +2.1% [+1.5,+2.7]  │       │  ├●┤  │   it helps. ship
B  +2.1% [-1.8,+6.0]  │   ├───┼──●────┼─  can't tell. too little data
C  +0.1% [-0.4,+0.6]  │     ├─●─┤     │   no meaningful effect
D  -1.9% [-2.6,-1.2]  │ ├●┤   │       │   it hurts. don't
```

Look at A and B. **They have the same point estimate and completely different meanings.** A dashboard that shows only +2.1% would have you treat them alike. And look at B against C: **B means *we don't know*, and C means *we know it doesn't do much.*** Those call for different actions.

(You will also hear **p-values.** A p-value under 0.05 corresponds to the 95% interval excluding zero. The interval tells you more, because it also shows the size.)

### How many users do I need?

Which raises the question to ask **before** starting: how big must the experiment be to detect the effect you care about? There is a rule of thumb worth memorising, for the usual settings:

```
users per group  ≈  16 × variance / (effect)²
```

Work it for the grocery app. Orders per user averages 3.41 with a variance of about 9, and the team wants to detect a 2% change, which is 0.068 orders:

```
16 × 9 / 0.068²  ≈  31,000 users per group
```

The important part is the square at the bottom. **To detect an effect half as large, you need four times the users.**

| Effect to detect | Users per group | At 10,000 new users a day |
|---:|---:|---|
| 5% | 5,000 | **One day** |
| 2% | 31,000 | About a week |
| 1% | 124,000 | **About a month** |
| 0.5% | 495,000 | **Over three months** |

This table settles a lot of planning. **If the best plausible effect of your change is 0.5% and you have 10,000 users a day, an A/B test is the wrong tool this quarter.**

### Decide before you look

The callout on this step: **decide the sample size and the metrics before you start.** Write them down, with the decision rule:

```
experiment   search-ranker-v3
primary      orders per exposed user
detect       +2% or more
sample       31,000 exposed users per arm
duration     14 days (two full weeks, to cover weekends)
ship if      CI excludes 0 on the primary, and
             p95 latency and cancellations not worse
```

Note the duration. **Run whole weeks**, even if the sample arrives sooner, because Sunday shoppers and Tuesday shoppers are different people. And be aware of the **novelty effect**: users click on anything new for a few days, so an early lift can fade.

### Significant isn't the same as worthwhile

One last distinction. With ten million users, a lift of 0.05% can be statistically unmistakable. **If it needs a new GPU cluster to serve, it is still a bad deal.** The statistics tell you the effect is real. Whether it is big enough to matter is a business question, and the interval tells you how big.

### Reading the diagram

The last box: **analysis**, fed by the logs. What should come out of it, for each experiment, is one line containing three numbers. **Write that line for a result that you would ship, and then for one that looks identical on a naive dashboard and that you wouldn't.**

### What an interviewer will push on

*"Treatment shows a 2% lift. How do you decide whether to ship?"* I'd look at the confidence interval, whether it excludes zero and what range of effects it allows, having fixed the sample size and primary metric in advance. Then guardrails, whether the test ran full weeks and whether the effect is large enough to justify its cost. A wide interval spanning zero means we need more data, which is different from no effect.

> **New words**
> - **Confidence interval:** a range of effect sizes consistent with the observed data at a stated confidence level.
> - **Statistical significance:** a result unlikely to have arisen from random variation alone.
> - **Power:** the probability that an experiment detects an effect of a given size when it exists.
> - **Novelty effect:** a temporary change in behaviour caused by something being new.

### Check yourself

**1. A result reads +3.5% with a 95% interval of −0.8% to +7.8%. What do you tell the product manager?**
We can't tell yet. It could be a good improvement or slightly harmful. The experiment needs more users or more time.

**2. You need 40,000 users per group to detect a 2% lift. Roughly how many to detect 1%?**
About 160,000 per group. Halving the effect quadruples the sample.

## 5
### Three ways to fool yourself

Everything is in place, and an experiment can still give you a confident wrong answer. **Three traps account for most of them.** Each has a story, and each has a defence.

### Trap 1: peeking

A team starts a two-week test on Monday. They are excited, so they check the dashboard every morning.

```
day 3    +0.9%   not significant
day 4    +1.4%   not significant
day 5    +1.8%   not significant
day 6    +2.6%   SIGNIFICANT!  🎉   "stop it, ship it"
```

It feels harmless. **It is one of the best-known ways to manufacture a false result.** The estimate wanders up and down as data arrives, and *significant at 95%* means that luck alone crosses the line one time in twenty **when you look once.** Look every day and stop at the first crossing, and you have given luck fourteen chances.

You can see it for yourself by simulating experiments with no effect at all:

```
10,000 A/A tests, nothing is different

check once, on day 14                    5% declared winners
check daily, stop at first "win"        22% declared winners
```

**More than one in five useless changes would have shipped.** It is like flipping a coin and being allowed to end the game at any moment you happen to be ahead.

**Defences:** decide the duration in advance and read the primary metric once, at the end. Watching for *breakage* daily is fine and sensible. If you genuinely need to be able to stop early, use a method built for it, called **sequential testing**, which most experimentation platforms offer.

A close relative: **checking twenty metrics and reporting the one that moved.** With twenty, one will look significant by chance. That is why there is a single primary metric, named beforehand.

### Trap 2: the split is wrong

An experiment on a new ranker shows a wonderful +7%. Before celebrating, someone looks at a line nobody usually reads:

```
exposed users
  control     100,412
  treatment    91,867     ◀── ?
```

It was configured 50/50. **Where did 8,500 people go?**

The answer, after a day: the new ranker crashed the app on older Android phones. **Those users never logged an exposure.** So the treatment group had quietly shed its users with cheap phones, who order less, and the remaining users ordered more on average. **The +7% was the crash.**

This is called a **sample ratio mismatch**, SRM, and the callout on this step is about it: **check the split ratio first. A mismatch means the experiment is broken.** Not adjusted, not noted. Broken, and its results are not to be read at all until the cause is found.

The check is three lines, and belongs at the top of every experiment report:

```python
from scipy.stats import chisquare

def check_srm(control, treatment):
    p = chisquare([control, treatment]).pvalue
    if p < 0.001:
        raise ExperimentInvalid(
            f"sample ratio mismatch: {control:,} vs {treatment:,}")

check_srm(100_412, 100_021)   # fine. ordinary wobble
check_srm(100_412,  91_867)   # raises
```

Common causes: **a variant that crashes or times out**, logging that differs between arms, a redirect that loses users and bot filtering that affects one arm more.

### Trap 3: the groups touch each other

A test of a new ranker that promotes restaurants with short preparation times. Treatment users see them first and order from them. Result: **+5% orders in treatment.**

It launches to everyone, and orders rise by nothing.

What happened: **both groups order from the same kitchens.** The treatment users filled up the fast restaurants, so control users faced longer waits and ordered less. **Part of the measured lift was taken from the control group.** When everyone got the new ranker, there was nobody left to take it from.

This is **interference**, and it appears wherever users share something:

| Product | What they share | So |
|---|---|---|
| Food delivery, cabs | **Drivers, kitchens** | One group's gain is the other's loss |
| Marketplace | Inventory | If treatment buys the last one, control can't |
| Ads | **Advertiser budgets** | Treatment can spend the budget first |
| Social feed, chat | **Each other** | A treated user's posts appear in a control user's feed |

**Defences** change the randomisation unit so that the things that interact stay together:

- **Randomise by city or zone.** All of Pune gets the new ranker and all of Nagpur doesn't
- **Switchback tests.** Alternate the whole market between variants in time slots, say every hour, and compare the slots. Common at ride-hailing and delivery companies
- **Cluster by social graph**, so friends are in the same arm

All of them have fewer independent units, so they need longer to reach a conclusion. That is the price.

### A checklist for reading any result

In order, and stop at the first *no*:

```
1. Is the split ratio what it should be?        if not: broken
2. Did it run the planned duration,
   in whole weeks?                              if not: wait
3. Could the groups affect each other?          if so: redesign
4. Does the primary metric's interval
   exclude zero?                                if not: no result
5. Are the guardrails intact?                   if not: don't ship
6. Is the effect big enough to be worth it?     if so: ship
```

### And keep a holdout

One last practice. After shipping, **leave a small share of users, say 2%, on the old experience for a few months.** It answers the questions a two-week test can't: did the lift persist after the novelty wore off, and do a year's worth of individually positive launches add up to what their sum claims? They often add up to less.

### The whole answer, in one minute

> "I randomise by user with a salted hash, log exposure identically in both arms before variant code runs and fix the primary metric, guardrails, sample size and duration in advance. At the end I first check for sample ratio mismatch, then read the effect with its confidence interval. I don't stop on an early significant peek without a sequential method. And where users share supply or interact, like delivery or social products, I randomise by cluster or use switchbacks because of interference."

### Reading the diagram

The complete system: **users, assignment, the two rankers, exposure + outcome logs, analysis.** Place the three traps on it. **Peeking lives in one box, a sample ratio mismatch is usually created in another and detected in a third and interference isn't inside any box.** Point to each, and say what interference would look like if you tried to draw it. (An arrow between the two ranker boxes.)

### What an interviewer will push on

*"You're testing a new matching algorithm for a ride-hailing app. Any concerns with a standard user-level A/B test?"* Yes, interference: both arms compete for the same drivers, so a gain in treatment can come at control's expense and overstate the effect. I'd use switchback experiments by time and zone or randomise by city, accept lower power and still check split health and run full weekly cycles.

> **New words**
> - **Peeking:** repeatedly testing for significance as data arrives and stopping on a favourable result.
> - **Sample ratio mismatch (SRM):** observed group sizes that differ from the configured split by more than chance allows.
> - **Interference:** one group's treatment affecting the other group's outcomes.
> - **Switchback test:** alternating an entire market between variants over time slots.

### Check yourself

**1. An experiment configured 50/50 has 510,000 users in control and 489,000 in treatment, and shows +4%. What do you do?**
Treat the result as invalid. A gap of that size at this scale is a sample ratio mismatch. Find the cause before reading any metric.

**2. A colleague checked the dashboard daily and stopped the test on day 5 when it turned significant. How much would you trust the result?**
Little. Stopping at the first significant peek greatly inflates false positives. Re-run for the planned duration or use a sequential test.

**3. Which needs a cluster or switchback design: a new font on the settings page, or a new surge pricing algorithm?**
Surge pricing. It changes demand and driver supply that both groups share. A font change doesn't affect other users.
