## 1
### A problem that reads your code

A classifieds app in Lucknow, where people sell scooters and sofas and find flats, has a problem. **Fake listings.** A lovely two-bedroom flat in Gomti Nagar for ₹7,000 a month, and a "landlord" who asks for a ₹2,000 booking fee on UPI before the viewing. There is no flat.

Deepak on the trust team looks at a few hundred and notices that nearly all of them contain the words *booking fee.* They write a rule, ship it on Monday and **fake listings fall 90% by Tuesday.**

By Friday they are back at the old level. The new ones say:

> *Small token amount to hold the flat for you*
>
> *b00king f.e.e only, refundable*
>
> *Details on WhatsApp 98•••••210* 

**Nothing was wrong with the rule. Somebody on the other side noticed it and changed their behaviour.** That is the single fact that makes this problem different from almost every other one in machine learning, and it is the summary of the step: they react to what you do.

### Compare a normal classifier

If you build a model to recognise mangoes in photos and deploy it, **mangoes don't respond.** They continue to look like mangoes. Your accuracy next year is about your accuracy this year.

Spam has an author, with a salary that depends on beating you:

| | **Recognising mangoes** | **Detecting spam** |
|---|---|---|
| The data tomorrow | Much like today | **Changed because of your model** |
| A wrong answer teaches the input | Nothing | **How to get past you** |
| Publishing how it works | Harmless | A manual for evading it |
| A good month means | It works | It works, **or they haven't adapted yet** |
| "Done" | Is possible | **Never** |

### Three things shift when you act

The summary names them, and each creates a problem that a later step solves:

**Scores shift.** Once you block everything above 0.9, attackers keep modifying listings until they score 0.89. A pile-up appears just under your threshold. → *Step 7*

**Actions shift.** If you ban an account the second it posts, the attacker learns in one second what triggered it, and tries again with a variation. **A fast, clear rejection is free tutoring.** → *Step 3*

**Data shifts.** Once you block a listing, nobody sees it, nobody reports it and no victim complains. **You stop receiving evidence about exactly the things you act on.** → *Step 6*

### What you are actually optimising

If it can't be won permanently, what is the goal? A useful way to put it: **make abuse cost the attacker more than it earns, without making the product worse for everyone else.**

```
THE SCAMMER'S ARITHMETIC

today
  1,000 fake listings × 0.4% find a victim × ₹2,000   = ₹8,000
  cost: a script and an afternoon                     = ₹500
  profit: excellent

after good defences
  phone verification per account            ₹15 each
  accounts die after ~3 listings
  listings get 1/10th of the views before removal
  1,000 listings now need 333 accounts                = ₹5,000
  × 0.04% find a victim × ₹2,000                      = ₹800
  profit: negative. they go and bother someone else
```

This framing is worth saying out loud in an interview. **It explains why friction, delay and reduced reach are powerful even when they don't block anything outright.**

### And the other side of the ledger

Kamla, who is 61 and selling their late husband's Bajaj scooter, **posts a listing with a phone number in the description, in capitals, from a new account, at midnight.** Every one of those is a spam signal.

If the system bans Kamla, that is a real harm to a real person, and they will never come back to argue. **False positives are the other cost, and they are nearly invisible from a dashboard.** Every design decision in this lesson is between these two:

```
too lax   →  someone's mother loses ₹2,000 to a fake flat
too harsh →  Kamla is told they are a criminal
```

### Clarify

```
"What are we protecting?"    listings, messages, signups
"Volume?"                    600k listings and 9M messages a day
"How much is abusive?"       about 3% of listings
"Latency?"                   a decision in under 200 ms
"Worst outcome?"             someone paying a scammer
"Who reviews?"               40 moderators, ~25k cases a day
"Appeals?"                   yes, required
```

The sixth line quietly constrains everything. **With 600,000 listings and capacity to read 25,000, a person can look at about one in 25.** Automation must handle the rest.

### The shape of the answer

Everything in the lesson hangs between two boxes: something is attempted, and a decision is made about it.

```
   action                                          decision
(post a listing)                              (allow, limit, hold ...)
       │                                              ▲
       └──▶ cheap rules ──▶ model ────────────────────┘     step 2, 3
                                                      │
            graph: who is connected to whom           │     step 4
            people, for the hard cases                │     step 5
            random review, to know the truth          │     step 6
            safe rollout of changes                   │     step 7
            a plan for when parts fail                │     step 8
```

### Reading the diagram

Only two boxes: an **action** and a **decision.** **Before reading on, put Kamla's scooter listing on the left and the Gomti Nagar flat on the left as well, and write what you would want to know in order to treat them differently.** Then, for each thing you wrote, ask how hard it would be for the scammer to fake. The answers that are hard to fake are the good features.

### What an interviewer will push on

*"How is spam detection different from an ordinary classification problem?"* It's adversarial. Attackers observe decisions and adapt, so the distribution shifts in response to the model, instant feedback teaches evasion and blocking removes the evidence needed to measure and retrain. That leads to layered defences, graded actions, graph features that are expensive to fake, random-sample review for honest metrics and careful rollouts.

> **New words**
> - **Adversarial setting:** a problem in which the people producing the inputs actively adapt to defeat the system.
> - **False positive:** a legitimate user or action wrongly treated as abusive.
> - **Friction:** anything that makes an action slower or more effortful to complete.

### Check yourself

**1. A keyword filter cut spam by 90% in its first week and by 5% after six weeks. What happened?**
Spammers noticed and changed their wording. Defences keyed on something cheap to change decay quickly once deployed.

**2. Why can an instant, explicit rejection message make a spam problem worse?**
It gives the attacker immediate feedback on what triggered detection, so they can iterate variations until one passes.

## 2
### 600,000 listings and 200 milliseconds

A listing is posted. **Before it appears to anyone, something must look at it, and Kamla shouldn't notice that anything did.** The budget is about 200 milliseconds.

Think of how an airport does this. **Not everybody gets the same search.** A name on a no-fly list is stopped at the desk in a second, with no further analysis. Most people walk through a scanner. A few are taken aside. Cheap, certain checks first, and expensive judgement for what is left.

That is the summary of the step: cheap filters first, and the model judges the rest.

### Layer 1: rules and reputation

Some things don't need intelligence. **They need a lookup:**

