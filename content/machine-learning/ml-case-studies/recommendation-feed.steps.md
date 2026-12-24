## 1
### One more video

Imran drives an auto in Bengaluru. Between rides they open a short-video app, and it shows them someone restoring a rusted Bajaj scooter. They watch all 48 seconds. Then a cricket clip, which they skip. Then a man in Kerala explaining how a clutch works, **which they watch twice and send to their brother.**

They never searched for anything. **The app chose all of it, from 80 million videos, a few seconds before each one appeared.** This lesson designs the system that chooses.

The recommenders lesson in the *ML Systems* module covers the general funnel. This one is the case study: a full 45-minute answer for one product, including the parts that are specific to a video feed and the parts that are uncomfortable.

### Clarify

```
"How many users?"                    60M daily, peak 40k
                                     feed requests/s
"How big is the catalogue?"          80M videos,
                                     500k new per day
"How many per request?"              10
"Latency?"                           p95 under 200 ms
"Is there a follow graph?"           yes, but most viewing is
                                     from people you don't follow
"What are we optimising?"            ◀── the important one
```

### What are we optimising?

Spend a minute here, because this answer decides what the system becomes. Consider the candidates:

| If we maximise | The feed learns to show |
|---|---|
| **Clicks or plays** | Misleading openings. *"Wait for the end"* |
| **Watch time** | Whatever is hardest to put down, including at 2 am |
| **Likes and shares** | Outrage travels very well |
| **Whether people are glad they came, and come back next month** | **Things like the clutch video** |

The last row is what a company actually wants, **and it can't be a training label**, since you learn it weeks later and it can't be attributed to one video. So the standard arrangement has two levels:

```
LONG-TERM GOAL    90-day retention, satisfaction surveys
                  measured in experiments. decides what ships
                          ▲
                          │  chosen so that improving these
                          │  tends to improve that
SHORT-TERM        completion, shares, saves, quick skips,
PREDICTIONS       "not interested", reports
                  predicted per video. used to rank
```

Say this structure early. **It is the single most senior thing you can say in this interview**, and it sets up the multi-task model in step 3 and the feedback loops in step 6.

### Requirements

| Kind | Requirement |
|---|---|
| Functional | 10 personalised videos per request, endless scroll |
| Functional | **React within the session**: three skips should change what comes next |
| Functional | New videos from new creators must be able to get seen |
| Latency | 200 ms p95 for a page |
| Safety | Removed or policy-violating videos never appear |
| Availability | **A worse feed is fine. An empty feed isn't** |

### Size it

```
peak requests                   40,000 per second
catalogue                   80,000,000 videos

score everything?
  80M videos × 50 µs  =  over an hour per request

so: a funnel
  80M ──▶ 1,500 ──▶ 500 ──▶ 100 ──▶ 10
```

One line of arithmetic justifies the whole architecture. **You can't run a good model on 80 million items in 200 ms, so cheap stages narrow the field for expensive ones.**

And one more number, for storage:

```
embeddings: 80M × 128 dims × 1 byte  ≈ 10 GB
```

**The index of every video's vector fits in memory on one machine.** That tends to surprise people, and it makes the retrieval design simple.

### The outline

```
1. this: scope and objective
2. retrieval: 80M → 1,500, from several sources
3. ranking: pre-rank to 500, then a multi-task model
4. re-ranking: variety, rules, new creators
5. signals: how a watch event becomes a feature
6. training: and the feedback loop it creates
7. the session: reacting in seconds, and prefetching
8. not narrowing the world
```

### The budget

Write it now and fill it in as you go:

```
p95                                  200 ms
───────────────────────────────────────────
retrieval, sources in parallel        35 ms
feature fetch                         25 ms
pre-rank     1,500 → 500              15 ms
rank           500 → 100              55 ms
re-rank        100 →  10              10 ms
                                     ──────
                                     140 ms
network and headroom                  60 ms
```

### Reading the diagram

One box: a **viewer.** Everything in the lesson is drawn around this one person, and the last arrows will lead back to them, because **what Imran does with the feed becomes the data that builds the next feed.** Before reading on, write down three signals the app could observe about Imran that would tell you they liked the clutch video, and one that would tell you they were annoyed by the cricket clip.

### What an interviewer will push on

*"What would you optimise a video feed for?"* Ultimately long-term satisfaction, measured by retention and surveys in experiments. For ranking I'd predict several short-term outcomes, such as completion, shares, quick skips and reports, and combine them with weights chosen so that improvements move the long-term metric. Optimising watch time or clicks alone produces clickbait and compulsive content.

> **New words**
> - **Feed:** a continuously generated, ranked list of content for one user.
> - **Objective:** the quantity a system is designed to increase.
> - **Funnel:** a sequence of stages that each reduce the number of candidates and increase the effort spent per candidate.

### Check yourself

**1. A team optimises the ranker for total watch time and it rises 9%, while 30-day retention falls 2%. How would you read this?**
The model found content that holds attention now and leaves people less inclined to return. Watch time was a proxy and it has diverged from the goal. Don't ship, and revisit the objective.

**2. Why can't 90-day retention be used directly as the ranking model's label?**
It arrives months late and can't be attributed to any single video shown. It is used to evaluate experiments, while shorter-term outcomes train the model.

## 2
### 1,500 out of 80 million

The first stage has 35 milliseconds to go from 80 million videos to about 1,500. **Its job is recall: make sure the videos Imran would love are somewhere in the pile.** It may include plenty they wouldn't.

### No single source is enough

Ask what could make a video right for Imran at this moment, and you get several unrelated answers:

- **It matches their taste.** Vehicle repair, Kannada comedy
- **It is from someone they follow.** A mechanic in Mysuru posted this morning
- **Everyone in Bengaluru is watching it.** A flyover has flooded and there is footage
- **It is like the thing they just watched.** They finished a clutch video 20 seconds ago
- **It is brand new**, and nobody knows yet whether it is good

Each of those is found by a different method. **So retrieval is several small retrievers, run in parallel and merged.**

### The five sources

```
                 Imran opens the feed
                         │
    ┌─────────┬──────────┼──────────┬──────────┐
    ▼         ▼          ▼          ▼          ▼
 embedding  follows   trending   similar to   fresh
  nearest             in city    last watched  pool
   600       250        200         300        150
    └─────────┴──────────┼──────────┴──────────┘
                         ▼
              merge, dedupe, filter
                       ~1,500
```

