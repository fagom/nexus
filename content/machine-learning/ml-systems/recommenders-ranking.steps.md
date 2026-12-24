## 1
### Five million songs, a tenth of a second

Farhan opens a music streaming app on the Mumbai local at 8:50 am. The home screen needs to show **twenty songs they will probably want to hear.** The catalogue has **five million.** The screen should appear in about 100 milliseconds.

The naive design is easy to state. Train a good model that predicts *how likely is Farhan to enjoy this song, right now?*, run it on every song and show the top twenty. **This lesson starts by showing that this is impossible, and then builds what is done instead**, which is one of the most reused architectures in the industry. Feeds, shopping, video, job listings and ads are all shaped like this.

### Do the arithmetic

A good ranking model uses a few hundred features and a neural network. Say it takes **50 microseconds to score one song**, batched on good hardware, which is generous.

```
5,000,000 songs × 50 µs  =  250 seconds

one home screen: over four minutes
```

And that is before fetching any features for those five million songs. And Farhan is one person, while the app serves **20,000 requests a second** in the morning peak:

```
20,000 requests/s × 250 s of compute each  =  5 million cores
```

**Not slow. Absurd.** No amount of optimisation closes a gap of four orders of magnitude, so the design has to change shape.

### The key observation

Look at those five million songs from Farhan's point of view. They listen to Hindi indie and some Tamil film music. **4.9 million of the songs are obviously not going to be on their home screen**: Norwegian black metal, nursery rhymes in Polish, a podcast intro from 2011.

You don't need a sophisticated model to know that. **A crude method can throw them out.** The expensive model is only needed for the hard question: of a few hundred songs that are all plausible, which twenty are best?

### Think how you pick a film to watch

You already run this algorithm. Faced with a service that has 20,000 titles, you don't evaluate 20,000 titles.

1. **Get to a few hundred, cheaply.** Open *Thrillers*, or *Because you watched Drishyam.* A second
2. **Skim down to a handful.** Poster, rating, length. Ten seconds each
3. **Think properly about four.** Read the synopsis, watch a trailer. Minutes each
4. **Apply some rules.** Not that one, we saw something similar yesterday. Not that one, the kids are up

Four stages. **The method gets more expensive as the number of items gets smaller**, so the total effort stays reasonable. That is the whole architecture.

### The funnel

For Farhan's home screen:

```
                                         per item    stage cost
5,000,000 songs
    │  1. RETRIEVE   embedding search     ~ nothing      25 ms
    ▼
    1,000 candidates
    │  2. PRE-RANK   a light model          ~ 10 µs      10 ms
    ▼
      400
    │  3. RANK       the heavy model       ~ 100 µs      40 ms
    ▼
      100 scored
    │  4. RE-RANK    rules, variety         ~ rules       5 ms
    ▼
       20 on screen                                    ──────
                                                        80 ms
```

**Eighty milliseconds instead of four minutes.** The heavy model, the thing that was impossible, now runs on 400 items and is comfortable.

### Each stage has one job

It helps to fix the responsibilities now, because most design mistakes are a stage doing the wrong one:

| Stage | Its job | Measured by | A failure looks like |
|---|---|---|---|
| **Retrieve** | Don't miss the good ones | **Recall** | The perfect song was never considered |
| **Pre-rank** | Cut cost without losing the best | Recall of the ranker's favourites | Good candidates dropped to save time |
| **Rank** | **Get the order right** | Ranking quality, engagement | Good songs at position 17 |
| **Re-rank** | Make the *list* good | Diversity, policy, freshness | Twenty songs by one artist |

Note the first row carefully. **If retrieval doesn't include a song, no later stage can show it**, however good the ranker is. It sets the ceiling for the whole system.

### Some of it needn't happen now

One more lever before we go stage by stage. **Much of the work doesn't depend on the request at all** and is done in advance: song embeddings are computed when a song is uploaded, the search index is built offline and Farhan's taste profile is updated in the background as they listen. **The 80 ms is only the work that genuinely needs to know it is 8:50 and they are on a train.**

### Reading the diagram

