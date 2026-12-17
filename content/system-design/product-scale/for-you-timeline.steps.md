## 1
### Two kinds of feed

Open a social app from 2010 and the home screen answered a simple question: **what have the people I follow posted, newest first?** You designed that in the news feed lesson.

Open X today on the **For You** tab and it answers a much harder one: **of everything posted by anybody, what are the best thirty things to show this person right now?**

Kavya opens the app in Bengaluru. In her first screen there is:

- a post from her college friend, **whom she follows**, from 20 minutes ago
- a thread about Postgres from an engineer in Brazil, **whom she has never heard of**
- a photo of the rain outside her own city, **from a stranger**, posted 6 minutes ago

Two of the three came from accounts she does not follow. **Nobody asked for them. The system decided.**

### Why this is hard

Count what "of everything" means:

```
posts created per day              500,000,000
people opening the app             250,000,000 a day
feed requests at peak              ~100,000 per second
time allowed per request           ~300 ms
```

A good ranking model needs perhaps **1 ms of compute to score one post for one person.** Scoring every post from the last day, for Kavya alone, would take:

```
500,000,000 posts × 1 ms  =  about 6 days
```

We have 300 milliseconds. **So the central problem of the design is to look at almost nothing and still find the best things.**

### The answer is a funnel

You have met this shape in search. Use cheap methods to get from millions to a thousand, and the expensive method only on the thousand.

```
everything            500,000,000
      │  candidate sources: cheap
      ▼
plausible                   1,500
      │  filters: cheaper still
      ▼
allowed                     1,000
      │  ranking model: expensive
      ▼
scored and ordered          1,000
      │  diversity, safety
      ▼
shown                          30
```

Each stage sees far fewer items than the one before and can afford to spend far more on each. **That sentence is the architecture**, and the remaining steps fill in one stage at a time:

| Stage | Step |
|---|---|
| Who is asking? | 2 |
| Candidates from people she follows, **in-network** | 3 |
| Candidates from people she doesn't, **out-of-network** | 4 |
| Scoring them | 5 |
| Removing what must not be shown | 6 |
| Surviving when a stage is slow | 7 |
| Changing it without doing harm | 8 |

### Who coordinates

One service owns a request from start to finish. It calls the sources in parallel, applies the filters, calls the ranker and assembles the screen. X calls theirs the **home mixer**, and that is the box name we will use.

It holds no data of its own. **It is the conductor**: it knows the order of the stages, their deadlines and what to do when one fails.

### Requirements, stated

For an interview, write these down first:

- **Latency**: a full feed in a few hundred milliseconds
- **Freshness**: a post from two minutes ago can appear
- **Personal**: two people get different feeds
- **Safe**: blocked accounts and removed posts never appear
- **Available**: a worse feed is acceptable. **An empty one is not**

The last is a design constraint and not a slogan. It decides most of step 7.

### Reading the diagram

Two boxes: the **app** and a **home mixer** marked *pipeline*, with one arrow between them. Kavya pulls to refresh, and that arrow fires. Everything added in the coming steps is something the mixer calls **before it is allowed to answer her**, within 300 ms.

### What an interviewer will push on

*"Design the For You feed."* State the core constraint first: hundreds of millions of candidate posts and a few hundred milliseconds. Propose a multi-stage pipeline: cheap candidate generation from followed and unfollowed sources, filtering, a heavy ranker on about a thousand candidates and final rules, with candidate counts at each stage.

> **New words**
> - **Candidate:** an item that might be shown and is passed on for further evaluation.
> - **In-network / out-of-network:** posts from accounts the user follows / from accounts they don't.
> - **Mixer:** the service that orchestrates the stages of a feed request and combines their results.

### Check yourself

**1. A ranking model takes 1 ms per post and the budget allows 500 ms of scoring on one core. Why can't it be run on all posts from the last day?**
It could score 500 posts, and there are hundreds of millions. Cheaper stages must first reduce the candidates to a small number.

**2. What is the difference between an in-network and an out-of-network candidate?**
An in-network post is from an account the user follows. An out-of-network post is from one they don't, and was found by some other method.

## 2
### Before finding anything, know who is asking

Kavya pulls to refresh. The request that arrives at the mixer contains almost nothing:

```json
{ "user_id": 88123, "device": "android", "locale": "en-IN" }
```

Nothing can be personalised from that. So the first thing the mixer does is **gather what is known about her.** This is called **hydration**, filling out a thin request with data.

### What it needs

Three groups of things, and each is used by a later stage:

**1. Her relationships.**

```
follows   [ 412 account ids ]
blocked   [ 3 ]
muted     [ 17 accounts, words: "ipl spoilers" ]
```

*Used by:* the in-network source, to know whose posts to fetch, and the filters, to know whose to remove.

**2. What she has done recently.**