| Source | How | Freshness | Weakness |
|---|---|---|---|
| **Embedding** | Nearest neighbours to Imran's taste vector | Index rebuilt hourly | Blind to what happened 5 minutes ago |
| **Follows** | Recent uploads by followed creators | Seconds | Only people they already know |
| **Trending** | Precomputed list per city and language | Minutes | Same for everyone nearby |
| **Similar to recent** | Neighbours of the last few videos watched | **Instant** | Narrows quickly if overused |
| **Fresh pool** | A sample of new uploads needing views | Seconds | Mostly not very good |

Look down the weakness column. **Each source's weakness is covered by another**, which is the argument for having several.

### The main one: embeddings

The workhorse deserves a paragraph of how. **A two-tower model learns a vector for every user and every video, such that a user is close to the videos they enjoy.** Video vectors are computed in advance and held in an approximate nearest-neighbour index. At request time:

```python
vec = await user_tower.embed(user_id, recent_watches)  # ~6 ms
ids = await ann.search(vec, k=600)                     # ~12 ms
```

The ranking-scale module has a full lesson on training this. For the case study, know two facts: **the item side is precomputed**, and **the user side includes recent behaviour**, so the query point moves as Imran watches.

### Run them together, and don't wait for stragglers

Five network calls in parallel take as long as the slowest. So give them a shared deadline, **and proceed with whatever has arrived:**

```python
async def retrieve(user, deadline=0.035):
    tasks = {name: asyncio.create_task(src(user))
             for name, src in SOURCES.items()}

    done, late = await asyncio.wait(tasks.values(), timeout=deadline)
    for t in late:
        t.cancel()

    pool = {}
    for name, t in tasks.items():
        if t in done and not t.exception():
            for video_id in t.result():
                pool.setdefault(video_id, []).append(name)
        else:
            metrics.increment("retrieval.miss", source=name)
    return pool
```

Two details. **A slow trending service costs Imran 200 trending candidates and nothing else.** And `pool` records *which* sources proposed each video, which is useful twice: it is a strong feature for the ranker (proposed by three sources is a good sign) and it lets you measure what each source contributes.

### Filter before spending anything

Some candidates must go before any model looks at them:

```python
def eligible(video, user, seen):
    return (
        video.status == "live"            # not removed
        and video.id not in seen          # not already shown
        and video.creator not in user.blocked
        and video.allowed_in(user.region)
    )
```

*Already shown* is the interesting one, at this scale. Imran may have seen 40,000 videos, and you don't want to fetch that list per request. **A Bloom filter per user answers "have they probably seen this?" in a few tens of kilobytes**, and its occasional false positive just means one good video is skipped, which is harmless.

Removal is the other. **A video taken down by moderation must stop appearing within seconds, and the index is rebuilt hourly**, so `status` is checked against a fresh set at request time and not against the index.

### New videos at 500,000 a day

A number from the clarifying questions comes due here. **Six new videos arrive every second, and none of them has any watch history**, so the embedding source can't place them well and trending can't see them. Without the fresh pool, a new creator's first upload would get zero views, forever.

So a new video is embedded from its **content**, frames, audio, caption and language, at upload time, and enters the fresh pool immediately. Step 4 guarantees it some exposure.

### How do you know retrieval is good?

Offline, with recall against what people went on to enjoy:

```
of videos Imran completed tomorrow,
what share was in today's 1,500?

all sources                      78%
without "similar to recent"      69%     worth keeping
without trending                 76%     modest
without embeddings               41%     the backbone
```

Removing one source at a time shows what each is worth, **which is how you decide where the next engineer-quarter goes.**

### Reading the diagram

A second box: **retrieval sources**, with an arrow from the viewer. It is drawn as one box and it is five things. **Name them from memory, and for each say which video in Imran's feed it might have produced**: the scooter restoration, the clutch explanation, a flooded flyover.

### What an interviewer will push on

*"How do you get candidates from a catalogue of 80 million videos in a few tens of milliseconds?"* Several retrievers in parallel under a shared deadline: ANN search over precomputed two-tower embeddings, followed creators, regional trending lists, neighbours of recently watched videos and a fresh pool for new uploads. I'd merge and dedupe, filter removed and already-seen items and measure each source's marginal recall.

> **New words**
> - **Retrieval source:** one independent method of proposing candidate items.
> - **Bloom filter:** a compact structure that answers set-membership queries with no false negatives and occasional false positives.
> - **Cold start:** the difficulty of recommending an item or serving a user with no interaction history.

### Check yourself

**1. The trending service starts taking 400 ms. What happens to the feed with the design above?**
It misses the deadline and is dropped from the merge. Users get a feed without trending candidates, at normal latency, and a metric records the misses.

**2. Why check whether a video has been removed at request time, when it was fine when the index was built?**
The index may be an hour old. A policy takedown has to take effect in seconds.

## 3
### Spending the model on the right 500

We have about 1,500 plausible videos and roughly 95 milliseconds for feature fetching and scoring. **Two stages use it: a light model to cut to 500, then the real ranker.**

### The light pass

The pre-ranker answers one crude question: **which thousand can we safely ignore?** It is a small model over features already in memory, such as source, popularity, language match and length, and it is trained to imitate the full ranker's scores.

```
1,500 videos × ~20 features × small model   ≈ 15 ms
keep the top 500
```

It exists for cost. **At 40,000 requests a second, not running the big model on 1,000 videos is 40 million big-model inferences a second that you don't buy.** It also serves as the fallback ordering if the big model times out.

### The real ranker: what it knows

Now 500 videos get proper attention. For each one, the model is given features from four places:

| About | Examples | Where it comes from |
|---|---|---|
| **Imran** | Languages, usual session length, skip rate | Feature store, refreshed daily |
| **The video** | Length, completion rate so far, share rate in the last hour | Feature store, **refreshed in minutes** |
| **Imran and this creator** | Watched 6 of this mechanic's last 8 videos | Feature store, refreshed in minutes |
| **Right now** | 3:40 pm, on 4G, **last five videos watched and skipped** | The request, **and seconds-fresh session state** |