Two boxes: a **user request**, and a **ranker, multi-task · ~40 ms.** As drawn, the ranker would have to face five million songs. **Say the number it can realistically score in the 40 ms on its label**, at 100 µs each. (400.) The next three steps build what goes in front of it to make that true.

### What an interviewer will push on

*"Why are recommender systems built in multiple stages?"* Because a model good enough to rank well is far too expensive to run on millions of items per request. So cheap retrieval cuts millions to about a thousand, optimising recall, a light model cuts to a few hundred, the heavy model orders those and a final re-ranking stage handles list-level concerns like diversity and policy. Each stage gets a candidate count and a latency budget.

> **New words**
> - **Candidate generation / retrieval:** the first stage, which selects a manageable set of possibly relevant items from the full catalogue.
> - **Ranking:** scoring and ordering the candidates with a more expensive model.
> - **Re-ranking:** adjusting the final list for properties of the list as a whole and for business rules.

### Check yourself

**1. A scoring model takes 200 µs per item and the ranking stage has 50 ms. How many items can it score, ignoring parallelism?**
250.

**2. Users complain that a particular new album never appears for them, and the ranker scores its songs highly when tested directly. Which stage do you suspect?**
Retrieval. If the songs aren't selected as candidates, the ranker never sees them.

## 2
### A thousand out of five million

Stage one has an unusual brief. **It doesn't need to find the best twenty songs. It needs to find about a thousand songs that almost certainly contain them**, in 25 milliseconds. It is allowed to include plenty of mediocre ones. It is not allowed to miss the great ones.

### Start with the dumb sources

Before anything clever, notice how far you can get with database queries:

```python
def simple_sources(user):
    return {
        "recent":    recently_played(user, limit=100),
        "followed":  new_from_followed_artists(user, limit=150),
        "local":     trending_in(user.city, limit=100),
        "language":  popular_in(user.languages, limit=150),
    }
```

Four lookups, precomputed, a few milliseconds. **For many users, a large share of what they end up playing is already in there.** In an interview, proposing these first is a good sign.

What they can't do is **discovery**: find a song Farhan has never heard, by an artist they have never heard of, that they will love. For that you need a notion of taste.

### Taste as a position on a map

Imagine placing every song in the catalogue as a point on a map, **so that songs enjoyed by the same people are near each other.** Hindi indie forms a neighbourhood. Carnatic fusion is across town. Workout EDM is far away.

Now place **Farhan on the same map**, at a point that summarises what they listen to.

```
                                    ● carnatic fusion
              ● Prateek Kuhad      ●
           ●   ● When Chai         ● tamil indie
         ●  ★ FARHAN ●
           ●    ●
        hindi indie


                                              ● workout EDM
                                             ● ●
   ● devotional
    ●
```

**The candidates for Farhan are the songs nearest to the star.** That is the whole idea. Finding them is a nearest-neighbour search, which the AI System Design course covers in its vector search lesson: with an index like HNSW, **the closest 500 out of five million takes about 10 ms.**

### How the map is made

The coordinates are **embeddings**, vectors of perhaps 128 numbers, and they are learned by a model with two halves. It is called a **two-tower model**:

```
   USER TOWER                        ITEM TOWER

 listening history               audio, artist, genre,
 languages, city                 language, who plays it
        │                               │
   ┌────┴────┐                     ┌────┴────┐
   │ network │                     │ network │
   └────┬────┘                     └────┬────┘
        ▼                               ▼
   [ 128 numbers ]                 [ 128 numbers ]
    where Farhan is                 where the song is
        │                               │
        └────────▶  dot product  ◀──────┘
                  how close are they?
```

It is trained on listening logs, with one instruction repeated a few billion times: **move a user closer to songs they played and further from songs they didn't.** The map is what results.

The split into two towers is the important engineering decision. **Because the item tower never looks at the user, every song's vector can be computed in advance** and put into an index. At request time, only Farhan's vector is computed, once, and then it is a lookup.

### The request, in code

