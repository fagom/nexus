## 1
### "The new checkout works"

A food delivery company in Ahmedabad redesigns its checkout page: one screen instead of three. It ships on 20 October. **In the week that follows, completed orders are up 14%.** Jignesh, who led the project, writes it up for the company all-hands.

Then Hetal from finance asks a question. **"Wasn't Diwali on the 29th?"**

It was. Orders go up 14% around Diwali every year, with any checkout page at all, including a bad one. **So did the redesign help, hurt or do nothing? From this data, it is impossible to say.** That is the problem this lesson's system exists to solve.

### Why before-and-after fails

Comparing this week with last week compares two weeks that differ in many ways at once. Just in that fortnight:

```
things that changed between 13 Oct and 20 Oct

  the checkout page             ◀── the one we care about
  Diwali shopping began
  a competitor's app was down on the 22nd
  it rained for three days (people order in)
  marketing ran a 20% coupon
  India played Australia on the 24th
  the recommendations team shipped a new home screen
```

**Seven causes and one number.** No amount of cleverness with the number will separate them.

And there is a second problem, underneath the first. **Even if nothing at all had changed, the number would have moved**, because orders fluctuate by a few per cent from week to week for no reason anyone can name. That is noise.

So a measured change has three possible ingredients: *the effect of our work, the effect of everything else and chance.* We want the first one alone.

### The trick

The solution is about a century old and it is one of the best ideas there is. **Show the new checkout to half the users and the old one to the other half, at the same time, and decide who gets which by coin toss.**

```
                 users, 20 Oct – 3 Nov
                          │
                     coin toss
                 ┌────────┴────────┐
                 ▼                 ▼
            OLD checkout      NEW checkout
             "control"         "treatment"
                 │                 │
              Diwali            Diwali        same
              rain              rain          same
              coupon            coupon        same
              the match         the match     same
                 │                 │
             31.2% order       32.1% order
                 └────────┬────────┘
                          ▼
            difference = the checkout, plus chance
```

Look at what happened to the list of seven causes. **Diwali hit both groups. So did the rain, the coupon and the cricket.** They cancel out. The only systematic difference between the two groups is the page.

That is an **A/B test**, or randomised controlled experiment, and the summary of this step: only randomised comparison separates the effect from noise and seasonality.

### Why the coin toss matters

The randomness is doing more work than it appears to. Suppose Jignesh had instead given the new checkout to **everyone who had updated the app.** Seems fair. But people who update promptly have newer phones, live in cities and order more often. **The new checkout would have looked wonderful because of who saw it.**

Or suppose users could opt in to try it. Then it is tested on enthusiasts.

**A coin toss has no opinions.** With enough users, the two groups end up alike in phone, city, appetite and every other property, **including the ones nobody thought to measure.** That last part is what no amount of careful matching can give you.

### And the chance part

Randomising deals with everything else. **Chance is still in there**, and it is handled by statistics: by asking how big a gap two identical groups would typically show by luck alone, and whether ours is bigger than that. Step 4 does this properly.

### The result

Jignesh runs it, for two weeks over the same Diwali:

```
                 users     ordered    rate
old checkout    410,000    127,900    31.2%
new checkout    410,000    131,600    32.1%

difference: +0.9 points, +2.9% relative
95% interval: +0.7 to +1.1 points
```

**The redesign helps, by about 3%.** Not 14%. That is a less exciting slide for the all-hands and a much more useful fact, and at this company's size it is worth about ₹11 crore a year.

It could as easily have said −2%, with orders still "up 12% since launch". **That is the case where the experiment pays for the whole platform.**

### Why a platform?

One experiment is a spreadsheet. **This company has 60 teams who want to run 900 experiments a year, many at once, on the same users.** At that point a set of problems appears, and they are the rest of the lesson:

| Problem | Step |
|---|---|
| Who sees which version, consistently, in microseconds? | 2 |
| Who actually counts as being in the experiment? | 3 |
| Is the difference real, and how big? | 4 |
| Is the experiment itself broken? | 5 |
| What if the new version crashes the app? | 6 |
| What if one user's treatment affects another's? | 7 |
| What do all the wins add up to after a year? | 8 |

### Clarify

In an interview, the questions that shape the design:

```
"How many users?"                  12M monthly
"Concurrent experiments?"          ~150
"Where do they run?"               app, web and backend services
"Latency allowed for assignment?"  effectively none: < 1 ms
"Who reads results?"               PMs, mostly not statisticians
"How fast must a bad one stop?"    minutes
```

The fifth line is more important than it looks. **If the people reading the results aren't statisticians, then a large part of the design is making results hard to misread.** That becomes the closing theme of the lesson.

### Reading the diagram

Two boxes: **users** and an **SDK** marked **hash assign.** The SDK is a small library inside the app that answers one question: *which version does this person get?* **Before reading on, try to design it. It must give Jignesh's mother the same checkout every time they open the app, on any server, without looking anything up.** Step 2 is the answer, and it is four lines.

### What an interviewer will push on

*"Why do we need A/B tests? Can't we compare metrics before and after a launch?"* Because many other things change at the same time, such as seasonality, campaigns and other launches, and metrics vary by chance. Randomly assigning users to control and treatment over the same period makes the groups alike in everything except the change, so external effects cancel and the remaining difference can be tested against noise.

> **New words**
> - **A/B test:** an experiment that randomly assigns users to two versions and compares their outcomes.
> - **Control / treatment:** the group that gets the existing version, and the group that gets the new one.
> - **Confounder:** a factor other than the change being tested that could explain a difference in outcomes.

### Check yourself

**1. Orders rose 9% in the month after a new search page launched. Give two explanations that don't involve the search page.**
For example, a festival or marketing campaign in that month, or another feature launched at the same time. Random week-to-week variation is another.

**2. A team gives a new feature to users in Bengaluru and compares them with users in Jaipur. What is wrong?**
Assignment isn't random. The cities differ in many ways that affect the outcome, so a difference can't be attributed to the feature.

## 2
### The same answer, every time

Jignesh's mother is in the new-checkout group. **They open the app at 8 am and see the new checkout. They open it at 1 pm, and it must still be the new checkout**, and at 9 pm on their tablet as well. If it flips between visits, they are confused and the experiment is meaningless.

So assignment must be **random across people and fixed for each person.** And it is asked for constantly: every screen may check several experiments. At this company, about **400,000 times a second**, with a budget of well under a millisecond.

### The obvious design

Toss a coin the first time, and write the result in a database:

```python
def variant(user_id: str, experiment: str) -> str:
    row = db.get(user_id, experiment)
    if row:
        return row.variant
    v = random.choice(["control", "treatment"])
    db.insert(user_id, experiment, v)
    return v
```

It works, and then:

- **400,000 database reads a second**, on the critical path of every screen
- If that database is slow, **every screen in the app is slow**
- Two requests arrive together on two servers, both find nothing and **both toss their own coin**
- 12 million users × 150 experiments is **1.8 billion rows** that exist only to remember coin tosses

### Don't store it. Compute it