That is the meaning of the box labelled **features, seconds fresh.** The bottom row is what makes the feed feel alive, and step 5 is how it gets there.

### The real ranker: what it predicts

One network, several outputs:

```
            features for (Imran, clutch video, now)
                            │
                    ┌───────┴───────┐
                    │ shared layers │
                    └───────┬───────┘
        ┌─────────┬─────────┼─────────┬──────────┐
        ▼         ▼         ▼         ▼          ▼
    complete    share      like    skip<3s   "not
                                             interested"
      0.71      0.09       0.22     0.08      0.004
```

This is a **multi-task** model. It predicts each outcome separately because **they mean different things and they disagree**: a video can have a high chance of a comment and a high chance of a report.

### The value function

To sort, the five numbers must become one. **A formula combines them, and it is where the product's values are written down:**

```python
WEIGHTS = {
    "complete":        1.0,
    "share":           4.0,
    "like":            1.5,
    "skip_fast":      -2.0,
    "not_interested": -25.0,
    "report":        -200.0,
}

def value(pred):
    return sum(w * pred[k] for k, w in WEIGHTS.items())
```

Work it for two videos:

```
                 complete share  like  skip  not_int report   value
clutch video       0.71   0.09   0.22  0.08  0.004   0.0002   +1.10
street fight       0.83   0.15   0.10  0.06  0.030   0.006    -0.49
```

Look at this closely. **The street fight video would be watched more and shared more. On watch time alone, it wins easily.** It loses because it is much more likely to make Imran tap *not interested* or report it, and those carry large negative weights.

That is the value function doing its job. A few properties worth saying aloud:

- **The weights are a product decision**, set by people and tuned in experiments against retention
- **They can change without retraining**, since they are applied after prediction
- **They are reviewable.** "Why does the feed show so many fight videos?" has an answer you can act on

### Length needs care

One video-specific trap. **A 9-second video is nearly always completed and a 3-minute one rarely is**, so raw completion probability makes the feed drift towards very short clips. The usual correction is to predict watch time *relative to what is typical for a video of that length*:

```
"how much more of this will Imran watch than an
 average viewer watches of a video this long?"
```

Mentioning this shows you have thought about video specifically.

### Make 55 milliseconds work

500 videos, a neural network, 40,000 requests a second. Three things make it fit:

1. **One batched call.** All 500 candidates go through the model together, on a GPU
2. **Compute the shared part once.** Imran's features and the session are identical for all 500 rows, so the user side of the network runs once
3. **Cache the item side.** The video's features and even its partial representation are the same for every viewer this minute

```python
async def rank(user, session, videos):
    u = model.encode_user(user, session)            # once
    v = await item_cache.get_many(videos)           # mostly hits
    preds = await model.score(u.expand(len(v)), v)  # one batch
    return sorted(videos, key=lambda x: -value(preds[x.id]))
```

### And if it times out

```python
try:
    async with asyncio.timeout(0.080):
        ranked = await rank(user, session, shortlist)
except TimeoutError:
    ranked = shortlist          # already in pre-ranker order
```

**Imran gets a slightly worse feed and never sees a spinner.** That was a requirement: a worse feed is fine and an empty one isn't.

### Calibration, briefly

A detail an interviewer may probe. **Because the value function adds probabilities with weights, the probabilities have to be roughly right in absolute terms.** If the report head says 0.006 when the true rate is 0.0006, the −200 weight is punishing ten times too hard. So calibration is monitored per head, and it matters more here than in a system that only sorts by one score.

### Reading the diagram

Three boxes have appeared: **pre-rank, → 500**, the **multi-task ranker, value function**, and **features, seconds fresh** feeding it from below. **Explain the parenthesis on the ranker to someone non-technical, using the two videos in the table.** Then say which single weight you would change if leadership wanted fewer fight videos, and whether that needs a retrain.

### What an interviewer will push on

*"How do you design the ranking model for a video feed?"* A light pre-ranker to about 500, then a multi-task network predicting completion adjusted for length, shares, likes, quick skips and negative feedback, combined by a weighted value function with strong penalties for reports. User computation is shared across candidates and scoring is batched, with a timeout that falls back to the pre-ranker's order.

> **New words**
> - **Value function:** a formula combining several predicted outcomes into one ranking score.
> - **Calibration:** agreement between predicted probabilities and observed frequencies.
> - **Feature store:** a system that serves precomputed model inputs with low latency and keeps them consistent with training.

### Check yourself

**1. Product wants to reduce videos that people later mark "not interested". What is the cheapest experiment?**
Increase the negative weight on that head in the value function and A/B test it. No retraining is needed.

**2. After launch, the feed drifts towards 10-second clips. What in the objective might cause this?**
Raw completion probability favours short videos, which are easier to finish. Predict watch time relative to what is normal for the length.

## 4
### A good ten

The ranker has ordered 100 videos for Imran by value. Here are the top ten, as they come out:

```
 1.  engine teardown        mechanic_mysuru    1.31
 2.  carburettor cleaning   mechanic_mysuru    1.28
 3.  clutch plates          mechanic_mysuru    1.24
 4.  brake shoes            mechanic_mysuru    1.22
 5.  scooter restoration    garage_diaries     1.19
 6.  chain tightening       mechanic_mysuru    1.18
 7.  spark plug check       mechanic_mysuru    1.15
 8.  bike restoration       garage_diaries     1.14
 9.  oil change             garage_diaries     1.11
10.  gearbox sound          mechanic_mysuru    1.09
```

**Every score is defensible and the page is awful.** Ten repair videos from two people. By the fourth one Imran is bored, and nothing in the list could tell us so, because **the ranker scored each video alone and boredom is a property of the sequence.**

The last stage exists for properties of the list. It has 10 milliseconds and it does three jobs.

### Job 1: rules that always hold

First, things that are not up for negotiation by any score:

- **No removed videos**, re-checked once more
- **Nothing age-restricted** for an account that may be a minor
- **Nothing the user has asked not to see**: a muted creator, a hidden topic
- **Sensitive categories** are not recommended to people who didn't seek them out

These are code, with tests. **You don't want "usually" for any of them.**

### Job 2: variety