```
10:41  liked     post 7712   (databases)
10:39  replied   post 6530   (bangalore traffic)
10:36  dwelled   post 9001   for 41 s   (cricket)
10:36  hid       post 9004   (crypto)
```

*Used by:* retrieval, to find similar things, and the ranker, **for which this is the most valuable input there is.** What she did four minutes ago says more about what she wants now than anything she did last year. Notice that the list includes a *hide*. **Negative actions matter as much as positive ones.**

**3. What she has already been shown.**

```
seen in the last day   [ 7712, 6530, 9001, 9004, … 600 ids ]
```

*Used by:* the filters. Few things make a feed feel broken as quickly as **seeing the same post again on every refresh.**

### Fetch it all at once

These live in three different stores. Look at the difference between asking one after another and asking together:

```
sequential   follows 15 ms ─▶ actions 20 ms ─▶ seen 10 ms     =  45 ms
parallel     follows 15 ms ┐
             actions 20 ms ├─────────────────────────────     =  20 ms
             seen    10 ms ┘
```

```python
async def hydrate(user_id: int) -> Context:
    follows, actions, seen = await asyncio.gather(
        graph.follows(user_id),
        history.recent_actions(user_id, limit=200),
        history.recently_shown(user_id, hours=24),
    )
    return Context(user_id, follows, actions, seen)
```

With a total budget of 300 ms, saving 25 ms is worth having. **The latency of parallel calls is that of the slowest one**, so the general rule for the mixer is: anything that does not depend on something else starts immediately.

### A budget for the whole request

It helps to write down where the 300 ms goes, now, before adding stages:

| Stage | Budget |
|---|---:|
| Hydrate context | 25 ms |
| Candidate sources, in parallel | 60 ms |
| Filters | 10 ms |
| Ranking | 130 ms |
| Visibility and assembly | 40 ms |
| Network and slack | 35 ms |
| **Total** | **300 ms** |

Doing this unprompted in an interview is very effective. It turns "it should be fast" into something you can reason with, **and it tells you which stage you cannot afford to make sequential.**

### How fresh must each be?

The three kinds of context have very different requirements, and it affects how they are stored:

- **Follows** change a few times a week. **Cache them** freely
- **Blocks** change rarely, **and must take effect immediately.** If Kavya blocks someone and they appear in her next refresh, that is a serious failure. Read these strongly, or invalidate on write
- **Recent actions** must include **the like from ten seconds ago**, because that is the point of them. They are written to a low-latency store as they happen, and not by a nightly job
- **Seen ids** can be approximate. A **Bloom filter** works well: a compact structure that answers "have we shown this?" with occasional false yeses. A false yes hides one post she would have seen, which nobody will ever notice

### "Shown" has to be recorded

One detail that is easy to forget. The seen list only exists if **something writes to it.** When a feed is returned, the client reports which posts actually appeared on screen, and those ids are appended. Posts that were returned and never scrolled to should remain eligible.

### Reading the diagram

A new box: **follows + history**, with an arrow from the mixer labelled *hydrate.* Kavya blocks an account and pulls to refresh two seconds later. Which box must already know, and what would have to be true of its cache?

### What an interviewer will push on

*"What data do you need before you can generate candidates?"* The viewer's follows, blocks and mutes, their recent positive and negative actions and the ids already shown. I'd fetch them in parallel, keep recent actions near real time since they drive relevance, and treat blocks as needing immediate consistency.

> **New words**
> - **Hydration:** loading additional data needed to process a request, given only identifiers.
> - **Latency budget:** an allocation of the total allowed response time across stages.
> - **Bloom filter:** a compact set representation that can give false positives and no false negatives.

### Check yourself

**1. Three independent lookups take 15, 20 and 10 ms. How long does hydration take if they run in parallel?**
About 20 ms, the time of the slowest.

**2. Which needs stronger consistency: the list of accounts a user follows or the list they have blocked?**
The blocked list. Showing content from someone just blocked is a serious failure, while a follow appearing a minute late is harmless.

## 3
### Posts from people she follows

Kavya follows 412 accounts. The first candidate source must answer: **what have those 412 posted recently?**

### You have seen two answers to this

The news feed lesson compared them.

**Push**, or fan-out on write: when someone posts, copy the post id into the inbox of each follower. Reading a feed is then one lookup.

**Pull**, or fan-out on read: store each post once, and at read time go and gather from the followed accounts.

The news feed lesson chose push for most accounts, with pull for celebrities. **For a ranked feed, the balance changes**, and it is worth seeing why.

- **Push does a huge amount of work for feeds that are never opened.** A post by someone with 20 million followers is 20 million writes, many to people who will not open the app today
- **In a ranked feed, a precomputed inbox is not the answer anyway.** It is only a list of candidates, to be merged with others and re-ordered by the model on every request
- **Deletes and blocks must chase the copies**