- This phone number was on 14 listings removed for fraud last week
- This image is byte-for-byte or near-identical to one from a known fake
- This device was banned yesterday
- This link goes to a known phishing domain
- This account has posted 400 listings in the last hour

```python
def rules(a: Action) -> Verdict | None:
    if reputation.is_banned(a.device) or reputation.is_banned(a.phone):
        return Verdict.block("known_bad_identity")
    if image_hashes.near_known_bad(a.images, max_distance=6):
        return Verdict.block("known_bad_image")
    if any(domains.is_phishing(d) for d in a.link_domains):
        return Verdict.block("phishing_link")
    return None                 # no opinion. pass it on
```

A millisecond or two, mostly Redis lookups. **Note the return type: a rule either has a confident answer or has no opinion.** It never says "this is fine".

On the classifieds app, this layer stops about **40% of abusive listings**, because attackers reuse things. It is also the layer a human can change in five minutes when a new scam appears at 9 pm.

### Layer 2: the model

Everything else goes to a classifier, typically gradient-boosted trees, **which combines a couple of hundred weak signals into one probability.** *New account* means little. *New account, price 60% below the area's median, phone number in an image and 11 listings from this IP today* means a lot.

```python
async def score(a: Action) -> float:
    f = await features.gather(a, timeout=0.060)     # one batched fetch
    return model.predict_proba(f)                   # ~5 ms
```

### The features that matter most

If you remember one category of feature from this lesson, make it this one: **velocity. How many times has something happened, recently?**

The reason is simple and deep. **A scammer's content can look exactly like an honest person's. Their rate cannot**, because the business only works at volume.

Look at the Gomti Nagar flat. As a listing, it is unremarkable. Then look at what surrounds it:

```
listing: "2BHK Gomti Nagar, ₹7,000"         looks fine

listings from this device, last 1 h              23
listings from this IP, last 24 h                140
accounts created from this device, last 7 d      31
listings with this photo, last 7 d               58
messages sent by this account, first 10 min     212
distinct cities this account posted in, 1 d       9
```

No honest landlord has a flat in nine cities.

### Computing velocity

These are counters over sliding windows, keyed by different things: account, device, IP, phone, image hash. **In Redis, each is a few operations:**

```python
async def bump(kind: str, key: str, window_s: int) -> int:
    now = time.time()
    k = f"v:{kind}:{key}"
    pipe = redis.pipeline()
    pipe.zadd(k, {f"{now}:{uuid4().hex}": now})
    pipe.zremrangebyscore(k, 0, now - window_s)   # drop what has aged out
    pipe.zcard(k)
    pipe.expire(k, window_s)
    _, _, count, _ = await pipe.execute()
    return count

n = await bump("listings_by_device", device_id, window_s=3600)
```

For very hot keys, bucketed counters are cheaper, and the idea is the same. **What matters is that they are current to the second.** A nightly count would see the 23 listings tomorrow, after every one of them had found its victims.

### Keys of different strength

A detail that shows experience. **Each thing you count by costs the attacker a different amount to change:**

| Count by | Attacker's cost to get a fresh one | Watch out for |
|---|---|---|
| Account | **Free.** Sign up again | Weak alone |
| IP address | Cheap, with proxies | **Jio puts thousands of honest people behind one IP** |
| Phone number | ₹15–50 | Good |
| Device fingerprint | Moderate | Good |
| UPI id receiving money | **High**: needs a bank account | Excellent |
| Behaviour and timing | Hard to fake at scale | Excellent |

The warning on the IP row is the kind of thing that sinks a naive design. **A rule of "more than 50 signups from one IP, block" will block a mobile network in Kanpur.**

### Putting the layers together

```python
async def decide(a: Action) -> Verdict:
    if v := rules(a):
        return v                               # ~2 ms, 40% of the bad
    p = await score(a)                         # ~70 ms
    return policy.for_score(p, a)              # step 3
```

```
600,000 listings a day, 3% abusive = 18,000

rules + reputation     stops   7,200   in ~2 ms
model, confident       stops   8,100   in ~70 ms
left for later layers          2,700   graph, review, reports
honest listings delayed        none noticeable
```

### Why keep rules, if there is a model?

A fair interview question. **They do different jobs:**

- A rule can be **written and deployed in minutes** during an attack. A model takes days to retrain
- A rule is **explainable**, which matters for appeals
- A rule **needs no training examples**, and a new scam has none yet
- A model **generalises** to variations that no rule anticipated, and combines weak evidence

So new attacks are met with a rule first, and absorbed into the model at the next retrain. **Then the rule is deleted**, or in three years there are 900 of them and nobody knows what they do.

### Reading the diagram

The change line says **rules then model**, and three boxes have appeared: **rules + reputation**, a **real-time model** and **velocity features** feeding the model. **Send Kamla's scooter listing through, then the Gomti Nagar flat, and at each box write what it knows and what it says.** Notice that the listing text barely features in either story.

### What an interviewer will push on

*"What is the architecture for deciding whether a new post is spam?"* Layered by cost. First, rules and reputation lookups for known-bad identities, hashes and links. Then a gradient-boosted model over a couple of hundred features, the most valuable being real-time velocity counts by account, device, IP, phone and content hash. The output goes to a policy that picks an action. Rules handle new attacks in minutes and the model absorbs them later.

> **New words**
> - **Reputation:** accumulated knowledge about an identity or resource, such as a device, number or domain.
> - **Velocity feature:** a count of events for some key over a recent time window.
> - **Device fingerprint:** an identifier derived from characteristics of a device or browser.

### Check yourself

**1. Why are velocity features more robust than content features against spammers?**
Content can be rewritten for free. High volume is inherent to how most spam makes money, so hiding the rate means giving up the business.

**2. A rule blocks any IP with more than 100 signups a day, and support is flooded by users from one mobile carrier. Why?**
Mobile carriers place very many customers behind shared IP addresses. IP velocity needs to be combined with other keys or given much higher limits for such ranges.

## 3
### 0.71

The model has looked at a listing for a PlayStation and returned **0.71.** New account, decent photos, price a bit low, third listing today.

Is it spam? **Honestly, maybe.** Of a hundred listings that score 0.71, about seventy are scams and thirty are students selling a PlayStation before they move cities.

