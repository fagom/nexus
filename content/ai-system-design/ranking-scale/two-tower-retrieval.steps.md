## 1
### You open the app and it already knows

Divya in Pune finishes dinner and opens a short-video app. **In about 300 milliseconds there is a feed**: a Marathi cooking video, a clip of a Test match, someone repairing a Royal Enfield. It is good. They scroll for half an hour.

The app has **200 million videos.** Somewhere between their thumb touching the icon and the first frame appearing, twenty were chosen for Divya in particular. This lesson is about the first and least intuitive part of how.

### Do the arithmetic first

The company has an excellent ranking model. Give it Divya, one video and a few hundred features about both, and it predicts how likely they are to watch it to the end. It takes about **50 microseconds per video on a GPU**, batched.

So score every video and show the best twenty:

```
200,000,000 videos × 50 µs  =  10,000 seconds
                            =  2 hours 47 minutes

time available              =  0.3 seconds

and there are 40,000 people opening the app this second
```

Off by a factor of about 30,000, **for one user.** No amount of hardware closes that. The accurate model cannot look at most of the catalogue. It can look at perhaps 500 videos.

### So who picks the 500?

Think about how a company hires for one role from 20,000 applications. **Nobody interviews 20,000 people.** A fast, crude screen reduces them to 200. A recruiter reduces those to 30. The expensive panel interview happens to five.

Each stage is more accurate and more expensive than the one before, **and sees far fewer candidates.** Recommendation systems are built exactly this way, and the shape is called a funnel:

```
    200,000,000   videos
         │
         │   RETRIEVAL         very cheap, rough        ~15 ms   ◀── this lesson
         ▼
            500   candidates
         │
         │   RANKING           expensive, accurate      ~60 ms
         ▼
             60   scored and ordered
         │
         │   RE-RANKING        rules: variety, safety    ~5 ms
         ▼
             20   Divya's feed
```

### The two stages have opposite jobs

This distinction is the most useful thing in the step. **Ranking is about precision: put the best thing first. Retrieval is about recall: don't lose the best thing.**

See what that implies. If retrieval returns 500 videos and 400 of them are mediocre, **nothing bad has happened.** The ranker will sink them. But if the one video Divya would have loved isn't among the 500, **no ranker on earth can show it to them.** It was never a candidate.

```
retrieval lets in a bad video     →  ranker fixes it.      cheap mistake
retrieval leaves out a good one   →  nobody can fix it.    permanent
```

So retrieval is judged on recall, and it is allowed to be sloppy about order.

### Why not rules?

The first version of most products does retrieval with queries someone wrote by hand:

```sql
SELECT id FROM videos
WHERE  language = 'mr' AND category IN ('food', 'cricket')
ORDER  BY views_last_24h DESC
LIMIT  500;
```

It is fast, and it works for a while. Its limits show up quickly. **Everyone in Pune who likes food gets the same 500 videos.** The motorbike repair video can never appear, because nobody wrote a rule connecting Divya to motorbikes, even though people with their exact viewing history love those videos. And each new idea is another query for someone to maintain.

What we want is something that **learns** which videos suit which person, and can search 200 million of them in milliseconds. That is the two-tower model, and step 2 builds it.

### Clarify

In an interview, establish these before drawing anything:

```
"How many items?"           200M, 500k new a day
"How many users?"           80M daily active
"Requests?"                 40,000 a second at peak
"Latency for retrieval?"    p99 under 30 ms
"How fast must a new
 video be eligible?"        within 15 minutes
"Logged-out users?"         yes, about 10%
```

Each line forces something later. The first forces an index. The fifth forces a plan for new items. The last forces a source of candidates that needs no history at all.

### The interface

Whatever is inside, retrieval has a very small contract, and it is worth writing down:

```python
def retrieve(user_id: str, context: Context, k: int = 500) -> list[Candidate]:
    """Return k item ids likely to interest this user right now.
    Order is approximate. Recall matters; precision does not."""

@dataclass
class Candidate:
    item_id: int
    score: float
    source: str        # which generator found it
```

The `source` field looks unimportant. **In step 7 it will be the only way to answer "is this part of the system doing anything?"**

### Reading the diagram

Three boxes: a **request**, something called an **ANN index**, and a **ranker.** ANN stands for approximate nearest neighbour, and step 2 explains how recommending a video turns into finding a nearby point. **For now, write a number on each side of the index box: how many videos are behind it, and how many travel along the arrow to the ranker.** The ratio between those two numbers is the reason for the lesson.

### What an interviewer will push on

*"Why not run your best ranking model over all the items?"* Cost. At 50 microseconds per item, 200 million items is hours per request against a budget of a few hundred milliseconds. So the system is a funnel: a cheap retrieval stage optimised for recall narrows to a few hundred candidates, and the expensive ranker optimised for precision orders those. An item that retrieval misses can't be recovered downstream.

> **New words**
> - **Retrieval (candidate generation):** the first stage of a recommender, which selects a few hundred plausible items from the full catalogue.
> - **Ranker:** the model that scores and orders the retrieved candidates.
> - **Recall:** the share of the items that should have been found which actually were.

### Check yourself

**1. A ranking model takes 20 µs per item and the ranking stage has 40 ms. How many candidates can it score, ignoring batching effects?**
2,000.

**2. After an improvement to the ranker, a category of videos users love still never appears in feeds. Where would you look?**
At retrieval. If those videos aren't among the candidates, the ranker never sees them and improving it changes nothing.

## 2
### Matchmaking

Imagine a matrimonial bureau with two hundred million profiles and a client at the desk. One way to work: **take the client and each profile in turn, read both together and judge the pair.** Very accurate. It takes a lifetime per client.

