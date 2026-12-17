## 1
### What happens when you open the app

You follow 300 people on a photo app. You tap the icon and, in less than half a second, you see their recent posts, newest or most interesting first. That screen is the **feed**, and building it for hundreds of millions of people is one of the most asked system design questions.

It is asked so often because it contains one excellent trade-off in the middle. This lesson walks towards that trade-off and then through it.

### Three operations

Strip the product to what matters:

1. **Post.** Asha publishes a photo
2. **Follow.** Ben follows Asha
3. **Read the feed.** Ben opens the app and sees Asha's photo, among others

And the data behind them is small to describe:

```
posts     id · author_id · created_at · caption · media_url
follows   follower_id · followee_id
```

Ben's feed is, by definition: **recent posts where the author is someone Ben follows.** Keep that sentence in mind. Every design in this lesson is a different way of computing it.

### Scope it out loud

Before designing, narrow the question:

- Photos and video are stored in **object storage behind a CDN.** The feed deals in post ids and text
- Likes, comments, stories, ads and messaging: **out of scope** unless asked
- Start with **newest first.** Ranking comes in step 6

### Get the numbers, because they choose the design

```
daily active users      200 million
feed opens per user     10 a day
posts per user          1 every 2 days

feed reads   200M × 10 / 86,400   ≈  23,000 per second
posts        200M × 0.5 / 86,400  ≈   1,200 per second
```

Now read the two results side by side. **There are about 20 reads for every write.** And at peak, reads are perhaps 70,000 a second.

That ratio is the most important fact in the problem. **When reads vastly outnumber writes, it is usually worth doing extra work at write time to make reads cheap.** Hold that thought for step 3.

One more number, which will matter in step 4: the average account has a few hundred followers, **and a few accounts have 50 million or more.**

### Requirements that shape the design

| Requirement | Consequence |
|---|---|
| Feed loads in **under 300 ms** | We cannot do heavy computation per open |
| A new post appearing **5 seconds late is fine** | **We may compute feeds asynchronously.** This is a big permission |
| A post must **never be lost** | Posts go to a durable store first |
| A deleted or private post must **not be shown** | Something must check at read time. Step 7 |

The second row deserves to be asked as a question in the interview: *"is it acceptable for a new post to take a few seconds to reach followers?"* **Getting a yes unlocks most of the design.**

### Start with the write path

It is the simple half. Asha's phone uploads the photo to object storage, then tells the post service, which inserts a row:

```python
def create_post(author_id, caption, media_url):
    return posts.insert(
        id=ids.next(),          # time-sortable
        author_id=author_id,
        caption=caption,
        media_url=media_url,
    )
```

One detail worth including: a **time-sortable id**, such as a Snowflake id. Sorting by id is then sorting by time, which will make feeds and pagination easier later.

The posts table is partitioned by `author_id`, so that "Asha's recent posts" is a read from one place.

### Reading the diagram

An author, a post service and a posts store, connected. On the other side, a reader, **connected to nothing.** How to draw the arrows between that reader and those posts is the whole question, and the next two steps give the two opposite answers.

### What an interviewer will push on

*"Design Instagram's home feed."* Spend the first minutes on scope and numbers, and get to the sentence: reads outnumber writes by a large factor and a few seconds of delay is acceptable, so precomputing feeds is on the table. Then say that very popular accounts will complicate that.

> **New words**
> - **Feed (timeline):** the list of recent posts shown to a user from the accounts they follow.
> - **Time-sortable id:** an identifier whose ordering matches creation time.
> - **DAU:** daily active users.

### Check yourself

**1. Which single ratio most influences a feed design?**
Reads to writes. A high ratio justifies doing work at write time so that reads are cheap.

**2. Why ask whether new posts may appear a few seconds late?**
If yes, feeds can be updated asynchronously by background workers. If no, the design space is much narrower.

## 2
### Answer 1: work it out when they ask

Ben opens the app. The most natural thing in the world is to compute his feed right then, from the definition. This is called **fan-out on read**, or **pull.**

### Write it

In SQL it is almost the English sentence:

```sql
SELECT p.*
FROM posts p
JOIN follows f ON f.followee_id = p.author_id
WHERE f.follower_id = :ben
ORDER BY p.created_at DESC
LIMIT 20;
```

On your laptop, with test data, it takes 4 ms and it is perfect. There is no extra storage, no background jobs, no cache to get stale. A new post appears instantly and a deleted one disappears instantly.