If the only two buttons are *allow* and *ban*, both are bad. **Allow, and seventy scams go live. Ban, and thirty students are called criminals.** The way out of this is to notice that there were never only two buttons.

### A range of responses

Think about how a good bank treats a slightly odd transaction. It doesn't close your account. **It sends you an OTP.** For you, ten seconds of annoyance. For a thief without your phone, the end of the matter.

That is the summary of the step: friction, and not just bans. **Match the severity of the action to the confidence of the score:**

| Score | Action | What the person experiences | If they're innocent | If they're a scammer |
|---|---|---|---|---|
| < 0.30 | **Allow** | Nothing | — | — |
| 0.30–0.60 | **Limit reach** | Listing is live, shown lower, capped views | Sells a bit slower | **Finds very few victims** |
| 0.60–0.80 | **Challenge** | "Verify your phone number to publish" | 30 seconds | **Needs a new SIM for each account** |
| 0.80–0.97 | **Hold for review** | "We'll publish this within 2 hours" | A wait | Never goes live |
| > 0.97 | **Suspend** | Account locked, with an appeal link | Serious, rare and reversible | Gone |

The PlayStation at 0.71 gets the OTP. **The student types six digits and sells their PlayStation. The scammer with 31 accounts now has a problem.**

### Why the middle rows are so good

Look at the two columns on the right together. **The best actions are asymmetric: they cost an honest person almost nothing and cost an attacker a lot.**

A phone verification is trivial once and ruinous three hundred times. A posting limit of five listings a day is invisible to Kamla and fatal to a scam that needs a thousand. **When choosing interventions, look for this asymmetry.** It lets you act on uncertain scores.

### Where the thresholds come from

The numbers 0.30, 0.60, 0.80 and 0.97 weren't guessed. **Each is where the expected cost of one action crosses the expected cost of the next.** Put rough prices on the outcomes:

```
cost of a scam listing going live            ₹400  (victims, support, trust)
cost of challenging an honest seller         ₹ 25  (some give up)
cost of holding an honest listing            ₹120
cost of suspending an honest account         ₹900

at score p, expected cost of

  allowing      p × 400
  challenging   (1 − p) × 25  +  p × 400 × 0.25    (75% of scammers drop out)
  holding       (1 − p) × 120 +  p × 20            (review catches nearly all)
```

```python
def cheapest(p: float) -> str:
    cost = {
        "allow":     p * 400,
        "challenge": (1 - p) * 25 + p * 100,
        "hold":      (1 - p) * 120 + p * 20,
        "suspend":   (1 - p) * 900,
    }
    return min(cost, key=cost.get)
```

The point is less the particular numbers than the method. **It also tells you that the thresholds should differ by surface.** A fake listing for rented flats, where victims lose a deposit, deserves much lower thresholds than a fake listing for second-hand textbooks.

This reasoning assumes that 0.71 really means 71%, so **the model's scores must be calibrated**, and checked after every retrain.

### Policy lives outside the model

So the mapping from score to action is configuration, separate from the model, owned by people who can change it at short notice:

```yaml
surface: listings.rentals
version: 18
actions:
  - {below: 0.20, do: allow}
  - {below: 0.45, do: limit_reach, max_views: 200}
  - {below: 0.70, do: challenge,   kind: phone_otp}
  - {below: 0.93, do: hold,        queue: rentals, sla_hours: 2}
  - {else: suspend, appealable: true}
```

During a wave of fake flats in June, when students arrive, the trust lead lowers these in minutes. **No retraining and no deploy.**

### Don't teach them

Step 1 warned that a fast, clear rejection is free tutoring. Graded actions help here too. **Reduced reach is silent: the listing looks normal to its author.** A scammer doesn't know whether their listing is failing because it was caught or because nobody wants the flat.

Two related techniques: **delay enforcement by a random interval**, so it is hard to tell which of the last twenty changes triggered it, and **act on batches**, taking down an operator's forty accounts together instead of one by one as each is noticed.

This is for listings that are very likely abusive. **For the uncertain middle, be open with people**: an honest seller should be told that their listing is under review and what they can do.

### Every action must be reversible

The last design rule. **Some of these decisions will be wrong, at a rate of thousands a month.** So:

- Each decision records the score, the model version, the policy version and the main reasons
- A suspended user can **appeal**, and a person reads it
- An upheld appeal **restores everything**, including reach, and becomes a training label
- Nothing is deleted while it can still be appealed

```json
{"listing": "L-88120", "score": 0.71, "action": "challenge",
 "model": "listings-v23", "policy": 18,
 "reasons": ["price_far_below_area", "account_age_2h", "device_listings_1h=3"],
 "at": "2026-12-18T21:04:11+05:30"}
```

When a support agent asks *why was this person challenged?*, that row answers in one second.

### Reading the diagram

The boxes haven't changed. **Look at the last one, decision, and write five different things that can come out of it.** Then take three listings, scoring 0.15, 0.71 and 0.99, and follow each out. Finally, say which of the five outputs a scammer learns the least from.

### What an interviewer will push on

*"Your classifier says 0.7. What do you do with the post?"* Neither allow nor ban. I'd use graded actions: reduced reach at lower scores, a challenge such as phone verification in the middle, hold for review higher up and suspension only at very high confidence. Thresholds come from the relative costs of false positives and false negatives per surface, live in config and every action is logged and appealable.

> **New words**
> - **Graded enforcement:** choosing among actions of different severity according to confidence and risk.
> - **Challenge:** a step, such as an OTP, that a user must complete before an action proceeds.
> - **Reach limiting:** reducing how many people see a piece of content without removing it.

### Check yourself

**1. Why is phone verification an especially good response to a mid-range spam score?**
It costs a legitimate user a few seconds once, while an attacker running hundreds of accounts has to obtain and pay for a number for each.

**2. Should the suspension threshold be the same for rental listings and for second-hand books?**
No. Thresholds follow from the cost of each kind of error. A fake rental can cost a victim a deposit, so it justifies acting at lower scores.

## 4
### Forty perfectly normal people

Deepak pulls up an account that has been bothering them. **Sofa for sale, Indira Nagar.** Account is five weeks old. Verified phone. Two listings. Reasonable price. Replies to messages politely.

