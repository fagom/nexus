## 1
### The best quarter in the company's history

A regional news app in Jaipur sets its ranking team one target: **increase clicks.** The team is good. They train a model that predicts the probability a reader will tap a story, sort the feed by it and ship.

Clicks rise 31% in a month. There is cake. **Three months later, the top stories in the app look like this:**

> *You won't believe what this Udaipur teacher found in a student's bag*
>
> *Doctors are BEGGING you to stop drinking chai this way*
>
> *Photos: actress's airport look leaves fans shocked*

The municipal budget, the water supply schedule and the exam results, the things the app was loved for, are on page four. **Daily readers are down 18%, and the app store reviews say "full of garbage now".**

Nobody wrote a line of code that says *promote garbage.* The model did exactly what it was asked. **That is the first callout of this lesson: clicks alone reward clickbait.**

### Why it happens

A click measures one thing: **how tempting the item looked before the person had seen it.** It contains no information about what happened after.

Follow two stories through Meena, a reader:

```
"Doctors are BEGGING you to stop drinking chai this way"
   taps it               ✓ click
   reads for 6 seconds
   it is an ad for green tea
   closes the app, annoyed

"Water supply in Malviya Nagar off on Thursday, 9 am–4 pm"
   taps it               ✓ click
   reads it to the end
   shares it in their building's WhatsApp group
   fills two buckets on Wednesday night
```

**To a click model, these are the same event.** Both are a 1. To Meena, one is why they will delete the app and the other is why they installed it.

And a model trained on clicks will prefer the first, because curiosity gaps get tapped more often than civic notices. Run that for three months, with creators learning what gets distributed, and you get the feed above.

### What we actually want

Ask the founder what the app is for and they won't say clicks. **They will say something like: people should find it worth opening every morning.** Call that long-term value. It is the right goal, and it has an awkward property:

> **No single label measures it.**

Look at what is available:

| Signal | Says | Misses | Gamed by |
|---|---|---|---|
| Click | It looked interesting | Whether it was any good | Clickbait |
| Time spent | It held attention | Whether that was welcome | Padding, autoplay |
| Like | They approved | Most people never tap it | "Like if you love your mother" |
| Share | **It was worth passing on** | Rare | Outrage |
| Hide / report | It was bad | Silent disappointment | Brigading |
| Returned next week | **The actual goal** | Which story caused it | Hard to game, and hard to learn from |

The last row is closest to what we want and is nearly useless as a training label: **it arrives a week late and can't be attributed to any one story out of the hundred Meena saw.**

### The plan

Since no single signal works, the design is to **predict several and combine them:**

```
for this reader and this story, predict:

   P(click)           0.31
   P(read to end)     0.12
   P(share)           0.04
   P(hide)            0.09

value = 1.0 × click
      + 4.0 × read to end
      + 8.0 × share
      − 25  × hide
      = 0.31 + 0.48 + 0.32 − 2.25  =  −1.14
```

That is the chai story. **High click probability, and a negative value**, because it is likely to be hidden. Do the same for the water notice and it comes out at +2.3 and goes to the top.

The formula is called a **value model**, and it is the spine of this lesson. Steps 3 and 4 build its two halves: the predictions and the weights. Steps 5 and 6 make the predictions trustworthy. Step 7 deals with what a per-story score can never do.

### Where this sits

Ranking is the middle of a funnel. **By the time we start, retrieval has already cut millions of stories down to about 500 candidates** for Meena. The job here is to order them, in about 100 milliseconds:

```
millions ──▶ retrieval ──▶ 500 ──▶ THIS LESSON ──▶ 20 on screen
                                       │
                                       ├─ 2  prune to 100 cheaply
                                       ├─ 3  predict many outcomes
                                       ├─ 4  combine into one value
                                       ├─ 5  calibrate
                                       ├─ 6  remove position bias
                                       └─ 7  diversity and safety
```

### Clarify

```
"How many candidates?"      500 from retrieval
"Latency?"                  p99 100 ms for ranking
"Requests?"                 12,000 a second at peak
"Which actions can we log?" click, dwell, finish, like,
                            share, hide, report
"What does the business
 mean by success?"          weekly active readers
"Any hard rules?"           no unlabelled ads, no unverified
                            election claims
```

The fifth question is the one that marks a senior answer. **Asking what success means, before discussing models, is most of the difference between this lesson and the cake.**

### Reading the diagram

Only two boxes: **500 candidates** and **value + rerank**, with nothing between them yet. **The whole lesson is what goes in the gap.** Before reading on, take the chai story and the water notice, invent your own value formula on paper and check that it puts them in the right order. Then try to write a headline that would game your formula.

### What an interviewer will push on

*"Design the ranking model for a feed. What do you optimise?"* Not a single engagement metric, because clicks alone reward clickbait and the real goal, long-term satisfaction, has no direct per-item label. I'd predict several outcomes, including completion, shares and hides, combine them in a value function with negative weights for harm and set those weights by online experiments against retention.

> **New words**
> - **Ranking:** ordering a set of candidate items for a particular user.
> - **Proxy metric:** a measurable quantity optimised in place of the outcome actually cared about.
> - **Value model:** a formula that combines several predicted outcomes for an item into one score.

### Check yourself

**1. A model trained to maximise watch time starts promoting very long videos with the answer held until the last ten seconds. What happened?**
The proxy was optimised in a way that diverges from the goal. Padding increases time spent without increasing value. Completion, satisfaction signals and negative feedback need to be in the objective.

**2. Why not train directly on "did the user come back next week"?**
It arrives late and can't be attributed to a particular item among the many a user saw, so it is a very weak per-item training signal. It is better used to evaluate the system and tune the weights.

## 2
### 500 candidates, 100 milliseconds

The ranking team has designed a model they are proud of. It reads the reader's history, the story, the publisher, the time of day, 900 features in all, through a large network with several prediction heads. **It takes 0.6 ms per story on their serving GPUs.**

Now count:

```
500 candidates × 0.6 ms             =  300 ms per request
budget for all of ranking           =  100 ms

at 12,000 requests a second:
6 million model evaluations a second
≈ 3,600 GPUs' worth of compute
```