Then build the page one slot at a time, **penalising each candidate for resembling what is already on it**, with hard caps as a backstop:

```python
def compose(ranked, n=10):
    page, pool = [], list(ranked)

    def adjusted(v):
        same_creator = sum(p.creator == v.creator for p in page)
        same_topic   = sum(p.topic   == v.topic   for p in page)
        return v.score - 0.25 * same_creator - 0.10 * same_topic

    while pool and len(page) < n:
        best = max(pool, key=adjusted)
        pool.remove(best)
        if count(page, creator=best.creator) >= 2:
            continue
        if count(page, topic=best.topic) >= 4:
            continue
        page.append(best)
    return page
```

Imran's page, afterwards:

```
 1.  engine teardown        mechanic_mysuru
 2.  scooter restoration    garage_diaries
 3.  Kannada standup        praveen_comedy
 4.  clutch plates          mechanic_mysuru
 5.  flyover flooding       blr_updates
 6.  bike restoration       garage_diaries
 7.  dosa cart, VV Puram    foodwalks
 8.  old Kannada song       retro_kannada
 9.  CNG conversion costs   auto_anna
10.  temple elephant bath   karnataka_daily
```

**Still clearly Imran's feed, and now something they would scroll.** And number 9, which was ranked 38th, is about converting an auto to CNG: probably the most useful video they will see this month.

### Job 3: give new creators a chance

The third job needs more explanation, because at first it looks like deliberately making the feed worse.

A man in Hubballi who repairs tractors uploads his first video today. It is excellent. **It has no views, so the model has no evidence about it, so it scores modestly, so it is never placed in a top ten, so it gets no views.** Follow that loop and the platform can only ever recommend people who are already popular. New creators give up, and in two years the catalogue is stale.

The only way out is to show the video to some people *before* we know it is good. So there is a **guaranteed trial**: every eligible new video gets a first batch of impressions, say 300, placed in front of viewers whose tastes roughly fit.

```python
def with_exploration(page, fresh, viewer, rng=random):
    if rng.random() > 0.30:              # on ~30% of pages
        return page
    fits = [v for v in fresh
            if v.impressions < 300 and topic_fit(v, viewer) > 0.5]
    if fits:
        slot = rng.randrange(5, len(page))   # never near the top
        page[slot] = rng.choice(fits).marked(explore=True)
    return page
```

After 300 impressions there is evidence. **If people finish it and share it, its features now say so and it competes on merit. If they skip it, it fades.**

### Can we afford that?

Do the arithmetic, since someone will ask:

```
new videos per day                         500,000
eligible after quality and safety checks   200,000
× 300 trial impressions                 60,000,000

total impressions per day            3,000,000,000
                                     ─────────────
cost of exploration                            2%
```

**Two per cent of impressions buys every eligible new creator a fair hearing.** That is a very good trade, and stating it as a budget is better than stating it as a principle.

Note the other choices in the code: it goes in the **lower half** of the page, where a miss costs less, it is **matched to plausible viewers** and it is **marked**, so these impressions can be analysed separately and excluded from measures of the ranker's accuracy.

### How do you tune penalties and caps?

The 0.25, the 0.10 and the cap of two were all invented. **They are tuned the same way as the value weights: in A/B tests.** And it is worth predicting the shape of the result, because it affects how the test is read:

| Change | Week 1 | Month 3 |
|---|---|---|
| More variety | Watch time down slightly | **Retention up** |
| Less variety | **Watch time up** | Retention down |

**A two-week test judged on watch time will vote against variety every single time.** That is why the long-term metric has to be the one that decides, and why a holdout group runs for months.

### Across pages, too

One refinement. The feed is endless, so page boundaries are invisible to Imran. **Capping two per creator per page still allows twenty from one creator in ten minutes.** So the counters are kept over the session, a small piece of state, and the penalties apply to the last 30 or so videos shown.

### Reading the diagram

A new box after the ranker: **re-rank, diversity · explore.** Take the two words and give the sentence for each that would persuade a sceptical product manager, **with a number in the second one.** Then delete the box and describe Imran's feed after a week, and the tractor mechanic's channel after a month.

### What an interviewer will push on

*"Why not just show the top ten by predicted score?"* Because items are scored independently and lists have properties of their own: the top ten is often near-duplicates from one creator. I'd compose the page with similarity penalties and per-creator and per-topic caps over the session, enforce hard rules in code and spend a bounded share of impressions, around 2%, on trials for new uploads, tuned against long-term retention.

> **New words**
> - **Re-ranking:** reordering a scored list to satisfy list-level objectives and rules.
> - **Exploration:** showing items whose value is uncertain in order to learn about them.
> - **Exploration budget:** the share of impressions set aside for exploration.

### Check yourself

**1. An experiment that removes the per-creator cap raises watch time 3% over two weeks. Would you ship?**
Not on that. Repetition often raises short-term watch time and lowers retention over months. Look at the long-term metric in a longer holdout.

**2. Why place exploration videos in slots 6 to 10 instead of slot 1?**
A poor video in the first slot costs much more, since it shapes whether the person keeps scrolling. Lower slots give the trial its impressions at lower risk.

## 5
### From a thumb to a feature

Imran watches the clutch video twice and shares it. **Ten seconds later they pull down for more.** For the next page to reflect what just happened, that share has to travel from their phone into the features the ranker reads, in less time than it takes to read this sentence.

This step follows that journey.

### What the app records

The client sends events as things happen, batched every second or two:

```json
{
  "user": 4418802,
  "session": "s_9f31",
  "events": [
    {"type": "impression", "video": 771203, "pos": 3, "t": 1797499201},
    {"type": "watch",      "video": 771203, "ms": 96400, "loops": 2},
    {"type": "share",      "video": 771203, "via": "whatsapp"}
  ]
}
```

Look at the first event. **We record that the video was shown, and in which position, even before we know what Imran did with it.** Without impressions you can't compute a rate, since *9,000 shares* means nothing until you know whether it was shown ten thousand times or ten million, and you can't build negative training examples.

*Impression* should mean **actually on screen**, and not merely sent to the phone. Videos that were prefetched and never reached are not evidence of anything.

### One stream, several readers

Events go onto a durable log, Kafka or similar. **From there, several consumers read the same events for different purposes and at different speeds:**