The model says 0.08, and the model is right: **there is nothing wrong with this account.**

Deepak then asks a different question. *What else has logged in from this phone?* **Thirty-nine other accounts.** Each is five weeks old, has a verified number, has two listings and replies politely. And last night, between 1:10 and 1:40 am, all forty of them edited their listings to add the same UPI id.

That is the summary of the step: **rings look normal alone.**

### Why the model couldn't see it

Everything so far has judged **one action by one account.** A patient operator knows this, and designs each account to sit comfortably below every threshold. Twenty-three listings an hour gets caught, so they post two. A new account is suspicious, so they age it for a month.

**The abuse has been divided into pieces that are each innocent.** It only exists in the relationships between them, so the relationships are what must be examined.

### Draw it

Make each account a node, and each shared thing a node too. **Draw a line when an account uses that thing:**

```
   acct 1     acct 2     acct 3     acct 4      acct 917
     │ ╲        │ ╲        │ ╲        │ ╲          │
     │  ╲       │  ╲       │  ╲       │  ╲         │
     └───┴──────┴───┴──────┴───┴──────┘   │        │
              DEVICE 7F3A                 │     DEVICE C21
         ┌────────────────────────────────┘        
         │                                    (Kamla. alone)
    UPI scam@okbank
         │
   acct 5 ... acct 40
```

On the left, a dense clump. On the right, Kamla, connected to their own phone and nothing else. **Nobody needs a model to see which is which.**

### Finding the clumps

The basic algorithm is **connected components**: group together everything that can be reached from everything else. With a union-find structure it is short:

```python
class Clusters:
    def __init__(self):
        self.parent: dict[str, str] = {}

    def find(self, x: str) -> str:
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def link(self, a: str, b: str) -> None:
        self.parent[self.find(a)] = self.find(b)

c = Clusters()
for e in events.last_days(30):
    for key in e.strong_keys():            # device, phone, payout UPI
        c.link(f"acct:{e.account}", key)
```

Note `strong_keys`. **Which links you draw decides everything.** Link on IP address and every Jio user in Lucknow becomes one enormous "ring". So link on things that are rarely shared by strangers, and **ignore any key shared by too many accounts**, such as the computer in a cyber café:

```python
if degree(key) > MAX_DEGREE:     # a café PC used by 900 people
    continue
```

### Sharing isn't guilt

A component is a lead, and no more. **A family of five shares a phone. A furniture shop has eight staff posting from one tablet.** So each cluster gets its own features, and those are scored:

| Cluster signal | Family on one phone | Furniture shop | **The ring** |
|---|---|---|---|
| Accounts | 4 | 8 | **40** |
| Created within the same week | No | No | **Yes** |
| Active at the same minutes | No | Working hours | **1:10–1:40 am, together** |
| Listing text similarity | Low | Moderate | **96% templated** |
| Money goes to | Different UPIs | One business account | **One personal UPI** |
| Reports from buyers | None | Rare | **7** |

The third row is a particularly good one. **Coordinated timing is hard to avoid when one person is operating forty accounts.**

### It runs offline and feeds the front

Building a graph of millions of accounts doesn't fit in a 200 ms request. **So it doesn't try to.** Look at the loop in the diagram:

```
every decision ──▶ event log
                       │
                  graph job, every 15 min        slow, thorough
                       │
                  flagged clusters
                       │
                       ▼
              rules + reputation                 fast, a lookup
                       │
        next listing from device 7F3A is stopped in 2 ms
```

**The expensive analysis happens in the background, and its conclusions become cheap lookups.** When account 41 is created on that phone tomorrow and posts its first, perfectly innocent sofa, the rules layer already knows.

### Act on the whole ring at once

How you enforce matters. **Ban the accounts one by one as you notice them and the operator learns from each ban**, and replaces accounts as they fall. Take down all forty, their listings, the device and the payout id in one action and they lose a month of preparation in a second, with no clue which of the forty gave them away.

Because a cluster action is large, **it goes to a person for approval first.** A bug that merges a popular device into a ring could otherwise suspend thousands of honest people at once:

```python
def act_on(cluster: Cluster):
    if cluster.size > 20 or cluster.score < 0.98:
        return review_queue.put(cluster, priority="high")
    enforce_all(cluster)
```

### Also warn the victims

A product point that is easy to miss and very good to raise. **The forty accounts have been messaging people for a week.** Some of those people are about to transfer money. The takedown should trigger a message to everyone who was in conversation with them: *this account was removed for fraud. Don't send any payment.* It may be the most valuable thing the system does that day.

### Reading the diagram

Two boxes have appeared: **graph analysis** and an **event log**, and the arrows make a loop: decision to log, log to graph and graph back into **rules + reputation**, labelled **clusters.** **Trace account 41 on the day it is created, and say which box stops it and what that box knows.** Then say how long it took the system to learn that.

### What an interviewer will push on

*"Spammers have made each account look completely normal. How do you catch them?"* Look at relationships. I'd build a graph linking accounts through strong shared identifiers such as device, phone and payout destination, find dense components in an offline job and score clusters on creation time, synchronised activity and templated content. Results feed back into the real-time reputation layer, and large takedowns are reviewed and done as a batch.

> **New words**
> - **Connected component:** a set of nodes in a graph that are all reachable from one another.
> - **Abuse ring:** a group of accounts controlled or coordinated by the same operator.
> - **Coordinated behaviour:** activity across accounts that is synchronised or templated in ways independent users would not be.

### Check yourself

**1. Why not link accounts that share an IP address?**
Many unrelated people share IPs through mobile carriers, offices and public Wi-Fi, so it would merge huge numbers of honest users into false clusters.

**2. A cluster of 12 accounts shares one tablet. What else would you look at before acting?**
Creation times, whether they act in synchrony, how similar their content is, where payments go and whether there are buyer complaints. A small shop looks like this too.

## 5
### The 2,700

After rules, the model and the graph, there is a remainder. **A few thousand listings a day where the system does not know.** Here is one:

> **Golden retriever puppies, 6 weeks, ₹9,000.** Vaccinated. Advance required to reserve. Account 3 weeks old, verified, photos appear original.