**For an app with 10,000 users, this is the right design, and you should ship it.** It is worth saying that in an interview.

### Now run it at our numbers

Posts are partitioned by author across, say, 200 database shards. Ben follows 300 people, **whose posts are spread over most of those shards.** So serving Ben's feed means:

1. Look up the 300 ids Ben follows
2. **Query perhaps 150 different shards**, each for recent posts by some of those authors
3. Wait for **all** of them to answer
4. Merge the results, sort them and keep 20

Count what that costs at peak:

> 70,000 feed opens a second × 150 shard queries = **10.5 million database queries a second**

To render twenty photos each.

### And the latency is worse than the load

Remember the tail latency lesson. Step 3 above waits for the slowest of 150 shards. If each shard is slow 1% of the time:

> 1 − 0.99¹⁵⁰ = **78% of feed loads hit at least one slow shard**

So even if we bought enough databases to survive the load, **most feed opens would be slow.** The requirement was 300 ms.

### It gets worse for exactly the wrong people

The cost of pull grows with **how many accounts you follow.** A new user following 15 people is cheap. Your most engaged user, who follows 3,000 accounts and opens the app 60 times a day, **is the most expensive request in the system, sixty times a day.**

### "Cache the result"

A reasonable next move: compute Ben's feed once and cache it for a minute. It helps when Ben opens the app twice in a minute. But feeds are **per person**, so one user's cached feed is no use to any other, and the first open after expiry is as slow as ever. And it raises a question: *when a new post arrives, which cached feeds are now wrong?*

If you follow that question, asking how to keep a stored feed up to date as posts arrive, **you arrive at the next step on your own.**

### Name the trade so far

| | Pull |
|---|---|
| Cost of a post | **One insert.** Nothing else |
| Cost of a feed open | **High**: hundreds of lookups, merge, sort |
| Extra storage | None |
| New post visible | Immediately |
| Good when | Few users, few follows or feeds are rarely read |

We have a system with 20 reads per write, **and this design makes the write trivially cheap and the read very expensive.** It has put the work on the wrong side.

### Where pull is still right

Do not discard it, because it comes back in step 4. It is the right choice for:

- **Users who have not opened the app in months.** Why maintain a feed nobody reads?
- **Content from accounts with enormous followings**, as we will see
- **One-off views**, such as someone's profile page, which is just "recent posts by this author"

### Reading the diagram

A feed service has appeared between the reader and the posts, labelled **merge + hydrate.** Merge is what this step described. *Hydrate* means turning post ids into full posts, with author names and image URLs, and it will still be there when we have changed everything else.

### What an interviewer will push on

*"Why not just query the posts of everyone the user follows?"* It works at small scale. At large scale each read fans out to many shards, load is reads × shards touched and latency is set by the slowest shard. Since reads dominate, we would rather pay at write time.

> **New words**
> - **Fan-out on read (pull):** building a user's feed at request time by querying the accounts they follow.
> - **Hydration:** expanding ids into the full objects needed for display.

### Check yourself

**1. In a pull design, a user follows 500 accounts spread over 120 shards. How many shard queries does one feed open need?**
About 120, plus the lookup of who they follow.

**2. Name one situation in which pull is the better design.**
Any of: a small product, users who rarely open the app or posts from accounts with millions of followers.

## 3
### Answer 2: work it out when they post

Turn it around. Instead of assembling Ben's mail when Ben comes to the door, **deliver each letter to his letterbox when it is sent.**

Give every user a stored list: the ids of the posts that belong in their feed. When Asha posts, **add her post's id to the list of each person who follows her.** This is **fan-out on write**, or **push.**

### Watch one post

Asha has 400 followers, Ben among them. She publishes post `9931`.

1. **The post service saves the post** and returns success to Asha. She is done, in 50 ms
2. It emits an event: `PostCreated {id: 9931, author: asha}`
3. **A fan-out worker** picks up the event
4. It asks the follower graph: *who follows Asha?* 400 ids
5. For each of them, it **pushes `9931` onto the front of that person's feed list**

```
before   ben's feed:  [9928, 9917, 9902, ...]
after    ben's feed:  [9931, 9928, 9917, 9902, ...]
```

The worker is short:

```python
def on_post_created(event):
    followers = graph.followers_of(event.author)
    for batch in chunks(followers, 1_000):
        with redis.pipeline() as p:
            for user in batch:
                key = f"feed:{user}"
                p.lpush(key, event.post_id)
                p.ltrim(key, 0, 499)      # keep 500
            p.execute()
```

### Now look at a read

Ben opens the app.

1. `LRANGE feed:ben 0 19`: **the 20 newest ids, in about a millisecond**
2. Fetch those 20 posts by id, from a post cache, in one batched call
3. Return

```python
def get_feed(user):
    ids = redis.lrange(f"feed:{user}", 0, 19)
    return posts.get_many(ids)
```

**No fan-out, no merging, no sorting.** The expensive query from the previous step has gone. It does not matter whether Ben follows 30 accounts or 3,000.

### Do the accounting

We did not make work disappear. We moved it. Check that we moved it in the right direction:

| | Pull | Push |
|---|---:|---:|
| Per second, reads | 23,000 × 150 queries = **3.5 M queries** | 23,000 **single lookups** |
| Per second, writes | 1,200 inserts | 1,200 posts × 300 followers = **360,000 list appends** |

360,000 in-memory appends a second is a comfortable job for a modest Redis cluster. **We traded millions of database queries for hundreds of thousands of cheap writes**, and we took them off the path where a person is waiting.

### Why a queue in the middle

Step 2 to 3 goes through Kafka, or similar, and that is deliberate:

- **Asha does not wait** for 400 writes before seeing "posted"
- **A spike is absorbed.** At midnight on New Year's Eve, posts multiply by 20. Fan-out falls behind by a minute and catches up. We agreed that a delay is acceptable
- **A crashed worker loses nothing.** The event is redelivered. Pushing the same id twice is the one thing to guard against, since delivery is at least once

### Store ids, and not posts

Look at what is in Ben's list: **numbers.** Not copies of the photos or captions. That decision does a lot:

- **It is small.** 500 ids × 8 bytes = 4 KB per user. For 200 million users, about **800 GB** of Redis. Large and affordable
- **Edits are free.** Asha fixes a typo in her caption and there is one copy to change
- **Deletes are manageable**, as step 7 shows

### Cap it

`ltrim(key, 0, 499)` keeps the newest 500. Almost nobody scrolls past that. For the few who do, **fall back to pull** for older posts. And for users who have not opened the app in a month, **do not maintain a list at all**, and rebuild it with a pull when they return. That alone can remove a large share of the fan-out work.

### Reading the diagram

This is where the diagram fills in. Follow the top path with your finger: author, post service, `PostCreated`, fan-out workers, feed cache. That is the write. Then the bottom: reader, feed service, feed cache. That is the read. **The two paths meet at the feed cache and nowhere else.**

One label is a preview of trouble: the workers say **"skip celebrities".**

### What an interviewer will push on

*"Walk me through what happens when a user publishes a post."* Persist, emit an event, workers look up followers in batches and append the id to each follower's capped feed list. Then raise the weakness yourself: the cost is proportional to the follower count, so an account with 50 million followers breaks this.

> **New words**
> - **Fan-out on write (push):** delivering a reference to a new post into each follower's stored feed at publish time.
> - **Materialised feed:** a precomputed, stored feed for a user.

### Check yourself

**1. In a push design, what is stored in a user's feed list?**
The ids of posts, newest first, capped at a fixed length. The posts themselves are fetched separately.

**2. An account with 2,000 followers posts. How many writes does push perform?**
About 2,000 appends, one per follower, done asynchronously.

## 4
### Then a footballer posts

The push design is running beautifully. Feeds load in 80 ms. The team is pleased.

At 10:47 pm a footballer who has just won a world cup posts a photo of himself with the trophy. **He has 50 million followers.**

### Run the worker

The fan-out worker does what it was written to do. It asks who follows him. **It receives 50 million ids.** It starts appending.

Our whole cluster comfortably does about 500,000 appends a second. So:

> 50,000,000 ÷ 500,000 = **100 seconds, if the cluster did nothing else at all**

It is not doing nothing else. Now watch the second-order effects, which are worse:

- **Some of his followers see the post in 2 seconds and some in several minutes.** Fans are screenshotting a post that their friends cannot find
- **Every other post in the system is stuck behind it.** Asha posts her dinner at 10:48. Her event is in the same queue, **behind 50 million appends.** Her 400 followers will see it when the footballer is done
- **He is excited, so he posts again at 10:49.** And his teammates, with 30 million each, post too
- Kafka lag climbs, Redis CPU pins and the on-call engineer is paged during the final