### So pull, but make pulling very fast

The idea: keep **all recent posts in memory, indexed by author.** X has described a system of this kind, called **Thunder.**

```
in-memory store: author id → that author's recent posts, newest first

  4412  →  [ (p91, 10:42), (p88, 10:15), (p71, 08:03) ]
  8120  →  [ (p93, 10:44) ]
  9917  →  [ (p90, 10:39), (p85, 09:58), … ]
  ...
```

Kavya's request becomes: **412 lookups in a hash map, and a merge.**

```python
def in_network(follows, limit=600, max_age=hours(48)):
    cutoff = now() - max_age
    heap = []
    for author in follows:
        for post in store.recent(author)[:20]:   # newest 20 each
            if post.created < cutoff:
                break                            # the rest are older
            heapq.heappush(heap, (post.created, post.id))
            if len(heap) > limit:
                heapq.heappop(heap)              # drop the oldest
    return [pid for _, pid in heap]
```

In memory, that is **a few milliseconds.** Network round trips and disk were what made pull slow, and both are gone.

### Does it fit in memory?

Always check.

```
posts per day                500,000,000
kept                         48 hours            →  1 billion posts
per entry                    id, author, time, flags: ~40 bytes
                                                 →  40 GB
```

**Forty gigabytes.** That fits on one large server. It is sharded by author over a number of machines and replicated, for throughput and safety, and the text and media of the posts live elsewhere. **This is an index of who posted what, when.** It is the number that makes the design reasonable, so it is worth saying aloud.

### Keeping it current

New posts arrive on a stream, such as Kafka. Each shard of the store consumes the stream and inserts.

```
user posts ──▶ posts database ──▶ stream ──▶ in-memory store
                                             (searchable in ~1 s)
```

```python
for event in stream.consume("posts"):
    if event.kind == "created":
        store.prepend(event.author, event.id, event.time)
    elif event.kind == "deleted":
        store.remove(event.author, event.id)
```

A restarted machine rebuilds itself **by replaying the last 48 hours of the stream.** It needs no disk of its own.

### Compare the costs directly

| | Push to inboxes | **Pull from memory** |
|---|---|---|
| A post by someone with 20M followers | **20 million writes** | **One insert** |
| A feed request | One read | ~400 in-memory lookups |
| Work for users who never open the app | **All of it** | **None** |
| A deleted post | Chase millions of copies | Remove one entry |
| A newly followed account | Backfill the inbox | **Works on the next request** |
| Celebrity special case | Required | **None** |

The last row is pleasant: **the hybrid logic disappears**, because a celebrity is just another key in the map. The price is more work per read, which is affordable only because the reads are from memory.

### Which to say in an interview

Both are correct answers to different products. A good sentence: *"For a chronological feed I'd fan out on write. For a ranked feed, where candidates are re-scored per request anyway and reads can be served from an in-memory index of recent posts, I'd pull."* **Tying the choice to the product is the point.**

### Reading the diagram

New boxes: **recent posts**, *in memory, by author*, fed by **new posts**, with an arrow from the mixer labelled *in-network.* The change is marked **+ in-memory in-network store.** Kavya's friend posts at 10:44. Trace the post to the store, and then trace her 10:45 refresh to it. **How many writes happened on her behalf?** None.

### What an interviewer will push on

*"Would you use fan-out on write or on read for the in-network part?"* On read, from an in-memory index of the last couple of days of posts keyed by author. Candidates are re-ranked per request anyway, it avoids millions of writes for large accounts and work for inactive users, and the index is only tens of gigabytes.

> **New words**
> - **Fan-out on write / on read:** copying a post to followers' inboxes when it is created / gathering posts from followed accounts when a feed is requested.

### Check yourself

**1. An account with 5 million followers posts. How many writes does the in-memory pull design need?**
One insert into the store, per replica.

**2. Why is it feasible to keep the index for this in memory?**
It holds only ids, authors and timestamps for the last day or two, which is on the order of tens of gigabytes. Text and media are stored elsewhere.

## 4
### The thread from Brazil

The second source has a harder job. Kavya should see that excellent Postgres thread by an engineer in São Paulo. **She does not follow them. Nobody she follows has shared it. There is no edge in any graph that leads to it.**

How do you find a needle like that in 500 million posts, in 50 milliseconds?

### Put people and posts on the same map

The idea is **embeddings.** An embedding turns something into a list of numbers, a point in space, **arranged so that similar things are close together.**

Imagine for a moment that there were only two numbers. Horizontal is *how technical*, vertical is *how much about sport.*

```
        sport
          ▲
          │   • IPL memes
          │       • cricket stats
          │
          │              • fantasy cricket app launch
          │
          │  • rain photos
          │                      • Postgres thread
          │                    ★ KAVYA    • Rust release notes
          └──────────────────────────────▶  technical
```