Pet scams are common and so are people whose dog had puppies. The model says 0.64. **No amount of feature engineering settles this.** A person who looks at it for forty seconds, notices that the "vaccination card" in photo 4 has a date from before the puppies were born and messages the seller, settles it.

That is the summary of the step: **people on the hard cases.**

### The queue is a scarce resource

Deepak's team has 40 moderators and can review about 25,000 items a day. **So the design question is which 25,000.** A first-in-first-out queue is a poor answer, because items are very unequal:

```
two items waiting, same model score 0.7

A  a listing for a used mixer, 3 views so far
B  a flat for rent, 4,100 views, 62 people have messaged the owner

review A an hour late   →  nothing happens
review B an hour late   →  several people pay a deposit
```

So the queue is ordered by **expected harm: how likely it is to be abuse, how bad that would be and how many people will see it before someone looks.**

```python
SEVERITY = {"rentals": 10, "jobs": 8, "pets": 6, "electronics": 4, "books": 1}

def priority(item: Item) -> float:
    exposure = item.expected_views_next_hour + 5 * item.open_conversations
    uncertainty = 1 - abs(2 * item.score - 1)        # peaks at p = 0.5
    return SEVERITY[item.category] * exposure * (item.score + uncertainty)
```

B is reviewed in four minutes and A this afternoon.

### Give the reviewer what they need

A moderator's speed and accuracy depend heavily on the screen in front of them. **Showing just the listing makes them guess.** A good case view puts the evidence together:

```
CASE 88120 · pets · score 0.64 · priority 1,840

Golden retriever puppies, 6 weeks, ₹9,000

why it's here     advance payment requested
                  account age 21 days
account history   2 earlier listings, 0 reports
linked            device used by 3 other accounts → [view]
this photo        no matches elsewhere
messages sent     31, of which 28 contain a UPI id  ◀── !
buyer reports     1: "asked for money, stopped replying"

[ allow ]  [ remove: scam ]  [ remove: banned animal sale ]
[ ask seller for proof ]  [ escalate ]        policy: pets §3
```

Note the buttons. **A decision is made by choosing a reason from the policy**, and that structure is what makes the decision useful afterwards.

### Their verdicts become labels

The second half of the summary. **Every reviewed case is a labelled example of exactly the kind the model finds difficult.** That is extremely valuable training data, and it flows back:

```python
def on_verdict(case: Case, v: Verdict):
    labels.write(
        item=case.item_id,
        features=case.features_at_decision_time,   # as the model saw them
        label=v.is_abuse,
        reason=v.policy_reason,
        source="review",
    )
    if v.is_abuse:
        reputation.add(case.identities(), reason=v.policy_reason)
```

Two effects, at two speeds. **The reputation update takes effect in seconds**: the UPI id from those 28 messages is now known bad, for every future listing. **The label takes effect in days**, at the next retrain.

### Appeals become labels too

And the other direction. **When a suspended user appeals and wins, you have learned of a false positive**, which is otherwise very hard to learn of. An overturned appeal is one of the most informative examples in the system.

```
decision: suspend (0.98)  →  user appeals  →  reviewer: legitimate shop,
                                              bulk-posted Diwali stock
                                           →  restored in 3 hours
                                           →  label: not abuse
                                           →  feature added: business account
```

Appeals go to **a different reviewer** from the one who made the original call, for obvious reasons.

### Check the checkers

Human labels are not automatically correct. **Two moderators will disagree about the puppies on a meaningful fraction of days**, and a tired one at the end of a shift will make mistakes. Standard controls:

- A share of cases, say 5%, **is reviewed by two people independently**, and agreement is tracked per policy. Low agreement usually means the written policy is unclear
- **Known-answer cases** are mixed into queues
- Severe actions, such as large takedowns, need a second approval

```
agreement between reviewers, November

rentals: deposit scams      96%   clear policy
pets: advance payments      71%   ◀── rewrite the guideline
jobs: MLM recruitment       64%   ◀── rewrite the guideline
```

### Look after the people

One thing belongs in the design and is often left out of it. **Some queues contain disturbing material.** Those need blurred-by-default images, limits on hours in that queue, rotation and proper support. It affects staffing and tooling, and raising it unprompted is the mark of someone who has thought about operating this.

### When the queue overflows

On the day a new scam wave hits, 90,000 items want review and capacity is 25,000. **Decide in advance what happens:**

| Backlog | Response |
|---|---|
| Normal | Hold and review within 2 hours |
| 2× capacity | Lower-severity categories switch from *hold* to *limit reach* |
| 4× capacity | Challenge instead of hold wherever possible. Emergency rule for the specific wave |

Without this, the default behaviour is that **every held listing on the platform waits four days, including Kamla's.**

### Reading the diagram

A new box, **reviewers**, has an arrow in from decision labelled **uncertain** and an arrow out to rules + reputation labelled **labels.** **Follow the puppy listing in, and then follow what comes out.** Then find a listing that is posted tomorrow, by a different account, and is stopped because of what happened to this one.

### What an interviewer will push on

*"Where do humans fit in an automated spam system?"* On uncertain and high-impact cases, in a queue prioritised by expected harm: likelihood, severity and exposure. Reviewers see the evidence in one place and decide against named policy reasons. Their verdicts and upheld appeals become training labels and immediate reputation updates. I'd measure inter-reviewer agreement and define in advance how the system degrades when the queue overflows.

> **New words**
> - **Human in the loop:** routing some decisions to a person, typically the uncertain or high-stakes ones.
> - **Inter-reviewer agreement:** how often independent reviewers reach the same decision on the same case.
> - **Appeal overturn:** an enforcement decision reversed after the affected user contests it.

### Check yourself

**1. You can review 1,000 items a day and 8,000 are uncertain. How do you choose?**
By expected harm: probability of abuse combined with severity and how many people will be exposed before review. The rest get a lighter automated action such as reduced reach.

**2. Moderators agree with each other only 60% of the time on one category. What do you do before retraining the model on their labels?**
Fix the policy. Low agreement suggests the guideline is ambiguous, and labels produced under it are noisy.

## 6
### 98% precision

At the quarterly review, Deepak's manager presents a slide: **the spam system has 98% precision.** Of the listings it blocks, 98% are spam.

Someone from finance, who has no background in any of this, asks an excellent question. **"How do you know?"**