One user action has degraded the product for everyone.

### State the problem precisely

> **With fan-out on write, the cost of a post is proportional to the author's follower count, and follower counts are wildly uneven.**

Look at how uneven, because the averages from step 1 hid this:

| Account | Followers | Writes caused by one post |
|---|---:|---:|
| Your colleague | 300 | 300 |
| A local restaurant | 20,000 | 20,000 |
| A popular creator | 2,000,000 | 2 million |
| **The footballer** | **50,000,000** | **50 million** |

The top row and the bottom row differ by a factor of **150,000.** A design sized for the average is being asked to handle a distribution in which the average means nothing. This is called a **power law**, and it appears in followers, views, file sizes, customer sizes and much else. **Whenever you design something, ask what the biggest key looks like.** It is one of the most transferable habits in system design.

### The tempting fixes, and why they are not enough

- **More workers.** It helps, and you would need to provision for the largest post anyone might make, idle the rest of the time. Redis still has to absorb 50 million writes
- **A separate queue for big accounts.** Good: it stops Asha's dinner from waiting behind him. **It does not reduce the 50 million writes**
- **Rate limit his posts.** A product decision nobody will approve

### Look for waste instead

Here is the observation that unlocks it. Of his 50 million followers, **how many will open the app in the next hour?** Perhaps 10 million. We would be doing 40 million writes into feeds that nobody will look at today.

And notice something else. **Those 50 million feeds would all receive the same id.** We are about to copy one fact 50 million times, when it could be kept in one place and read by whoever wants it.

One post, read by millions of people. **That is the ideal case for a cache**, and a terrible case for copying.

### So do not fan these out

The rule becomes:

```python
def on_post_created(event):
    if followers_count(event.author) > CELEBRITY:
        celebrity_posts.add(event.author, event.post_id)
        return                    # one write. Done
    fan_out(event)                # as before
```

The footballer's post now costs **one write**, into a small per-author list of his recent posts. It is instantly available, to everybody, at the same moment.

Which leaves an obvious question: if it is not in Ben's feed list, **how does Ben see it?** That is the next step.

### Reading the diagram

A new box: **celebrity posts, pulled at read**, with an arrow from the feed service. And the label on the workers, "skip celebrities", now makes sense. Trace the footballer's post and then Asha's: they take completely different paths through the same system.

### What an interviewer will push on

*"What breaks in your design?"* Or specifically, *"a user with 100 million followers posts."* Quantify it: 100 million writes per post, minutes of lag and head-of-line blocking for everyone else's posts. Then propose not fanning out above a follower threshold.

> **New words**
> - **Celebrity problem:** the difficulty that fan-out on write becomes prohibitively expensive for accounts with very many followers.
> - **Power law:** a distribution in which a few items are orders of magnitude larger than the typical one.
> - **Head-of-line blocking:** items waiting because a slow item ahead of them occupies the queue.

### Check yourself

**1. A cluster can do 400,000 feed appends a second. How long does fanning out a post to 20 million followers take, at best?**
50 seconds, with the cluster doing nothing else.

**2. Besides being slow to deliver, how does a celebrity's fan-out harm users who do not follow them?**
It occupies the workers and queue, so everyone else's posts are delayed behind it.

## 5
### Use both

We now have two designs, each good exactly where the other is bad:

- **Push** is excellent for Asha, with 400 followers, and terrible for the footballer
- **Pull** is terrible across 300 ordinary accounts and **excellent for the footballer**, whose recent posts are one small, extremely cacheable list

So do not choose. **Push for most authors, pull for the few, and merge the two when the user opens the app.** This is the hybrid design, and it is the answer the question has been leading to.

### Follow Ben opening the app

Ben follows 300 accounts. 296 are ordinary people. **4 are celebrities.** At 10:50 he opens the app.

**1. Read his precomputed list.** Posts from the 296, already assembled by push.

```
feed:ben  →  [9931 asha, 9928 om, 9917 lila, ...]
```

**2. Read the recent posts of his 4 celebrities.** Four lookups, in parallel, and almost certainly in cache, since millions of other people are reading the same four lists.

```
celeb:footballer  →  [9940, 9935]
celeb:singer      →  [9921]
celeb:actor       →  []
celeb:comedian    →  [9899]
```