Another way. **Beforehand, place every profile on a huge wall map**, so that similar people are pinned near each other: the marathon-running doctors here, the Carnatic-singing accountants there. When a client arrives, have one conversation, **work out where on the wall that client's ideal match would be pinned** and read the fifty profiles around that spot.

The expensive work on two hundred million profiles happened once, in advance. At the desk, you did one conversation and one look at the wall. **That is the two-tower model.**

### Two networks

There are two small neural networks, and they never see each other's input.

The **user tower** takes what is known about Divya, their recent watches, language, city, the hour, and outputs a list of, say, 128 numbers. **A point on the map.**

The **item tower** takes what is known about a video, its title, creator, audio, category, and outputs 128 numbers. **A point on the same map.**

How well a video suits a person is the dot product of the two points: multiply them position by position and add up.

```
   Divya, 9 pm, Pune                    "Misal pav at home"
   watches: food, cricket               creator: @aaichi_recipe
          │                                      │
    ┌─────▼──────┐                        ┌──────▼─────┐
    │ USER TOWER │                        │ ITEM TOWER │
    └─────┬──────┘                        └──────┬─────┘
          │                                      │
   [0.8, 0.1, -0.3, ...]                  [0.7, 0.2, -0.4, ...]
          └───────────────┐      ┌───────────────┘
                          ▼      ▼
                         dot product
                             0.91    → a very good match
```

### With three numbers, by hand

It helps to do one. Pretend the map has three dimensions, roughly *food*, *cricket* and *machines*:

```
Divya               [ 0.9,  0.6,  0.2 ]

misal pav video     [ 0.9,  0.0,  0.1 ]   0.81 + 0.00 + 0.02 = 0.83
Test match clip     [ 0.0,  1.0,  0.0 ]   0.00 + 0.60 + 0.00 = 0.60
bike repair video   [ 0.1,  0.0,  0.9 ]   0.09 + 0.00 + 0.18 = 0.27
tax advice video    [ 0.0,  0.0,  0.0 ]                      = 0.00
```

Higher is better. In reality nobody names the dimensions: **the model invents them during training**, and there are a hundred or more.

### In code

The whole model is short:

```python
import torch.nn as nn
import torch.nn.functional as F

class Tower(nn.Module):
    def __init__(self, in_dim: int, out_dim: int = 128):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, 512), nn.ReLU(),
            nn.Linear(512, 256), nn.ReLU(),
            nn.Linear(256, out_dim),
        )

    def forward(self, x):
        return F.normalize(self.net(x), dim=-1)   # unit length

class TwoTower(nn.Module):
    def __init__(self, user_dim, item_dim):
        super().__init__()
        self.user = Tower(user_dim)
        self.item = Tower(item_dim)
```

It is trained on history. **For every "Divya watched this video to the end", pull their two points closer together, and push Divya's point away from videos they didn't watch.** Repeat a few billion times and the map organises itself.

### Why the separation is everything

Now the key property, and the summary of this step. **The item tower's output doesn't depend on the user.** The misal pav video lands on the same point whether Divya or anybody else is looking.

So all 200 million item points can be computed **in advance**, and loaded into an index built to answer *which points are closest to this one?* At request time, the work is:

```
OFFLINE, once a day
  200M videos ──▶ item tower ──▶ 200M vectors ──▶ build ANN index

ONLINE, per request
  Divya's features ──▶ user tower                     ~3 ms
                         │
                         ▼  one vector
                    ANN index search, top 400        ~10 ms
                         │
                         ▼
                    400 video ids                    ≈ 13 ms total
```

```python
def retrieve(user_id: str, ctx: Context, k=400) -> list[Candidate]:
    x = features.for_user(user_id, ctx)
    q = user_tower(x)                          # the only model call
    ids, scores = index.search(q, k)           # FAISS, ScaNN, ...
    return [Candidate(i, s, "two_tower") for i, s in zip(ids, scores)]
```

**One small forward pass and one index lookup, whether the catalogue has two million videos or two hundred million.**

### What the index does

Comparing Divya's vector with all 200 million would still be too slow. An **ANN index** avoids it: it either clusters the points and searches only the nearest clusters, or links each point to its neighbours and walks the graph towards the query. **It looks at a tiny fraction and finds nearly all of the true closest points.** The *Vector Database at Scale* lesson builds one.

The memory is manageable: 200M × 128 numbers × 1 byte after quantisation is about **25 GB.** It fits on one large machine, replicated for traffic.

### What you give up

This design has a real cost, and a good answer names it. **The two towers never look at each other's input, so the model can't learn anything that depends on the combination.**

*Divya watches cricket videos, but only when India is playing.* *They have already seen this creator's last four videos today.* **A model that reads user and video together can use facts like that. A dot product of two independently computed points cannot.**

| | **Two-tower** | **Ranker (reads both together)** |
|---|---|---|
| User–item interactions | None, until the final dot product | **Rich** |
| Precompute items? | **Yes** | No |
| Cost for 200M items | ~10 ms | Hours |
| Right for | **Retrieval** | **Ranking 500** |

That is why both stages exist. The crude model finds the neighbourhood and the clever one chooses within it.

### Why not let them interact a little?

A natural follow-up in an interview: *could you add one cross layer at the top?* **The moment the score needs a network that takes both vectors as input, the index stops working**, since nearest-neighbour search only knows how to find points with a high dot product or a small distance. You would be back to evaluating a function per item. The restriction is the price of the index.

### Reading the diagram

The change line says **two-tower model and ANN index**, and three boxes have appeared: a **user tower**, an **item tower** and an **item catalogue.** **Look at the arrow from the item tower to the index: it is labelled "offline". Look at the arrow from the request to the user tower: it isn't.** Say what would happen to the latency if you had to swap those two labels.

### What an interviewer will push on