Three times over the latency budget, and a hardware bill that would end the company. **And most of that compute would be spent carefully evaluating stories that had no chance.** Candidate 473 is a kabaddi result from a district Meena has never read about.

### A first cut

The answer is one more stage of the same funnel idea. **Put a much cheaper model in front, let it cut 500 to 100 and give only those to the heavy one.** It is called a **pre-ranker**, or a light ranker.

It is a screening interview. Ten minutes on the phone won't tell you whom to hire, **and it will reliably tell you whom not to fly in.**

```
500 candidates
     │
     ▼
┌──────────────┐   40 features, small network
│  PRE-RANKER  │   0.02 ms per story           10 ms for 500
└──────┬───────┘
       │  best 100
       ▼
┌──────────────┐   900 features, large network
│ HEAVY RANKER │   0.6 ms per story            60 ms for 100
└──────┬───────┘
       ▼
   value + rerank                             ≈ 75 ms total  ✓
```

From 300 ms to 75, and about a quarter of the hardware.

### What makes it cheap

Three things, and they are the levers you can name in an interview:

- **Fewer features.** 40 instead of 900, chosen because they are already in memory: story age, publisher quality, language match, topic affinity, a few counters
- **A smaller model.** Two layers, or a gradient-boosted tree
- **No expensive inputs.** No lookups of long user histories and no cross features that need computing per pair

```python
FAST = ["age_hours", "lang_match", "topic_affinity", "publisher_ctr_7d",
        "item_ctr_1h", "item_hide_rate_1d", "source"]

def prune(candidates: list[Item], user: User, keep=100) -> list[Item]:
    x = fast_features.batch(user, candidates, FAST)   # one lookup
    scores = pre_ranker.predict(x)                    # one call
    top = np.argpartition(-scores, keep)[:keep]
    return [candidates[i] for i in top]
```

Note both calls are **batched.** 500 separate feature lookups would cost more than the model saves.

### The features come from somewhere

The diagram adds a second box alongside the pre-ranker: **features.** At request time, both rankers need numbers about the reader and the stories, and those come from a feature store: an in-memory lookup, kept fresh by stream jobs.

```
reader:123    topics_7d: {civic: .4, cricket: .3}   lang: hi
story:88812   age_h: 1.4   ctr_1h: .062   hide_rate: .008
publisher:17  quality: .91   ctr_7d: .048
```

One habit that saves a lot: **fetch everything for the request in one round trip**, reader once and all stories as a batch.

### Teach the small model to imitate the big one

Now a subtlety that separates a good answer. **What should the pre-ranker be trained to predict?**

The obvious answer is clicks. But its job isn't to predict clicks. **Its job is to not throw away anything the heavy ranker would have put in the top 20.** So train it to imitate the heavy ranker. This is **distillation:**

```python
for batch in logged_requests:
    with torch.no_grad():
        teacher = heavy_ranker.value(batch.all_features)   # the target

    student = pre_ranker(batch.fast_features)
    loss = F.mse_loss(student, teacher)
    loss.backward()
    opt.step()
```

If the heavy model values completion and penalises hides, **the student learns that too, automatically.** A pre-ranker trained on raw clicks would helpfully pass the chai story through and cut the water notice, undoing step 1 before the good model is even called.

### How you know it isn't hurting

The right metric follows from the job. **Take a sample of requests, run the heavy ranker on all 500, offline where time doesn't matter, and ask: of its true top 20, how many survived the pre-ranker?**

```python
def survival(requests, keep: int) -> float:
    kept = total = 0
    for r in requests:
        ideal = set(heavy_top(r.candidates, k=20))
        survivors = set(prune(r.candidates, r.user, keep))
        kept += len(ideal & survivors)
        total += 20
    return kept / total
```

And sweep the cut-off:

```
keep    top-20 that survive    latency    GPUs at peak
  50          88.1%             42 ms         450
 100          97.4%             75 ms         900    ◀── chosen
 200          99.3%            135 ms       1,800
 500         100.0%            310 ms       3,600
```

Illustrative figures, and a very typical curve. **Going from 100 to 200 buys two points of fidelity and doubles the bill.** This table is the whole decision, and drawing it on a whiteboard is a strong move.

### Don't let it starve the new

One trap. **The fast features lean on engagement counters, and a story published six minutes ago has none.** A pure pre-ranker will cut it every time, so breaking news never reaches the model that might have loved it.

A small reservation fixes it:

```python
fresh = [c for c in candidates if c.age_minutes < 30][:10]
rest = prune([c for c in candidates if c not in fresh], user, keep - len(fresh))
return fresh + rest
```

The water notice, posted at 8:52 am, is the reason for those two lines.

### Under load

The stage also gives you a useful dial for bad days. **`keep` is a runtime setting.** During an election count, when traffic triples, dropping it from 100 to 60 cuts heavy-model load by 40% and costs a few points of fidelity. That is a much better failure than timeouts.

### Reading the diagram

Two boxes have appeared: **features** and a **pre-ranker**, both fed before anything heavy happens. **Write a number on the arrow into the pre-ranker and another on the arrow out of it.** Then say what each number is multiplied by, in milliseconds, on either side. That multiplication is the justification for the box.

### What an interviewer will push on

*"Your ranking model is too slow to score all the candidates. What do you do?"* Add a pre-ranking stage: a small model on a few cheap features that cuts hundreds of candidates to a shortlist, ideally distilled from the heavy model so that it preserves that model's top items. I'd choose the cut-off from a curve of top-k survival against latency and cost, protect fresh items with a small reservation and use the cut-off as a load-shedding dial.

> **New words**
> - **Pre-ranker (light ranker):** a cheap model that shortlists candidates for a more expensive ranking model.
> - **Distillation:** training a small model to reproduce the outputs of a larger one.
> - **Feature store:** a service that provides precomputed model inputs at low latency.

### Check yourself

**1. The heavy model costs 0.5 ms per item and has a 40 ms budget. How many items can it score sequentially?**
80. Anything beyond that must be removed by an earlier stage.

**2. Why train the pre-ranker on the heavy model's scores instead of on clicks?**
Its job is to keep the items the heavy model would rank highly. Trained on clicks it would optimise a different objective and could discard exactly the items the full value model prefers.