Posts have positions. **And so does Kavya**, computed from what she likes, replies to and lingers on. She sits among the technical posts.

Now the question *"what would Kavya like?"* has become a geometric one:

> **Which posts are nearest to the star?**

The Postgres thread is right next to her. It does not matter that it is from Brazil, or that she has no connection to its author. **Real embeddings have a hundred or so dimensions and no labels on the axes, and the idea is exactly this.**

### Where the positions come from

Two neural networks, trained together. This is called a **two-tower model.**

```
     user tower                     post tower

  her recent actions             the post's text,
  who she follows                author, topic,
  language, time of day          early engagement
         │                              │
         ▼                              ▼
   [0.12, -0.83, 0.40, …]        [0.10, -0.79, 0.44, …]
      user vector                   post vector
         └──────────  similarity  ──────┘
```

They are trained on history: **when a person engaged with a post, pull their two vectors closer. When they were shown it and scrolled past, push them apart.** After billions of examples, nearness means "likely to engage".

The separation into two towers is what makes it fast. **A post's vector does not depend on who is looking**, so it can be computed once, when the post is created, and stored.

### At request time

```python
def out_of_network(ctx, k=900):
    user_vec = user_tower(ctx.features)            # once, ~5 ms
    return ann_index.search(user_vec, k=k)         # ~20 ms
```

Two steps: compute her vector, and search for the nearest post vectors.

### Searching a hundred million points

Comparing her vector with every post vector would be far too slow. So the post vectors are held in an **approximate nearest neighbour** index, ANN, which finds *almost* the nearest points by looking at a tiny fraction of them.

One common structure, HNSW, works like travelling to an address. Take a motorway to the right city, then main roads to the right area, then streets to the right door. **Each layer narrows the search, and only a few thousand vectors are ever compared.**

"Approximate" means that it sometimes misses the 40th best post and returns the 1,001st. **For candidate generation this hardly matters**, since a ranker will re-order everything anyway. Trading a little recall for a thousandfold speedup is exactly right here.

### Keeping it fresh

A rain photo posted six minutes ago must be findable. So new posts are **embedded as they arrive, from the stream, and inserted into the index within seconds**, and posts older than a couple of days are removed. That is the *embed* arrow in the diagram.

### The cold start problem

A question that nearly always follows. **What about a brand new user**, with no actions, so no meaningful position? And a brand new post, with no engagement?

- **New user**: fall back on what is known, language, location and the topics chosen at signup, plus posts that are popular with similar people. **Their vector becomes useful within a session or two**
- **New post**: its text and author already give a reasonable position. Then give it **a little exploratory exposure**, to a small audience, and let their reactions decide whether it spreads

### Why keep both sources?

If embeddings are so good, why not drop the in-network source? Because **following someone is an explicit statement.** Kavya wants to see her friend's post about their new job, however average it looks to a model. Typical feeds mix the two roughly half and half, **and each source covers the other's blind spot.**

### Reading the diagram

A new box: **retrieval, two-tower**, with *out-of-network* from the mixer and *embed* from the new posts. Note that new posts now flow to **two** places. Trace the Brazilian thread: from the moment it is written to the moment it is one of Kavya's candidates.

### What an interviewer will push on

*"How do you recommend posts from accounts the user doesn't follow?"* A two-tower model embeds users and posts into the same space, post vectors are computed on ingest and held in an ANN index and at request time I compute the user vector and fetch the nearest few hundred posts. Mention freshness of the index and cold start.

> **New words**
> - **Embedding:** a vector of numbers representing an item, placed so that similar items are close together.
> - **Two-tower model:** a model with separate networks for users and items, trained so matching pairs have similar vectors.
> - **ANN:** approximate nearest neighbour search.

### Check yourself

**1. Why is it useful that the post tower doesn't take the viewer as input?**
A post's vector can be computed once and indexed, so a request only computes the user vector and performs a search.

**2. An ANN index misses 5% of the true nearest posts. Why is that usually acceptable here?**
This stage only produces candidates for a later ranker, and there are many good candidates. The speedup is worth far more than the missed few.

## 5
### 1,500 candidates and 30 slots

The two sources have returned about 1,500 posts, and cheap filters have cut that to 1,000. **Now order them.** This is where most of the compute is spent, and where the product's character is decided.

### "Which will she like?" is the wrong question

The naive version trains a model to predict the probability that Kavya presses Like, and sorts by it.

Think about what that feed becomes. **It fills with things that are easy to like**: puppies, platitudes and jokes. The careful Postgres thread that she would read for three minutes and bookmark scores poorly. Worse, a post designed to enrage may earn plenty of engagement and leave her feeling bad about having opened the app.

A single action is a poor stand-in for value.

### Predict many things

So the model predicts **the probability of each of a number of reactions**, for this viewer and this post. One model, many outputs.