**3. Merge by time.** The ids are time-sortable and each list is already sorted.

```
[9940, 9935, 9931, 9928, 9921, 9917, 9899, ...]
  └ footballer   └ asha         └ singer
```

**4. Take 20 and hydrate them.** One batched fetch for the post bodies and authors.

Total: about **six cache reads.** Around 50 ms. In code:

```python
def get_feed(user, limit=20):
    pushed = redis.lrange(f"feed:{user}", 0, limit - 1)

    celebs = graph.followed_celebrities(user)
    pulled = redis.mget_lists(
        [f"celeb:{c}" for c in celebs], limit)

    ids = heapq.merge(pushed, *pulled, reverse=True)
    return hydrate(take(ids, limit))
```

### Why each half is cheap

It is worth being able to explain why this is not the worst of both:

- The push half is cheap because **the expensive authors have been removed from it.** No post ever fans out to more than the threshold
- The pull half is cheap because **the number of celebrities any one person follows is small**, usually a handful, **and their lists are the hottest keys in the cache**

### Where is the line?

The callout in the next step asks for this, so think it through now. What makes someone a "celebrity"? It is the point where **the write cost of pushing exceeds the read cost of pulling.**

Roughly: pushing costs *followers* writes per post. Pulling costs one extra cache read for each feed open by each active follower. A threshold somewhere between **100,000 and a million followers** is a typical answer, and the honest way to set it is to measure.

Two refinements worth a sentence each:

- **Make it a flag on the account and not a live comparison**, with hysteresis, so that someone hovering at 100,000 followers does not flip between systems every hour
- **When an account crosses the line, nothing needs migrating urgently.** New posts take the new path. Old ones are already in people's lists and age out

### Edge cases that come up

| Situation | Handling |
|---|---|
| Ben follows someone new | **Backfill**: fetch their last few posts and merge them into his list |
| Ben unfollows someone | **Filter at read time.** Do not rewrite his list |
| Ben has not opened the app in three months | His list was not maintained. **Build it by pull on his return**, then resume push |
| Ben's list was lost with a Redis node | **It is derived data.** Rebuild it the same way |

The last row is an important property. **The feed cache can be deleted entirely and reconstructed from posts and follows.** It is a cache, so it does not need the durability of a database.

### Reading the diagram

The diagram has both halves in it now, and the feed service has two arrows going out: one to the feed cache and one to celebrity posts. **Its label, merge + hydrate, is steps 3 and 4 of the walk above.** Trace Ben's request and count the reads.

### What an interviewer will push on

*"So, push or pull?"* Both. Push for the vast majority of authors, because reads dominate. Pull for accounts above a follower threshold, because their fan-out cost is prohibitive and their posts cache extremely well. Merge at read time. Then state how you would choose the threshold.

> **New words**
> - **Hybrid fan-out:** combining fan-out on write for most authors with fan-out on read for authors with very large followings.
> - **Backfill:** filling in data for a period before a process or relationship existed.
> - **Hysteresis:** using different thresholds for switching on and switching off, to avoid flapping.

### Check yourself

**1. A user follows 500 ordinary accounts and 3 celebrities. Roughly how many cache reads does a feed open need before hydration?**
Four: their own feed list and the three celebrities' recent-post lists.

**2. The Redis cluster holding feed lists is lost. Has any user data been lost?**
No. Feed lists are derived from posts and follows and can be rebuilt.

## 6
### Newest is not the same as best

The feed works. It shows posts in time order. Then product notices something in the data. Ben's brother posted photos of his newborn daughter at 2 pm. Ben opened the app at 9 pm, **and the photos were 140 posts down, under a brand's eleventh promotional image of the day.** He never saw them.

So the order should reflect what Ben is likely to care about. That is **ranking**, and it changes the read path in a specific, well-understood way.

### Two stages

You cannot score every post on the platform for Ben on every open. So it is done in two stages:

1. **Candidate generation.** Cheaply gather a few hundred posts that *might* belong. **We have already built this**: the merge of his feed list and his celebrities' posts, asked for 500 ids and not 20
2. **Ranking.** Score those few hundred with something more careful, sort by score and take the top 20

It is hiring: a quick screen takes thousands of applicants to thirty, and interviews are spent on the thirty.

### What a score looks like

A ranker estimates how likely Ben is to engage with each post, from signals such as:

| Signal | Brother's baby photos | Brand's 11th ad |
|---|---|---|
| How often Ben interacts with this author | **Very often** | Never |
| How others are reacting | Many comments, quickly | Few |
| How old the post is | 7 hours | 20 minutes |
| How many posts from this author already shown | 0 | **10** |
| **Score** | **0.91** | **0.04** |

In production the scoring is a machine-learned model. **In a system design interview you do not need to design the model.** You need to design where it sits, what it is given and what happens when it is slow.

```python
def get_feed(user, limit=20):
    ids = candidates(user, limit=500)
    feats = features.get_many(user, ids)    # batched
    scores = ranker.score(feats)            # one call
    top = sorted(ids, key=scores.get, reverse=True)
    return hydrate(top[:limit])
```

Note the two batched calls. **Scoring 500 posts with 500 separate requests would ruin the latency.** A budget for the whole thing might be: 20 ms candidates, 40 ms features, 40 ms scoring, 40 ms hydration.

### Ranking breaks pagination

Here is a subtle problem that interviewers like. Ben sees posts 1 to 20 and scrolls down. The app asks for **page 2.**

With the naive `OFFSET 20`, between the two requests some new posts have arrived and the scores have shifted. **So the list has moved underneath him.** Posts from page 1 reappear on page 2, and others are never shown at all.

Two fixes, usually combined:

- **Rank once per session.** On the first open, compute the ordered list of ids and keep it for a few minutes under a session key. Page 2 is a read of positions 20 to 39 **of that same list**
- **Use a cursor and not an offset.** The client sends back an opaque token meaning "continue this list after position 20"

```
GET /feed
→ { posts: [...20], cursor: "s_8fk2:20" }

GET /feed?cursor=s_8fk2:20
→ { posts: [...20], cursor: "s_8fk2:40" }
```

New posts since he started are offered separately, as the familiar **"New posts ↑" pill**, which he can tap when he likes.

### Do not show the same thing twice

Related: if Ben opens the app again in an hour, posts he has already seen should not lead. The client reports what was actually on screen, and a per-user **seen set**, with a short lifetime, is applied as a filter. A Bloom filter keeps it small.

### State the threshold

The callout asks for the celebrity threshold and its reason. A good way to say it:

> "I'd start by not fanning out for accounts over about 100,000 followers. The threshold is set by fan-out cost: at that size one post is 100,000 writes, a noticeable fraction of a second of cluster capacity. I'd tune it by watching fan-out lag against feed read latency, since moving it down reduces the first and increases the second."

A number, the quantity that decides it and how you would tune it.

### Reading the diagram

One new box at the end of the read path: **ranker.** Notice what did not change. Fan-out, the feed cache and the hybrid merge are all exactly as they were, and they have been reinterpreted: **their output is now candidates.** That is a good property of the earlier design and worth pointing out.

### What an interviewer will push on

*"Now make the feed ranked instead of chronological."* Keep the existing path as candidate generation, fetch a few hundred, score them in one batched call to a ranking service and return the top N. Then raise pagination yourself: rank once per session and page with a cursor, or items will duplicate and disappear.

> **New words**
> - **Candidate generation:** cheaply selecting a manageable set of items that might be shown.
> - **Ranker:** the component that scores candidates to decide their order.
> - **Cursor pagination:** paging by a token that marks a position in a stable ordering, as opposed to a numeric offset.

### Check yourself

**1. Why split the work into candidate generation and ranking?**
The ranking model is too expensive to run over all possible posts. A cheap first stage cuts the set to a few hundred that the model can score in tens of milliseconds.

**2. Users report seeing the same post on page 1 and page 2. What is the likely cause?**
Offset pagination over a list that is re-ranked or receives new items between requests.

## 7
### Asha deletes a post

At 11 pm, Asha posts a photo and notices, two minutes later, that her house number is clearly visible in the background. She taps **Delete.**

**That post's id has already been pushed into the feed lists of her 400 followers.** What do we do about that?

### The obvious answer

Do the fan-out again, in reverse. Find her 400 followers and remove the id from each of their lists.

It is not crazy. Think about what it assumes, though:

- **It takes time**, and she wants the photo gone now. Until the last list is cleaned, people can still be shown it
- **A follower might get the insert after the delete**, if fan-out of the original post was still running. Now it is back
- **Some lists were rebuilt, or are in a session cache from ranking**, and are not where we expect
- And consider the other events that should hide a post: **she blocks someone. She switches her account to private. A moderator removes the post. Her account is suspended.** Is each of those a fan-out too? Suspending an account with 2 million followers would mean rewriting 2 million lists