```
                 phone
                   │  events
                   ▼
              ┌─────────┐
              │  Kafka  │
              └────┬────┘
      ┌────────────┼─────────────┐
      ▼            ▼             ▼
   session      aggregates    data lake
   state        (stream job)  (raw, forever)
   seconds      ~1 minute     hours
      │            │             │
      ▼            ▼             ▼
  "Imran's     "this video's   training
   last 50"    share rate"     next model
```

**Three speeds, chosen by how quickly each use goes stale.**

### Speed 1: session state, in about a second

The most valuable features are about the last few minutes. They are kept as a short list per user in Redis, appended to as events arrive:

```python
async def on_watch(e):
    key = f"recent:{e.user}"
    entry = pack(e.video, e.topic, e.creator, e.ms, e.skipped)

    pipe = redis.pipeline()
    pipe.lpush(key, entry)
    pipe.ltrim(key, 0, 49)          # keep the last 50
    pipe.expire(key, 6 * 3600)
    await pipe.execute()
```

The next feed request reads it in one call. **The ranker sees: finished a clutch video twice and shared it, skipped two cricket clips.** No model was retrained and nothing was recomputed. The input changed, so the output changes.

### Speed 2: aggregates, in about a minute

Other features are about the video, across everybody. *Share rate in the last hour. Completion rate among Kannada speakers.* These need counting over millions of events, which is a job for a stream processor over time windows:

```sql
SELECT video_id,
       SUM(CASE WHEN type = 'share' THEN 1 ELSE 0 END) * 1.0
         / NULLIF(SUM(CASE WHEN type = 'impression'
                           THEN 1 ELSE 0 END), 0)  AS share_rate_1h,
       COUNT(*)                                    AS events_1h
FROM   events
GROUP  BY video_id,
          HOP(event_time, INTERVAL '1' MINUTE, INTERVAL '1' HOUR);
```

A one-hour window, recomputed every minute, written to the online feature store. **This is what lets the flooded-flyover video go from unknown to everywhere in Bengaluru within fifteen minutes of being posted.**

One statistical trap: **a video shown 3 times and shared once has a 33% share rate.** Smooth small counts towards the average, or every lucky new video will look like a sensation.

```python
def smoothed_rate(shares, impressions, prior=0.02, weight=200):
    return (shares + prior * weight) / (impressions + weight)

smoothed_rate(1, 3)        # 0.025  barely moves
smoothed_rate(900, 10000)  # 0.087  trusted
```

### Speed 3: everything, forever

The third consumer writes raw events to object storage. **This is the training data for every future model**, and the place to go when someone asks why the feed did something last Tuesday. Nobody reads it on the request path.

### Log what the model saw

One addition that is easy to skip and very expensive to retrofit. **When the feed is served, log the feature values that were used to rank it.**

```json
{"request": "r_71ab", "model": "feed-v42", "video": 771203,
 "pos": 3, "features": {"share_rate_1h": 0.087,
 "recent_topic_match": 0.91, "creator_affinity": 0.75}}
```

The reason is training–serving skew, from the feature store lesson. If training later recomputes `share_rate_1h`, it will get today's value, which **includes the shares that happened because we showed the video.** The model would be learning from the future. Joining outcomes to features *as served* avoids the problem entirely.

### How big is this?

```
3 billion impressions/day, ~4 events each  = 12B events/day
average                                    ≈ 140k events/s
peak                                       ≈ 450k events/s
× 300 bytes                                ≈ 3.6 TB/day raw
```

Large and ordinary for a Kafka deployment, partitioned by user id so that **one person's events stay in order.** Order matters: the session list should show the skip after the share if that is how it happened.

### When a part falls behind

Decide what each lag means:

| If this stalls | The feed | So |
|---|---|---|
| Session consumer | Stops reacting within the session | **Page someone.** It is very visible |
| Aggregate job | Trending freezes, new hits don't spread | Alert on feature age |
| Data lake writer | **No effect at all today** | Ticket. Kafka retention gives you days to fix it |

The feed itself keeps serving through all three, with staler inputs. **Nothing on the read path waits for any of these jobs.**

### Reading the diagram

Two new things: **impression + watch events**, fed by the viewer, and an arrow from there **back up into features.** That arrow closes the first loop in the picture. **Trace Imran's share along it and put a time on each hop.** Then say which of their next page's ten videos might be different because of it.

### What an interviewer will push on

*"A user skips three cooking videos in a row. How does the system know by their next request?"* Client events go to a log partitioned by user, and a consumer appends them to a per-user recent-activity list in a low-latency store within about a second. The next request reads that as ranking features. Item-level rates come from a windowed stream job in about a minute, raw events go to the lake for training and served feature values are logged to avoid skew.

> **New words**
> - **Impression:** a record that an item was actually displayed to a user.
> - **Stream processor:** a system that computes continuously over events as they arrive, such as Flink.
> - **Smoothing:** pulling a rate computed from few observations towards a prior value.

### Check yourself

**1. A video with 2 impressions and 2 shares is being recommended to millions. What is likely missing?**
Smoothing of the share rate. On raw counts it has a 100% rate. With a prior weighted by a couple of hundred impressions it would look ordinary until there was real evidence.

**2. Why partition the event stream by user id?**
So that one user's events are processed in order, which the per-user session state depends on.

## 6
### The model is writing its own textbook

Every night, the previous day's logs become training data and a new ranker is trained. **It is ordinary practice, and there is something strange about it that is worth stopping to look at.**

Where did the labels come from? From what Imran did with the videos they were shown. **And who chose the videos they were shown? Yesterday's model.**

### Watch it go wrong

Play it forward, with no precautions:

```
Week 1   Imran watches a few mechanic videos
         │
Week 2   the model shows more of them
         most of Imran's watches are now mechanic videos,
         because most of what they're SHOWN is
         │
Week 4   retrain. "Imran overwhelmingly watches mechanic videos"
         show even more
         │
Week 12  retrain. Imran's feed is 90% engine repair.
         the model is extremely confident
         Imran opens the app less and couldn't tell you why
```

At no point was there a bug. **Every retrain correctly fitted the data.** The data was increasingly a record of the model's own previous choices. This is a **feedback loop**, and it is the characteristic problem of recommender systems.