```
post: "Postgres thread" , viewer: Kavya

  like it              0.21
  reply                0.04
  repost               0.06
  read for > 30 s      0.58
  open the profile     0.09
  "not interested"     0.01
  mute or block        0.001
  report               0.0002
```

```
post: "Outrage bait" , viewer: Kavya

  like it              0.12
  reply                0.19
  repost               0.05
  read for > 30 s      0.22
  open the profile     0.04
  "not interested"     0.17
  mute or block        0.06
  report               0.02
```

### Then combine them with weights

Each prediction is multiplied by how much that outcome is worth, **including negative values for outcomes we want to avoid**, and added up.

```python
WEIGHTS = {
    "like":            1,
    "reply":          10,
    "repost":          3,
    "dwell_30s":       4,
    "profile_open":    2,
    "not_interested": -40,
    "mute_block":    -150,
    "report":        -400,
}

def score(p: dict) -> float:
    return sum(WEIGHTS[k] * p[k] for k in WEIGHTS)
```

Work both posts through it:

| | Postgres thread | Outrage bait |
|---|---:|---:|
| like | 0.21 | 0.12 |
| reply | 0.40 | **1.90** |
| repost | 0.18 | 0.15 |
| dwell | **2.32** | 0.88 |
| profile | 0.18 | 0.08 |
| not interested | −0.40 | **−6.80** |
| mute or block | −0.15 | **−9.00** |
| report | −0.08 | **−8.00** |
| **Score** | **+2.66** | **−20.67** |

Look at the reply row. **The bait would have won on replies.** It loses because of what else is predicted to happen. The negative terms are doing the most important work in the formula.

And notice where the product's values now live: **in the weights.** Changing `reply` from 10 to 30 would visibly change what a country reads tomorrow morning. Step 8 comes back to that.

### Then a few rules on top

Sorting purely by score still makes a bad screen. If Kavya is in a cricket mood, **the top ten might be ten posts about the same match, six from one account.** Each is individually right. Together they are tiresome.

So a final pass adjusts the order:

```python
def diversify(ranked, n=30):
    out, per_author = [], Counter()
    for post in ranked:
        if per_author[post.author] >= 2:
            continue                         # at most two per author
        if out and out[-1].topic == post.topic and len(out) % 3:
            post.defer()                     # break up runs of one topic
            continue
        out.append(post)
        per_author[post.author] += 1
        if len(out) == n:
            break
    return out
```

Typical rules: a cap per author, no long runs of one topic, a mix of in-network and out-of-network and ads at their agreed positions.

### Say how many candidates each stage sees

The callout, and it is the cost argument for the whole design. Put numbers on it:

```
stage               items     cost per item     total per request

ANN retrieval   100,000,000     not touched       ~20 ms
candidates            1,500     ~5 µs             ~8 ms
ranking model         1,000     ~0.1 ms on a GPU, batched   ~100 ms
diversity               200     ~10 µs            ~2 ms
```

The expensive model touches **one thousand posts out of hundreds of millions.** At 100,000 requests a second that is still **100 million predictions a second**, which is why ranking is the largest line on the infrastructure bill, **and why cutting the candidates from 1,000 to 700 is a decision worth millions.**

If there is room, mention the standard middle step: **a light ranker**, a small model that cuts 3,000 candidates to 800 before the heavy one runs.

### Reading the diagram

A new box: **ranker, multi-action**, with an arrow from the mixer labelled *score.* Run both example posts through it and write the two scores. Then halve every negative weight in your head, and see whether the order of the two changes.

### What an interviewer will push on

*"What does your ranking model optimise?"* It predicts several outcomes per post, positive ones like replies and dwell and negative ones like hides, blocks and reports, and the score is a weighted sum. Then diversity rules run on top. Give candidate counts per stage, and note that the weights are product policy.

> **New words**
> - **Multi-task (multi-action) model:** one model that predicts several outcomes for the same input.
> - **Dwell time:** how long a user spends looking at an item.
> - **Re-ranking:** adjusting a scored list with rules that consider the list as a whole, such as diversity.

### Check yourself

**1. Post A has P(like)=0.3 and P(report)=0.01. Post B has P(like)=0.1 and P(report)=0. With weights like=1 and report=−400, which scores higher?**
B, with 0.1, against A's 0.3 − 4.0 = −3.7.

**2. Why is a diversity step needed after a good scoring model?**
The model scores posts individually. A screen of the individually best posts can all be from one author or about one topic.

## 6
### What must not be shown

Some candidates should never reach Kavya's screen, however well they score. The reasons are of different kinds, and **where in the pipeline each is checked matters.**

### List them