The approach does not survive the list.

### Check when you read

Go back to what is in a feed list: **ids.** Before anything is shown, every id must be turned into a post by the hydration step. **That is a natural checkpoint, and everything passes through it.**

So leave the lists alone. When hydrating, drop anything that should not be shown:

```python
def hydrate(viewer, ids):
    posts = post_store.get_many(ids)        # batched
    out = []
    for p in posts:
        if p is None or p.deleted:
            continue
        if p.removed_by_moderation:
            continue
        if not visibility.can_see(viewer, p):
            continue
        out.append(p)
    return out
```

Now replay Asha's delete. **One write: mark post 9931 as deleted**, and invalidate its entry in the post cache. From that moment, no feed for anyone can contain it, **however many lists still hold the number 9931.** The id in those lists is a key to a door that no longer opens.

### Look how much this one check handles

| Event | With reverse fan-out | With a read-time check |
|---|---|---|
| Asha deletes a post | 400 list edits | **1 write** |
| Asha blocks Om | Find and remove all her posts from Om's list | **1 write** to the block list |
| Asha goes private | Re-evaluate every list containing her posts | **1 write** to her account |
| Asha is suspended, 2 M followers | 2 million list edits | **1 write** |
| Ben unfollows Asha | Scan and clean his list | **Nothing.** The check sees he no longer follows |

### "Check privacy at read time, every time"

That is the callout, and it is worth understanding as a principle and not only a trick. **The feed list records what was true when the post was written.** Permission is a question about what is true **now.**

If visibility were decided at fan-out time, then: Asha posts, the id lands in Om's list, Asha blocks Om and **Om keeps seeing her posts.** That is a privacy incident of the kind that gets written about. So the rule:

> **Fan-out decides what might be shown. The read decides what may be shown.**

It is the same split as caching permissions in the authorisation lesson.

### The details that follow

- **Pages can come back short.** If 3 of 20 ids are filtered out, the user gets 17. So fetch a margin, 30 ids for a page of 20, and top up if needed
- **The check must be batched.** One call for "which of these 30 posts may Ben see?", and not 30 calls
- **Dead ids accumulate slowly.** A lazy clean-up can drop them when they are noticed during a read, or they simply age out at the 500 cap
- **Other copies need their own handling.** The photo file is cached on the CDN, so a delete also **purges the media URL.** Push notifications already sent cannot be recalled. Search indexes consume the delete event

That last bullet matters for Asha's actual problem. **Hiding the post from feeds is not enough if the image URL still loads.**

### Reading the diagram

Nothing new has been added. The step is about a responsibility of one existing box: the **feed service, merge + hydrate.** Put your finger on it and say the three questions it asks about every id before showing it: does it still exist, has it been removed and may this viewer see it?

### What an interviewer will push on

*"A user deletes a post that has been fanned out to a million feeds. What do you do?"* Do not rewrite the feeds. Mark the post deleted and filter at hydration time, since feeds hold ids. Same mechanism for blocks, privacy changes and moderation. Mention purging the media from the CDN.

> **New words**
> - **Soft delete:** marking a record as deleted without immediately removing it.
> - **Read-time filtering:** applying visibility rules when results are assembled for a viewer.

### Check yourself

**1. Why store post ids in feed lists and not copies of posts?**
Changes and deletions then need one write to the post, and every feed reflects them at the next hydration.

**2. Asha blocks Om. Om's feed list still contains ids of her posts. Why is that acceptable?**
The visibility check at read time removes them before anything is shown to Om.

## 8
### When parts of it break

The last step of the lesson is the question that usually ends the interview: **"The ranking service is down. What does the user see?"**

A weak answer treats the system as working or not working. A strong one goes box by box and says what the product does without each. That is **graceful degradation**, and for a feed it is unusually pleasant, because **an imperfect feed is nearly as good as a perfect one.**

### The ranker is down

It is the newest and most complex box, so it will fail most often. Ask what we have without it: **a merged list of recent posts from people Ben follows, already in time order.**

That is a perfectly good feed. It was the product for years. So:

```python
def order(viewer, ids):
    try:
        return ranker.rank(viewer, ids, timeout=0.150)
    except (Timeout, Unavailable):
        metrics.incr("feed.fallback.chronological")
        return ids                 # already newest first
```