## 3
### Four questions about one story

Step 1 ended with a formula that needs four numbers for every story: the probability Meena clicks, finishes reading, shares and hides. **So we need four predictions.**

The obvious engineering is four models. A click model, a finish model, a share model, a hide model, each trained on its own label. Think about what that means in practice:

```
4 training pipelines to maintain
4 models to run for each of 100 stories
4 copies of the work of understanding
  "who is Meena, and what is this story about?"

and the share model has to learn all of that
from shares, which happen on 0.8% of impressions
```

The last line is the worst. **Understanding the reader and the story is most of the job, it is the same job for all four predictions and the share model has almost no data to learn it from.**

### Share the understanding

So build **one network with a shared body and four small outputs on top, called heads.** The body learns about Meena and the story from all the data at once. Each head learns only the last part: given that understanding, how likely is *my* action?

```
              reader + story + context features
                             │
                    ┌────────▼────────┐
                    │   SHARED BODY   │   learned from every action
                    └────────┬────────┘
              ┌─────────┬────┴────┬─────────┐
              ▼         ▼         ▼         ▼
           ┌─────┐   ┌──────┐  ┌──────┐  ┌──────┐
           │click│   │finish│  │share │  │ hide │   heads
           └──┬──┘   └──┬───┘  └──┬───┘  └──┬───┘
              ▼         ▼         ▼         ▼
            0.31      0.12      0.04      0.09
```

This is **multi-task learning.** It is one forward pass instead of four, and the rare tasks benefit enormously: the share head stands on a body trained by billions of clicks.

```python
class SharedBottom(nn.Module):
    def __init__(self, d_in, tasks):
        super().__init__()
        self.body = mlp(d_in, [1024, 512])
        self.heads = nn.ModuleDict(
            {t: mlp(512, [128, 1]) for t in tasks})

    def forward(self, x):
        h = self.body(x)
        return {t: torch.sigmoid(head(h)) for t, head in self.heads.items()}

def loss(pred, labels, weights):
    return sum(weights[t] * F.binary_cross_entropy(pred[t], labels[t])
               for t in pred)
```

Each head has its own label and its own loss, **and the losses are added, so every task's mistakes flow back into the shared body.**

### And then it gets worse

The team trains this and finds something irritating. Click prediction improved. Share improved a lot. **Hide prediction got noticeably worse than the standalone model was.**

This has a name, and the callout on this step asks you to be able to explain it: **negative transfer.**

Look at what the body is being told about the chai story:

```
click head says:  "sensational wording is GREAT. learn to notice it
                   and push this representation UP"

hide head says:   "sensational wording is TERRIBLE. learn to notice it
                   and push this representation DOWN"
```

**One set of weights, pulled in opposite directions by two tasks.** And they don't pull equally: clicks outnumber hides by forty to one, so the body mostly becomes what the click task wants, and the hide head is left to work from a representation that has smoothed away the things it needed.

**Negative transfer is when learning tasks together makes one of them worse than learning it alone**, because they need the shared parameters to be different.

### Several experts, and a choice

The fix keeps the sharing and removes the compulsion. **Instead of one body, have several smaller ones, called experts. And give each head its own gate: a tiny network that decides how much to listen to each expert, for this particular example.**

This is **MMoE**, multi-gate mixture of experts, published by Google and widely used.

Think of a newsroom with a few specialists: one with a nose for hype, one who knows civic affairs, one who knows sport. **The person predicting clicks asks mostly the hype specialist. The person predicting hides asks the same specialists and weighs them differently.** Nobody has to agree on a single summary.

```
                     features
                        │
          ┌─────────────┼─────────────┐
          ▼             ▼             ▼
     ┌─────────┐   ┌─────────┐   ┌─────────┐
     │expert 1 │   │expert 2 │   │expert 3 │     shared by all tasks
     └────┬────┘   └────┬────┘   └────┬────┘
          └─────────────┼─────────────┘
                        │
    click gate          │         hide gate
   [0.7, 0.2, 0.1]      │      [0.1, 0.1, 0.8]    one gate PER task
          │             │             │
          ▼             │             ▼
      click head        │         hide head
```

```python
class MMoE(nn.Module):
    def __init__(self, d_in, tasks, n_experts=6, d=256):
        super().__init__()
        self.experts = nn.ModuleList(
            mlp(d_in, [512, d]) for _ in range(n_experts))
        self.gates = nn.ModuleDict(
            {t: nn.Linear(d_in, n_experts) for t in tasks})
        self.heads = nn.ModuleDict(
            {t: mlp(d, [128, 1]) for t in tasks})

    def forward(self, x):
        e = torch.stack([ex(x) for ex in self.experts], dim=1)  # [B, E, d]
        out = {}
        for t, gate in self.gates.items():
            w = torch.softmax(gate(x), dim=-1).unsqueeze(-1)    # [B, E, 1]
            out[t] = torch.sigmoid(self.heads[t]((w * e).sum(1)))
        return out
```

The one line to understand is the weighted sum. **Each task gets its own blend of the same experts.** Two tasks that agree can learn similar gates and share fully. Two that conflict can learn to lean on different experts and leave each other alone.

### The result

On the news app's data, measured by AUC, where higher is better and 0.5 is guessing:

| | Four separate models | Shared body | **MMoE** |
|---|---:|---:|---:|
| Click | 0.781 | 0.789 | **0.791** |
| Finish | 0.742 | 0.758 | **0.763** |
| Share | 0.694 | 0.741 | **0.748** |
| Hide | **0.812** | 0.771 ▼ | **0.819** |
| Cost per story | 4× | 1× | ~1.3× |

Illustrative numbers with the characteristic pattern. **The shared body helped three tasks and damaged the fourth. Gates kept the gains and repaired the damage.**

A later variant, PLE from Tencent, goes one step further and gives each task some private experts of its own as well as the shared ones. It's a good name to know and the idea is the same.

### Labels that depend on other labels

One practical trap. **You can only finish reading a story you clicked.** If the finish head is trained on all impressions, "didn't click" and "clicked and abandoned" are both zero. If it is trained only on clicked stories, it never sees the unclicked ones it will be asked about at serving time.

The standard answer is to predict the conditional and multiply:

```python
p_click  = heads["click"](h)
p_finish_given_click = heads["finish"](h)
p_finish = p_click * p_finish_given_click     # over all impressions
```

The finish loss is computed on `p_finish`, against all impressions. This is the idea behind **ESMM**, and it is a strong detail to volunteer.

### Reading the diagram

The change line says **multi-task model with gates.** There is a box of **shared experts** feeding three heads, **P(like), P(share) and P(hide)**, which all feed **value + rerank.** **Take the chai story and write a plausible number on each of the three arrows into value + rerank.** Then say why you would not want those three numbers to have come from an identical summary of the story.

### What an interviewer will push on

*"You need to predict clicks, shares and hides. One model or several?"* One multi-task model: the tasks share most of the work and rare ones benefit from the data of common ones, and it's one inference call. The risk is negative transfer when tasks conflict, such as clicks and hides on sensational content, so I'd use MMoE, with shared experts and a gate per task, and compare each head against a single-task baseline. Dependent labels like finish-after-click I'd model as conditional probabilities.

> **New words**
> - **Head:** a small output network that makes one prediction from a shared representation.
> - **Negative transfer:** a loss of accuracy on one task caused by training it jointly with other tasks.
> - **MMoE:** an architecture with shared expert networks and a separate gating network per task that weights them.

### Check yourself

**1. After merging five models into one shared-bottom model, four improved and "report" prediction got worse. What is the likely cause and a fix?**
Negative transfer: the report task needs features the dominant tasks push out of the shared representation. Give each task its own gate over several experts, or give it private experts.

**2. Why does a rare task like sharing often improve under multi-task learning?**
Most of what it needs to know about users and items can be learned from the abundant tasks. On its own it would have to learn all of that from very few positive examples.

## 4
### Two stories, four numbers each

The model now does its job. For Meena, at 8:55 am, it says:

```
                        click   finish   share   hide
A  chai warning          0.31    0.04    0.010   0.090
B  water cut Thursday    0.14    0.11    0.062   0.004
```

**Which goes first?** Look at it for a moment and notice that the model cannot tell you. It has answered every question it was asked. A is more likely to be clicked and B is more likely to be shared. **Deciding which of those matters more is not a prediction. It is a choice about what the product is for.**

### The formula

The choice is written down as weights:

```python
WEIGHTS = {
    "click":   1.0,
    "finish":  4.0,
    "share":   8.0,
    "hide":  -25.0,
}

def value(p: dict[str, float]) -> float:
    return sum(WEIGHTS[t] * p[t] for t in WEIGHTS)
```

Run both stories through it:

```
A  chai     1×0.31 + 4×0.04 + 8×0.010 − 25×0.090
          = 0.31   + 0.16   + 0.080   − 2.25      =  −1.70

B  water    1×0.14 + 4×0.11 + 8×0.062 − 25×0.004
          = 0.14   + 0.44   + 0.496   − 0.10      =  +0.98
```

**B, by a distance.** Now change one number. Set the hide weight to −2 instead of −25:

```
A  chai     0.31 + 0.16 + 0.080 − 0.18   =  +0.37
B  water    0.14 + 0.44 + 0.496 − 0.008  =  +1.07      B still wins, barely

and with click weight 8:
A  chai     2.48 + 0.16 + 0.080 − 0.18   =  +2.54
B  water    1.12 + 0.44 + 0.496 − 0.008  =  +2.05      A wins
```

**Same model, same predictions, different newspaper.** That is the summary of this step: weights express policy. Four numbers in a config file decide whether Meena opens the app to civic news or to chai warnings.

### Positive adds, harmful subtracts

Reading the weights as sentences is a good check that they mean what you intend:

- *A share is worth eight clicks*, because passing something on is strong evidence it was valuable
- *Finishing is worth four clicks*, because it happens after the reader has seen what the story really is
- *A hide costs twenty-five clicks*, because one bad experience does more to end a habit than one good tap does to build it

The negative terms matter as much as the positive ones. **A value function with only positive weights has no way to say "don't".** However bad a story is, it can only score zero or more, and anything provocative enough will climb.

### Who chooses them?

This is the question to have an answer for, and the honest one has two parts.

**Start from reasoning.** Look at base rates and at how each action relates to people coming back. A rough starting point is to regress next-month retention on each reader's mix of actions, and see which actions predict staying.

**Then tune by experiment.** Candidate weights are tested online, against the outcome the business actually cares about, which the model can't see directly:

```
experiment: hide weight, 3 weeks, 4% of readers per arm

hide weight   clicks/day   hides/day   weekly active   day-28 retention
   −10          +4.1%        +12%         −0.6%           −1.1%
   −25 (live)     —            —            —               —
   −50          −2.8%         −19%        +0.9%           +1.6%   ◀── 
  −120          −9.5%         −31%        −0.4%           −0.2%
```

Read it from the right. **At −50, clicks fall and more people are still here a month later.** At −120 the feed has become timid and boring, and that costs readers too. The team ships −50.

Notice that the winning arm **lost on clicks.** A team measured on clicks would have rejected it, which is step 1 again.

### Keep them out of the model

A design point that follows. **The weights live in configuration, outside the trained model.** So changing what the product values doesn't require retraining anything:

```yaml
# ranking/value.yaml
version: 41
owner: feed-ranking
weights:
  click:   1.0
  finish:  4.0
  share:   8.0
  hide:  -50.0
changelog:
  - "v41 hide -25 → -50. experiment 2291, +1.6% d28 retention"
```

It can be changed in minutes, rolled back in minutes and reviewed by people who don't read PyTorch. **The `changelog` line is worth insisting on**: in a year, someone will ask why a hide costs fifty clicks.

This is also why it would be a mistake to train one model to predict the combined value directly. **You would have baked today's policy into the weights of a network**, and lost both the ability to change it quickly and the ability to see why a story ranked where it did.

### You can explain a ranking

That second ability is underrated. When an editor asks *why is this story at number one?*, the decomposition answers:

```
story 88812  "Water supply off on Thursday"   rank 1 for reader 123

              p        weight    contribution
click       0.140   ×    1.0   =    +0.14
finish      0.110   ×    4.0   =    +0.44
share       0.062   ×    8.0   =    +0.50   ◀── mostly this
hide        0.004   ×  −50.0   =    −0.20
                               ─────────
                                    +0.88
```