*"Explain a two-tower model and why it's used for retrieval."* One network embeds the user and context, another embeds the item, into the same space, trained so that the dot product is high for items the user engages with. Because the item side doesn't depend on the user, item vectors are precomputed and indexed, so serving is one user-tower call plus an ANN lookup. The cost is no user–item feature interactions, which the downstream ranker supplies.

> **New words**
> - **Tower:** a neural network that maps one side of a pair, such as the user or the item, to a vector.
> - **Embedding:** the output vector, a point in a space where closeness means a good match.
> - **Dot product:** the sum of the element-wise products of two vectors, used here as the match score.

### Check yourself

**1. User vector [0.5, 1.0], items A [1.0, 0.2] and B [0.2, 0.9]. Which is retrieved first?**
B. A scores 0.5 + 0.2 = 0.7 and B scores 0.1 + 0.9 = 1.0.

**2. Why can item vectors be computed offline while user vectors are computed per request?**
An item's vector depends only on the item, which changes rarely and is known in advance. The user's vector depends on recent behaviour and context, such as the last few watches and the time of day.

## 3
### What counts as a "no"?

The model is trained by contrast: **pull Divya towards what they watched, push them away from what they didn't.** The first half is easy to source. The logs are full of completed watches.

The second half is a problem. **Divya has never said "I don't want this" about 199,999,000 videos.** They have never seen them. So where do the examples of *no*, the negatives, come from? The answer to that question decides whether the model works, and the obvious answer has a trap in it.

### The cheap trick

Training happens in batches of, say, 4,096 pairs of *(person, video they watched).* Look at one batch:

```
person      watched
────────    ─────────────────────
Divya       misal pav at home
Arvind      Royal Enfield clutch fix
Fatima      Kohli's cover drive
Joseph      appam without yeast
...         ...
```

**For Divya, every other video in the batch is a ready-made negative.** They watched the misal pav. They didn't, as far as we know, watch the clutch fix, the cover drive or the appam. Those 4,095 videos are already loaded and already passed through the item tower, **so using them as negatives costs almost nothing.**

This is called **in-batch negatives**, and it is how these models are normally trained. The computation is one matrix:

```
                 misal   clutch   cover   appam
                 ─────   ──────   ─────   ─────
Divya            [ HIGH ]   low     low     low
Arvind             low    [ HIGH ]  low     low
Fatima             low      low   [ HIGH ]  low
Joseph             low      low     low   [ HIGH ]

make the diagonal high and everything else low
```

```python
def loss(users, items, temp=0.05):
    u = model.user(users)                # [B, 128]
    v = model.item(items)                # [B, 128]
    logits = u @ v.T / temp              # [B, B] every pair
    labels = torch.arange(len(u))        # the diagonal
    return F.cross_entropy(logits, labels)
```

Six lines. **And it has a serious bias built into it.**

### Who ends up as a negative?

Ask which videos appear in a batch. **Videos that get watched a lot.** The batch is sampled from watches, so a video's chance of being somebody else's negative is proportional to its popularity.

Take Kohli's cover drive, with 40 million views, and the appam video, with 4,000:

```
per training day

cover drive   appears as someone's POSITIVE      400,000 times
              appears as someone's NEGATIVE    1.6 billion times

appam video   appears as someone's POSITIVE           40 times
              appears as someone's NEGATIVE      160,000 times
```

The cover drive is pushed away from people **1.6 billion times a day**, simply for being everywhere. Including from thousands of cricket fans who would love it and happened to be in a batch with it.

**The model learns that popular videos are bad.** That is the summary of this step. You deploy it and Divya, a cricket fan, is never shown the clip the whole country is talking about.

### The fix

The model should ask *is this video more likely for this person than its general availability would predict?* **So subtract out how often each video is sampled.** If a video turns up as a negative 10,000 times more than another, discount its score accordingly during training.

In the loss, that is one line, known as the **logQ correction:**

```python
def loss(users, items, sample_prob, temp=0.05):
    u = model.user(users)
    v = model.item(items)
    logits = u @ v.T / temp
    logits = logits - torch.log(sample_prob)[None, :]   # ◀── the fix
    labels = torch.arange(len(u))
    return F.cross_entropy(logits, labels)
```

`sample_prob` is each item's probability of appearing in a batch, estimated from counts in the stream. At serving time **the correction is not applied**: the index uses the plain dot product.

The intuition for the sign, if it helps. A very popular item has a relatively large probability, so `log(p)` is a smaller negative number and less is added to its logit than to a rare item's. **The rare item looks like a stronger competitor than it did, and the popular one is no longer the thing the model can improve its loss by crushing.**

### Another subtle one: false negatives

While looking at the matrix. **What if Arvind also loved the misal pav video?** It is in the batch as Divya's positive, so it is Arvind's negative, and we are training the model to hide something Arvind likes.

With 200 million videos this is rare for most items and common for hits. Two cheap mitigations: **mask out in-batch items that this user is known to have watched**, and never put two copies of the same video in one user's negatives.

```python
mask = same_item(item_ids) & ~torch.eye(len(u), dtype=torch.bool)
logits = logits.masked_fill(mask, float("-inf"))
```

### Too easy, too hard

In-batch negatives have one more weakness. **Most of them are trivially wrong for Divya.** A video about tractor finance in Punjab teaches nothing: the model already scores it near zero. What it needs practice on is *close* calls: a misal pav video in Telugu, a food video they scrolled past.

So mix in some **hard negatives**, typically items that were shown and skipped quickly, or that the previous model retrieved and the ranker rejected.

| Negative | Example for Divya | Teaches | Risk |
|---|---|---|---|
| **In-batch** | Tractor finance | Coarse structure of the map | Popularity bias, fixed by logQ |
| **Uniform random** | Any of 200M videos | That obscure junk exists | Almost all too easy |
| **Hard** | A food video they skipped in 1 second | **Fine distinctions** | Too many, and the model turns on things they'd like |