The way out is one of the nicest small ideas in system design. **A hash function turns any text into a number that looks random and is always the same for the same text.** That is precisely the combination we wanted.

So: take the user id and the experiment's name, hash them together and use the result as the coin.

```python
import hashlib

def bucket(user_id: str, salt: str) -> int:
    h = hashlib.sha256(f"{salt}:{user_id}".encode()).digest()
    return int.from_bytes(h[:8], "big") % 1000      # 0 … 999

def variant(user_id: str, experiment: str) -> str:
    return "treatment" if bucket(user_id, experiment) < 500 else "control"
```

Try it on three people:

```
bucket("u_88120", "checkout-v2")  →  317   →  treatment
bucket("u_40511", "checkout-v2")  →  842   →  control
bucket("u_77004", "checkout-v2")  →  129   →  treatment

ask again tomorrow, on another server, on a phone:
bucket("u_88120", "checkout-v2")  →  317   →  treatment
```

**No storage, no network call, no race condition and about a microsecond.** Any server, or the app itself, arrives at the same answer independently. That is the summary of the step: hash, don't store. Stable and local.

### Why the experiment name is in there

One detail carries a lot. **The salt, the experiment's name, is hashed with the user id.** Without it, every experiment would bucket Jignesh's mother as 317, and **the same people would be in treatment for every experiment the company ever runs.** Those unlucky users would get every half-finished idea at once, and no experiment's groups would be independent of another's.

With the name included, they are 317 for checkout and 904 for search. A fresh coin per experiment.

### Ramping for free

Using 1,000 buckets and not just a coin gives you something else. **To run at 5%, treatment is buckets 0–49. To widen to 20%, it becomes 0–199**, and everyone who was already in treatment stays in it:

```
 5%   [██░░░░░░░░░░░░░░░░░░]   0 – 49
20%   [████░░░░░░░░░░░░░░░░]   0 – 199     the first 5% are still here
50%   [██████████░░░░░░░░░░]   0 – 499     and here
```

Nobody flips back and forth as an experiment grows.

### Where the settings come from

The code needs to know that `checkout-v2` exists and is at 20%. **That is the new box in the diagram, experiment config**, and it is a small document that the SDK downloads and caches:

```json
{
  "version": 8812,
  "experiments": [
    {
      "key": "checkout-v2",
      "owner": "payments",
      "status": "running",
      "layer": "checkout",
      "range": [0, 200],
      "variants": {"control": 0.5, "treatment": 0.5},
      "where": {"platform": ["android", "ios"], "city_tier": [1, 2]}
    }
  ]
}
```

It is served from a CDN and refreshed every minute or so, in the background. **Assignment never waits for it.** If the config service is down, SDKs keep using the copy they have.

### Overlapping experiments

Now the second half of the summary: **layers, so tests can overlap.**

150 experiments at once, and only one set of users. **If each needed its own exclusive 10% of users, you could run ten.** But most experiments have nothing to do with each other. Someone testing checkout and someone testing search ranking can share users perfectly well, because each has its own independent coin.

The problem is the pairs that **do** interfere: two teams both changing the checkout page. A user in both treatments might see a combination that nobody designed or tested.

So experiments are grouped into **layers.** Within a layer, each user is in at most one experiment. Across layers, assignments are independent.

```
all users
│
├─ LAYER: checkout     [ one-screen (30%) ][ UPI first (30%) ][ free (40%) ]
│                        a user is in at most ONE of these
│
├─ LAYER: search       [ new ranker (50%)         ][ free (50%) ]
│                        independent of the layer above
│
└─ LAYER: home screen  [ carousel (20%) ][ free (80%) ]
```

In code, it is one more hash:

```python
def assign(user_id: str, exp: Experiment) -> str | None:
    b = bucket(user_id, exp.layer)                # which slot of the layer?
    lo, hi = exp.range
    if not lo <= b < hi:
        return None                               # not in this experiment
    coin = bucket(user_id, exp.key)               # then, which variant?
    return "treatment" if coin < 500 else "control"
```

The first hash, salted with the **layer**, decides which experiment in the layer you belong to. The second, salted with the **experiment**, decides your variant.

### Which id?

A closing detail that interviewers enjoy. **What is `user_id` for someone who hasn't logged in?** If assignment uses a device id before login and an account id after, the person may switch variants at the moment they sign in, halfway through a checkout.

| Experiment on | Hash on |
|---|---|
| A logged-in feature | Account id |
| Signup or landing page | Device id or cookie |
| A restaurant-facing feature | **Restaurant id** |
| Delivery dispatch logic | **City and hour**. See step 7 |

The unit of assignment is a decision, and it belongs in the config.

### Reading the diagram

A third box, **experiment config**, feeds the SDK. **Unplug it and describe what Jignesh's mother experiences when they open the app. Then unplug the network entirely and describe it again.** Both answers should be boring, and that is the property the design was after.

### What an interviewer will push on

*"How do you assign users to experiment variants at scale?"* Deterministically, by hashing the unit id with an experiment-specific salt into buckets. It needs no storage or network call, gives the same answer on every server and supports ramping by widening the bucket range. Config is cached in the SDK. For concurrency, experiments are grouped into layers: mutually exclusive within a layer and independent across layers.

> **New words**
> - **Deterministic assignment:** computing a user's variant from their id, so the same input always gives the same result.
> - **Salt:** an extra string mixed into a hash input, so that different uses produce independent results.
> - **Layer:** a group of experiments among which each user is assigned to at most one.

### Check yourself

**1. Two experiments hash only the user id, without a salt. What goes wrong?**
The same users land in treatment for both, so their assignments are perfectly correlated and the effect of one is mixed into the measurement of the other.

**2. An experiment is ramped from buckets 0–99 to 0–499. What happens to users who were already in it?**
Nothing. They are still within the range and keep their variant. The ramp only adds new users.

## 3
### Most of them never saw it

The restaurant team tests something small: **a "no onion, no garlic" filter in the search results**, for people who keep a Jain or sattvic diet. They assign 50% of all users to treatment, run it for two weeks and look at orders.

**No effect. The dashboard says +0.05%, indistinguishable from nothing.** They are about to delete the feature.

Before they do, somebody asks how many people in the treatment group opened the filter panel, which is the only place the feature appears. **The answer is 4%.**

### Dilution

Think about what that does to the measurement. The treatment group contains 410,000 people, **and for 394,000 of them nothing was different at all.** They got the identical app. Their orders are pure noise, poured into both sides of the comparison.

Suppose the filter is excellent and raises orders by 2.5% among people who see it:

```
                           people     effect on them
saw the filter panel        16,400        +2.5%
never opened it            393,600         0.0%

effect measured across everyone assigned:

   0.04 × 2.5%  +  0.96 × 0%  =  +0.1%
```

**A real 2.5% improvement has been diluted to a tenth of a per cent**, far too small to detect. The team was about to kill a good feature because of who they chose to count.

It is like testing a new medicine by giving it to everyone in a city and measuring the city's average fever.

### Count the ones who were exposed