That screen ends a lot of arguments, and it is free.

### Scale effects

One trap when setting weights. **The terms have very different base rates.** If shares happen 0.8% of the time, a weight of 8 contributes at most a few hundredths for most stories, and may be doing almost nothing. So look at **contributions**, weight times typical probability, when reasoning about what dominates, and not at the weights alone.

### Weights that depend on context

A refinement, if the interviewer wants more. **The right trade-off isn't identical for everyone.** A reader in their first week shouldn't be hit with the full penalty system tuned on loyal readers, and a story flagged as public safety, a flood warning, shouldn't have to earn its place through shares at all.

Do the first with a few segment-specific weight sets, each validated by experiment. **Do the second with an explicit rule in step 7**, and not by distorting a weight until it happens to work.

### Reading the diagram

The diagram is the same as before, and now attend to the last box, **value + rerank.** **Three arrows go into it. Write the multiplication that happens on each.** Then answer: if the CEO decides on Monday that the app should feel calmer, which box changes, and does anything need to be retrained?

### What an interviewer will push on

*"You have predicted probabilities for several actions. How do you turn them into a ranking?"* A weighted sum, with positive weights for valuable actions and large negative weights for hides and reports. The weights encode product policy, so they live in versioned config outside the model, start from how actions relate to retention and are tuned with online experiments on long-term metrics. Keeping them separate also makes each ranking explainable.

> **New words**
> - **Value function:** the weighted combination of predicted outcomes used as the final ranking score.
> - **Objective weights:** the coefficients expressing how much each outcome is worth to the product.
> - **Retention:** the share of users who are still active after a given period.

### Check yourself

**1. Story X has P(like)=0.2, P(hide)=0.02 and story Y has P(like)=0.3, P(hide)=0.06. With weights like=2 and hide=−20, which ranks higher?**
X scores 0.4 − 0.4 = 0 and Y scores 0.6 − 1.2 = −0.6, so X ranks higher despite the lower like probability.

**2. Why keep the weights outside the trained model?**
Product policy changes more often than the model does. Separate weights can be changed, experimented with and rolled back without retraining, and they keep rankings explainable.

## 5
### Does 0.10 mean 10%?

The value formula multiplies probabilities by weights and adds them up. **That arithmetic makes an assumption which nobody has checked: that when the model says 0.10, the thing happens 10% of the time.**

It doesn't follow automatically. Take all the impressions last week where the hide head said *about 0.10*, and count how many were actually hidden:

```
model said P(hide) ≈ 0.10        for 400,000 impressions
actually hidden                       12,000
                                  =   3.0%
```

**The model says 10% and reality says 3%.** It is overstating hides by more than three times, and so the −50 penalty is behaving like a −167 penalty. The experiment from step 4 chose a weight that the system isn't actually applying.

That is **miscalibration**, and the callout in the summary is the definition: **0.1 must mean 10%.**

### A weather forecaster

The idea is familiar. **A forecaster is well calibrated if, on all the days they said "30% chance of rain", it rained on about 30% of them.** A forecaster who says 30% and is rained on every other day may still rank days perfectly, the wetter-looking ones always getting higher numbers, **and you would still leave your umbrella at home when you shouldn't.**

That distinction is the key one:

- **Ranking quality**, AUC: are likelier things scored higher?
- **Calibration**: are the numbers themselves right?

A model can have excellent AUC and terrible calibration. **If you only sorted by one head's score, you wouldn't care. The moment you add two heads together, you care very much.**

### Where it comes from

The most common cause is something the team did on purpose. **Hides are rare, 0.6% of impressions, so to train efficiently they kept every hide and only one in ten of the non-hides.**

Look at what that does to the world the model sees:

```
REALITY                         TRAINING DATA

1,000 impressions               keep all hides, 10% of the rest
    6 hidden                        6 hidden
  994 not                          99 not
                                 ────
hide rate  0.6%                   105 examples
                                hide rate  5.7%   ◀── 10× too high
```

The model faithfully learns a world where hides are ten times as common as they are. **This is called downsampling, it is sensible and it shifts every prediction upward.**

### Fixing the known shift

Because we know exactly what we did, we can undo it exactly. If negatives were kept with probability `r`, the correction is one line:

```python
def undo_downsampling(p: float, r: float) -> float:
    return p / (p + (1 - p) / r)

undo_downsampling(0.057, r=0.1)   # 0.006
undo_downsampling(0.50,  r=0.1)   # 0.091
```

The second result is worth a look. **A raw output of "50-50" from this model means about 9%.** Plugging the raw number into the value formula would have been badly wrong.

### Fixing the unknown shift

Other causes don't come with a formula: the loss function, regularisation, a model that is simply overconfident. For those, **learn the correction from data.** Take recent traffic the model wasn't trained on and fit a mapping from *what it said* to *what happened.*

The standard tool is **isotonic regression**, which fits the best non-decreasing curve:

```python
from sklearn.isotonic import IsotonicRegression

cal = IsotonicRegression(out_of_bounds="clip")
cal.fit(scores_yesterday, hidden_yesterday)   # raw score → observed rate

p_hide = cal.predict(raw_scores_today)
```

*Non-decreasing* is the nice property: **it changes what the numbers are and never reorders them**, so ranking quality for that head is untouched. Platt scaling, fitting a two-parameter sigmoid, is the simpler alternative when there is little data.

### How you see it

The diagnostic is a picture, and it takes ten lines. **Bucket the predictions, and for each bucket compare the average prediction with the observed rate:**

```python
def calibration_table(p, y, bins=5):
    edges = np.quantile(p, np.linspace(0, 1, bins + 1))
    idx = np.clip(np.searchsorted(edges, p) - 1, 0, bins - 1)
    for b in range(bins):
        m = idx == b
        print(f"said {p[m].mean():6.3f}   happened {y[m].mean():6.3f}")
```

```
BEFORE                        AFTER
said   happened               said   happened
0.031   0.004                 0.004   0.004
0.058   0.009                 0.009   0.009
0.100   0.030  ✗              0.029   0.030  ✓
0.210   0.074                 0.076   0.074
0.440   0.190                 0.186   0.190
```