A common recipe is mostly in-batch, with a small fraction of hard ones added. **A small fraction**: a skip can mean *I'm on a bus*, and a model trained heavily on skips learns noise.

### How you would notice

In an interview, this is a good place to show that you'd verify. **Popularity bias has a clear signature in evaluation when you split recall by how popular the true item was:**

```
recall@400, held-out day           without logQ   with logQ
top 1% most popular videos             21%           64%
middle                                 48%           51%
bottom 50% (long tail)                 39%           37%
```

Illustrative, and the shape is the point. **A single overall recall number can hide that the model has stopped retrieving hits.** Always slice.

### Reading the diagram

One box has been added, **training**, with arrows to **both** towers. **Say why it points at both, using the matrix from this step: what changes in each tower when Divya's row is corrected?** Then trace the cover drive clip into training as a negative and name the one line of code that keeps that from burying it.

### What an interviewer will push on

*"How do you get negative examples for a retrieval model, and what goes wrong?"* In-batch negatives: other users' positives in the same batch, which is nearly free. Since batches are sampled from engagement, popular items appear as negatives in proportion to their popularity and get unfairly suppressed, so I'd apply a logQ correction using each item's sampling probability. I'd mask known positives, add a modest share of hard negatives and evaluate recall by popularity bucket.

> **New words**
> - **Negative example:** an item the model is trained to score low for a given user.
> - **In-batch negatives:** using the other examples' items in a training batch as negatives.
> - **logQ correction:** subtracting the log of an item's sampling probability from its score during training, to remove the bias from non-uniform sampling.
> - **Hard negative:** a negative that is similar to the positive and therefore difficult to tell apart.

### Check yourself

**1. After launching a two-tower model, the most popular videos almost never appear in retrieval results. What is the likely cause?**
In-batch negatives without a sampling correction. Popular items are used as negatives far more often than others and are pushed away from most users.

**2. Why not use only hard negatives?**
Many apparent hard negatives are things the user would actually enjoy, and skips are noisy. Training mainly on them pushes away good items and loses the coarse structure that easy negatives teach.

## 4
### A quiet Tuesday deploy

The ML team has a new version of the model. Offline recall is up 4%. An engineer deploys it on a Tuesday afternoon: **the new user tower rolls out to the serving fleet in eight minutes.** The index will be rebuilt by the usual nightly job.

By 3:15 pm, Divya's feed is a video about drip irrigation, a Bhojpuri wedding dance, a chartered accountancy lecture and a man restoring an axe. **Everybody's feed is like this.** Watch time across the app falls 40% in an hour.

No errors. Latency is normal. The index is returning 400 results for every request, with confident-looking scores. **The callout on this step: a mismatch returns confident nonsense.**

### What happened

Go back to the wall map from step 2. **The two towers are trained together, and together they invent the map.** Where "food" is, which direction means "cricket", all of it is decided jointly during training.

A new training run invents a **new map.** It may be a better one. It has nothing to do with the old one:

```
OLD MODEL's map                     NEW MODEL's map

  food •                                        • machines
                                  
           • cricket                • food
                                  
                  • machines                 • cricket
```

On that Tuesday afternoon, **the user tower was drawing Divya on the new map, and the index held videos placed on the old one.** The new tower said *Divya is here, where food is.* At that spot on the old map was drip irrigation.

```
3:15 pm

  user tower  v2  ──▶  "look near (0.2, 0.7)"
  index       v1  ──▶  at (0.2, 0.7) on MY map: agricultural videos
                       returned confidently. similarity 0.93
```

Nothing in the system had any way to notice. A vector is 128 numbers, **and 128 numbers from the wrong model look exactly like 128 numbers from the right one.**

### The rule

So the invariant for this whole class of system is short:

> **A query vector may only be compared with item vectors produced by the same training run.**

Which means the user tower and the index are not two deployable things. **They are one artefact with two parts**, and they are versioned, shipped and rolled back together.

### Build beside, then switch both

The deployment follows directly. It is blue-green:

```
1. train model v2                  → user_tower_v2, item_tower_v2
2. run item_tower_v2 over all 200M → 200M new vectors       ~5 hours
3. build a new index from them     → index_v2               ~2 hours
4. CHECK index_v2 with user_tower_v2 on held-out traffic
5. load v2 alongside v1 on the serving fleet
6. switch a pointer:  (tower v1, index v1) → (tower v2, index v2)
7. keep v1 loaded for a while. rolling back is the same switch
```

Nothing user-facing changes until step 6, and step 6 is atomic.

### In code

The design that makes the mistake impossible is to **make the pair a single object**, so that no code path can pick one half:

```python
@dataclass(frozen=True)
class RetrievalModel:
    run_id: str
    user_tower: Tower
    index: Index

    @classmethod
    def load(cls, manifest: Manifest) -> "RetrievalModel":
        tower = load_tower(manifest.tower_path)
        index = load_index(manifest.index_path)
        if tower.run_id != index.run_id:
            raise ValueError(
                f"tower is {tower.run_id}, index is {index.run_id}")
        return cls(tower.run_id, tower, index)

def retrieve(user_id, ctx, k=400):
    m = registry.current()                 # read ONCE per request
    q = m.user_tower(features.for_user(user_id, ctx))
    return m.index.search(q, k)
```

Two things to notice. **The run id is stored in both files and compared at load time**, so a mismatched manifest fails before it serves anyone. And `registry.current()` is called **once**: if it were called separately for the tower and for the index, a switch could land between the two lines.

### Check before switching

Step 4 in the list is cheap insurance. **Run a few thousand real requests through the new pair and measure recall against what those users went on to watch:**

```python
def gate(candidate: RetrievalModel, live: RetrievalModel, sample):
    new, old = recall_at(candidate, sample), recall_at(live, sample)
    if new < 0.95 * old:
        raise Blocked(f"recall {new:.3f} vs live {old:.3f}")
```