The fix is in the summary of the step: **only users who saw the difference count.** So the system records an event called an **exposure**, at the moment a user reaches the point where the two versions diverge. And the analysis includes only users with that event.

```
assigned          410,000   ┐
                            │  opened the app
                            │  searched
                            │  opened the filter panel
                            ▼
EXPOSED            16,400   ◀── this is the experiment
```

Compared on the 16,400 in each arm, the +2.5% is plainly visible.

### The subtle part: log it in both arms

There is one way to get this catastrophically wrong, and it is very natural. **In control there is no filter.** So the obvious code logs an exposure only when the filter is shown:

```python
# WRONG
if variant == "treatment":
    show(filter_chip)
    log_exposure("jain-filter")
```

Now treatment has 16,400 exposed users and control has **none.** And if you patch that by comparing with all of control, you are comparing people who open filter panels, who are engaged and hungry, with everybody. **The feature would appear to raise orders by 60%.**

The exposure must fire **at the same point, under the same condition, in both arms.** The condition is *this person reached the place where the feature would be*:

```python
# RIGHT
def on_filter_panel_opened(user):
    variant = exp.get(user.id, "jain-filter")   # logs exposure, BOTH arms
    if variant == "treatment":
        show(filter_chip)
```

A control user who opens the filter panel and sees the old panel **has been exposed to the control experience.** That is the person to compare with.

### Make the SDK do it

Since this is easy to get wrong, the platform removes the choice. **Asking for the variant is what logs the exposure**, once per user per experiment:

```python
class Experiments:
    def get(self, user_id: str, key: str) -> str | None:
        exp = self.config[key]
        variant = assign(user_id, exp)
        if variant is not None and self.seen.first_time(user_id, key):
            self.events.emit({
                "type": "exposure",
                "experiment": key,
                "variant": variant,
                "user": user_id,
                "ts": now(),
                "config_version": self.config.version,
            })
        return variant
```

That creates one rule for product engineers, and it is the only one they have to remember: **call `get` as late as possible, right where the behaviour differs.** Calling it at app startup "to have it ready" exposes everybody and brings the dilution back.

### The other stream

An exposure says who was in the experiment. **What they then did comes from ordinary product events**, which already exist and know nothing about experiments:

```json
{"type": "order_completed", "user": "u_88120", "amount": 412,
 "ts": "2026-12-18T20:14:09+05:30"}
```

That is the change line in the diagram: **an exposure and metric pipeline.** Two streams, joined later on user id and time:

```sql
SELECT   e.variant,
         count(DISTINCT e.user)                         AS users,
         count(DISTINCT o.user) * 1.0
           / count(DISTINCT e.user)                     AS conversion
FROM     first_exposures e
LEFT JOIN orders o
       ON o.user = e.user
      AND o.ts  >= e.ts                 -- ◀── only AFTER they were exposed
      AND o.ts  <  e.ts + interval '7 days'
WHERE    e.experiment = 'jain-filter'
GROUP BY e.variant;
```

Two details in that query. **Only orders after the exposure count**, since an order from the day before can't have been caused by the filter. And it is a `LEFT JOIN`, **so people who were exposed and didn't order stay in the denominator.** An inner join would compute the conversion rate of people who converted.

### Keeping metrics out of experiment code

Because the two streams are separate, something useful follows. **Teams don't have to decide in advance what to measure.** A month later, someone can ask whether the filter changed average basket size, or refunds, and the answer is another query over events that were being collected anyway.

So metrics are defined once, centrally, by name:

```yaml
- key: orders_per_user_7d
  event: order_completed
  aggregate: count
  window: 7d
  owner: analytics
  direction: up
```

and every experiment in the company that reports *orders per user* means the same thing by it.

### A caution

Narrowing to exposed users changes what the result means, and it should be stated correctly. **+2.5% is the effect on people who open the filter panel. The effect on the business is +2.5% on 4% of users.** Both numbers belong on the scorecard, or someone will add +2.5% to next year's revenue forecast.

### Reading the diagram

The change line says **exposure and metric pipeline**, and two boxes have appeared: **exposures**, fed by the SDK, and **metric events**, fed by the users. **Trace one control user who opens the filter panel and orders dinner. Name what lands in each box, and when.** Then trace a treatment user who never opens the app during the test, and confirm that they land in neither.

### What an interviewer will push on

*"An experiment on a feature that few users see shows no effect. What might be wrong?"* Dilution. If analysis includes everyone assigned and only 4% reach the feature, a real effect is shrunk 25 times. I'd analyse only exposed users, with exposure logged at the point of divergence identically in both arms, count outcomes after first exposure and report both the effect on exposed users and the overall impact.

> **New words**
> - **Exposure:** an event recording that a user reached the point where the experiment's variants differ.
> - **Dilution:** weakening of a measured effect by including users who could not have been affected.
> - **Triggered analysis:** analysing only users who were exposed to the difference between variants.

### Check yourself

**1. A feature raises conversion by 10% for the 5% of users who see it. What effect would you measure across all assigned users?**
About 0.5%.

**2. An engineer logs exposures only when the treatment UI renders. Why is that a serious bug?**
Control users who reached the same point aren't recorded, so there is no comparable control group. Exposure must be logged at the same point in both arms.

## 4
### 31.2 and 32.1

Jignesh's checkout experiment has finished and the database says:

```
control     31.2% of exposed users ordered
treatment   32.1%
```

Treatment is higher. **Is the checkout better?** Before answering, consider a thought experiment: take two groups of users and give both of them the *old* checkout. **Their conversion rates won't be identical.** One might be 31.0% and the other 31.5%, because one happened to contain a few more hungry people.

So the real question is: **is a gap of 0.9 points bigger than the gaps that luck produces?** This step is how that is answered.

### How big are the gaps from luck?

It depends on how many users there are, and intuition here is easy to build with a coin.

Toss a fair coin 100 times and **you'd not blink at 57 heads.** Toss it a million times and 570,000 heads would mean the coin is bent. **With more samples, luck shrinks.**

For a conversion rate, the typical size of the luck, called the **standard error**, has a formula you can compute on a whiteboard:

```
standard error of a rate   =  √( p(1 − p) / n )

for p = 0.31, n = 410,000  =  √( 0.31 × 0.69 / 410,000 )
                           =  0.00072   =  0.072 points

standard error of the DIFFERENCE between two such groups
                           =  0.072 × √2  ≈  0.10 points
```

So two identical groups of this size would typically differ by about 0.1 points. **We saw 0.9, nine times that.** This is not luck.

### Report an interval

The summary of the step: **effect with an interval.** Instead of saying *the effect is 0.9*, say how precisely it is known. A 95% confidence interval is, near enough, the estimate plus or minus two standard errors:

```
effect  =  +0.9 points
95% CI  =  +0.7  to  +1.1
```

Read it as: **the data are consistent with a true improvement anywhere from 0.7 to 1.1 points.** In code, the whole analysis is short:

```python
import math

def compare(c_conv: int, c_n: int, t_conv: int, t_n: int):
    pc, pt = c_conv / c_n, t_conv / t_n
    se = math.sqrt(pc * (1 - pc) / c_n + pt * (1 - pt) / t_n)
    diff = pt - pc
    return diff, (diff - 1.96 * se, diff + 1.96 * se)

compare(127_900, 410_000, 131_600, 410_000)
# (0.009, (0.0070, 0.0110))
```

The interval is far more useful than a yes or no, because it separates situations that a p-value blurs:

```
                          interval (points)
                     −1     0    +1    +2
                      ├─────┼─────┼─────┤
clearly good                │  ├──┤     │   ship
clearly bad           ├──┤  │           │   don't
clearly nothing           ├─┼─┤         │   no effect worth having
we don't know yet     ├─────┼───────────┤   too little data. NOT "no effect"
```

The last two are the important distinction. **A narrow interval around zero means you have learned that the change does nothing. A wide interval around zero means you have learned nothing.** Teams confuse these constantly.

### The sample-size sum

Now the callout on this step: **do the sample-size sum, because it shows why small effects are expensive.**

Before running an experiment, you can calculate how many users it needs to have a good chance of detecting the effect you hope for. A rule of thumb worth memorising, for the usual settings of 95% confidence and 80% power:

```
users needed PER ARM   ≈   16 × p(1 − p) / δ²

p = baseline rate
δ = the smallest absolute change you want to be able to see
```

Run it for a 31% baseline:

```
want to detect     δ         users per arm     at 60k new users a day
+10% relative    0.031           3,600              3 hours
 +3% relative    0.0093         39,600             1.5 days
 +1% relative    0.0031        356,000              12 days
 +0.3% relative  0.00093     3,960,000             130 days
```

Look down the middle column. **δ is squared in the formula, so halving the effect you want to see quadruples the users you need.** Detecting a third of a per cent takes four months.

That one table answers a surprising number of real questions. *Can this small team test a button colour?* No. *Why did the experiment on restaurant owners, of whom we have 9,000, show nothing?* It never could have.

```python
def users_per_arm(p: float, relative_lift: float) -> int:
    delta = p * relative_lift
    return math.ceil(16 * p * (1 - p) / delta**2)
```

A good platform shows this number on the form **before** the experiment can be started.

### Get more from the same users

The remaining phrase in the summary: **adjust with pre-period data.** It is a technique that makes experiments substantially shorter, and the idea is intuitive.

Most of the noise is **differences between people.** Meena orders 25 times a month and Raju orders once. If by chance a few more Meenas land in treatment, orders go up there for reasons unrelated to the checkout.

**But we know how much each person ordered last month, before the experiment.** So subtract out the part of their behaviour that was predictable, and compare what is left:

```
RAW                              ADJUSTED
Meena   27 orders                Meena   usually 25  →  +2
Raju     2 orders                Raju    usually  1  →  +1
Sana    11 orders                Sana    usually 10  →  +1

spread: enormous                 spread: small
```

This is **CUPED**, from Microsoft, and it is a few lines:

```python
import numpy as np

def cuped(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    # y: metric during the experiment. x: same metric, same user, before it
    theta = np.cov(x, y)[0, 1] / np.var(x)
    return y - theta * (x - x.mean())
```

The average effect is unchanged, because `x` was measured before assignment and is the same on average in both arms. **The variance can fall by half or more**, which means the same answer in half the time. It does nothing for brand-new users, who have no history.

### A trap with ratios

One technical point that catches experienced people. **The unit you randomised is the unit you must analyse.** Users were assigned, so users are the independent samples. If you compute *clicks per page view* and treat each page view as an independent sample, one person with 4,000 page views counts as 4,000 observations, **and the intervals come out far too narrow.** Aggregate to the user first, or use the delta method. The platform should do this for people.

### The scorecard

All of it comes together in the last box, **scorecard**, which is what a product manager actually sees:

```
checkout-v2 · 14 days · 820,000 users exposed

                      effect     95% interval
PRIMARY
  order conversion    +2.9%      +2.2% to +3.5%   ● better
SECONDARY
  basket size         −0.4%      −1.1% to +0.3%   ○ unclear
  time to pay         −31%       −33% to −29%     ● better
GUARDRAILS
  crash rate          +0.01%     −0.2% to +0.2%   ○ fine
  refunds             +1.8%      +0.4% to +3.2%   ● worse  ⚠
```

Effects, intervals, a plain word for each and the primary metric declared in advance. **And note the last line**: a real win with a real cost attached, which someone should look at before shipping.

### Reading the diagram

Two boxes have appeared: **join + stats**, fed by both streams, and a **scorecard.** **Say what enters the join from each side and write out the columns of one row that leaves it.** Then, for the scorecard, write what it should display if the experiment had been run on 4,000 users instead of 820,000. It should not say "no effect".

### What an interviewer will push on

*"How do you decide whether an experiment's result is real?"* Compare the difference with its standard error and report a confidence interval, on a primary metric chosen in advance, analysed at the unit of randomisation. Before launching I'd compute the sample size, which scales with one over the effect squared, and I'd use pre-experiment data with CUPED to cut variance. A wide interval around zero means inconclusive, and not no effect.

> **New words**
> - **Confidence interval:** a range of effect sizes that are consistent with the data.
> - **Standard error:** the typical amount an estimate varies due to random sampling.
> - **CUPED:** a variance reduction technique that adjusts each user's outcome using their behaviour before the experiment.

### Check yourself

**1. A baseline rate is 20% and you want to detect an absolute change of 1 point. Roughly how many users per arm?**
16 × 0.2 × 0.8 / 0.01² ≈ 25,600.

**2. An experiment reports +1% with a 95% interval of −6% to +8%. A PM concludes the feature has no effect. Do you agree?**
No. The interval includes large losses and large gains. The experiment was too small to say, so the result is inconclusive.

## 5
### Plus twelve per cent

A results page comes in that makes a team very happy. **New restaurant cards, +12% orders, interval +10% to +14%.** It is the best result of the year. A launch is scheduled.

Kiran, on the experimentation team, has a habit of distrusting good news and checks one thing first. **How many users are in each arm?**

```
control     402,118
treatment   371,904
```

It was configured as 50-50. **Thirty thousand people are missing from treatment.** Twenty minutes later they know why: the new cards load large images, and on cheap phones **the app crashes before the exposure event is sent.** Every user with a ₹7,000 handset who got the new design vanished from treatment.

So treatment consisted of people with good phones, **who order far more food.** The +12% was a measurement of who had survived. The feature, for the people it crashed, was a disaster.

That is the summary of the step: **broken experiments look like results.** Often they look like excellent ones.

### Check 1: is the split what you asked for?

The check Kiran did is the most valuable single line in an experimentation platform, and it has a name: a **sample ratio mismatch** test, SRM. **If you assigned 50-50, you should observe very nearly 50-50.** Some deviation is luck. How much is luck is exactly computable:

```python
from scipy.stats import chisquare

def srm(control: int, treatment: int, ratio=(0.5, 0.5)) -> float:
    total = control + treatment
    expected = [total * r for r in ratio]
    return chisquare([control, treatment], expected).pvalue

srm(402_118, 371_904)   # ≈ 0.0        this did not happen by chance
srm(387_450, 386_572)   # ≈ 0.32       fine
```

The first split is 52-48, **which sounds close and is, at this sample size, impossible by luck.** The usual alarm threshold is a p-value below 0.001.

When SRM fires, **the platform hides the results.** It doesn't show them with a warning triangle, because a person who has seen +12% will find a reason why the warning doesn't apply:

```python
def scorecard(exp: Experiment) -> Scorecard:
    if (p := srm(exp.control_n, exp.treatment_n, exp.ratio)) < 0.001:
        return Scorecard.invalid(
            f"Sample ratio mismatch: expected {exp.ratio}, got "
            f"{exp.control_n:,} / {exp.treatment_n:,}. Results are not valid. "
            "Common causes: crashes, redirects, bot filtering, exposure logging.")
    return compute(exp)
```

Common causes, worth knowing because an interviewer may ask: crashes or slow loads in one arm, a redirect that only one arm goes through, bot filtering that treats the arms differently and exposure logged at different points.

### Check 2: does the platform find effects that aren't there?

The second check is aimed at the platform itself. **Run an experiment in which both arms get exactly the same thing.** This is an **A/A test.**

The true effect is zero by construction. So if the statistics are right, a 95% test should announce a "significant" difference about **5% of the time, and no more.** Run hundreds, on historical data, and count:

```python
def aa_false_positive_rate(users, metric, runs=1000) -> float:
    hits = 0
    for i in range(runs):
        arm = np.array([bucket(u, f"aa-{i}") < 500 for u in users.ids])
        _, (lo, hi) = compare_means(metric[~arm], metric[arm])
        hits += (lo > 0) or (hi < 0)        # interval excludes zero
    return hits / runs
```

```
A/A, orders per user            5.1%   ✓ 
A/A, conversion rate            4.8%   ✓
A/A, clicks per page view      31.4%   ✗ ◀── 
```

The third line has found a bug. **That metric was being analysed per page view while users were randomised**, the trap from step 4, so it was declaring winners one time in three when nothing had changed. How many "successful launches" had it approved?

A/A tests run continuously, on every standard metric. They are the unit tests of the platform.

### Check 3: don't stop early

The third is a human problem, and it is the hardest to prevent. **An experiment is planned for two weeks. The dashboard updates daily. Jignesh looks at it every morning.** On day 4 it says significant, and they want to ship.

Follow why that is wrong. **A noisy estimate wanders.** Over fourteen days, the estimate for an experiment with no effect at all will drift up and down, and will sometimes drift past the significance line and come back:

```
an A/A test, looked at daily. true effect: zero

 effect
   +  │        ╭╮
──────┼────────││──────────────  "significant!"
      │  ╭╮   ╭╯╰╮
      │ ╭╯╰╮ ╭╯  ╰╮    ╭─╮
   0  ├─╯──╰─╯────╰╮──╭╯─╰──╮──
      │             ╰──╯    ╰──
      └────────────────────────▶ days
      1   2   3   4   5  ...  14
                  ▲
           stop here and you ship nothing, as a win
```

**If you check every day and stop the first time it looks significant, the false positive rate is not 5%. It is closer to 25%.** You have given luck fourteen chances instead of one. This is called *peeking.*

It is like tossing a coin and stopping the moment heads is ahead by three.

There are two good answers, and a platform can support both:

- **Fix the duration in advance**, from the sample-size sum, and don't show a verdict until it is reached
- **Use a sequential test**, a statistical method designed to be looked at continuously. It uses wider intervals early on, which narrow as data arrives, so that the 5% guarantee holds however often you peek

### Check 4: how many things did you look at?

One more, briefly, from the same family. **A scorecard with 40 metrics will show two "significant" results by chance alone**, since each has a 5% chance. So will a result sliced by 30 cities. *"No overall effect, but a significant win among Android users in Surat"* is what noise looks like.

The defences: **one primary metric, declared before the experiment starts**, a correction for multiple comparisons on the rest and any surprising slice treated as a hypothesis for a new experiment.

### The pre-flight list

Put together, what the platform checks before it will show the word *better*:

```
☑ sample ratio matches the configured split
☑ A/A false positive rate is ~5% for this metric
☑ planned duration reached, or a sequential test is in use
☑ primary metric was declared before launch
☑ analysis unit matches the randomisation unit
☑ ran for at least one full week      (weekends differ)
```

### Reading the diagram

A new box, **guardrails**, has appeared, with an arrow in from join + stats and an arrow back to the SDK labelled **stop.** Step 6 is about that loop. **For this step, look at the arrow from exposures into the join and put the crashing phones on it: say what fails to travel along that arrow, and which check in this step notices.**

### What an interviewer will push on

*"An A/B test shows a huge win. What do you check before believing it?"* First, sample ratio mismatch: if a 50-50 test came out 52-48 at this scale, something is dropping users and the result is invalid. Then that exposure logging is symmetric, the analysis unit matches the randomisation unit, the test ran its planned duration without stopping on a peek and the win is on the pre-declared primary metric and not one of forty.

> **New words**
> - **Sample ratio mismatch:** a statistically implausible difference between the configured and observed sizes of experiment arms.
> - **A/A test:** an experiment in which both arms receive the same treatment, used to validate the system.
> - **Peeking:** repeatedly checking a fixed-horizon test and stopping when it looks significant, which inflates false positives.

### Check yourself

**1. A 50-50 experiment has 1,000,000 users in control and 960,000 in treatment. Do you read the results?**
No. A gap that large at this size is far beyond chance. Find what is removing users from treatment first.

**2. A team checked their test daily for three weeks and stopped on day 6 when p fell below 0.05. What is the problem?**
Peeking. With many looks, a test with no real effect will often cross the threshold at some point, so the true false positive rate is much higher than 5%.

## 6
### 7:52 pm on a Friday

The payments team turned on an experiment at 7 pm: a new way of pre-filling the UPI id at checkout. **For a certain older Android version, it makes the Pay button do nothing.**

Friday dinner is the biggest hour of the company's week. People fill their cart with biryani, tap Pay, tap it again, tap it harder and open a competitor's app.

**How long does this go on for?** If the experiment is analysed the way steps 4 and 5 describe, properly, with a fixed two-week horizon and no peeking, the honest answer is *two weeks*, which is obviously insane.

Statistics for deciding whether something is **good** and monitoring for whether something is **harmful** are different jobs, at different speeds. This step is the second one: **stop harm automatically.**

### Don't start at 50%

The first protection is about how much damage is possible at all. **An experiment begins on a small share of users and widens in stages**, only moving on when the previous stage looked safe.

```
stage   traffic   for        the question being asked
─────   ───────   ────────   ────────────────────────────────
  0     staff     1 day      does it work at all?
  1       1%      a few h    does it crash or break anything?
  2       5%      1 day      is latency or payment success hurt?
  3      20%      2 days     anything bad that needs volume to see?
  4      50%      2 weeks    ◀── now measure whether it's better
```