| Reason | Example | Depends on | Cost to check |
|---|---|---|---|
| Too old | Posted nine days ago | The post | **Trivial** |
| Already seen | She scrolled past it at 9 am | Her history | **Trivial** |
| Blocked or muted author | Her ex | Her lists | **Trivial** |
| Muted words | "ipl spoilers" | Her settings and the text | Cheap |
| Deleted | The author removed it a minute ago | Current post state | A lookup |
| Protected account | Author went private this morning | Current relationship | A lookup |
| Removed by moderation | Taken down for harassment | Current moderation state | A lookup |
| Restricted in her country | Legal order in India | Her location and policy | A rule evaluation |
| Sensitive media | Graphic, and she has filtering on | Classifier labels and her settings | A rule evaluation |

### Cheap ones go before the model

The first four need only data that the mixer already has from hydration. **Run them before ranking**, because every candidate removed there is one that the expensive model does not score.

```python
def prefilter(candidates, ctx):
    cutoff = now() - hours(48)
    return [
        c for c in candidates
        if c.created >= cutoff
        and c.id not in ctx.seen
        and c.author not in ctx.blocked
        and c.author not in ctx.muted
        and not ctx.matches_muted_word(c)
    ]
```

If this takes 1,500 candidates to 1,000, **it has saved a third of the ranking bill**, in about a millisecond.

### Visibility rules go after

The others need **current** information and more expensive evaluation: is it deleted *now*, is the account private *now*, what does the policy for India say? Running them on all 1,500 would be wasteful, since only about 30 will be shown. **So they run at the end, on the short list.**

```python
async def visible(posts, ctx):
    states = await post_state.fetch_many([p.id for p in posts])
    out = []
    for p in posts:
        s = states[p.id]
        if s.deleted or s.removed:
            continue
        if s.protected and p.author not in ctx.follows:
            continue
        if not policy.allows(p, s, country=ctx.country,
                             settings=ctx.settings):
            continue
        out.append(p)
    return out
```

Over-fetch a little, ranking and keeping the top 50, so that 30 remain after some are removed.

### The shape

```
candidates   1,500
    │
    ▼  cheap filters      age, seen, blocked, muted     ~1 ms
             1,000
    │
    ▼  RANK               the expensive model           ~100 ms
                50
    │
    ▼  visibility rules   deleted, private, policy      ~25 ms
                30
    │
    ▼
  screen
```

It is a standard piece of pipeline reasoning: **order filters by cost and by how much they remove, around the expensive step.**

### Why the last check cannot be skipped

It is tempting to filter deleted posts when they enter the candidate stores and stop there. Consider what that relies on. The in-memory store and the ANN index are **derived copies, updated from a stream, seconds behind.** A post removed by moderation at 10:44:58 may still be in both at 10:45:00.

**So the final check reads the source of truth, on the posts about to be displayed.** It is the same rule as in the authorization lesson's search step: an index decides what is worth considering, and never what is allowed.

This also matters legally and ethically. A takedown of a post that endangers someone **must take effect now**, and not when an index next catches up.

### And if the check fails to run?

A question worth raising yourself, because step 7 is about failures and this one is special. **If the ranker times out, we show a worse order. If the visibility service times out, what do we show?**

Not the unfiltered list. **This stage fails closed**: posts whose visibility cannot be established are dropped, even if that means a shorter feed or falling back to posts from followed accounts whose state is cached. Every other stage in the pipeline may degrade by doing less. **This one may not degrade by allowing more.**

### Reading the diagram

A new box: **filters + visibility**, called from the mixer. It is one box doing two jobs at two different times. Number the mixer's calls in order for one request, and you should find that **this box is visited twice: before the ranker and after it.**

### What an interviewer will push on

*"Where do you filter out blocked, deleted and policy-violating posts?"* Cheap, viewer-specific filters run before ranking to save model cost. Deletion, privacy and policy checks run after ranking on the short list, against current state, because candidate indexes lag. That final stage fails closed.

> **New words**
> - **Pre-filtering / post-filtering:** removing candidates before / after the expensive stage of a pipeline.
> - **Visibility rules:** checks that decide whether a given viewer is allowed to see a given post.

### Check yourself

**1. Why remove already-seen posts before ranking and not after?**
The check is nearly free, and every post removed beforehand is one the expensive model doesn't have to score.

**2. A post was taken down two seconds ago and is still in the ANN index. What stops it from being shown?**
The visibility check on the final list, which reads the post's current state.

## 7
### It is 10:45 and the GPUs are unhappy

A request touches, directly or indirectly, a dozen services. **At any moment, something is slow.** With 100,000 requests a second, "a stage occasionally times out" means that it is happening to thousands of people right now.

The requirement from step 1 decides the approach: **a worse feed is acceptable. An empty one is not.**

### Every call has a deadline

The first rule. No stage is allowed to take as long as it likes, because **the slowest dependency would then set the latency of the feed.**