*We check the blocked listings that get appealed.* And how many blocked users appeal? *About 3%.* **So what do we know about the other 97%?**

A silence follows.

### The thing you block can't defend itself

Walk through it with one person. **Farhan lists a second-hand harmonium. The model wrongly scores it 0.99 and it is blocked.** Now:

- No buyer ever sees it, so no buyer can message Farhan and have a normal, successful sale
- No buyer can report that it was fine
- Farhan shrugs, assumes the app is rubbish and uses another one. **They don't appeal**

In the data, Farhan's harmonium is recorded as spam, blocked. **It will be in next month's training set as a positive example**, teaching the model that harmoniums are suspicious. And it counts towards the 98%.

That is the summary of the step: **blocked actions teach nothing.** And it is worse than nothing, because the absence of complaints looks like success.

### The loop

Left alone, it compounds:

```
model wrongly blocks harmoniums
         │
         ▼
no evidence that any harmonium is fine
         │
         ▼
retraining data: harmoniums = spam, 100% of the time
         │
         ▼
model blocks more harmoniums, more confidently
         │
         └──▶ precision, as measured, goes UP
```

### The only way to know

The fix is simple to state and slightly uncomfortable to do. **Take a random sample of what the system would block, and have it reviewed by a person as if the system didn't exist.**

```python
def route(item: Item, verdict: Verdict) -> Verdict:
    if verdict.action == "block" and random.random() < 0.01:
        review_queue.put(item, blind=True)          # reviewer doesn't see the score
        return Verdict.hold(reason="audit_sample", propensity=0.01)
    return verdict
```

Three details matter. **It is random**, and not the cases that look interesting. **The reviewer is blind to the model's score**, or they will agree with it. And the sampling probability is recorded, so results can be weighted correctly.

One per cent of 15,000 daily blocks is 150 items. **A few hours of one moderator's time, and it buys the only honest number in the system.** The first month:

```
random audit of blocked listings, November

reviewed        4,500
actually spam   3,960
legitimate        540

real precision  88%      (the slide said 98%)

by category
  rentals       97%
  electronics   91%
  musical instruments  41%   ◀── Farhan
```

Twelve per cent of blocks were wrong, which is about **1,800 honest people a day**, and in one category the model was worse than a coin.

### And what gets through

Precision is half the picture. **The other half is how much abuse the system misses**, and the same technique answers it: randomly sample **allowed** listings and review those.

```
random audit of ALLOWED listings

reviewed      10,000
spam             90      →  0.9% of what users see is spam
```

This number has a name, **prevalence**, and step 8 argues that it is the one to report to leadership.

### Some stay live, on purpose

For estimating how a new model would behave, teams sometimes go one step further and **let a tiny random share of would-be-blocked, low-severity items go live** to see what happens. It is a powerful source of unbiased labels, and it has an obvious ethical boundary: **never for categories where someone could be seriously harmed.** A possibly fake textbook listing, perhaps. A possibly fake flat with a deposit, no.

### User reports are not a substitute

A natural suggestion at this point is *users tell us what is spam, so use reports as labels.* Reports are useful, and the callout on this step is a serious warning about them: **user reports can be weaponised against victims.**

Think about who presses the button:

- **A scammer reports every competing honest listing** for the same kind of flat, to push them down
- **A man whose messages a woman stopped answering** organises twelve friends to report their business page
- **A group that dislikes a community** mass-reports listings by sellers with names from that community

In each case, a system that acts automatically on report counts **becomes the harasser's tool, and does the harassing efficiently.** So:

```python
def report_signal(item: Item) -> float:
    reports = dedupe_by_cluster(item.reports)      # 12 friends on one device = 1
    weight = sum(reporter_accuracy(r.user) for r in reports)
    if sudden_burst(reports) and not item.has_other_signals():
        alert("possible_brigading", target=item.owner)
        return 0.0                                  # no automatic action
    return weight
```

- **Reports raise priority for review. They don't remove anything by themselves**
- Reports from linked accounts count once
- A reporter whose past reports were upheld counts for more
- A sudden burst against one person, with no other signal, is treated as **evidence about the reporters**

### Labels, ranked

Putting the sources side by side:

| Source | Volume | Bias | Use it for |
|---|---|---|---|
| **Random audit** | Small | **Very low** | **Measuring.** Precision and prevalence |
| Review queue verdicts | Medium | Towards hard cases | Training |
| Appeals | Small | Towards people who fight | Finding false positives |
| User reports | Large | **High, and manipulable** | Prioritising review |
| The system's own blocks | Huge | **Circular** | **Nothing, unverified** |

The last row is the rule to remember: **never train on your own unreviewed decisions as if they were truth.**

### Reading the diagram

The boxes are unchanged. **Put Farhan's harmonium in at the left, let the model block it and follow the arrows. Show that nothing in the diagram, as drawn, would ever discover the mistake.** Then add one arrow that would, and label it with a percentage.

### What an interviewer will push on

*"How do you measure the precision of a system that blocks things before anyone sees them?"* With a random audit. Blocked items produce no organic feedback and few appeals, so I'd send a random sample of would-be blocks to blind human review to estimate precision, and sample allowed items to estimate prevalence. I wouldn't train on unreviewed blocks, and I'd treat user reports as a prioritisation signal since they can be weaponised.

> **New words**
> - **Precision:** the share of items flagged as abusive that really are.
> - **Prevalence:** the share of content users see that is abusive.
> - **Brigading:** coordinated mass reporting or targeting of a person by a group.

### Check yourself

**1. A team computes precision as (blocks not overturned on appeal) / (all blocks). What is wrong with it?**
Most wrongly blocked users never appeal, so unappealed false positives are counted as correct. Precision needs a random sample of blocks to be reviewed.

**2. A seller receives 40 reports in ten minutes from new accounts and has no other risk signals. What should the system do?**
Not remove them automatically. Treat it as possible brigading, deduplicate linked reporters, route it to a person and examine the reporting accounts.

## 7
### They are testing you

Deepak notices a strange shape in a chart. It is the distribution of model scores for rental listings, and there is **a tall, narrow spike just below 0.70**, the threshold at which listings get challenged.

```
listings by score, rentals, last week

0.0–0.1  ████████████████████
0.1–0.2  ███████
0.2–0.3  ███
0.3–0.4  ██
0.4–0.5  █
0.5–0.6  █
0.6–0.69 █████████████████   ◀── ???
0.70+    ██
```