At 1%, the broken Pay button affects one Friday diner in a hundred. **Hashing into buckets from step 2 is what makes this trivial**: each stage is a wider range, and nobody flips.

Note the division of labour in the last column. **Stages 0 to 3 look for harm. Only stage 4 looks for improvement.**

### Watch the things that must not break

The second protection is a set of **guardrail metrics**, checked every few minutes on every running experiment, whether or not the owning team thought about them. The summary names the families: crashes, latency and core metrics.

```yaml
guardrails:
  - metric: app_crash_rate
    stop_if: worse_by 20% relative
    min_users: 500
  - metric: payment_success_rate
    stop_if: worse_by 2% absolute
    min_users: 300
  - metric: checkout_p95_latency
    stop_if: worse_by 300 ms
    min_users: 1000
  - metric: orders_per_user
    stop_if: worse_by 8% relative
    min_users: 5000
```

These are **company-wide defaults.** The payments team doesn't need to remember that their experiment might break payments. They can add their own, and they can't remove these.

### Look for big effects, fast

There is an apparent contradiction with step 5, which said not to peek. It resolves nicely. **Peeking is dangerous when you are hunting for a small improvement. A guardrail is hunting for a large harm, and large effects are detectable in minutes with very little data.**

Payment success is normally 97%. In the broken experiment it is 71% on the affected phones, and about 88% across the treatment arm. **You don't need two weeks to tell 88 from 97. You need a few hundred users.**

So guardrails use a sequential test, built to be checked continuously, with a strict threshold so they don't fire on noise:

```python
async def check(exp: Experiment) -> None:
    for g in exp.guardrails:
        c, t = await stats.live(exp, g.metric)
        if min(c.users, t.users) < g.min_users:
            continue
        test = sequential_test(c, t, alpha=0.001)
        if test.harm_detected and test.lower_bound_of_harm > g.stop_if:
            await stop(exp, reason=f"{g.metric}: {test.summary}")
            return
```

### And then actually stop it

The arrow in the diagram from guardrails back to the SDK is labelled **stop**, and it is the point of the step. **A guardrail that sends an email to a team that has gone home is a diary entry.**

```python
async def stop(exp: Experiment, reason: str) -> None:
    await config.update(exp.key, status="stopped", range=[0, 0])
    await cdn.purge("experiments.json")
    await page(exp.owner, f"Stopped {exp.key} automatically. {reason}")
    audit.log(exp.key, "auto_stop", reason)
```

Stopping is a config change: the experiment's range becomes empty, so `assign` returns nothing and everyone gets the old code. **No deploy, no app store release.** SDKs pick it up within a minute.

### Friday, replayed

```
19:00   upi-prefill starts, stage 1: 1% of users
19:41   312 users in treatment have reached checkout
        payment success: control 97.1%, treatment 87.9%
19:45   guardrail check: harm detected, p < 0.0001
19:45   range set to [0, 0], config purged
19:46   all SDKs on the old checkout
19:46   page to payments on-call, with the numbers

users affected      about 340
orders lost         about 30
without the system  ~190,000 orders over the weekend
```

**Forty-five minutes and thirty dinners.**

### For this to work, the old path must still be there

There is a requirement on product code hiding in that replay. **"Switch it off" only works if off is a working state.** Both paths must exist in the shipped app:

```python
if exp.get(user.id, "upi-prefill") == "treatment":
    return PrefilledCheckout()
return Checkout()          # also the answer for: None, errors, config down
```

And the default, when anything at all goes wrong, including the SDK throwing, is the old behaviour.

The one category this doesn't cover is changes that write data in a new format or run a migration. **A flag can't un-write a database row**, so those need their own rollback plan before they are allowed to be experiments.

### A kill switch for people too

Automation handles what it can measure. **Some things are noticed by humans first**: support gets forty calls about a rude notification. So every experiment has a stop button, usable by anyone on call, without asking the owner:

```bash
$ exp stop upi-prefill --reason "support: pay button dead on Android 9"
stopped. 0 users in treatment within ~60 s. owner notified.
```

### When guardrails fire too often

The opposite failure is real too. **If guardrails stop healthy experiments every other day, teams will find ways around them.** So watch their precision: review each automatic stop, and tune thresholds and minimum sample sizes so that a stop is nearly always deserved. A crash rate guardrail that trips on three crashes among forty users needs a higher `min_users`.

### Reading the diagram

The loop is now complete: **join + stats** into **guardrails**, and **guardrails** back into the **SDK**, labelled **stop.** **Trace the broken Pay button round it and write a time next to each arrow.** Then delete the backward arrow, keep everything else and trace it again. The difference is the reason for the box.

### What an interviewer will push on

*"How do you keep a bad experiment from hurting the business?"* Ramp in stages starting at a small percentage, and monitor company-wide guardrails such as crashes, payment success and latency every few minutes with a sequential test tuned for large harms. A breach sets the experiment's allocation to zero through config, automatically, and pages the owner. That requires the old code path to remain in place as the default.

> **New words**
> - **Guardrail metric:** a metric monitored to detect harm from a change, regardless of what the change is trying to improve.
> - **Sequential test:** a statistical test designed to remain valid when results are checked repeatedly as data arrives.
> - **Staged rollout:** increasing the share of users exposed to a change in steps, with checks between them.

### Check yourself

**1. How can it be fine to check guardrails every five minutes when peeking at results is discouraged?**
They use sequential tests with strict thresholds and look for large harms, which are detectable quickly. The warning against peeking applies to stopping a fixed-horizon test early to declare a small win.

**2. An automatic stop sets an experiment to 0% and users continue to see the broken screen. Give a plausible cause.**
The client is using a long-cached config, or the old code path was removed from the build, so there is nothing to fall back to.

## 7
### The experiment that worked until it launched

The dispatch team has a new algorithm for assigning delivery riders to orders: **it gives treatment orders priority in choosing the nearest rider.** They randomise orders 50-50 and measure.

The result is spectacular. **Delivery time for treatment orders is 6 minutes faster than control.** They roll it out to 100%.

**Delivery times don't change at all.** Not by six minutes. Not by one.

### What happened

Picture a single neighbourhood at 8 pm. **There are ten riders and fourteen orders**, seven in treatment and seven in control.

```
WHAT THE EXPERIMENT DID

riders:   🛵🛵🛵🛵🛵🛵🛵🛵🛵🛵      10, shared by everyone

treatment orders   take the 7 NEAREST riders     →  24 minutes
control orders     get the 3 left over, then wait →  36 minutes

measured difference: treatment is 12 minutes faster!


WHAT THE LAUNCH DID

all 14 orders are "treatment"
they compete for the same 10 riders              →  30 minutes
exactly what it was before
```

The algorithm created no riders. **It moved them from control orders to treatment orders.** The treatment group got faster *by making the control group slower*, and the experiment counted the damage as improvement.