```python
async def candidates(user):
    vec = await user_tower.embed(user)          # ~5 ms

    nearest, simple = await asyncio.gather(
        ann_index.search(vec, k=500),           # ~10 ms
        simple_sources_async(user),             # ~8 ms
    )

    pool = dedupe([*nearest, *flatten(simple)])
    return [s for s in pool
            if s.available_in(user.country)][:1000]
```

**Several sources in parallel, merged and deduplicated.** Each source covers a weakness of the others: embeddings are good at taste and poor at *this came out an hour ago*, which the followed-artists query handles.

### How do you know it's working?

With recall, measured offline. **Take what users actually went on to play, and ask what share of it was in the candidate set.**

```python
def recall_at_1000(sessions):
    hits = total = 0
    for s in sessions:
        got = {c.id for c in retrieve(s.user_before)}
        hits  += len(got & s.played_next)
        total += len(s.played_next)
    return hits / total
```

And break it down by source, which tells you which ones to invest in:

```
source            candidates   recall alone   only this source found
embedding ANN        500          61%                  19%
followed artists     150          24%                   6%
recently played      100          31%                   4%
language popular     150          18%                   2%
──────────────────────────────────────────────
all together        1000          83%
```

**The last column is the useful one**: it is what you would lose by switching that source off.

### The problem of the new song

One gap, which you should raise before the interviewer does. **A song uploaded this morning has no listening history**, so nothing has taught the model where it goes on the map. This is the **cold start** problem.

Two answers. Give the item tower **content features**, the audio itself, language, genre and artist, so it can place a new song sensibly from day zero. And keep a **fresh releases** source that doesn't depend on the map at all.

New users have the mirror problem, and get the mirror answer: **language, city and a "pick three artists you like" screen.**

### Reading the diagram

A box has been added: **retrieval ~25 ms**, between the request and everything else. Account for the 25 ms from the code above: **what runs first, what runs in parallel and what is precomputed and so isn't in the 25 at all?**

### What an interviewer will push on

*"How do you retrieve candidates from millions of items?"* Multiple sources in parallel: a two-tower embedding model with approximate nearest neighbour search as the main one, plus cheap sources like recent, followed and locally popular. Item embeddings are precomputed and indexed, only the user embedding is computed per request. I'd measure recall of subsequent engagement per source, and handle cold start with content features.

> **New words**
> - **Embedding:** a learned vector that places a user or item in a space where closeness reflects affinity.
> - **Two-tower model:** a model with separate user and item networks whose outputs are compared by similarity.
> - **Cold start:** the difficulty of recommending to new users, or recommending new items, for which there is no interaction history.

### Check yourself

**1. Why must the item tower not take user features as input?**
Item embeddings have to be computed once and indexed in advance. If they depended on the user, they would need recomputing for every user and nearest-neighbour search would be impossible.

**2. Retrieval recall is 83% and the product wants it higher. You can add 500 more candidates or a new source. How do you decide?**
Measure both offline: the recall gained by each against the added latency and downstream cost. The "found only by this source" figure shows whether a new source adds something the existing ones don't.

## 3
### From a thousand to four hundred

Retrieval has delivered 1,000 songs. **The heavy ranker has time for about 400.** That leaves an awkward middle, and this short step is about the stage that fills it, and about a more general skill: **spending a latency budget.**

### You could just truncate

The simplest answer is to take the first 400 and drop the rest. **The trouble is that the 1,000 have no meaningful order.** They came from five different sources. A similarity score of 0.71 from the embedding index and *position 3 in trending in Mumbai* aren't comparable numbers. Cutting at 400 would be close to random with respect to quality.

### You could make the ranker faster

Score all 1,000 with the heavy model:

```
1,000 × 100 µs = 100 ms        budget for this stage: 40 ms
```

You could add hardware and parallelise. **At 20,000 requests a second, that is 2.5 times the GPU fleet, forever**, in order to carefully score 600 songs that mostly never had a chance.

### Or put a cheap model in front

The third option is the standard one. **A small model, with few features, scores all 1,000 roughly and passes the best 400 on.** This stage is called **pre-ranking**, or light ranking.

It is allowed to be crude, because its question is easy:

> Not *what order should these be in?*
> Only ***which 600 can I safely throw away?***

```
                    pre-ranker        ranker
features               ~20             ~400
model              small MLP or     deep network,
                   boosted trees    several outputs
per item              10 µs            100 µs
runs on              1,000 items     400 items
total                 10 ms            40 ms
```

Its features are the ones that are already in memory and cost nothing to fetch: **retrieval source and score, song popularity, language match, whether Farhan follows the artist.**

### How to train it: imitate the expensive one

There is a neat answer to *what should it predict?* **It should predict what the heavy ranker would have said.** You have logs of the heavy ranker's scores, so train the small model to reproduce them. This is called distillation: a small model learns from a large one.

And it gives you the right metric for free: **of the 20 songs the full ranker would have put on screen if it had scored all 1,000, how many survive the pre-ranker's cut?**

```python
def survival(sample):
    kept = wanted = 0
    for req in sample:
        ideal = set(top(heavy.score(req.candidates), 20))
        passed = set(top(light.score(req.candidates), 400))
        kept   += len(ideal & passed)
        wanted += 20
    return kept / wanted

# 0.983
```

**98.3% of the ideal screen survives, and the stage costs 10 ms.** You run this offline, on a sample small enough that scoring all 1,000 with the heavy model is affordable.

### Choosing the number 400

The cut-off isn't sacred. It is read off a curve:

| Passed to the ranker | Ideal top 20 retained | Ranker latency |
|---:|---:|---:|
| 100 | 84% | 10 ms |
| 200 | 93% | 20 ms |
| **400** | **98.3%** | **40 ms** |
| 600 | 99.2% | 60 ms |
| 1,000 | 100% | 100 ms |

**The knee is at 400.** Going to 600 costs 20 ms for under a point. This is the kind of table to sketch on a whiteboard: it shows you know the number is a trade-off and how you would find it.

### Budgets are a design tool

Step back, because the general technique is more valuable than this stage. **Start from the latency the product can tolerate and allocate it downwards**, giving every stage both a time and a count:

```
p95 budget for the home screen                 120 ms
────────────────────────────────────────────────────
retrieval          5,000,000 → 1,000            25 ms
feature fetch                                   15 ms
pre-rank               1,000 →   400            10 ms
rank                     400 →   100            40 ms
re-rank                  100 →    20             5 ms
                                               ──────
                                                95 ms
headroom                                        25 ms
```

Once this exists, arguments become concrete. *Can we add a transformer over listening history to the ranker?* turns into: *it adds 35 ms. Do we pass 200 instead of 400, and what does the retention curve say that costs?*

### And what to do when a stage is slow

Each stage should also have a timeout and a degraded answer:

```python
try:
    async with asyncio.timeout(0.060):
        ranked = await heavy.rank(shortlist)
except TimeoutError:
    metrics.increment("rank.timeout")
    ranked = shortlist          # pre-ranker's order is fine
```

**A benefit of having a pre-ranker that isn't obvious at first: it is also the fallback.** If the heavy model is slow on New Year's Eve, Farhan gets the cheap model's ordering and never notices.

### Do you always need this stage?

No. **If retrieval returns 300 items, or the ranker is light, skip it.** Every stage is another model to train, monitor and keep consistent with its neighbours. It earns its place when there is a real gap between what retrieval returns and what the ranker can afford.

### Reading the diagram

A new box: **pre-rank, → 400**, between retrieval and the ranker. The label is a count, which is apt, because **the stage exists to produce that number.** Say what arrives on its left, what leaves on its right and what would happen to p95 latency and to the GPU bill if you deleted it.

### What an interviewer will push on

*"Retrieval gives you 1,000 candidates and your ranking model can only score 400 in time. What do you do?"* Add a lightweight pre-ranker with cheap features, trained to imitate the full ranker, to cut 1,000 to 400 in about 10 ms. I'd choose the cut from a curve of how much of the full ranker's top 20 survives against latency, and use the pre-ranker's order as the fallback if the ranker times out.