Honest landlords don't cluster at 0.68. **Somebody has found the threshold.** They have been posting variations, noting which get an OTP prompt and which don't, and tuning their listings until they score just under it.

That is the summary of the step: **attackers probe thresholds.** A deployed defence is being continuously reverse-engineered by people who can run thousands of experiments against it for free.

### Make probing expensive and uninformative

A few measures blunt this directly:

- **Watch for the probing itself.** Many near-identical listings with small variations, from related accounts, is a strong signal on its own
- **Blur the boundary.** Vary the threshold slightly per account, so that a score that passed yesterday isn't guaranteed to pass today
- **Separate the signal from the response.** Delay actions by a random interval, so feedback can't be tied to a particular edit
- **Use more than one model**, on different features, so that gaming one doesn't game the other
- **Alert on pile-ups.** The spike itself is detectable automatically

```python
def near_threshold_share(scores: np.ndarray, t=0.70, band=0.03) -> float:
    return float(((scores > t - band) & (scores < t)).mean())

# alert if this is 3× the same hour last week
```

### But now you have to change something

The other half of the problem is what Deepak does next. They have a new rule: *listings with a phone number embedded in a photo, from accounts under a week old, get held.* **It looks obviously right.**

Somebody with an obviously right rule once shipped it straight to production at 7 pm on a Friday before Diwali. **It matched the photos of every small shop whose signboard has its phone number painted on it**, which is nearly every small shop in India, and held 31,000 listings in the busiest week of the year.

A spam rule is code that takes action against people, automatically, at scale. **It gets deployed like it could hurt, because it can.** The summary gives the procedure: shadow, ramp and watch for sudden shifts.

### 1. Shadow

**Run the new rule on live traffic, and do nothing with its answer except log it.** Real data, zero consequences:

```python
async def decide(a: Action) -> Verdict:
    verdict = await live.decide(a)

    for candidate in registry.shadow():
        would = await candidate.decide(a)
        log.shadow(rule=candidate.id, item=a.id,
                   live=verdict.action, would=would.action)

    return verdict          # only the live answer has any effect
```

After a day, look at what it would have done:

```
shadow report: rule photo-phone-v1, 24 h

would have held            6,210
  already caught by live     840
  NEW                      5,370

sample of 200 new, reviewed by hand
  scam                        38   19%
  honest, shop signboard     151   76%   ◀── 
  unclear                     11

verdict: do not ship
```

**The Diwali incident, discovered on a Wednesday, at the cost of an hour of reading.** Deepak narrows the rule to numbers overlaid on the image digitally, shadows it again and gets 91% scam.

### 2. Ramp

Then turn it on gradually, with numbers watched at each stage:

```yaml
rule: photo-phone-v2
stages:
  - {traffic: 1%,   for: 6h}
  - {traffic: 10%,  for: 24h}
  - {traffic: 50%,  for: 24h}
  - {traffic: 100%}
halt_if:
  - appeal_rate > 2 x baseline
  - holds_per_hour > 3 x shadow_estimate
  - listing_completion_rate < 0.98 x control
```

The `halt_if` conditions are checked by a machine, **and breaching one turns the rule off without waiting for a person to wake up.**

### 3. Watch for sudden shifts

Once it is live, and for everything already live, a small set of rates is compared with their own recent history:

```
                        now      same hour last week
block rate, rentals     11.4%    3.1%    ✗  3.7×
challenge pass rate     41%      78%     ✗
appeals per hour        212      19      ✗
score < threshold band  6.8%     1.9%    ✗
```

A sudden shift means one of three things, and all three deserve a person's attention: **a new attack, a bug on our side or a change in the world.** Diwali, a cricket final or a new government housing scheme can each move these numbers honestly.

### A kill switch for every rule

The last piece is mundane and vital. **Every rule, model and threshold can be disabled individually, in seconds, without a deploy**, and every decision records which of them fired. So when appeals spike at 9 pm, the path is:

```
21:04  alert: appeals 11× normal
21:06  decisions table: 94% of them cite rule photo-phone-v2
21:07  $ trust rules disable photo-phone-v2
21:08  held listings released automatically
```

Four minutes. The alternative is finding out which of 140 rules did it.

### Retraining is a deploy too

The same discipline applies to the model. **A nightly retrain is a new set of rules that nobody has read.** It gets shadowed against the current model, compared on the random audit set, checked for calibration, since the thresholds from step 3 depend on it, and ramped. And last week's model stays loaded, ready to come back.

### Reading the diagram

No new boxes. **Pick the box "rules + reputation" and imagine adding one line to it at 7 pm on a Friday. Trace how many of Saturday's listings that line touches.** Then describe the same change under the procedure from this step, and say at which point a person first sees a shop signboard.

### What an interviewer will push on

*"How do you roll out a new anti-spam rule safely?"* Shadow it on live traffic first and hand-review a sample of what it would newly catch, to estimate precision before it affects anyone. Then ramp in stages with automatic halt conditions on appeals, hold volume and completion rates. Every rule has an individual kill switch and decisions record which rule fired. I'd also monitor score distributions near thresholds for signs of probing.

> **New words**
> - **Shadow mode:** running a new rule or model on live traffic and logging its decisions without acting on them.
> - **Ramp:** releasing a change to a gradually increasing share of traffic.
> - **Threshold probing:** an attacker's systematic search for the point at which a system starts to act.

### Check yourself

**1. A new rule catches 95% of a hand-made test set of scams. Why still shadow it?**
The test set shows recall on known scams and says nothing about how many honest listings it matches. Shadowing on real traffic reveals its false positives before they happen to people.

**2. The share of listings scoring just under a threshold has tripled in a week. What might that mean?**
Attackers have located the threshold and are tuning their listings to stay below it. Investigate those listings, look for related accounts and consider changing features or thresholds.

## 8
### 9:30 pm, Redis is gone

A node in the Redis cluster that holds the velocity counters fails, and the failover doesn't go cleanly. **For nineteen minutes, the spam system cannot read any counters at all.**

Listings are still being posted, eleven a second. For each one, the code asks *how many listings has this device posted in the last hour?* and gets a timeout.