```python
async def with_deadline(coro, ms, fallback):
    try:
        return await asyncio.wait_for(coro, timeout=ms / 1000)
    except (asyncio.TimeoutError, ServiceError) as e:
        metrics.incr("feed.fallback", reason=type(e).__name__)
        return fallback
```

### And every call has an answer for "it didn't come back"

Go through the stages and decide, **in advance**, what each failure means:

| What fails | What we do | What Kavya gets |
|---|---|---|
| **Out-of-network retrieval** is slow | Cut it off at 60 ms. Continue with in-network only | A feed **of people she follows.** She may not notice |
| **In-network store** shard is down | Read its replica. Failing that, use the rest | A feed missing a few friends for a while |
| **Recent-actions store** is down | Use an older cached profile | A slightly less timely feed |
| **Heavy ranker** is overloaded | **Use the light ranker**, a small model on CPU | A feed in a somewhat worse order |
| **Both rankers** fail | Sort by time | **A chronological feed** |
| **Everything** except the post store fails | Newest posts from followed accounts, from cache | **The 2010 version of the product. It works** |
| **Visibility check** fails | **Drop what can't be verified** | A shorter feed |

Read the table from top to bottom. It is a **ladder**: each rung is simpler and more reliable than the one above, and there is always a rung below. **The last row but one is the important promise.** The most basic feed depends on almost nothing.

### In code, the ladder is short

```python
async def build_feed(req):
    ctx = await hydrate(req.user_id)

    inn, out = await asyncio.gather(
        with_deadline(in_network(ctx),     60, fallback=[]),
        with_deadline(out_of_network(ctx), 60, fallback=[]),
    )
    cands = prefilter(inn + out, ctx) or await cached_recent(ctx)

    ranked = await with_deadline(heavy_rank(cands, ctx), 130, None)
    if ranked is None:
        ranked = await with_deadline(light_rank(cands, ctx), 30, None)
    if ranked is None:
        ranked = sorted(cands, key=lambda c: c.created, reverse=True)

    return diversify(await visible(ranked[:50], ctx))
```

It reads almost like the table. That is a good sign.

### Under load, degrade on purpose

The ladder also gives you a tool for overload, before anything fails. During the last over of a World Cup final, traffic triples in a minute. Ranking capacity does not. So **the mixer deliberately does less per request**:

```
load      candidates ranked     ranker       out-of-network
normal          1,000           heavy        on
high              500           heavy        on        ← costs half as much
very high         500           light        on
extreme           300           light        off
```

Turning the first dial, **from 1,000 candidates to 500, roughly doubles capacity and most users could not tell.** This is **graceful degradation**, and having named dials that an on-call engineer can turn is much better than discovering the options during the final.

### Don't make it worse

Two traps that turn a slow stage into an outage:

- **Retrying.** If the ranker is slow because it is overloaded, retrying each timed-out call doubles its load. **On this path, fall back and do not retry**
- **Refreshing.** If the app shows a spinner for eight seconds, **users pull to refresh, and each pull is a new full request.** A fast, degraded feed reduces load. A slow, perfect one increases it

### Watch the rungs

A final, subtle danger. **Fallbacks hide failures.** The retrieval service could be completely broken for a week, and every user would get a plausible feed, and no alert would fire. So the share of requests served from each rung is itself a primary metric:

```
heavy rank, full candidates     96.1%
light rank                       3.2%
chronological                    0.7%   ◀── alert if this exceeds 2%
```

### Reading the diagram

The boxes are unchanged, because this step is about their absence. **Cover the retrieval box with your hand and describe Kavya's feed. Cover the ranker and describe it again. Cover both.** If each description is a feed a person could use, the design is done.

### What an interviewer will push on

*"Your ranking service is down. What do users see?"* A feed, in a simpler order. Every stage has a deadline and a fallback: in-network only if retrieval is slow, a light model or recency if the ranker fails. The exception is visibility checks, which fail closed. And I'd alert on the share of requests served degraded.

> **New words**
> - **Graceful degradation:** continuing to serve a reduced version of a feature when parts of the system fail or are overloaded.
> - **Deadline:** the maximum time a caller waits for a dependency before giving up.

### Check yourself

**1. Out-of-network retrieval is responding in 2 seconds. What should the mixer do?**
Abandon that call at its deadline and build the feed from in-network candidates.

**2. Why is it important to alert on how often fallbacks are used?**
Fallbacks make failures invisible to users and to basic health checks. Without that metric, a broken stage can go unnoticed for a long time.

## 8
### The most dangerous one-line change

An engineer proposes a small improvement:

```diff
  WEIGHTS = {
      "like":   1,
-     "reply": 10,
+     "reply": 25,
```

*"Replies are our best signal of engagement. This should increase time spent."*

It will probably do exactly that. It will also push up **whatever makes people argue**, because arguments generate replies. In three months, the product might be measurably more engaging and noticeably nastier. **One number, and it has changed what a hundred million people read over breakfast.**