There are three distinct mechanisms inside it, and they have different fixes.

### Mechanism 1: you only learn about what you showed

Imran might love videos about cricket statistics. **They have never been shown one, so there is no row in the training data saying so, and there never will be.** Absence of evidence gets learned as evidence of absence.

The fix is **exploration**, which step 4 built for new videos and which applies to topics too. Reserve a small share of slots for things outside the model's current picture of this person, **and record that they were exploration and with what probability they were chosen:**

```json
{"video": 90211, "pos": 7, "explore": true, "propensity": 0.004}
```

That `propensity` field is valuable later. **Knowing how likely an item was to be shown lets training weight it correctly**, giving an outcome on a rarely shown item more weight, which is called inverse propensity weighting.

### Mechanism 2: position does some of the work

A video in slot 1 is watched far more than the same video in slot 9, **because it is in slot 1.** Train naively and the model learns that whatever it placed first was good, which confirms its own ordering.

```
same videos, randomly reordered for a small sample

slot   completion rate
  1        61%
  3        52%
  6        43%
  9        37%
```

That 24-point gap is position, since the videos were shuffled. The standard fix: **give position to the model as a feature during training, and set it to the same value for every candidate at serving time.**

```python
# training: the model may explain a watch by its slot
X_train["position"] = logs.position

# serving: judge every candidate as if it were in slot 1
X_serve["position"] = 1
```

The model learns to separate *this was watched because it was first* from *this was watched because it was good.* In larger systems it is often a separate small "bias tower". The idea is the same.

### Mechanism 3: popularity compounds

Videos that get shown gather engagement, engagement improves their features and better features get them shown more. **A video that was lucky in its first hour can beat a better one that wasn't, permanently.**

Partial fixes: smoothed rates, decay on old engagement, per-creator exposure caps and monitoring how concentrated impressions are becoming.

### The training job, with all three

```python
def build_examples(day):
    rows = join(
        served_logs(day),          # features AS SERVED
        outcomes(day),             # what the viewer did
        on=["request_id", "video_id"],
    )
    rows = rows[rows.impressed]            # only what was on screen
    rows["weight"] = np.where(
        rows.explore,
        np.minimum(1 / rows.propensity, 50),   # capped IPW
        1.0,
    )
    return rows                    # includes `position`
```

Each line corresponds to something above. **Features as served** prevents leakage, **impressed only** prevents treating unseen videos as rejected, **the weight** handles exploration and **position** stays in as a feature.

### Don't ship last night's model because it exists

A retrain that runs daily will one day produce something bad, from a logging bug or a strange holiday. **So promotion has gates**: offline metrics against the current model on held-out data, sanity checks on the score distribution and then a small share of live traffic before the rest. Rollback is pointing back at yesterday's version.

### How would you even notice the loop?

This is a good question to be asked, because **the usual dashboards look great while it happens.** Offline accuracy improves, precisely because the world is becoming easier to predict. So track things that the loop damages:

| Metric | Healthy | Loop tightening |
|---|---|---|
| Distinct topics per user per week | Stable | **Falling** |
| Share of impressions going to the top 1% of videos | Stable | **Rising** |
| New creators reaching 10k views in their first month | Stable | Falling |
| 90-day retention against a holdout | Flat or up | **Down, slowly** |

### Say which long-term metric the test holds

The callout on this step: **say which long-term metric the A/B test holds.** Concretely, an experiment on the feed should be written up like this before it starts:

```
change      raise weight on "share" from 4 to 6
ship if     90-day retention not down, measured against
            a 1% holdout that keeps the old weights
watch       topic diversity per user, report rate
short-term  watch time, for information only
```

Without that second line, **a sequence of individually positive two-week tests can walk the product somewhere nobody would have chosen.** Each step raised engagement a little. The holdout is what measures the sum.

### Reading the diagram

A **training** box has appeared, fed by the events. **You can now trace a complete circle: the ranker produces the page, the viewer acts on the page, the events train the ranker.** Draw it with your finger, and mark on it the three places where a correction is applied: exploration, position and the holdout.

### What an interviewer will push on

*"You retrain the ranker daily on its own logs. What could go wrong?"* A feedback loop: it only observes outcomes for items it chose to show, position inflates outcomes for items it ranked highly and popular items compound. I'd keep an exploration budget with logged propensities, model position explicitly, train on features as served, monitor diversity and concentration and judge changes against a long-running retention holdout.

> **New words**
> - **Feedback loop:** a cycle in which a model's outputs shape the data used to train its successors.
> - **Position bias:** higher engagement with an item caused by where it was displayed.
> - **Propensity:** the probability with which the system chose to show an item, logged to correct for selection.

### Check yourself

**1. Offline prediction accuracy has improved every month for a year and retention has declined. Is that contradictory?**
No. As a feedback loop narrows what is shown, behaviour becomes easier to predict, so accuracy rises while the product gets worse for users.

**2. Why set position to a constant at serving time after training with it?**
At serving time the position hasn't been decided yet. Scoring every candidate as if in the same slot compares them on their merits.

## 7
### Three skips

It is 9 pm. Imran's daughter has borrowed their phone for ten minutes and watched four videos about drawing horses. They take the phone back, and the next three videos are about drawing horses. **They skip all three, in six seconds.**

A feed that shows them a fourth is a feed that feels broken. **This step is about how fast the system can change its mind**, and about a piece of engineering that works directly against it.

### Why session intent is special

Imran's long-term profile says mechanics and Kannada comedy, built from a year of viewing. Their session says horses, built from the last ten minutes. **Their thumb says *not horses*, as of four seconds ago.**

Those are three timescales, and the most recent should be able to overrule the others quickly:

```
LONG TERM     months    mechanics, comedy          user embedding
SESSION       minutes   drawing, horses            last 50 events
RIGHT NOW     seconds   skipped 3 horses in 6 s    last 3 events  ◀── wins
```

### The mechanism is already built

Nothing new needs inventing, which is a nice property of the design so far. **Skips are events, events update the per-user list within a second and the next request reads it.** What matters is that the ranker is given the sequence itself and not only an average.

An average over the last 50 videos would barely move after three skips. **A sequence model reads them in order and can learn what a run of fast skips on one topic means**:

```
input to the ranker, newest first

  t-1   horse drawing    skipped  1.8 s
  t-2   horse drawing    skipped  2.1 s
  t-3   horse drawing    skipped  1.6 s
  t-4   horse drawing    watched  41 s
  t-5   horse drawing    watched  38 s
  ...
  t-12  CNG conversion   watched  72 s

→ P(skip<3s | next video is horse drawing) = 0.89
```

With `skip_fast` carrying a negative weight in the value function, horse videos drop out of the top of the ranking by themselves. The ranking-scale module has a lesson on sequential models.

### A cheap guard as well

Models are probabilistic, and this particular experience is annoying enough to deserve a deterministic backstop in the re-ranker. **Three fast skips on a topic suppresses it for the rest of the session:**

```python
def suppressed_topics(recent, window=8):
    fast = Counter(
        e.topic for e in recent[:window]
        if e.skipped and e.ms < 3000)
    return {t for t, n in fast.items() if n >= 3}
```

Note what it doesn't do. **It doesn't touch Imran's long-term profile.** Six seconds of skipping is strong evidence about tonight and weak evidence about their life. Tomorrow a horse video may be fine.

### Retrieval has to move too

A detail that is easy to miss. **If all 1,500 candidates were retrieved because of the horse videos, re-scoring them won't help.** So the retrieval sources read the same session state: *similar to recently watched* excludes skipped items as seeds, and the user tower takes recent positive watches as input, so the query vector itself shifts back towards mechanics.

### Now the thing working against you: prefetch

Here is the engineering tension. **Videos are big, and a feed only feels good if the next one plays the instant Imran swipes.** On 4G, starting a download at the moment of the swipe means a second of black screen. So the app fetches ahead.

How far ahead? Consider two choices:

```
PREFETCH 10

playing:  [horse]
waiting:  [horse][horse][horse][horse][horse][horse][horse][horse][horse][horse]
          Imran skips three.
          seven more are ALREADY ON THE PHONE, decided before
          we learned anything


PREFETCH 2

playing:  [horse]
waiting:  [horse][horse]
          Imran skips three. the app asks again.
          the next page is ranked WITH the skips
```

**Every prefetched video is a decision made early, with less information.** A deep buffer gives smooth playback and a feed that takes a minute to react. A shallow one reacts immediately and risks stalls.

### Say a number, and why

The callout on this step: **say how many videos you prefetch, and why not more.** A good answer separates two things that are often conflated, *how many are decided* and *how many are downloaded*:

| | Choice | Reason |
|---|---|---|
| **Ranked and sent** as ids | A page of 10 | One request is efficient |
| **Downloaded** in full | **Only the next 1** | Instant swipe |
| **Downloaded**, first 2 seconds only | The 2 after that | Fast starts, little waste |
| **Re-ranked** | After 3 fast skips, or every 5 videos | **Unplayed slots can still change** |

And the costs of going deeper, in numbers:

```
average video 6 MB. user swipes away after 4 of a page of 10

download all 10:     60 MB fetched, 36 MB never seen
download as above:  ~32 MB fetched,  ~8 MB never seen

× 3B impressions a day, CDN at ~₹1.5/GB
saving: of the order of crores per month
```

And for Imran specifically, **it is their mobile data.** On a prepaid plan of 1.5 GB a day, a feed that wastes half of it is a feed that gets uninstalled.

### Adapt it

The right depth depends on the connection, so the client decides:

```kotlin
fun prefetchPlan(net: Network): Plan = when {
    net.isDataSaver      -> Plan(full = 0, headSeconds = 2, heads = 1)
    net.isWifi           -> Plan(full = 2, headSeconds = 3, heads = 3)
    net.downlinkMbps > 5 -> Plan(full = 1, headSeconds = 2, heads = 2)
    else                 -> Plan(full = 1, headSeconds = 1, heads = 1)
}
```

### Invalidating what was sent

The last piece. After three fast skips, the client has seven ids it was told to play. **It asks the server for a new page, passing what has happened, and replaces the slots it hasn't started:**

```
POST /feed/next
{ "session": "s_9f31",
  "played":   [801, 802, 803],
  "skipped":  [801, 802, 803],
  "discard":  [804, 805, 806, 807, 808, 809, 810] }
```

Sending the skips in the request itself is a nice trick: **it removes the race with the event pipeline.** Even if Kafka is two seconds behind, the ranker for this request knows.

### Reading the diagram

The boxes are all the same as in the last step. **This step is about the speed of one loop through them: viewer, events, features, ranker, viewer.** Time it for Imran's third skip. Then find the thing that isn't on the diagram at all and that could make the whole loop irrelevant for a minute. (It lives on the phone.)

### What an interviewer will push on

*"A user's interest changes mid-session. How quickly does your feed adapt, and what limits it?"* Recent events reach ranking features in about a second, and I'd pass the latest skips in the next-page request to avoid even that delay. The ranker reads the recent sequence and a rule suppresses a topic after repeated fast skips. The main limit is client prefetch, so I'd download only one video fully, partial heads for two more and allow unplayed slots to be re-ranked.

> **New words**
> - **Session:** one continuous period of use of the app.
> - **Sequence model:** a model that takes an ordered history of events as input.
> - **Prefetch:** downloading content before the user asks for it.

### Check yourself

**1. After increasing prefetch to 10 videos for smoother playback, "not interested" taps rise. Why might that be?**
The feed now takes much longer to react to skips, because many upcoming videos were chosen and downloaded before the user's reaction was known.

**2. Should three fast skips on a topic permanently lower that topic in the user's profile?**
No. It is strong evidence about the current session and weak evidence about lasting taste. Suppress it for the session and let the long-term profile move slowly.

## 8
### The rabbit hole

One last user. **Rohan is 19, and three weeks ago a relationship ended.** One night they watched a sad video about loneliness to the end. The feed noticed. It showed another, which they also finished. It showed more.

Three weeks later, at 2 am, **nine out of ten videos in their feed are about being alone and there being no point.** Every component in this lesson is working as designed. Completion predictions are accurate. Watch time is up. Their session length has doubled. On the dashboard, Rohan is a success story.

This step is here because a feed for millions of people will have many Rohans in it, **and because an interviewer for a senior role will want to know whether you would have noticed.**