Three things in those six lines:

- **A timeout.** A ranker that takes 4 seconds is worse than one that is down. We give it 150 ms
- **The fallback needs nothing that could also be broken.** It returns what we already had
- **A metric.** Otherwise the ranker could be broken for a week and nobody would know, because feeds still load

### Now go around the diagram

Do the same for every box. This table is essentially the answer to the question.

| What fails | What the user sees | How |
|---|---|---|
| **Ranker** | A chronological feed | Return candidates in time order |
| **Fan-out workers fall behind** | New posts appear minutes late | Events wait in Kafka. **Alert on lag.** Optionally pull recent posts for close friends |
| **Feed cache, one node** | Slightly slower feed for some users | **Rebuild their lists by pull**, with a concurrency limit |
| **Feed cache, all of it** | A simpler feed for a while | Serve from celebrity posts and recent posts by their most-interacted accounts. **Do not let 200 M users pull at once** |
| **Celebrity store** | A feed missing celebrity posts | Skip that half of the merge |
| **Posts store, one shard** | A feed with a few posts missing | Hydration drops what it cannot load |
| **Post service** | **Cannot publish.** Reading works | Client keeps the post as a draft and retries |
| **The graph store** | Feeds still load from lists. Fan-out pauses | Cached follow lists for reads |

Read down the middle column. **In almost no row does the user see an error.** That is a property of the design, and you can claim it.

### The dangerous one

One row deserves more attention, because the fallback can cause a second outage. **If the whole feed cache is lost**, the naive fallback is "rebuild by pull". That is the design from step 2, the one that needed 10 million queries a second. **Every user opening the app would trigger it simultaneously and take down the posts database**, turning a degraded feed into no product at all.

So the fallback needs its own limits: cap concurrent rebuilds, serve a cheap generic feed to everyone else and warm lists gradually, most active users first. **"What load does my fallback create?" is a very good question to ask out loud.**

### Degrade on purpose, too

Some of these switches are useful before anything has failed. On New Year's Eve at midnight, with posting at 20 times normal, on-call can:

1. Turn ranking off and free its capacity
2. Raise the celebrity threshold's strictness, so fewer accounts fan out
3. Stop fanning out to users inactive for more than 3 days
4. Show "new posts" counts less often

Flags, prepared and tested in advance.

### What to put on the dashboard

Because degraded states are quiet, the health of this system is in a few numbers:

- **Feed load p99**, the promise
- **Time from post to appearing in a follower's feed**, the freshness
- **Fan-out lag**, the early warning
- **Share of feeds served by a fallback**, which is how you notice that "everything works" is not true

### The whole answer, in one minute

> "Reads outnumber writes about twenty to one and a few seconds of delay is fine, so I'd precompute: on publish, workers push the post id into each follower's capped feed list in Redis. Accounts above roughly 100k followers are excluded and pulled at read time, because one post would be millions of writes. On read I merge the list with those authors' recent posts, rank a few hundred candidates and hydrate the top twenty, checking deletion and privacy there. If the ranker is slow we return chronological, and if caches are lost we rebuild gradually so the fallback doesn't take out the database."

### Reading the diagram

The complete system. Point at any box, say that it has caught fire and describe Ben's next app open in one sentence. The callout asks you to be able to do this **before you are asked.** It is a very good way to spend the last five minutes of the interview.

### What an interviewer will push on

*"Your feed cache cluster just went down entirely."* Feeds are derived, so no data is lost, but naive rebuilding would send full pull traffic to the database. Serve a reduced feed, cap and prioritise rebuilds and warm gradually. Recognising that the recovery is the dangerous part is the point.

> **New words**
> - **Graceful degradation:** continuing to serve a useful, reduced experience when components fail.
> - **Fallback:** the alternative behaviour used when a dependency is unavailable or too slow.

### Check yourself

**1. The ranking service is responding in 6 seconds. Is that better or worse for the feed than it being completely down?**
Worse, if the caller waits for it. A short timeout turns it into the "down" case, which has a good fallback.

**2. Why is "if the feed cache misses, compute the feed by pull" dangerous as a fallback for a full cache outage?**
Every read would miss at once and send the expensive pull query to the database at full traffic, likely taking it down.

**3. Which metric tells you that users are getting a degraded feed while error rates look fine?**
The share of responses served by a fallback path, such as chronological ordering.