> **New words**
> - **Pre-ranking:** a lightweight scoring stage between retrieval and the main ranker.
> - **Latency budget:** the maximum time allotted to a request, divided explicitly among its stages.

### Check yourself

**1. A pre-ranker has excellent AUC on click prediction and drops 30% of what the heavy ranker would have shown. Is it a good pre-ranker?**
No. Its job is to preserve the heavy ranker's top items, so it should be evaluated on that survival rate.

**2. You're given an extra 20 ms of budget. How would you decide where to spend it?**
Measure the marginal gain of each option, such as passing more candidates to the ranker or retrieving more, on recall or on an online metric, and spend it where the gain per millisecond is highest.

## 4
### The expensive one

We are down to 400 songs, all plausible, and 40 milliseconds. **This is where the real model runs.** Two questions define it: what it knows and what it predicts.

### What it knows

Consider two candidate songs for Farhan, both Hindi indie, about equally close on the embedding map. **What would a friend who knew them well use to choose between them?**

> *It's 8:50 on a weekday, so they are commuting. They skip anything slow in the morning. They have played that artist four times this week and are probably a bit tired of them. This other song, their flatmate has had on repeat.*

Every clause of that is a feature. They fall into four groups, and **naming the groups is the easy way to brainstorm features in an interview:**

| Group | Examples | Changes |
|---|---|---|
| **User** | Languages, average session length, skip rate in the mornings | Days |
| **Item** | Tempo, age of the song, completion rate across all listeners | Hours |
| **User × item** | **Times Farhan played this artist this week**, skipped this song before | **Minutes** |
| **Context** | **8:50 am, on mobile data, headphones connected**, last three songs played | **Seconds** |

The bottom two rows are the ones that make recommendations feel intelligent, and **they are also the ones that must be fresh.** If Farhan skipped three sad songs in the last two minutes, the next screen should know. That is what the arrow from the feature store is for, and the feature store lesson is how it is built.

### What it predicts

Now the more interesting question. The obvious target is *will they play it?* **Train on that alone and watch what happens.**

A song with a shocking title gets played a lot. It also gets skipped after eight seconds, a lot. **A model that only predicts plays learns to show clickbait**, is delighted with itself and makes the app worse.

So ask what you actually want, and notice that it is several things:

```
for each of the 400 songs, predict:

  P(plays it)               0.31
  P(finishes it | plays)    0.82
  P(saves it)               0.06
  P(skips in 15 s)          0.09
```

**One network, several outputs, sharing most of its layers.** This is **multi-task learning**, and it is the standard design for a modern ranker.

```
            features
               │
        ┌──────┴──────┐
        │ shared      │     learns a general picture
        │ layers      │     of the user and the song
        └──────┬──────┘
     ┌─────────┼─────────┬─────────┐
     ▼         ▼         ▼         ▼
   play     finish     save      skip
   0.31      0.82      0.06      0.09
```

Sharing has a practical benefit beyond saving compute. **Saves are rare and plays are plentiful**, so the save head learns much better by borrowing what the shared layers learned from plays.

### Turning four numbers into one

To sort, you need a single score. **Combine them, with weights that encode what the product values:**

```python
WEIGHTS = {"play": 1.0, "finish": 2.0, "save": 6.0, "skip": -3.0}

def score(p):
    listened = p.play * p.finish
    return (WEIGHTS["play"]   * p.play
          + WEIGHTS["finish"] * listened
          + WEIGHTS["save"]   * p.play * p.save
          + WEIGHTS["skip"]   * p.play * p.skip)
```

Work it for two songs:

```
                 play   finish   save   skip    score
clickbait         0.55   0.20    0.01   0.60    -0.18
quietly great     0.31   0.82    0.06   0.09     0.85
```

**The clickbait has nearly twice the probability of a play, and finishes far below the other.** That is the point of the design.

Notice what the weights are: **a product decision, in four numbers.** *How much do we value a save over a play?* isn't a question the model can answer. It is set by the team and tuned in A/B tests against something longer-term, such as whether people are still subscribed in three months. And because they are applied after the model, **they can be changed without retraining anything.**