On that Tuesday, this check would have printed a recall of roughly zero and stopped the deploy.

### But new videos arrive all day

A follow-up question, and a good one. **500,000 videos are uploaded every day, and a video must be retrievable within 15 minutes.** If the index is only built at night, how?

The answer doesn't violate the rule. **New videos are embedded with the currently live item tower and added to the live index**, usually via a small side index searched alongside the main one:

```python
async def on_publish(video):
    m = registry.current()
    vec = item_towers[m.run_id](features.for_item(video))
    await fresh_index[m.run_id].add(video.id, vec)
```

While v2 is being prepared, new uploads are embedded **twice**, once per tower, into each version's fresh index. So at the moment of the switch, v2 already has today's videos.

### Daily retraining

Many teams retrain daily, which means this whole procedure runs **every day, unattended.** That changes what matters: the gate must be automatic, a failed gate must leave yesterday's pair serving and someone must be told. A stale-by-one-day model is fine. **A mismatched one is an outage.**

```
alerts
  retrieval model age          > 72 h     ticket
  gate failed                  any        ticket
  tower/index run_id mismatch  any        page
  mean top-1 similarity        shift >3σ  page   ◀── catches the rest
```

The last one is a useful smoke alarm: **the distribution of similarity scores jumps when vectors stop meaning what they should**, whatever the cause, including a feature that changed its units upstream.

### What it costs

Two indexes of 25 GB loaded at once means double the memory during the switch window, and re-embedding 200 million videos is a few GPU-hours. **Against an afternoon of irrigation videos for 80 million people, it is cheap.**

### Reading the diagram

The boxes haven't changed, which is deceptive. **Draw a dashed line around the boxes that must always come from the same training run.** You should enclose the user tower, the item tower and the ANN index, and not the ranker. Then describe what Divya sees if a deploy moves one box across that line by itself.

### What an interviewer will push on

*"How do you deploy a new version of a two-tower model?"* The user tower and the item index share an embedding space, so they're one artefact. I'd embed the catalogue with the new item tower, build a new index alongside the old, validate recall with the new pair and then switch tower and index atomically, with run ids checked at load time and the old pair kept for rollback. New items are written to both versions during the transition.

> **New words**
> - **Embedding space:** the coordinate system a particular trained model maps its inputs into. Spaces from different training runs are not comparable.
> - **Atomic switch:** a change that takes effect entirely or not at all, with no observable in-between state.

### Check yourself

**1. After a model deploy, retrieval returns unrelated items with high similarity scores and no errors. What is the first hypothesis?**
The query tower and the index come from different training runs. Check the run ids of both.

**2. A new video is uploaded while v2's index is being built and v1 is live. Where should its vector go?**
Both: embedded with v1's item tower into v1's fresh index so it is retrievable now, and with v2's into v2's so it is present after the switch.

## 5
### Divya's cousin gets married

On Saturday morning, Divya follows a mehendi artist, searches for one saree-draping video and messages three reels of wedding choreography to a group chat. **For the next week, their interests are completely different from their last six months.** And something else happens on Saturday: an earthquake in Assam, and within twenty minutes there are videos of it that the whole country wants to see.

Ask the two-tower model for Divya's 400 candidates that afternoon. **Food, cricket, a bit of food.** No mehendi artist, since the user vector is dominated by months of history. No earthquake, since those videos were uploaded half an hour ago and nobody had watched anything like them when the model was trained.

The model isn't broken. **It is one way of guessing what somebody wants, and one way has blind spots.**

### Ask several people

If you wanted to recommend a film to a friend, you might think of films you know they like, what their friends are watching, what is out this week and the sequel to the thing they finished yesterday. **Four different lines of thought, each good at something.**

Production recommenders do the same. Alongside the two-tower model run several other **candidate sources**, most of them very simple:

| Source | The idea | How it's built | Good at | Would give Divya |
|---|---|---|---|---|
| **Two-tower** | Suits your taste | This lesson | Long-term interests | Misal pav |
| **Follows** | New from people you chose | A list per creator | Explicit intent | **The mehendi artist** |
| **Co-engagement** | "People who watched X also watched Y" | Counting pairs in logs | **Short-term shifts** | **More saree draping** |
| **Content similar** | Looks or sounds like the last few | Embeddings of video and audio | Brand-new videos | A dance to the same song |
| **Trending** | Big right now, near you | A windowed counter | **News. Logged-out users** | **The earthquake** |

Each of those fills a gap the model has. **That is the summary of the step.**

### They are not sophisticated

It is worth seeing how little some of these are. Trending, in full:

```python
def trending(region: str, k=50) -> list[int]:
    return redis.zrevrange(f"trending:{region}", 0, k - 1)

# updated by a stream job on every completed watch
def on_watch(e):
    redis.zincrby(f"trending:{e.region}", 1.0, e.item_id)
    # a separate job multiplies all scores by 0.9 every 5 minutes
```

And co-engagement, with a lookup table rebuilt hourly from the logs:

```python
def co_engaged(recent: list[int], k=100) -> list[int]:
    scores = Counter()
    for age, item in enumerate(recent[:10]):          # newest first
        for other, strength in also_watched[item]:
            scores[other] += strength * 0.8 ** age    # recent counts more
    return [i for i, _ in scores.most_common(k)]
```

Ten lines, and **it reacts to the saree video within seconds**, with no model involved.

### Run them in parallel and merge

At request time, all sources are called at once, each with a quota and a deadline:

```python
SOURCES = {                 # source: (quota, timeout in seconds)
    "two_tower":   (250, 0.025),
    "co_engage":   (120, 0.015),
    "follows":     (60,  0.015),
    "content":     (50,  0.025),
    "trending":    (20,  0.010),
}

async def retrieve(user_id, ctx) -> list[Candidate]:
    async def one(name, quota, timeout):
        try:
            async with asyncio.timeout(timeout):
                return await sources[name].get(user_id, ctx, quota)
        except TimeoutError:
            metrics.increment("retrieval.timeout", source=name)
            return []

    batches = await asyncio.gather(
        *(one(n, q, t) for n, (q, t) in SOURCES.items()))
    return merge(batches)
```

**The stage takes as long as its slowest source, capped by the timeouts.** And if one source is down, Divya gets a feed from the other four, which they will probably not notice.

### Merging

The same video will often arrive from more than one source. **Deduplicate by id, and keep the list of sources that found it:**

```python
def merge(batches: list[list[Candidate]]) -> list[Candidate]:
    seen: dict[int, Candidate] = {}
    for batch in batches:
        for c in batch:
            if c.item_id in seen:
                seen[c.item_id].sources.add(c.source)
            else:
                c.sources = {c.source}
                seen[c.item_id] = c
    return [c for c in seen.values() if eligible(c.item_id)]
```

Two details. **Scores from different sources are not comparable**, a dot product of 0.83 and a trending count of 41,000, so no attempt is made to sort them against each other. **That is the ranker's job**, and it scores every candidate on the same scale. Which source found a video is itself a useful feature to give it.

And `eligible` is where the unglamorous filters live: deleted, blocked by this user, not available in India, already seen this week, age-restricted.

### Quotas are a product decision

Look at the numbers in `SOURCES`. **They decide what the app feels like.** Raise `follows` and it becomes more like a subscription feed. Raise `trending` and everybody's feed converges. Raise `two_tower` and it becomes more personal and more narrow.

Quotas can also depend on the user, which solves a problem from the requirements:

```python
def quotas(user) -> dict[str, int]:
    if user.is_logged_out:
        return {"trending": 400, "content": 100}
    if user.watch_count < 20:                 # joined today
        return {"trending": 250, "content": 150, "co_engage": 100}
    return DEFAULT
```

A person who installed the app four minutes ago has no useful user vector. **They get trending and whatever resembles the first three things they watch**, and migrate towards the personalised sources as history accumulates.

### Saturday, again

With the sources in place:

```
Divya, Saturday 4 pm: 468 candidates after merge

two_tower     241   misal pav, Test highlights, ...
co_engage     114   saree draping ×30, wedding choreography ×22, ...
follows        51   the mehendi artist's new video
content        43   dances to "Zingaat"
trending       19   earthquake in Assam, footage from Guwahati
```

And the ranker, which can see that it is Saturday and what Divya did this morning, puts the mehendi video third.

### Reading the diagram

A new box, **other sources**, has its own arrow into the **ranker**, and notably **not** into the ANN index. **Say what that tells you about how trending works.** Then turn off the ANN index box and describe Divya's feed. It should be worse and it should exist, which is a second reason for the design.

### What an interviewer will push on

*"Would you use only the two-tower model for retrieval?"* No. I'd run several sources in parallel: the two-tower for long-term taste, co-engagement for in-session shifts, follows for explicit intent, content similarity for new items and trending for breaking content and logged-out users. Each has a quota and a deadline, results are deduplicated with their sources recorded and the ranker puts them on one scale.

> **New words**
> - **Candidate source (generator):** one method of proposing items to the ranker.
> - **Co-engagement:** a relationship between items that are frequently consumed by the same people.
> - **Quota:** the maximum number of candidates a source may contribute to a request.

### Check yourself

**1. A user has just created an account. Which sources can produce useful candidates, and which can't?**
Trending works immediately, and content similarity works after a first watch or two. The two-tower model and follows have little or nothing to work with yet.

**2. Why not merge the sources by sorting all candidates on their scores?**
The scores mean different things, such as a dot product and a view count. The ranker scores all candidates with one model, which is what makes them comparable.

## 6
### Posted four minutes ago

Joseph runs a small tea shop in Kottayam. At 6:10 am they upload their first video ever: **their mother making appam in an iron pan older than Joseph is.** It is, as it happens, a wonderful video. If a hundred thousand of the right people saw it, a third of them would watch it twice.

Zero people will see it. Follow why:

- **Two-tower:** nobody has watched it, so it appears in no training data
- **Co-engagement:** nobody has watched it, so it is in no pair
- **Follows:** Joseph has no followers
- **Trending:** it has no views

It has no views, so it isn't retrieved. **It isn't retrieved, so it gets no views.** This is the **cold-start problem**, and the loop is closed: left alone, the video stays at zero forever, and Joseph doesn't upload a second one.

### It needs two different things

It is worth splitting the problem, because the step has a two-part answer:

1. **A position.** Where on the map does this video go, when nobody has interacted with it?
2. **A chance.** Even with a good position, somebody has to be willing to show it before there is any evidence

### Part 1: place it by what it is

We know a lot about the video before anyone watches it. **It has a title in Malayalam. The frames show a pan and batter. The audio is someone talking over a sizzle. It was uploaded from Kottayam at breakfast time.**

If the item tower takes **content** as input, it can compute a point for a video it has never seen:

```
ID-ONLY ITEM TOWER
   input:  item_id 88123407
   output: a learned point for id 88123407
           … which was never learned. random.  ✗

CONTENT ITEM TOWER
   input:  title text, frame embedding, audio embedding,
           language, creator region, duration
   output: a point near other Malayalam home-cooking videos  ✓
```

```python
class ItemTower(nn.Module):
    def forward(self, x: ItemFeatures):
        content = torch.cat([
            self.text(x.title),
            self.visual(x.frames),
            self.audio(x.audio),
            self.lang(x.language),
        ], dim=-1)

        id_vec = self.id_embedding(x.item_id)
        if self.training:
            keep = torch.rand(len(id_vec), 1) > 0.2
            id_vec = id_vec * keep               # ◀── ID dropout

        return F.normalize(self.mlp(torch.cat([content, id_vec], -1)), dim=-1)
```