On the right, the two columns agree. That is what calibrated looks like.

### By segment

Now the second half of the summary: **correct and monitor by segment.** An overall table can look perfect while being wrong for everybody:

```
P(hide), predicted vs actual

all readers         0.6%  vs  0.6%   ✓
  Hindi             0.4%  vs  0.7%   ✗ under
  English           1.0%  vs  0.4%   ✗ over
  new readers       0.6%  vs  1.8%   ✗✗ badly under
```

**Errors in opposite directions cancelled.** And the last line has consequences: for new readers the penalty is being applied at a third of its intended strength, so the people most likely to leave are being shown the most garbage.

So calibration is computed for the slices that matter, language, platform, new versus established readers, and where a slice is large enough and consistently off, it gets its own calibrator.

### It drifts

And it doesn't stay fixed. **During an election week, hide rates on political stories double.** A calibrator fitted in October is wrong in November. So:

- **Refit daily**, on the last few days of traffic. It takes seconds
- **Monitor the ratio** of predicted to observed, per head and per major slice
- **Alert on it**

```python
for head in heads:
    ratio = predicted[head].mean() / observed[head].mean()
    metrics.gauge("calibration.ratio", ratio, head=head)   # 1.0 is perfect

# alert: ratio < 0.85 or ratio > 1.15 for 2h
```

This alert also catches things that have nothing to do with modelling. **If the app release on Friday broke the hide button's logging, observed hides fall to zero and the ratio explodes**, which is often the first anyone hears of it.

### You need the log

Every check in this step compared two things: what the model said and what then happened. **That requires having recorded what the model said, at the time.** Hence the new box in the diagram, the impression log:

```json
{
  "request": "r-9f21", "reader": 123, "story": 88812, "ts": "08:55:04",
  "position": 1, "model": "mmoe-v17", "weights": "v41",
  "raw":  {"click": 0.41, "finish": 0.29, "share": 0.21, "hide": 0.04},
  "p":    {"click": 0.14, "finish": 0.11, "share": 0.062, "hide": 0.004},
  "value": 0.88
}
```

Actions are joined to it as they arrive. **It is the training data for tomorrow's model, the fitting data for today's calibrator and the evidence in any incident.** Note that `position` is in there. Step 6 will need it.

### Reading the diagram

A new box, **impression log**, hangs off value + rerank. **Trace one week's loop: a prediction goes into the log, and something comes back out of the log to change future predictions. Name two different things that come back.** Then say which of the two could be refreshed every day in seconds.

### What an interviewer will push on

*"Why does calibration matter if you're only ranking?"* Because the final score combines several heads with weights, so the absolute values matter: a hide probability that's three times too high triples the penalty. Calibration drifts and is broken outright by negative downsampling. I'd correct for the sampling analytically, fit isotonic regression on recent traffic and monitor predicted-to-observed ratios by head and segment.

> **New words**
> - **Calibration:** agreement between predicted probabilities and observed frequencies.
> - **Downsampling:** training on only a fraction of the majority class to save compute, which shifts predicted probabilities.
> - **Isotonic regression:** fitting a non-decreasing function, commonly used to map raw scores to calibrated probabilities.

### Check yourself

**1. A head predicts an average click probability of 0.12 and the observed click rate is 0.06. Its AUC is excellent. Is there a problem?**
Yes. It orders items well but overstates probabilities by two times, so its term in the value function has twice the intended influence.

**2. Overall calibration is perfect but users on Android see far too much content they hide. What would you check?**
Calibration by segment. Under-prediction of hides for Android users can be cancelled out in the aggregate by over-prediction elsewhere.

## 6
### Why is story one so good?

An analyst at the news app pulls a chart that seems to show the ranking model is brilliant:

```
click rate by position in the feed

position 1   ████████████████████  18.0%
position 2   ████████████          11.2%
position 3   █████████              8.1%
position 5   █████                  4.6%
position 10  ██                     2.0%
position 20  █                      0.9%
```

*Look how well we rank. The stories we put first get clicked twenty times as often.*

Then somebody runs an uncomfortable experiment. For a sliver of traffic, **they take the story the model put at position 10 and show it at position 1.** Same story. **Its click rate goes from 2% to 13%.**

Most of that beautiful curve was never about the stories. **People click the top item because it is the top item**: it is on screen when the app opens, their thumb is already there and they assume it was put first for a reason. This is **position bias**, and the summary of the step is its one-line description: top items get clicked anyway.

### Why this poisons training

It would be a curiosity, except for where training data comes from. **The model learns from clicks on a feed that the model arranged.** Follow one mediocre story:

```
Monday     the model, by chance, ranks a dull story at 1
           it gets a 12% click rate, because it is at 1

Monday     training data now says: "this story, 12% click rate.
night      excellent story"

Tuesday    the model ranks it at 1 again, with more confidence
           it gets clicked again, because it is at 1

...        and meanwhile a better story sits at 14, gets a 1% click
           rate and is learned to be poor
```

**The model's past decisions become evidence for its past decisions.** Without a correction, it gradually learns *items that used to be ranked highly are good*, which is circular, and it gets worse with every retraining.

### Separate the two causes

A click needs two things to happen. **The reader has to look at the story, and then the story has to be worth clicking.**

```
P(click)  =  P(looked at it)   ×   P(click | looked at it)
                    │                       │
             depends on POSITION     depends on the STORY
             a fact about the screen  ◀── this is what we want
```

For the dull story at position 1: 90% looked, and 13% of those clicked. For the good story at 14: 6% looked, **and 40% of those clicked.** The second story is three times better, and the raw click rates said the opposite.

So the goal is a model of the right-hand factor only.

### The trick: show it position, then take it away

The standard fix is delightfully simple. **During training, give the model the position as an input, through its own small side network.** It will learn to explain the position effect with that input, *position 1, so of course it was clicked*, and the main network is left to explain what remains, which is the story.

**At serving time, remove it.** Every candidate is scored as if it had the same position, because nothing has a position yet.