### Why the system does this

It follows from things we built, and it is important to see that it needs no malice and no bug:

```
watches one        ──▶  completion predicted high
      ▲                          │
      │                          ▼
less else is shown  ◀──  ranked higher, shown more
      │                          │
      ▼                          ▼
profile narrows     ◀──  watches it, because it's there
```

**It is the feedback loop from step 6, acting on a person instead of on a metric.** And the signal we train on, *did they keep watching?*, can't distinguish *this helped me* from *I couldn't stop.*

The same shape produces milder and far more common versions: a feed that becomes only political anger, only diet content for a teenage girl or only get-rich-quick trading videos for someone in debt.

### Four things the design does about it

**1. Caps on concentration, over the session and the week.** The re-ranker already limits creators and topics per page. Extend it in time, with tighter limits for categories that are fine occasionally and harmful in bulk:

```python
CAPS = {                        # max share of last 100 videos
    "default":          0.40,
    "extreme_dieting":  0.03,
    "sadness_despair":  0.05,
    "gambling_trading": 0.05,
    "self_harm":        0.00,   # never recommended
}
```

A classifier assigns the categories. The list and the numbers are owned jointly with a trust and safety team, informed by clinical advice where it applies.

**2. Different handling for the dangerous end.** Content about self-harm or suicide is **not a ranking problem.** It is removed or withheld by moderation, and signs that a user is seeking it lead to support resources, such as Tele MANAS on 14416 in India, shown plainly, instead of to more videos.

**3. Deliberate breadth.** The exploration budget also serves this purpose. **For a user whose topic diversity has collapsed, increase the share of slots given to other things they have enjoyed in the past.** For Rohan that might be the football clips and the cooking videos from two months ago.

```python
def breadth_slots(user):
    now, before = user.topic_entropy_7d, user.topic_entropy_90d
    if now < 0.5 * before:
        return 3          # of 10, from their older interests
    return 1
```

**4. Controls that work.** *Not interested*, *show me less of this* and *reset my recommendations*, each with a large and visible effect. And for accounts of minors, stricter caps, no autoplay past a time limit and break reminders on by default.

### Negative feedback has to outweigh completion

This connects back to the value function. **If a user taps *not interested* once and watches the next one anyway, a naive system reads the watch and ignores the tap.** An explicit statement of what someone wants should dominate what their attention did at 2 am. That is why the weight on it was −25 against +1 for a completion, and why it also feeds a suppression rule.

### Name the metric

The callout on this step: **name the metric that would tell you the feed is harming people.** It is a good discipline, because *we care about wellbeing* is unfalsifiable and a metric isn't. A workable set:

| Metric | What a bad movement suggests |
|---|---|
| **Share of users for whom one sensitive category exceeds X% of their week** | Rabbit holes are forming |
| **Survey: "Was your time on the app today well spent?"**, asked of a random sample | Engagement and value are diverging |
| Sessions over 3 hours ending after 2 am, among under-25s | Compulsive use |
| "Not interested" and report rate per 1,000 impressions | The feed is pushing things people reject |
| Median topic diversity per user | General narrowing |

The first is the direct one. **Put it on the same dashboard as watch time, and make it a guardrail that can block a launch.** A change that raises retention by 1% and doubles the number of users whose feed is more than a third despair doesn't ship.

### In the launch rule

Which makes the experiment template from step 6 complete:

```
change      new sequence model in the ranker
ship if     90-day retention not down
            AND users over any sensitive-category cap: not up
            AND "time well spent" survey: not down
            AND report rate: not up
short-term  watch time, for information only
```

### Is this the engineer's job?

It is fair to ask whether any of this belongs in a system design answer. **It does, for the same reason rate limiting belongs in an API design.** The system has a predictable failure mode at scale, the failure has a mechanism, the mechanism has mitigations and the mitigations need components, data and metrics that are very hard to add afterwards. Raising it unprompted, briefly and concretely, is a strong signal.

Where the line sits between respecting what an adult chooses to watch and protecting them from a loop is a real question on which reasonable people differ. **The design's job is to make that a setting someone decides deliberately, instead of a side effect of maximising completion.**

### The whole answer, in one minute

> "I'd build a funnel: several retrieval sources in parallel to about 1,500 candidates, a light pre-ranker to 500, then a multi-task ranker whose predictions are combined by a value function with heavy weights on negative feedback. A re-ranker enforces rules, variety and a 2% exploration budget for new uploads. Events update session features in seconds and train the next model, with corrections for position and selection. Client prefetch is shallow so the feed can react. Launches are judged against a long-term retention holdout, with guardrails on diversity and on harmful concentration."

### Reading the diagram

The whole system, with both loops closed. **Do a final pass: cover it and redraw it from memory, with the latency beside each stage.** Then answer for Rohan. Which box contains the caps, which contains the signal that started the problem and which metric, on which dashboard, would have told someone in week one instead of week three?

### What an interviewer will push on

*"Your feed maximises engagement very effectively. What could go wrong for users, and what would you build?"* Feedback loops can concentrate someone's feed on harmful or distressing content, because completion can't distinguish value from compulsion. I'd cap sensitive categories over time windows, keep self-harm content out of recommendations entirely with support resources instead, weight explicit negative feedback heavily, restore breadth when a user's diversity collapses and track harmful concentration as a launch-blocking guardrail.

> **New words**
> - **Guardrail metric:** a metric that must not worsen for a change to launch, whatever happens to the primary metric.
> - **Topic diversity (entropy):** a measure of how evenly a user's viewing is spread across topics.

### Check yourself

**1. A new ranker improves 90-day retention by 1.2% and doubles the share of teenage users whose feed is over 20% extreme dieting content. Ship?**
No. It breaks a harm guardrail. Fix the concentration, with caps or objective changes, and re-test.

**2. Why is watch time a particularly poor signal for detecting this kind of harm?**
It rises as the problem gets worse. Someone stuck in a loop of distressing content often watches more, so the primary engagement metric reports success.

**3. A user taps "not interested" on a gambling video and then watches two more that autoplay. What should the system conclude?**
The explicit signal should dominate. Suppress the category for them. Passive completion after an explicit rejection is weak evidence that they want more.