One line in there deserves explanation. **During training, the id is blanked out for a random 20% of examples.** If it weren't, the model would learn to rely on the id for everything, since for popular videos the id is the easiest signal, and it would have no idea what to do when the id is new. Dropping it forces the model to practise placing videos from content alone, **which is exactly the job at 6:10 am.**

Within minutes of upload, the video is embedded and sits in the fresh index, near other appam and dosa videos. Someone whose vector points at Kerala home cooking can now retrieve it.

### Part 2: give it a small chance

Retrievable isn't the same as shown. **The ranker leans heavily on engagement statistics, and this video's are all zero.** It will lose to every established video, every time.

So the system deliberately spends a little of its traffic on finding out. **An exploration budget: a small, fixed share of feed slots reserved for items with too little data to judge.**

```python
def assemble(ranked: list[Item], fresh: list[Item], n=20) -> list[Item]:
    feed = ranked[:n]
    if fresh and random.random() < 0.6:            # about 3% of slots
        slot = random.randint(5, n - 1)            # never in the top few
        feed[slot] = pick_fresh(fresh)
    return feed
```

Which fresh video gets the slot? A standard answer is **Thompson sampling**: keep a belief about each video's completion rate, wide when data is scarce, draw a random value from each belief and pick the highest.

```python
import numpy as np

def pick_fresh(items: list[Item]) -> Item:
    draws = [np.random.beta(1 + i.completions,
                            1 + i.shows - i.completions) for i in items]
    return items[int(np.argmax(draws))]
```

The behaviour that falls out is what you'd want. **A video with no shows could be anything, so it sometimes draws high and gets tried. A video that has been shown 500 times and skipped 490 draws low and stops being tried.** A video that keeps being completed draws high more and more often.

### Joseph's morning

```
06:10   uploaded
06:14   embedded from content, in the fresh index
06:14 – 07:30   shown in exploration slots to   300 people   61% completed
07:30 – 09:00   promoted to a wider pool       6,000 people  58% completed
09:00           enough history for co-engagement and trending:Kerala
14:00           no longer "new". competing normally
next morning    in the training data. the model learns its id
```

**The loop from the top of the step is now open.** Each stage buys enough evidence to justify the next, larger one.

### And if it had been bad

Consider the other upload at 6:10: forty seconds of the inside of someone's pocket. **It gets the same first 300 chances, 4% complete it and it is never shown again.** The total cost of finding that out was 300 slightly worse feed positions. That is what a budget is for.

### What exploration costs, and who pays

It is a real trade, and it's good to say so. **On average, an unknown video is worse than the video it displaced**, so exploration costs a little watch time today:

```
80M users × 20 slots × 3%  =  48M exploratory impressions a day

short term   watch time    −0.6%
long term    creators who post again in week 2    +11%
             share of views on videos < 7 days old  +8 points
```

Illustrative numbers, with the usual shape. **A catalogue only stays alive if new things can break in**, and measuring this needs an experiment that runs for weeks, on creators as well as viewers.

A few guardrails go with it: **fresh videos pass safety classification before they are eligible for exploration**, slots are kept out of the top positions and the budget is capped per user so no single feed feels random.

### New users

The mirror problem, briefly. **A new user has no history, so their vector is uninformative.** The same two ideas apply: place them by what is known, language, region, device, hour, and explore, by showing a deliberately varied first session and updating quickly on what they finish.

### Reading the diagram

No new boxes. **Take the appam video and walk it through the existing ones at 6:14: it enters at the item catalogue, so say which box gives it a position and which box it must be added to.** Then name a box it can't pass through yet, and say when that changes.

### What an interviewer will push on

*"How do you recommend an item that was uploaded five minutes ago?"* Two parts. The item tower uses content features, with id dropout in training, so a new item gets a sensible embedding immediately and goes into a fresh index. And a small exploration budget, for example a few per cent of slots allocated by Thompson sampling, gathers initial engagement so the item can graduate into the normal sources. I'd measure creator retention as well as short-term watch time.

> **New words**
> - **Cold start:** the problem of recommending items or serving users for which there is little or no interaction history.
> - **Exploration:** deliberately showing uncertain options in order to learn about them.
> - **Thompson sampling:** choosing among options by sampling from the current belief about each one's value and taking the best sample.

### Check yourself

**1. Why does an item tower that uses only item ids fail for new items?**
The embedding for an id is learned from interactions. A new id has none, so its vector is effectively random. Content features give it a meaningful position.

**2. A team removes the exploration budget and watch time rises 0.6%. What would you want to see before keeping the change?**
Longer-term effects: whether new creators still get views and keep posting, and whether catalogue freshness falls. The gain may be borrowed from the future.

## 7
### "Recall is up 6%"

The quarterly review. An engineer presents a new two-tower model with a slide that says **recall@400 improved from 52% to 58%**, and asks to launch it.

Nandini, who has seen this before, asks a question. **"Recall of what?"**

Of the videos users watched to the end, in last week's logs. *And how did those videos come to be in front of those users?* The old system chose them. **There is a long pause.**

### The test was written by the incumbent

That pause contains the main difficulty in evaluating a recommender. **The logs only record reactions to what the current system decided to show.**

Picture Divya's history. They would love videos about restoring old furniture. **The old model never showed them one, so there is no completed watch of one in the logs.** Now evaluate two new models against those logs:

```
MODEL A  retrieves what the old model retrieved, a bit better
         → finds the misal videos Divya watched   → recall ▲

MODEL B  discovers Divya would love furniture restoration
         → retrieves videos with no watch in the log
         → scored as MISSES                       → recall ▼
```