```
TRAINING                              SERVING

 reader+story    position = 1          reader+story    position = ∅
      │              │                      │              │
┌─────▼─────┐  ┌─────▼─────┐          ┌─────▼─────┐        ✗
│ main tower│  │ bias tower│          │ main tower│
└─────┬─────┘  └─────┬─────┘          └─────┬─────┘
      └────── + ─────┘                      │
             │                              ▼
             ▼                     how good is this story,
         P(click)                  wherever we put it
```

```python
class Ranker(nn.Module):
    def __init__(self, d_in, max_pos=50):
        super().__init__()
        self.main = mlp(d_in, [512, 256, 1])
        self.bias = nn.Embedding(max_pos, 1)     # one number per position
        self.drop = nn.Dropout(0.1)

    def forward(self, x, position=None):
        logit = self.main(x)
        if self.training and position is not None:
            logit = logit + self.drop(self.bias(position))
        return torch.sigmoid(logit)
```

This is the idea behind the **shallow tower** that YouTube described for its recommender. It is a dozen lines. Two details make it work: **the bias tower sees only position**, and nothing about the story, or it would start explaining story quality too. And the two are **added in logit space**, so the position effect acts as a shift.

### Which is why position must be logged

The second half of the summary: **feed position in training only, and log it.**

You can't train this without knowing where each story was when it was shown, **and that information exists only at the moment of serving.** It can't be reconstructed later. Hence the `position` field in the impression log from step 5, and it pays to log a little more:

```json
{"story": 88812, "position": 1, "seen": true, "visible_ms": 2400,
 "device": "android", "surface": "home"}
```

`seen` matters too. **A story at position 18 that was never scrolled into view is not a story the reader rejected**, and counting it as a negative example teaches the model that low-ranked stories are bad, which is the same circle again. Train on impressions that were actually on screen.

`device` and `surface` are there because the curve differs: position 3 is above the fold on a tablet and below it on a small phone.

### The serious trap

One mistake deserves stating, because it is easy to make and hard to notice. **If position is passed as an ordinary feature to the main model, and then set to some constant at serving time, the main model will have learned to lean on it for everything.** At serving time its most important input is suddenly a lie, and ranking quality collapses, while offline metrics, computed with the real positions, look wonderful.

```
offline AUC, position as a normal feature     0.91   "amazing"
online, position set to 0 for everything      clicks −14%
```

**Position is a feature for the bias tower only.** And any offline evaluation must score items the way serving will: without it.

### Measuring the curve directly

The other family of fixes is worth one paragraph. **Estimate `P(looked | position)` explicitly and weight each click by its inverse**, so a click at position 14 counts for much more than a click at 1. This is **inverse propensity weighting.** To estimate the propensities without bias, you randomise the order slightly for a small share of traffic:

```python
if random.random() < 0.005:                 # 0.5% of requests
    i, j = random.sample(range(10), 2)
    feed[i], feed[j] = feed[j], feed[i]     # swap two stories
    log.mark_randomised()
```

A tiny cost, and the resulting data is valuable far beyond this: **it is the only traffic where you know the position wasn't chosen by the model**, which also makes it the honest set to evaluate on.

### Other things that get clicked anyway

Position is the largest and not the only one. **Stories with a photo, stories with a red LIVE badge and stories in a larger card all get extra clicks because of how they are presented.** The same treatment applies: log the presentation, let a bias term absorb it in training and hold it constant when scoring.

### Reading the diagram

No new boxes. **Follow the arrow into the impression log and then imagine the loop back into training. Write on it the one field that must be present for this step to be possible.** Then take the dull story that got lucky on Monday, and describe what happens to it on Tuesday without the bias tower and with it.

### What an interviewer will push on

*"You train your ranker on click logs from your own ranker. What goes wrong?"* Position bias: items shown higher are clicked more regardless of quality, so the model learns to confirm its own past rankings. I'd log position and visibility, train with a separate shallow tower that takes position and drop it at serving time, or weight by inverse propensity estimated from a small amount of randomised traffic. And I'd evaluate without the position input.

> **New words**
> - **Position bias:** the tendency of items in prominent positions to receive more engagement independently of their quality.
> - **Shallow (bias) tower:** a small side network that models effects such as position during training and is removed at serving time.
> - **Propensity:** the probability that an item was observed, used to reweight feedback.

### Check yourself

**1. Story A has a 10% click rate at position 1 and story B has 6% at position 8. Which is probably the better story?**
Probably B. Position 1 receives far more attention than position 8, so a 6% rate from there suggests a much higher click rate among readers who saw it.

**2. Why is position removed at serving time?**
Position is the output of ranking, so it doesn't exist yet when candidates are scored. The aim is to score how good each item is independently of where it will appear.

## 7
### Twenty excellent stories

Everything now works. The predictions are good, calibrated and free of position bias, and the weights are tuned. **On the evening India wins a Test series in Australia, Meena opens the app.** The top eight stories, each one scored correctly:

```
1. India seal historic series win in Sydney
2. Captain: "We never stopped believing"
3. Five moments that won India the series
4. How the fast bowlers turned it around
5. In pictures: India's celebrations
6. Former players react to the win
7. PM congratulates the team
8. What the win means for the rankings
```

**Every one deserves a high score. The feed is terrible.** Meena wanted to know about the win, and they also live in a city where the main road to their office is closing tomorrow. That story is at 23.

### A score can't see its neighbours

This isn't a flaw in the model, and no better model would fix it. **Every story was scored alone.** "How good is story 4?" has a different answer depending on whether stories 1 to 3 are about the same match, and nothing upstream ever asked that question.

**Some properties belong to the list and not to any item in it.** Variety is one. So there is a last stage, after the score, which looks at the whole list. That is the summary of this step: diversity and safety after the score.

### Diversity

Build the feed one slot at a time. **For each slot, take the best remaining story, with a penalty for resembling what has already been picked:**

```python
def diversify(items: list[Scored], n=20, penalty=0.35) -> list[Scored]:
    chosen, pool = [], list(items)
    while pool and len(chosen) < n:
        def adjusted(it):
            same = sum(it.topic == c.topic for c in chosen[-5:])
            return it.value - penalty * same
        best = max(pool, key=adjusted)
        chosen.append(best)
        pool.remove(best)
    return chosen
```