### Training data

Briefly, since the framework lesson covers it. **Every screen shown is logged with its positions and what Farhan did next**, giving labels for all four heads. Two cautions carry over: songs at position 1 get played more because they are at position 1, so **model position explicitly**, and songs that were never shown have no labels, so **keep some exploration.**

### Serving it in 40 ms

The 400 candidates are scored **as one batch.** User and context features are computed once and shared across all 400 rows, and item features come from a cache. On a GPU, a batch of 400 through a moderately sized network is comfortably inside the budget. **One batched call, never 400 calls.**

### Reading the diagram

The ranker box now has a second input: **features**, arriving from below. Take the label on the ranker, **multi-task · ~40 ms**, and expand both halves: **name the four things it predicts, and say what is batched to make the 40 ms possible.** Then decide which single feature you would most hate to have stale, and why.

### What an interviewer will push on

*"What objective would you use for a feed ranker?"* Not clicks alone, which rewards clickbait. I'd train a multi-task model predicting several outcomes, such as click or play, completion, save and quick skip, and combine them in a weighted score that reflects product value. The weights are tuned online against retention and can change without retraining. I'd also handle position bias and keep exploration.

> **New words**
> - **Multi-task learning:** training one model to predict several targets at once, sharing most of its parameters.
> - **Head:** the part of a multi-task network that produces one of its outputs.
> - **Value model:** the formula that combines predicted probabilities into one ranking score.

### Check yourself

**1. Leadership wants the feed to favour saves more, starting next week. Do you retrain?**
No. Increase the weight on the save probability in the combining formula and test it. The model's predictions are unchanged.

**2. Why score the 400 candidates in one batch?**
A batched forward pass uses the hardware efficiently and lets user and context computation be shared. 400 separate calls would add far too much overhead for a 40 ms budget.

## 5
### The twenty best songs make a bad playlist

The ranker has scored everything. Sort by score, take the top twenty and look at Farhan's home screen:

```
 1.  Prateek Kuhad   Kasoor              0.91
 2.  Prateek Kuhad   cold/mess           0.90
 3.  Prateek Kuhad   Tum Jab Paas        0.88
 4.  Prateek Kuhad   Khone Do            0.87
 5.  Prateek Kuhad   Raat Raazi          0.86
 6.  Prateek Kuhad   Dil Beparvah        0.85
 ...
```

**Every individual prediction is correct.** They really would enjoy each of these. **And it is a terrible screen.**

That is the reason for the last stage. **The ranker scores items one at a time, and some properties belong to the list.** *Too many by one artist* isn't true of any single song.

### Job 1: variety

Walk down the ranked list and build the screen, **penalising an item for resembling what has already been picked.** The classic form is called maximal marginal relevance:

```python
def diversify(ranked, n=20, penalty=0.15, max_per_artist=3):
    chosen = []
    pool = list(ranked)

    while pool and len(chosen) < n:
        def adjusted(s):
            same = sum(c.genre == s.genre for c in chosen)
            return s.score - penalty * same

        best = max(pool, key=adjusted)
        pool.remove(best)
        if sum(c.artist == best.artist for c in chosen) < max_per_artist:
            chosen.append(best)

    return chosen
```

Twenty lines and a few microseconds. **The screen now has three Prateek Kuhad songs and seventeen other things**, including a When Chai Met Toast track that was ranked 31st and becomes Farhan's song of the year.

### Job 2: rules

Some things must happen regardless of any score, **and they belong in code where they can be read and audited:**

```python
def allowed(song, user, now):
    if not song.licensed_in(user.country):
        return False
    if song.explicit and user.is_minor:
        return False
    if song.id in user.hidden:
        return False
    if song.id in user.played_in_last(hours=3):
        return False
    return True
```

Licensing, age, *don't play this again* and *they just heard it.* **You don't want any of these learned probabilistically.**

This is also where business placements go, such as a promoted release in slot 6. **Cap them and label them**, because every one displaces something the user would have preferred.

### Job 3: exploration, and why it isn't optional

This is the deepest of the three. Follow what happens without it:

```
  the model shows songs it predicts Farhan likes
                    │
                    ▼
  Farhan can only play what is shown
                    │
                    ▼
  logs contain plays of those songs, and nothing else
                    │
                    ▼
  the model retrains on the logs, and becomes more
  certain that Farhan likes only those songs
                    │
                    └──────▶  repeat
```

After a year, Farhan's app plays them the same sixty songs, and the model has excellent metrics. **It is a feedback loop: the system is generating its own evidence.** The same loop concentrates plays on artists who are already popular, because a new artist is never shown and so can never produce the data that would justify showing them.

The countermeasure is to **deliberately spend a little.** Reserve a slot or two for songs the model is uncertain about:

```python
def with_exploration(screen, pool, slots=2, rng=random):
    uncertain = [s for s in pool if s.impressions < 500]
    for pos in rng.sample(range(8, len(screen)), slots):
        if uncertain:
            pick = uncertain.pop(rng.randrange(len(uncertain)))
            screen[pos] = pick.marked(explore=True)
    return screen
```

Note two choices: **it uses positions from 8 downward**, where a miss costs little, and it **marks** the picks, so they can be analysed separately. More refined versions use bandit algorithms to choose what to explore. The principle is the same.

### Job 4: freshness and fatigue

Two smaller ones that users notice immediately. **A new release from an artist they follow should appear today.** And **a song that has been shown five times and ignored five times should stop appearing**, which needs impression history as an input.

### Measure the list

Because the goals changed, so do the metrics. Alongside engagement, track:

| Metric | Watches for |
|---|---|
| Distinct artists per screen | Collapse into sameness |
| **Share of plays going to the top 1% of songs** | **Popularity feedback loop** |
| Share of plays that are first-ever plays of an artist | Whether discovery still happens |
| 30- and 90-day retention | Whether all of it is working |

A diversity change will often **cost a little engagement this week and help retention over months.** That is why a long-running holdout group is worth keeping.

### The whole answer, in one minute

> "With millions of items and about 100 ms, I'd use a funnel. Retrieval combines a two-tower embedding index with simple sources to get about a thousand candidates, optimised for recall. A light pre-ranker cuts to a few hundred. A multi-task ranker with fresh features predicts several outcomes, such as play, completion and skip, combined into one score with product weights. A final re-ranker enforces rules, diversifies and reserves exploration slots to counter feedback loops. Each stage has a candidate count, a latency budget and a fallback."

### Reading the diagram

The complete funnel: **user request, retrieval, pre-rank, ranker** with its **features, re-rank, feed of 20.** The callout says *give each stage a candidate count and a latency budget.* **Do it from memory, on paper: a number and a time beside every box.** Then delete the re-rank box and describe Farhan's screen a week later, and again a year later.

### What an interviewer will push on

*"Engagement is up, and you notice 80% of plays now go to 0.5% of the catalogue. Is that a problem, and what would you do?"* Probably: it suggests a popularity feedback loop, with risks to discovery, creators and long-term retention. I'd add exploration with an uncertainty-based policy, cap repetition in re-ranking, correct for exposure in training data and judge changes against a long-term holdout on retention as well as short-term engagement.

> **New words**
> - **Diversity (in ranking):** variety among the items in one result list.
> - **Maximal marginal relevance (MMR):** building a list by trading each item's relevance against its similarity to items already chosen.
> - **Feedback loop:** a cycle in which a model's outputs determine the data it is later trained on.

### Check yourself

**1. Where would you enforce "never recommend explicit songs to users under 18", and why not in the ranker?**
As a hard filter in code, in retrieval or re-ranking. A model gives probabilities and can't guarantee a rule.

**2. An exploration policy reduces plays per session by 1.5% in a two-week test. Would you remove it?**
Not on that alone. Its value is in data and long-term outcomes. Look at discovery, catalogue coverage and retention over a longer period, and tune how much is spent.

**3. Why penalise similarity during list construction instead of lowering those items' scores in the ranker?**
Similarity depends on what else is in the list, which is unknown when items are scored individually. It can only be computed while assembling the list.