That is the summary of the step: **users affect each other.** An A/B test quietly assumes that what happens to the control group is what would have happened if the experiment didn't exist. **When the two groups share something, that assumption is false.** The name for it is interference, or spillover.

### Where this appears

It is worth learning to recognise, because the interviewer will often describe a product and wait to see whether you spot it:

| Product | What is shared | How a naive test misleads |
|---|---|---|
| **Delivery, ride-hailing** | Riders and drivers | Treatment takes supply from control. **Overstates** |
| **Marketplace with stock** | The last five units | Treatment buys them first. Overstates |
| **Ad auctions** | Advertiser budgets | Treatment spends the budget control needed |
| **Messaging, social** | The other person | Your friend's new feature makes **you** more active. **Understates** |
| **Referrals** | Social connections | Treated users bring in control users |

Note that the error can go either way. **Competition for a shared resource inflates the measured effect. Positive network effects shrink it**, since control improves too.

A quick test for any proposed experiment: *if I put one person in treatment, can anybody else's experience change?*

### Fix 1: randomise clusters

If the problem is that treatment and control share things, **make sure that the units you compare don't.** For delivery, riders in Ahmedabad don't deliver biryani in Surat. So assign **whole cities**, or whole delivery zones, to one arm.

```
BY ORDER                      BY CITY

┌───────────────┐           ┌──────────┐  ┌──────────┐
│ T C T T C C T │           │ T T T T  │  │ C C C C  │
│ C T C T C T C │           │ T T T T  │  │ C C C C  │
│ T C C T T C T │           └──────────┘  └──────────┘
└───────────────┘            Ahmedabad       Surat
 everyone shares             each arm has its OWN riders
 the same riders
```

Within Ahmedabad, every order uses the new algorithm, **so whatever it does to rider availability is included in the measurement.** It is the same code as before, with a different id in the hash:

```python
def arm(order: Order, exp: Experiment) -> str:
    unit = order.city_id if exp.unit == "city" else order.user_id
    return "treatment" if bucket(unit, exp.key) < 500 else "control"
```

For social products, the clusters are communities of people who mostly interact with each other.

### Fix 2: switch back and forth

Cities have a problem: **there aren't many of them, and Ahmedabad is not much like Kochi.** For operations, there is a clever alternative. **Randomise time.** Give the whole city the new algorithm for half an hour, then the old one, then toss again.

```
Ahmedabad, Friday evening

18:00  18:30  19:00  19:30  20:00  20:30  21:00  21:30
┌──────┬──────┬──────┬──────┬──────┬──────┬──────┬──────┐
│  T   │  C   │  C   │  T   │  C   │  T   │  T   │  C   │
└──────┴──────┴──────┴──────┴──────┴──────┴──────┴──────┘

in each slot, ALL orders use the same algorithm,
so no slot's treatment orders are stealing from its control orders
```

This is a **switchback experiment**, and it is standard at delivery and ride-hailing companies. Each city is compared with itself, which removes the Ahmedabad-versus-Kochi problem.

```python
def arm(city: str, t: datetime, exp: Experiment, minutes=30) -> str:
    slot = int(t.timestamp() // (minutes * 60))
    return "treatment" if bucket(f"{city}:{slot}", exp.key) < 500 else "control"
```

It has one wrinkle of its own: **carry-over.** At 19:30 the riders are still where the previous slot's algorithm left them. So the first few minutes of each slot are excluded from the analysis, and slot length is chosen to be comfortably longer than a delivery.

### The price

The last clause of the summary: **accept less power.** There is no free version of this, and it helps to see the size of the bill.

Step 4 said that precision comes from the number of independent units. Count them:

| Design | Independent units, 2 weeks | Smallest effect detectable | Unbiased here? |
|---|---:|---|---|
| By order | ~4,000,000 | ~0.2% | **No** |
| By city, 40 cities | **40** | ~8% | Yes |
| Switchback, 30-min slots, 40 cities | ~20,000 | ~1.5% | Mostly |

**Four million units became forty.** A test that could detect a fifth of a per cent can now detect only eight per cent.

And yet the choice is easy, once stated plainly: **a precise measurement of the wrong quantity is worth less than a rough measurement of the right one.** The first row would give a tight, confident, completely false interval.

One rule goes with it: **analyse at the level you randomised.** With 40 cities, the standard error is computed across 40 cities. Computing it across four million orders will produce beautiful intervals that mean nothing.

### Choosing

```
can one unit's treatment change another unit's outcome?
│
├─ no    (a checkout layout, an email subject line)
│        → randomise USERS. cheap and precise
│
└─ yes
   ├─ through a shared resource that resets quickly
   │  (riders, drivers, live capacity)
   │        → SWITCHBACK
   │
   └─ through relationships, or effects that persist
      (social features, loyalty programmes)
            → randomise CLUSTERS or regions
```

A platform should ask this question on the form where an experiment is created, and set the unit accordingly.

### Reading the diagram

The boxes haven't changed, since this is about what is fed into one of them. **Look at the SDK box, "hash assign", and write down what is being hashed for each of three experiments: a new checkout button, a new rider dispatch algorithm and a new referral bonus.** Three different answers, same box.

### What an interviewer will push on

*"How would you A/B test a new driver-matching algorithm?"* Not by randomising orders or riders, because both arms draw on the same drivers, so treatment can improve by taking supply from control and the effect vanishes at launch. I'd use a switchback design, alternating the algorithm by city and time slot, or randomise whole cities, analyse at that unit and accept lower power. I'd handle carry-over by discarding the start of each slot.

> **New words**
> - **Interference:** when the treatment assigned to one unit affects the outcome of another.
> - **Switchback experiment:** a design that alternates treatment and control over time for a whole market or system.
> - **Carry-over:** the effect of a previous period's treatment persisting into the next period.

### Check yourself

**1. A new feature shows a subset of users "only 3 left!" earlier, and they buy more in an A/B test. Stock is limited. Why might the total effect be zero?**
Treated users may simply be buying the limited stock before control users can. The arms share inventory, so the gain can come from the control group.

**2. A switchback uses 10-minute slots for an algorithm affecting deliveries that take 35 minutes. What is wrong?**
Carry-over. Most deliveries span several slots, so outcomes can't be attributed to one arm. Slots should be considerably longer than the process being measured.

## 8
### Sixty-one wins

At the end of the year, the company adds up its experiments. **Sixty-one launches, each backed by a clean A/B test, each with a measured improvement in orders.** Somebody sums the column:

```
experiment                     measured lift
one-screen checkout                +2.9%
UPI shown first                    +1.8%
reorder button on home             +3.4%
streak badge for daily orders      +5.1%
... 57 more                         
                                  ──────
sum                               +74%
```

Orders this year grew **19%**, and a good part of that was new cities.

**Where did the rest go?** Nobody cheated and no test was broken. This last step is about why short experiments systematically promise more than the year delivers, and what to do about it.

### Reason 1: novelty

Look at one of them week by week. **The streak badge: order five days in a row and get a little flame next to your name.** The experiment ran for two weeks and measured +5.1%. The team kept a control group a while longer, out of curiosity:

```
lift in orders, streak badge

week 1    ████████████████  +6.4%   ┐  the experiment
week 2    ██████████         +3.8%  ┘  saw these. average +5.1%
week 3    ██████             +2.1%
week 4    ███                +1.0%
week 6    █                  +0.4%
week 10   ▏                  +0.1%
```

People poked at the new thing because it was new, and then it was furniture. **The long-run effect is roughly nothing, and the two-week test measured the excitement.** This is the **novelty effect**, and the summary of the step: novelty fades.

The opposite exists too. **When a familiar screen is rearranged, people are slower for a while**, and a good redesign can test badly for two weeks. That is sometimes called change aversion.

A cheap diagnostic the platform can run automatically: **plot the effect by day since each user's first exposure.** A line sloping towards zero is a warning. And look at new users separately, since nothing is novel to someone who has never seen the old version.

```python
def effect_by_tenure(exp) -> list[tuple[int, float]]:
    out = []
    for week in range(1, exp.weeks + 1):
        c, t = outcomes(exp, weeks_since_first_exposure=week)
        out.append((week, t.mean() / c.mean() - 1))
    return out
```

### Reason 2: we picked the lucky ones

The second reason is subtler and purely statistical. **Every measured effect is the true effect plus some noise. And we launch the ones that measured well.**

Imagine two experiments that both have a true effect of +1%. By luck, one measures +2.6% and the other measures −0.5%. **The first is launched and celebrated. The second is shelved.** We systematically select the cases where the noise was flattering, so the launched effects are, on average, overstated. This is the **winner's curse.**

You can see it in a ten-line simulation:

```python
import numpy as np

rng = np.random.default_rng(0)
true = rng.normal(0.5, 1.0, 100_000)          # true effects, in %
measured = true + rng.normal(0, 1.2, 100_000) # what each test reported
launched = measured > 2.0                     # "significant wins"

print(f"reported by the winners  {measured[launched].mean():.1f}%")  # ~3.3%
print(f"their true effect        {true[launched].mean():.1f}%")      # ~1.6%
```

**The winners report double what they deliver**, with every individual test perfectly honest.

### Reason 3: they overlap

And the third. **Several wins are the same win.** The reorder button and the one-screen checkout both help a person who already knows what they want order faster. Each, tested alone against a world without the other, gets credit for that person. Launched together, the person orders dinner once.

**Effects don't add.**

### So measure the sum directly

None of those three can be fixed inside individual experiments. **But all three can be answered by one more experiment, and it is beautifully simple.**

At the start of the year, set aside a small group of users, say 2%, **who get none of the year's launches.** At the end of the year, compare them with everyone else. This is a **long-term holdout.**

```
                Jan                                      Dec

98% of users    ○───●────●──●─────●────●───●──●────●────●    all 61 launches
                    checkout  UPI   badge  ...

 2% of users    ○────────────────────────────────────────○    none of them

                              compare here
                                   │
                                   ▼
                    the TRUE combined effect: +9.6%
```

One number that already includes the fading of novelty, the winner's curse, the overlaps and every interaction nobody thought of. **Sixty-one launches that claimed 74% were worth 9.6%.** Which is, to be clear, an excellent year.

### Running a holdout

It is just another layer in the hashing from step 2, checked before every launch is shown:

```python
def is_held_out(user_id: str, year: int) -> bool:
    return bucket(user_id, f"holdout-{year}") < 20          # 2%

def feature_enabled(user: User, key: str) -> bool:
    if config[key].launched_in_year and is_held_out(user.id, config[key].launched_in_year):
        return False
    return exp.get(user.id, key) == "treatment" or config[key].launched
```

A few rules make it workable:

- **Bug fixes, security fixes and legal changes are exempt.** Nobody is kept on a broken payment page for science
- **It is refreshed yearly.** Last year's holdout users get everything, and a new 2% is drawn
- **Old code paths have to be kept alive for a year**, which is a real engineering cost and should be weighed
- **Support needs to know** that some customers legitimately don't have the reorder button

### The last callout

The lesson ends on a sentence that is worth being able to defend: **a platform is only as good as how hard it is to misread.**

Think back over the eight steps and notice how little of it was about computing an average. **Almost every mechanism exists to stop a reasonable person from believing something false:**

| The tempting misreading | What prevents it |
|---|---|
| "Orders rose after we launched" | Randomisation |
| "No effect" (only 4% saw it) | Exposure logging |
| "No effect" (the test was tiny) | Intervals, and the sample-size sum up front |
| "+12%!" (crashes removed users) | **Sample ratio check, which hides the result** |
| "It's significant on day 4" | Fixed horizons or sequential tests |
| "6 minutes faster" (stolen riders) | Choosing the unit of randomisation |
| "+74% this year" | **A long-term holdout** |

So the design principle for the whole product is to **make the correct reading the default one.** Declare the primary metric on the form. Show intervals in words. Refuse to display an invalid result. Put the sample size next to the start button. A PM at 6 pm before a launch review should have to work quite hard to reach a wrong conclusion.

### The whole answer, in one minute

> "Users are assigned by hashing their id with a salt, locally, with layers for concurrent tests. Exposure is logged at the point of divergence in both arms and joined with centrally defined metrics. Results are effects with confidence intervals, using CUPED, after sample size is planned. The platform blocks results on sample ratio mismatch, ramps in stages and stops automatically on guardrails. Where users share resources I randomise clusters or use switchbacks, and a long-term holdout measures what a year of launches actually added."

### Reading the diagram

The finished platform. **Take the streak badge and walk it through every box: assigned, exposed, measured, checked, shown as a win.** Every box does its job and the conclusion is still wrong. Then say what you would add to the picture, outside any single experiment, to find that out.

### What an interviewer will push on

*"Your teams report a combined 70% improvement from A/B tests this year and the business grew 19%. Explain."* Three things. Novelty effects inflate short tests and then fade, the winner's curse means launched results are biased upward by selection on noisy estimates and overlapping features claim the same users so effects don't add. I'd keep a small long-term holdout that gets none of the year's launches to measure the true cumulative effect.

> **New words**
> - **Novelty effect:** a temporary change in behaviour caused by something being new.
> - **Winner's curse:** the tendency of effects selected for looking large to be overestimated.
> - **Holdout:** a group of users deliberately excluded from a set of launches, to measure their combined effect.

### Check yourself

**1. A new badge shows +6% in week one and +1% in week four. Which number belongs in next year's forecast?**
Neither with confidence, but the trend says the durable effect is much closer to 1% or lower. Keep measuring, or rely on the long-term holdout.

**2. Why are the effects of launched experiments overestimated on average, even if every test is valid?**
Launch decisions select tests whose measured effect was large, and measurements that are large are disproportionately ones where noise happened to be positive.

**3. Ten experiments each show +3%. A holdout shows the ten together are worth +11%. Is something broken?**
Not necessarily. Fading, selection bias and overlap between features all make the combined effect smaller than the sum. This is the ordinary result.