So how is a system like this allowed to change?

### Every change is an experiment

Nothing is launched on reasoning alone, however good the reasoning. **A random slice of users gets the new version and another gets the old, and the two are compared.**

```
users, split by hash of user id

  2%   treatment   reply weight 25
  2%   control     reply weight 10
 96%   unaffected
```

After two weeks:

| Metric | Control | Treatment | Change |
|---|---:|---:|---:|
| Time spent per day | 31.0 min | 33.2 min | **+7.1%** |
| Replies per user | 2.1 | 3.4 | **+62%** |
| "Not interested" taps | 1.8 | 2.7 | **+50%** |
| Blocks per user per week | 0.40 | 0.61 | **+53%** |
| Reports | 0.09 | 0.15 | **+67%** |
| Still active after 14 days | 84.2% | 82.9% | **−1.3 points** |

Read only the first two rows and this is the best launch of the year. **Read all six and it is a bad one.** People spent longer, liked it less and some of them left.

### So decide the guardrails first

That is why an experiment has two kinds of metric, **agreed before it starts**:

- **Target metrics**: what you hope to improve
- **Guardrail metrics**: what you refuse to make worse. Blocks, mutes, reports, hides, retention, latency

```yaml
experiment: reply_weight_25
owner: home-ranking
target:
  - replies_per_user: increase
guardrails:
  - reports_per_user:  { max_increase: 5% }
  - blocks_per_user:   { max_increase: 5% }
  - d14_retention:     { max_decrease: 0.3pp }
  - feed_p99_latency:  { max_increase: 30ms }
```

Deciding them in advance matters, **because after seeing +7% time spent, everybody becomes very creative about why reports don't count.**

### Short term and long term

The deepest difficulty is visible in the last row of the results. **Engagement moves in hours. The cost of a worse product arrives over months.** A change that adds clickbait looks excellent for two weeks and erodes the reason people come at all.

Two defences:

- **Run important experiments longer**, and watch retention and survey answers to "was this worth your time?"
- **Keep a holdout**: a small group, say 1%, who receive **none of the ranking changes made this year.** Every individual experiment may have looked good. Comparing the whole year's product with the holdout answers whether **all of them together** made things better

### Some things an average will hide

One more habit. **Break results down.** A change can be neutral overall and clearly harmful for new users, for people posting in Tamil or for small creators whose reach quietly halved. An experiment readout that only shows global averages will approve all three.

### Who is allowed to change the weights?

The callout is the question that distinguishes a staff-level answer. **The weights are product policy.** `reply: 25` against `reply: 10` is a decision about what kind of conversation the company amplifies. During an election, it is a decision with consequences for an election.

It should not be something one engineer can edit on a Tuesday. A reasonable answer in an interview:

- **Weights live in version-controlled configuration**, with an owning team
- **Changes need review from ranking, trust and safety and, for some, policy or legal**
- **Every change is tied to an experiment readout**, including guardrails
- **Rollout is staged, with a kill switch**
- **There is a record**: who changed what, when and on what evidence, because one day somebody external will ask
- **Freeze windows** around events such as national elections

### The whole answer, in one minute

> "A home mixer orchestrates a funnel. It hydrates the viewer, gathers candidates from an in-memory store of recent posts by followed accounts and from a two-tower retrieval index, drops seen and blocked posts cheaply, scores about a thousand with a multi-action model, applies diversity rules and runs visibility checks on the final list. Every stage has a deadline and a fallback, down to a chronological feed, except visibility, which fails closed. Ranking changes ship as experiments with guardrails and a long-term holdout, and the weights are reviewed as product policy."

### Reading the diagram

The complete system. Point at the box that the one-line diff would change. **It is the smallest possible edit, to one box, and nothing about the diagram would look different afterwards.** That is why the safeguards in this step are processes around the system.

### What an interviewer will push on

*"How do you safely change the ranking algorithm?"* A/B test with guardrail metrics for negative feedback, retention and latency agreed up front, segment the results, keep a long-term holdout to catch cumulative effects and treat the scoring weights as reviewed product policy with staged rollout and a kill switch.

> **New words**
> - **Guardrail metric:** a measure that an experiment must not worsen beyond an agreed limit.
> - **Holdout:** a group of users deliberately excluded from changes over a long period, as a baseline.

### Check yourself

**1. An experiment raises time spent by 6% and raises blocks by 40%. Should it launch?**
No. Blocks are a guardrail, and an increase of that size indicates the feed is showing people things they actively don't want.

**2. Why keep a holdout group for a year when every change is already A/B tested?**
Individual tests are short and measure one change. The holdout measures the combined, long-term effect of all of them.

**3. Why are ranking weights described as product policy?**
They determine what kinds of content are amplified to millions of people, which is a decision with social consequences and needs appropriate ownership and review.