**What should it do?** This is a decision that gets made one way or another, and if nobody made it in advance, it is made by whichever exception handler happens to be there. This last step is about making it on purpose.

### The two obvious answers

**Fail closed.** If we can't check it, block it.

```
9:30 – 9:49 pm
12,500 listings rejected. every single one.
including Kamla's scooter.
the app is, in effect, down, and telling its users they look like spammers
```

**Fail open.** If we can't check it, allow it.

```
9:30 – 9:49 pm
scammers notice in about 90 seconds that nothing is being checked
one script posts 40,000 fake flats
moderators spend the next week cleaning up
```

Both are bad. **The first turns a cache failure into a product outage. The second turns it into an abuse incident.**

### The answer in between

The summary of the step: **fail open with tight rate limits, rather than blocking everyone.** Let people through, and cap how much anyone can do while the lights are off.

It works because of an asymmetry you have seen before. **Kamla wants to post one scooter. The scammer needs to post a thousand flats.** A limit of three listings an hour is invisible to the first and fatal to the second, and it needs no velocity history at all, only a simple counter that can live in the process's own memory.

```python
emergency = TokenBucket(per_key=3, per_seconds=3600, store=local_memory)

async def decide(a: Action) -> Verdict:
    if v := rules(a):
        return v                                  # known-bad still blocked

    try:
        f = await features.gather(a, timeout=0.060)
    except (TimeoutError, StoreUnavailable):
        metrics.increment("spam.degraded")
        if not emergency.allow(a.device):
            return Verdict.hold(reason="degraded_rate_limit")
        if a.category in HIGH_RISK:
            return Verdict.hold(reason="degraded_high_risk")
        return Verdict.allow(recheck=True)

    return policy.for_score(model.predict_proba(f), a)
```

Read the branch from the top:

- **Known-bad lookups still run**, from a local copy of the reputation list
- **Tight per-device limit** on everything else
- **High-risk categories are held**, not allowed. A flat with a deposit can wait twenty minutes
- **Everything else goes live, marked for recheck**

### Come back for them

That last flag matters. **When the counters return at 9:49, a job re-scores everything that was allowed during the gap**, with full features, and acts on what it finds:

```python
async def recheck(window: tuple[datetime, datetime]):
    async for item in listings.allowed_with_recheck(window):
        verdict = await decide(item.as_action())
        if verdict.action != "allow":
            await enforce(item, verdict)
```

A scam that slipped in at 9:35 is down by 10:05 instead of staying up for a week.

### Different parts fail differently

It is worth deciding per dependency, in a table, before any of it happens:

| What fails | Behaviour | Why |
|---|---|---|
| Velocity store | Allow with tight local limits, hold high-risk, recheck later | Above |
| Model server | Rules plus limits. Hold high-risk | Rules still catch the known 40% |
| Reputation store | Use the local snapshot, up to an hour old | Slightly stale bans are fine |
| Review queue backed up | Hold becomes *limit reach* for low-severity items | Don't make Kamla wait four days |
| Graph job | Nothing, for hours | It is offline anyway. Alert |
| **Signups** during any of the above | **Tighten hard, or pause** | New accounts are what an attacker needs most, and honest users can wait |

And then **rehearse it.** Switch off the velocity store in staging, on purpose, once a quarter. An untested fallback path is a guess.

### What to put on the wall

The second callout, and the last idea in the lesson, is about measurement: **report the prevalence users see, alongside appeal overturns.**

Most teams' default dashboard shows this:

```
spam listings removed this month    412,000   ▲ 38%
```

It looks like success. **It goes up when you get better and it goes up when you are being overrun.** It goes up if you start wrongly removing harmoniums. It tells you nothing.

The two numbers that do:

```
SPAM PREVALENCE                        APPEAL OVERTURN RATE
of listings people viewed,             of enforcement decisions appealed,
what share was abusive?                what share was reversed?

measured by random sampling            measured by the appeals team
of views                               

        0.9%   ▼ from 1.6%                     14%   ▲ from 9%

"are we protecting people?"            "are we hurting people?"
```

**They have to be shown together, because each one can be improved by sacrificing the other.** Block everything and prevalence goes to zero while overturns explode. Block nothing and overturns go to zero while prevalence does. A change is good when one improves and the other holds.

Prevalence is weighted by **views**, deliberately. A scam listing seen by 40,000 people is a much worse failure than one removed after three.

### The whole answer, in one minute

> "Spam is adversarial, so I'd layer it: rules and reputation in milliseconds, then a model with real-time velocity features, with graded actions from reduced reach to suspension based on confidence. Coordinated rings are caught by an offline graph job feeding reputation. Uncertain cases go to reviewers by expected harm, and a random audit gives honest precision. Rules ship through shadow and ramp. If features fail I fail open with tight limits. I report view-weighted prevalence together with appeal overturns."

### Reading the diagram

The finished system. **Unplug the box "velocity features" and trace two listings arriving a second later: Kamla's scooter and the 400th flat from one device.** Say what each experiences. Then plug it back in and say what happens to the listings that got through in between.

### What an interviewer will push on

*"Your feature store goes down. Does your spam system block or allow?"* Neither blindly. I'd keep known-bad checks from a local snapshot, allow ordinary actions under tight per-device rate limits, hold high-risk categories and signups and re-score everything allowed once features return. Failing closed is a product outage and failing open invites a flood. The behaviour per dependency is decided in advance and rehearsed.

> **New words**
> - **Fail open / fail closed:** when a check cannot run, permitting the action, or refusing it.
> - **View-weighted prevalence:** the share of content views that were of abusive content.
> - **Degraded mode:** a deliberately reduced way of operating while a dependency is unavailable.

### Check yourself

**1. Why do tight rate limits make failing open acceptable?**
Legitimate users perform few actions, so a low limit rarely affects them, while most abuse depends on high volume and is capped by it.

**2. "Removals are up 50% this quarter." Is that good news?**
It can't be told from that number. It may mean better detection, more abuse or more false positives. View-weighted prevalence and the appeal overturn rate would tell you.

**3. After a 30-minute outage of the model server, what should happen to listings that were allowed during it?**
They should be re-scored with the full system once it recovers, with enforcement on any that fail, which is why they are marked for recheck when allowed.