The first cricket story pays nothing. The second is marked down a little, the fourth a lot, **until something else becomes the best choice.** Meena's feed becomes:

```
1. India seal historic series win in Sydney      cricket
2. MI Road closed from tomorrow for metro work   civic
3. Five moments that won India the series        cricket
4. Class 10 datesheet released                   education
5. Captain: "We never stopped believing"         cricket
6. Cold wave warning for Jaipur                  weather
```

Same stories, same scores, a much better front page.

### Safety and policy

The second job of this stage is rules that must hold **regardless of score**:

| Rule | Why it can't be left to the value function |
|---|---|
| Unverified election claims are not shown | A high enough share probability would outweigh any penalty |
| Removed or blocked publishers are excluded | It is a fact, and there is nothing to trade off |
| A flood warning for your district is pinned first | **It must appear even if nobody would ever share it** |
| At most one sponsored story in any six | A contractual and trust constraint |
| No photos of minors in crime reports | A legal requirement |

The third row is a good one to think about. **You could try to make the flood warning rank first by tuning weights, and you would distort everything else to do it.** A rule says it directly.

```python
def finalise(scored: list[Scored], reader: Reader) -> list[Scored]:
    allowed = [s for s in scored if policy.allows(s, reader)]     # hard exclude
    pinned = [s for s in allowed if policy.must_pin(s, reader)]
    rest = [s for s in allowed if s not in pinned]
    feed = pinned + diversify(rest)
    return policy.space_out_sponsored(feed, max_per=6)[:20]
```

The principle for deciding where something goes: **if it is a trade-off, it is a weight. If it is a promise, it is a rule.** And rules are explicit code, in one place, that a lawyer or an editor can be walked through.

### Experiments watch guardrails

The last clause of the summary. **Every change to this system, a new model, a new weight, a new penalty, ships as an experiment with two kinds of metric:** the one it is trying to improve, and the ones it is not allowed to damage.

```
experiment 2417: diversity penalty 0.20 → 0.35, 3 weeks

TARGET
  day-28 retention             +1.3%   ✓

GUARDRAILS                              limit
  hides per reader             −6%     ≤ +2%     ✓
  reports per 10k              flat    ≤ +5%     ✓
  time to see local alerts     −18%    ≤ 0%      ✓
  Hindi readers' retention     +1.0%   ≥ −0.5%   ✓
  p99 ranking latency          +3 ms   ≤ +10 ms  ✓

decision: ship
```

Guardrails are agreed **before** the experiment starts. Otherwise, a result that improves the target and doubles reports will find someone willing to argue that reports don't matter much.

### Making it fast

The second callout on this step is a performance point, and it is often the single biggest one: **reuse the user-side computation across candidates.**

Look at what the heavy model does for Meena's 100 stories. **Each of the 100 inputs contains the same reader features**: Meena's history, their topic affinities, their language. Naively, the network processes Meena a hundred times.

```
NAIVE                              SHARED

[Meena + story 1]   ──▶ network    Meena ──▶ user layers  ONCE
[Meena + story 2]   ──▶ network                  │
[Meena + story 3]   ──▶ network         ┌────────┼────────┐
   ...                                  ▼        ▼        ▼
[Meena + story 100] ──▶ network      story 1  story 2 … story 100
                                     small per-story layers
100 × user work                        1 × user work
```

```python
def score(reader_x, story_x):               # reader_x: [1, R]; story_x: [N, S]
    u = user_net(reader_x)                  # computed once
    u = u.expand(len(story_x), -1)          # broadcast, no copy
    return mmoe(torch.cat([u, item_net(story_x)], dim=-1))
```

If user-side processing is 60% of the cost, doing it once instead of 100 times removes **nearly 60% of the model's compute**, with identical outputs. It has to be designed for, since user features that are mixed with story features in the first layer can't be hoisted out.

### The latency budget, assembled

```
feature fetch, batched                12 ms
pre-ranker, 500 → 100                 10 ms
heavy MMoE, 100, user side shared     38 ms
calibrate + value                      2 ms
policy + diversity                     4 ms
                                    ──────
p99                                  ~66 ms   budget: 100 ms  ✓
```

And the fallback, if the heavy model is unavailable: **serve the pre-ranker's order, with the policy stage still applied.** A slightly worse feed, and the flood warning still appears.

### The whole answer, in one minute

> "Clicks alone reward clickbait, so I predict several outcomes and combine them into a value score with negative weights for hides. A distilled pre-ranker cuts 500 candidates to 100, and an MMoE model predicts the outcomes with a gate per task to limit negative transfer. I calibrate each head by segment, since the heads are added, and remove position bias with a shallow tower used only in training. Diversity and hard policy rules apply after scoring, and weights are tuned by experiments with guardrails on retention and reports."

### Reading the diagram

The finished pipeline. **Start at "500 candidates" and follow the flood warning, a story with almost no predicted shares, to Meena's screen. Name every box that might have dropped it, and what stops each from doing so.** Then follow the chai story and name the box that sinks it.

### What an interviewer will push on

*"Your ranker's top ten results are all about the same event. How do you fix that?"* In a re-ranking stage after scoring, since diversity is a property of the list and items are scored independently. A greedy selection with a penalty for similarity to items already chosen, or per-topic caps. Hard requirements like safety rules and pinned alerts live in the same stage as explicit rules, and I'd ship changes through experiments with guardrails.

> **New words**
> - **Re-ranking:** a final stage that reorders scored items using properties of the whole list, such as variety.
> - **Policy rule:** an explicit constraint applied regardless of model scores.
> - **Guardrail metric:** a metric that an experiment must not worsen beyond an agreed limit.

### Check yourself

**1. A legal requirement says a certain class of content must never appear for under-18 users. Weight or rule?**
A rule. A negative weight can always be outweighed by other terms. A requirement that must hold needs an explicit filter.

**2. A ranker scores 200 items per request and the user-feature layers are half of its compute. What is the saving from computing them once per request?**
Close to half of the total. The user-side work drops from 200 times to once, and the outputs don't change.

**3. An experiment raises retention by 1% and doubles the report rate. The guardrail on reports was +5%. What do you do?**
Don't ship it as is. The guardrail was agreed in advance and was breached badly. Find what is driving the reports and iterate.