**Model B is the better product and it fails the test.** That is the summary of the step: offline recall favours what the old system showed. A team that optimises it hard will build an increasingly precise copy of last year's recommender.

### So use offline numbers for what they can do

They are not useless. **Offline recall is fast and free, and it is very good at catching a broken model.** Use it as a gate, computed properly:

- **Split by time.** Train on data up to Sunday, evaluate on Monday. A random split lets the model see the future
- **Slice.** By item popularity, new versus old items, language, new versus established users
- **Keep a slice of unbiased data.** If 0.5% of requests get some randomly chosen candidates, the watches on those are not filtered through the old model's opinion

```python
def evaluate(model, day):
    out = {}
    for name, sample in slices(logs.completed_watches(day)):
        hits = [e.item_id in ids(model.retrieve(e.user_id, e.context))
                for e in sample]
        out[name] = sum(hits) / len(hits)
    return out
```

```
recall@400          live    candidate
overall             0.52      0.58
  head items        0.71      0.80
  long tail         0.31      0.29   ▼
  items < 24h old   0.22      0.14   ▼▼  ◀── look here
  Malayalam         0.47      0.48
  randomised slice  0.28      0.27
```

Read that and the 6% looks different. **The new model is better at hits and much worse at new videos, and on the unbiased slice it is no better at all.**

### Then ask the users

The decision is made by an **online experiment.** Route 2% of users to the new pair for two weeks and compare what matters:

```
                              control   treatment   
watch time per user            41.2 min   41.6 min    +1.0%  
sessions per week              9.4        9.3         −1.1%  
"not interested" taps          2.1%       2.4%        ▲ guardrail
distinct creators seen / week  118        104         ▼ guardrail
day-14 retention               78.3%      78.1%       flat
p99 retrieval latency          24 ms      25 ms       ✓
```

Watch time is up slightly and **people are seeing fewer creators and hiding more videos.** That is not a launch. Nandini's question was worth about a quarter's work.

### Is each source earning its place?

Now the callout on this step: **measure each source's unique contribution and delete the ones that add none.**

Over two years, sources accumulate. There are now eleven, one built by an intern, one for a festival campaign in 2024. Each costs machines, latency and somebody's attention. **And "it supplies 60 candidates per request" says nothing about value**, since another source may supply the same 60.

This is where the `source` field from step 1 pays off. For every video Divya actually watched, **ask which sources had proposed it, and count the ones that only one source found:**

```python
def unique_contribution(events) -> dict[str, float]:
    total, only = 0, Counter()
    for e in events:
        total += 1
        if len(e.sources) == 1:
            only[next(iter(e.sources))] += 1
    return {s: n / total for s, n in only.items()}
```

```
last 7 days, completed watches

source            proposed    found ONLY by it   cost/month
────────────────  ────────    ────────────────   ──────────
two_tower           61%            34%            ₹18 lakh
co_engage           38%            16%            ₹ 6 lakh
follows             12%             9%            ₹ 2 lakh
trending             7%             4%            ₹40,000
content             14%             5%            ₹ 7 lakh
similar_creators    22%           0.3%   ◀──      ₹11 lakh
festival_2024        3%           0.0%   ◀──      ₹ 3 lakh
```

Look at `similar_creators`. **It proposed 22% of everything people watched, which sounds essential, and almost all of it was also found by something else.** It costs ₹11 lakh a month. Turn it off for 1% of users, confirm that nothing moves and delete it.

### The feedback loop, once more

One last thing to say, since it ties the lesson together. **This system trains on logs that it created.** What it shows becomes what is watched, and what is watched becomes what it learns to show. Left alone, that loop narrows.

The counterweights have all appeared already, and it is worth listing them together:

| Pressure towards narrowing | Counterweight |
|---|---|
| Popular items dominate training | **logQ correction**, step 3 |
| One model's blind spots | **Several sources**, step 5 |
| New items never get data | **Content features and exploration**, step 6 |
| Evaluation rewards imitation | **Randomised slice and online tests**, step 7 |

### The whole answer, in one minute

> "Retrieval narrows hundreds of millions of items to a few hundred candidates, optimising recall. I'd use a two-tower model, so item vectors are precomputed into an ANN index and serving is one user-tower call plus a lookup, trained with in-batch negatives and a logQ correction. Tower and index ship as one versioned pair. I'd add co-engagement, follows and trending sources, handle new items with content features and exploration, and judge changes by online experiments, tracking each source's unique contribution."

### Reading the diagram

The finished system. **Point at every box that has an arrow into the ranker, and for each say what kind of video it finds that the others would miss.** If you can't name one for a box, you have just performed the analysis from the callout on this step.

### What an interviewer will push on

*"Your new retrieval model has better offline recall. Do you ship it?"* Not on that alone. Logged engagement only covers what the old system showed, so recall favours models that imitate it. I'd check recall by slice, including fresh and tail items and any randomised traffic, then run an online experiment with guardrails on diversity, hides and retention. And I'd measure unique contribution per source, to know what each part is adding.

> **New words**
> - **Exposure bias:** the distortion that arises because feedback is only observed for items the current system chose to show.
> - **Unique contribution:** the share of successful recommendations that only one particular source proposed.
> - **Guardrail metric:** a measure that must not get worse for a change to launch, even if the target metric improves.

### Check yourself

**1. Why can a genuinely better retrieval model score worse on offline recall?**
It may retrieve items the user would love but was never shown. Those have no positive label in the logs and are counted as misses.

**2. A source supplies 25% of watched videos and has a unique contribution of 0.2%. What do you conclude?**
Nearly everything it finds is also found elsewhere. It is a candidate for deletion, confirmed by turning it off for a small share of traffic.

**3. Offline evaluation uses a random 90/10 split of last month's logs. What is wrong with that?**
The model can train on events that happened after the ones it is tested on, which leaks the future. Split by time.
