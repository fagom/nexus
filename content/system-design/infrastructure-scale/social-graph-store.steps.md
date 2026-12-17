## 1
### What is in one screen

Open a social app and look at a single post:

```
┌────────────────────────────────────┐
│ Nisha posted a photo · 2 h         │  who wrote it?
│                                    │
│ [ a dog in a raincoat ]            │  what is attached?
│                                    │
│ ♥ 214 likes · 31 comments          │  how many of each?
│ Liked by Rohan and 213 others      │  did any FRIEND OF YOURS like it?
│                                    │
│ Rohan: excellent raincoat          │  which comments? by whom?
│ Fatima: i demand more dog          │  have you blocked either?
└────────────────────────────────────┘
```

Each question on the right is a lookup. Who is the author. What is her profile photo. Is this viewer allowed to see it. How many likes. Which of the likers are the viewer's friends. The newest two comments. Who wrote each. Whether the viewer has blocked them.

**One post is twenty or thirty lookups. A screen is several hundred.**

### It is a graph

Draw the same data and it is dots and arrows:

```
                authored
        Nisha ───────────▶  post 881
          ▲                  ▲      ▲
          │ friend           │ liked │ comment on
          │                  │      │
        You ◀── friend ───  Rohan ──┘
```

People, posts, photos and comments are **nodes.** Friendships, likes and authorship are **edges.** Nearly every question on the screen has the same form:

> **Start at one node. Follow edges of one type. Return what is at the other end**, or count it.

*Who liked post 881? How many? Who are Rohan's friends? What are the newest comments on 881?* These are **one-hop queries**, and they are essentially the whole workload.

### The numbers

Facebook published a paper about the system they built for this, called **TAO**, and its description of the workload is the right starting point:

```
reads          about 1 billion per second
writes         millions per second
read : write   roughly 500 : 1
query shape    one hop, small result, very high rate
freshness      recent data is read the most
```

### Why not just MySQL?

It is a fair question, since the data fits tables perfectly well:

```sql
SELECT user_id FROM likes
WHERE  post_id = 881
ORDER  BY created_at DESC
LIMIT  10;
```

And in fact **the data is stored in MySQL, sharded over many thousands of databases.** What MySQL cannot do is answer a billion of these a second.

### Why not MySQL plus memcached?

That is what they had first, the look-aside cache from the previous lesson. It works, and at this scale it has specific weaknesses when the data is a graph:

- **A list of edges is stored as one opaque value.** One new like on a post with two million likes means **deleting and rebuilding a huge cached list**
- **Every product team writes its own cache logic**, its own keys and its own invalidation. Each gets it slightly wrong, in different ways
- **The clients control the cache**, so there is no single place to coordinate refills, and herds are hard to stop

### The idea

So build a service that **understands the data model.** It exposes nodes and edges through a small API, and it owns the caching, the sharding and the invalidation.

```python
tao.obj_get(881)                        # the post
tao.assoc_range(881, "liked_by", 0, 10) # newest 10 likers
tao.assoc_count(881, "liked_by")        # 214
tao.assoc_add(rohan, "likes", 881)      # Rohan likes it
```

Because the cache knows that `assoc_add` adds one edge to one list, **it can update the list and the count in place.** Because all access goes through it, every product gets the same correct behaviour. That is the argument for the whole system, and the rest of the lesson builds it.

### Reading the diagram

Two boxes, with nothing between them: **web servers** and **sharded MySQL.** Put the numbers on the gap: a billion reads a second on the left, and on the right a set of databases that would be delighted with a hundredth of that. The next steps fill the gap.

### What an interviewer will push on

*"Design the backend for likes, comments and friendships at Facebook's scale."* Characterise it first: a graph read with enormous numbers of one-hop queries at about 500 reads per write. Then propose objects and association lists stored in sharded SQL, behind a graph-aware caching tier that owns invalidation.

> **New words**
> - **Node / edge:** an entity in a graph / a relationship between two entities.
> - **One-hop query:** a query that follows edges directly from one node, without going further.
> - **TAO:** Facebook's distributed store and cache for social graph data.

### Check yourself

**1. A feed shows 25 posts and each needs about 20 lookups. How many lookups does one page load make?**
About 500.

**2. What is the drawback of caching "all likers of a post" as a single opaque value?**
Every new like invalidates or rewrites the entire list, which is very expensive for posts with many likes and discards a mostly correct value.

## 2
### Two kinds of thing

The data model has exactly two concepts. That austerity is deliberate, and it is what makes the system scalable.

### Objects

An **object** is a node: an id, a type and some fields.

```
id 42    type user     { name: "Nisha", city: "Pune" }
id 881   type post     { text: "monsoon ready" }
id 77    type user     { name: "Rohan" }
id 5512  type comment  { text: "excellent raincoat" }
```

### Associations

An **association** is a directed edge: from one object, of one type, to another object, with a timestamp.

```
(77,  likes,     881,   t=10:42)    Rohan likes post 881
(881, liked_by,  77,    t=10:42)    the same fact, from the post's side
(42,  authored,  881,   t=08:15)
(881, comment,   5512,  t=10:50)
```

That is the whole model. **Friendships, likes, tags, check-ins, group memberships and event invitations are all associations of different types.**

### The unit is a list

The next idea is the one that matters for performance. **All associations with the same source and the same type form a list, kept newest first, with a count stored alongside it.**

```
(881, liked_by)   count: 214
   [ 77  at 10:42 ]
   [ 93  at 10:39 ]
   [ 12  at 10:31 ]
   [ 58  at 10:12 ]
   ...
```

Now read the questions from the screen in step 1 against that structure:

| On the screen | Operation | Cost |
|---|---|---|
| "214 likes" | Read `count` | **One number. No counting** |
| "Liked by Rohan and…" | Read the head of the list | The first few entries |
| The two newest comments | Head of `(881, comment)` | Two entries |
| Did **I** like this? | Is my id in `(881, liked_by)`? | A point lookup |
| "See more" | Continue from a timestamp | The next page |

Every one is cheap, because **the structure was chosen to match the questions.** Newest first, because feeds show recent things. A stored count, because `SELECT COUNT(*)` over two million likes on every page view would be ruinous.

### In the database

It is two tables per shard:

```sql
CREATE TABLE objects (
  id    bigint PRIMARY KEY,
  type  text   NOT NULL,
  data  bytea  NOT NULL
);

CREATE TABLE assocs (
  id1   bigint NOT NULL,        -- source
  type  text   NOT NULL,
  id2   bigint NOT NULL,        -- target
  time  bigint NOT NULL,
  data  bytea,
  PRIMARY KEY (id1, type, id2)
);

CREATE INDEX ON assocs (id1, type, time DESC);
```

plus a table of counts per `(id1, type)`, updated in the same transaction as the edge.

### How it is sharded

There are trillions of edges, over thousands of databases. The placement rule is:

> **An association is stored on the shard of its source object.**

So everything that starts at post 881, its likers, its comments, its tags and all their counts, **lives together on post 881's shard.** A one-hop query touches one shard. Always.

The shard id is embedded in the object's id when it is created, so finding the right shard is a bit operation and needs no directory:

```python
def shard_of(object_id: int) -> int:
    return object_id >> 48
```

### The price: every edge is stored twice

Look back at the two rows for Rohan's like. *"What has Rohan liked?"* starts at 77 and lives on **Rohan's shard.** *"Who liked 881?"* starts at 881 and lives on **the post's shard.** Each question must be answerable on one shard, so **the edge is written in both directions.**

These are **inverse associations.** Adding a like is therefore:

```
1. write (77,  likes,    881)  on Rohan's shard
2. write (881, liked_by, 77)   on the post's shard
```

Two shards, **and no transaction across them.** If the process dies between 1 and 2, Rohan's profile says he liked the post and the post does not know it. TAO accepts this and repairs such half-edges in the background, which step 8 returns to. For likes, that is a good trade. It would not be for money.

### What is deliberately missing

No joins. No arbitrary `WHERE`. No multi-hop queries. No cross-shard transactions. **Every one of those would make some query touch many shards**, and the system exists to guarantee that the common query touches one. Saying what a design refuses to do, and why, is a strong signal in an interview.

### Reading the diagram

Still two boxes. Put the model inside the database box: objects, lists and counts, divided into shards. Then take "Rohan likes Nisha's post" and say which shards are written, and take "show the post" and say which shard is read.

### What an interviewer will push on

*"How would you model and shard likes?"* As directed associations grouped into per-source, per-type lists ordered by time with a stored count, sharded by source id so reads touch one shard. Store the inverse edge for the other direction, and state the cost: two writes on two shards, repaired asynchronously if one fails.

> **New words**
> - **Object / association:** a node with fields / a typed, directed, timestamped edge between two nodes.
> - **Association list:** all edges of one type from one source, newest first.
> - **Inverse association:** the same relationship stored in the opposite direction.

### Check yourself

**1. On which shard is the edge `(post 881, comment, 5512)` stored?**
On the shard of post 881, the source object.

**2. Why store a count with each association list?**
Counts are displayed constantly. Computing them by scanning a list that may hold millions of edges on every read would be far too expensive.

## 3
### A billion reads, and somewhere to serve them

The data is modelled and sharded. Now put something between a billion reads a second and the databases.

### A cache that speaks the model

The first layer is a tier of cache servers that understand objects and association lists. A web server asks it, and never talks to MySQL.

```
web server:  assoc_range(881, "liked_by", 0, 10)
                 │
                 ▼
cache server for shard(881)
    in memory?  yes → return 10 entries           ~1 ms
                no  → fetch, keep, return
```

The servers in a tier **divide the shards among themselves**, so each shard's hot data is held by one server in the tier. With a high hit rate, well over 99% of reads end here.

Because it knows the structure, it can be clever in ways a plain key-value cache cannot:

- It holds **the head of a list**, the newest few thousand edges, which is what nearly all reads want
- **A count can be served even when the list is not cached**
- **"Did I like this?" can be answered "no" from a cached complete list**, without going to the database to confirm an absence

### Call them followers

These servers are called **followers**, for a reason that will be clear in the next step: they follow a leader, which is the only one that talks to the database.

### One tier is not enough

A tier might be a few hundred machines. Now work out the load. **A billion reads a second over one tier is millions per machine**, far too many. And there is a second problem: making the tier bigger means more servers that every web server must connect to, and a single hot shard is still served by one machine in it.

So there is not one tier. **There are many, each holding the same data.**

```
  web servers          web servers          web servers
      │                    │                    │
      ▼                    ▼                    ▼
┌────────────┐      ┌────────────┐      ┌────────────┐
│ follower   │      │ follower   │      │ follower   │
│ tier A     │      │ tier B     │      │ tier C     │
│ all shards │      │ all shards │      │ all shards │
└────────────┘      └────────────┘      └────────────┘
```

Each tier is a **complete cache of the graph.** A web server is assigned to one tier and sends all its reads there.

### What that buys

| Need | Answer |
|---|---|
| Twice the read capacity | **Add another tier** |
| A very hot object | It is cached **once per tier**, so ten tiers spread it over ten machines |
| A tier is being upgraded | Move its web servers to another tier |
| Limit on connections | Web servers connect only to their own tier |

This is the line in the step: **add another tier to add read capacity.** It is the same move as read replicas for a database, applied to the cache.

### What it costs

Two things, and both lead directly to the next step.

**Memory.** Ten tiers hold roughly ten copies of the hot data. At this read volume, that is a price worth paying.

**Coherence.** This is the serious one. Rohan likes post 881, **and post 881's like list is now cached in ten different places.** Nine of them know nothing about what just happened. Somebody has to tell them.

And there is a related danger on the read side. **When the same list expires or is missing in all ten tiers, ten tiers go to the database for it at once**, and within each tier, perhaps thousands of requests. A layer is needed that can absorb that.

### Reading the diagram

Two new boxes: **follower tier A** and **follower tier B**, between the web servers and MySQL. They hold the same data as each other. Send a read through tier A and then the same read through tier B, and then ask the awkward question: after a write through A, what does B say?

### What an interviewer will push on

*"How do you scale reads to a billion per second?"* A graph-aware cache in multiple independent follower tiers, each caching all shards, with web servers assigned to a tier. Read capacity and hot-object capacity scale by adding tiers. Then raise the cost yourself: several copies must be kept coherent on writes.

> **New words**
> - **Follower tier:** a complete set of cache servers that serves reads for a group of web servers.
> - **Cache coherence:** keeping multiple cached copies of the same data consistent with each other after changes.

### Check yourself

**1. Read traffic doubles. What is the simplest way to add capacity in this design?**
Add another follower tier and assign some web servers to it.

**2. What new problem is introduced by having several tiers that each cache the same list?**
A write must be propagated to all of them, or some tiers will keep serving the old list.

## 4
### Somebody has to be in charge

Rohan taps the heart on post 881. His web server is attached to tier A. Three things need to happen:

1. The edge is **written to the database**
2. **Tier A's** cached list shows it
3. **Tiers B, C and D's** cached lists show it, sooner or later

If each follower did its own writing and told the others, we would have ten writers for the same shard, racing each other and each other's notifications. So add one more layer.

### One leader per shard

For every shard there is exactly one cache server designated the **leader.** It is the only thing that talks to that shard's database.

```
  tier A        tier B        tier C          followers
    │             │             │
    └──────┐      │      ┌──────┘
           ▼      ▼      ▼
         ┌──────────────────┐
         │  leader, shard 9 │                 one per shard
         └────────┬─────────┘
                  ▼
            MySQL, shard 9
```

Two rules follow:

- **A read that misses in a follower goes to the leader**, which answers from its own cache or reads the database
- **A write goes from the follower to the leader**, which performs it

### Follow the like

```
1. web server   ──▶ follower A    assoc_add(881, liked_by, 77)
2. follower A   ──▶ leader 9      forward the write
3. leader 9     ──▶ MySQL 9       BEGIN; insert edge; count += 1; COMMIT
4. leader 9                       update its own cached list and count
5. leader 9     ──▶ follower A    reply: done, here is the change
6. follower A                     apply it, then answer the web server
7. leader 9     ──▶ tiers B, C, D "(881, liked_by) changed"   async
```

### What having a leader buys

**Writes to one shard are serialised.** Two people liking the same post in the same millisecond both go through leader 9, which orders them. There are no races between cache servers to reason about.

**Misses are collapsed.** If ten tiers miss on the same list at once, ten requests reach leader 9, **and leader 9 makes one database query** and answers all ten. The thundering herd from the previous lesson is absorbed by the shape of the system, with no leases needed for it.

**The database is shielded.** It talks to one client per shard, at a rate that client controls.

### Invalidate or refill?

Step 7 of the flow says *changed.* What exactly is sent to the other tiers is a real design choice, and the callout points at it.

**For an object**, send an **invalidation**: *object 881 changed, drop your copy.* It is small, and the next reader fetches one small thing.

**For an association list, invalidation would be wasteful.** Look at what it would do:

```
tier B holds:  (881, liked_by)  count 214, newest 6,000 edges
message:       "invalidate"
tier B:        throws away all 6,000 edges
next read:     miss → fetch 6,000 edges from the leader again

...to learn that ONE edge was added.
```

On a popular post receiving 50 likes a second, **every tier would be discarding and refetching the list continuously.** So for lists, the leader sends a **refill** message describing the change:

```
message:  "(881, liked_by) add 77 at 10:42, count now 215"
tier B:   inserts one edge at the head. count = 215. Done
```

```python
def on_refill(msg):
    cached = lists.get((msg.id1, msg.type))
    if cached is None:
        return                      # we don't hold it. Nothing to do
    if cached.version != msg.prev_version:
        lists.drop(msg.id1, msg.type)   # we missed one. Refetch later
        return
    cached.add(msg.id2, msg.time)
    cached.count = msg.count
    cached.version = msg.version
```

Note the middle branch. **A delta is only safe to apply if we have all the deltas before it.** The message carries the version it expects, and a tier that has missed one falls back to dropping the list. It is a good detail to volunteer, because it is the question that follows "send a delta".

### Is the leader a single point of failure?

For one shard, briefly, yes. It is the obvious objection. **Reads mostly do not need it**, since followers serve hits without it, and when a leader dies another server takes over its shard. Step 8 walks through that.

### Reading the diagram

A new box: **leader tier, one per shard**, between the followers and MySQL. Trace Rohan's like through the seven numbered steps. Then count: how many boxes can talk to the database for shard 9? The answer is the reason for the box.

### What an interviewer will push on

*"How do you keep multiple cache tiers consistent after a write?"* Route all writes for a shard through one leader, which commits to the database and then notifies the follower tiers asynchronously: invalidations for objects, and versioned deltas for association lists so a single new edge doesn't discard a large cached list.

> **New words**
> - **Leader:** the one cache server per shard that performs writes and fills from the database.
> - **Refill message:** a notification describing a change precisely enough for a cache to update its copy in place.

### Check yourself

**1. Five follower tiers miss on the same list at the same moment. How many database queries result?**
Ideally one. The misses go to the shard's leader, which fetches once and answers all of them.

**2. Why send a delta for an association list and not an invalidation?**
An invalidation would discard a large cached list, and force it to be refetched, because of a change to one edge.

## 5
### The heart that unfills itself

Rohan taps the heart. It turns red. He scrolls down, scrolls back up and the post is re-rendered. **The heart is grey again**, and the count says 214.

He taps it again. Now he is confused, support is getting tickets and a product manager is asking why likes "don't work".

### How it could happen

His write went through the leader and into the database. Everything is durable. Now suppose the design had been: *leader replies "ok" and then notifies all tiers, including his, asynchronously.*

```
t = 0 ms    Rohan taps.  write → leader → committed
t = 15 ms   leader replies "ok" to his web server
t = 40 ms   he scrolls back. READ → follower tier A
            tier A has not received the notification yet
            → "214 likes, you have not liked this"    ✗
t = 90 ms   the notification reaches tier A
```

For 75 ms, **the system contradicted something he had just done and seen.**

### The fix is in the order of two lines

Look again at steps 5 and 6 from the previous step's flow. **The leader's reply to the follower that forwarded the write contains the change, and that follower applies it to its own cache before answering the web server.**

```python
def handle_write(op):                      # on follower A
    result = leader_for(op.id1).write(op)  # commit
    apply_locally(result)                  # 1. update MY cache
    return result                          # 2. only then, reply
```

Replay:

```
t = 0 ms    Rohan taps.  write → follower A → leader → committed
t = 15 ms   leader → A: "done: add 77 to (881, liked_by), count 215"
t = 15 ms   A applies it to its cache
t = 16 ms   A replies to his web server
t = 40 ms   he scrolls back. READ → tier A
            → "215 likes, you liked this"             ✓
```

His reads go to tier A, **and tier A was updated before he was told that the write succeeded.** So it is impossible for his next read to miss his like. That property is **read-after-write consistency**, and it cost nothing but doing two things in the right order.

### And everybody else

Nisha, whose post it is, is being served by **tier C.** Tier C hears about the like when the leader's asynchronous notification arrives.

- At t = 40 ms, **Nisha sees 214**
- At t = 120 ms, **Nisha sees 215**

Is that a problem? Ask it as a product question: **would Nisha ever know, or mind?** She does not know that Rohan tapped. A like that appears a tenth of a second later is indistinguishable from a like that happened a tenth of a second later.

### State it out loud

The callout. There is a precise sentence here, and saying it early in an interview changes the quality of the whole conversation:

> **"This gives read-after-write consistency for the writer, and eventual consistency for everyone else."**

Then make it concrete with a table, if there is a whiteboard:

| Who | Sees the change |
|---|---|
| Rohan, on the tier that handled his write | **Immediately** |
| Nisha, on another tier in the same region | Within milliseconds to a second |
| Someone in another region | Within seconds, after replication |
| Anyone, if a notification is lost | **When it is detected or the entry is refreshed** |

### Where the guarantee ends

It is worth knowing the edges, because "read-after-write" is a claim that invites probing:

- **It holds for reads through the same tier.** If Rohan's next request is routed to a different tier, say his web server was drained, he can see the old value for a moment. Keeping a user's requests on one tier makes this rare
- **It holds for the direction that was written through.** The inverse edge is written to another shard, so *"posts Rohan has liked"* may lag behind *"likers of 881"*
- **It says nothing about causality between different objects.** Nisha might see Fatima's reply "thanks Rohan!" before she sees Rohan's comment, if they arrive on different paths

### When this model is not acceptable

And the other half of showing judgement: name the data for which it would be wrong. **A block.** If Nisha blocks someone and that person continues to see her photos from a stale tier for a few seconds, that can matter a great deal. Checks like that are given stronger handling, such as reading from the leader. **One store can offer different guarantees for different association types.**

### Reading the diagram

The same boxes. Draw Rohan's write as a loop: up from tier A to the leader, down to the database and **back through tier A before it returns to him.** Then draw the arrow to tier B and note that it happens after he has his answer. The order of those two arrows is the step.

### What an interviewer will push on

*"A user likes a post and refreshes. Are they guaranteed to see their like?"* Yes, if the follower that forwarded the write applies the leader's result to its cache before replying, and their reads stay on that tier. That is read-after-write for the writer. Other users are eventually consistent, and I'd name the few relations, like blocks, that need more.

> **New words**
> - **Read-after-write consistency:** a client sees its own completed writes in its subsequent reads.
> - **Eventual consistency:** replicas and caches converge to the same value some time after writes stop.

### Check yourself

**1. What must the follower do before acknowledging a write to the client, to give read-after-write?**
Apply the change returned by the leader to its own cache.

**2. A user's write was handled by tier A and their next read is routed to tier D. Can they miss their own write?**
Yes, briefly, until tier D receives the asynchronous notification.

## 6
### Users on other continents

Everything so far is in one region, say Oregon. A user in Dublin would pay **150 ms of ocean for every lookup**, and a page makes hundreds, some of them one after another. It would be unusable.

So Dublin gets its own copy of everything: **its own follower tiers, its own leaders and its own replica databases.**

### The problem with two of everything

If Dublin's databases accepted writes and Oregon's did too, then the same like list could be changed in both places at once, and something would have to merge the results. That is multi-leader replication, with all of its conflicts.

The design declines it, with one rule:

> **Every shard has exactly one primary region. All writes for that shard happen there.** Other regions hold read-only replicas of it.

### Follow a read, in Dublin

Aoife opens Nisha's post.

```
web server, Dublin
   └─▶ follower, Dublin          hit → done            ~1 ms
         └─▶ leader, Dublin      miss
               └─▶ replica DB, Dublin                  ~5 ms
```

**It never leaves Ireland.** Every read, hit or miss, is served within the region.

### Follow a write, from Dublin

Aoife likes the post. Post 881's shard has its primary region in Oregon.

```
1. web server, Dublin   ──▶ follower, Dublin
2. follower, Dublin     ──▶ leader, Dublin
3. leader, Dublin       ══▶ leader, Oregon      across the ocean, 75 ms
4. leader, Oregon       ──▶ DB, Oregon          COMMIT
5. leader, Oregon       ══▶ leader, Dublin      reply, with the change
6. leader, Dublin                               apply to its cache
7. follower, Dublin                             apply to its cache
8. reply to Aoife                               ~160 ms total
```

The write paid for an ocean. **And Aoife still gets read-after-write**, because the change was applied to her local caches on the way back, at 6 and 7, exactly as in the previous step. Her heart stays red.

### Is a slow write acceptable?

Look at the ratio from step 1: **about 500 reads for every write.** We have made 500 operations local and fast at the price of making one operation 150 ms slower, and that one is a tap on a heart, which the app can show as red instantly while the request is in flight. **It is a very good trade, and saying why is the answer.**

### How the others find out

Meanwhile, two streams carry the change outwards:

- **Database replication** copies the committed rows from Oregon to Dublin's replica, and to Singapore's and so on
- **Refill and invalidation messages** travel to the caches in each region, **delivered as the change arrives in that region's replica.** That ordering matters: if the invalidation beat the data, a cache would refetch the old value from the local replica and keep it. It is the same bug as in the distributed cache lesson, and the same fix

So Sean, also in Dublin but on another tier, sees Aoife's like shortly after replication delivers it, typically well under a second.

### Primary per shard, not per company

A detail that is easy to miss. **Different shards can have different primary regions.** There is no single "main" data centre. Shards of mostly European users can be primary in Dublin, so those users' writes are local, and shards of American users are primary in Oregon.

| | One primary region for everything | **Primary per shard** |
|---|---|---|
| Writes from far away | Always slow for them | Fast for most users' own data |
| Loss of that region | **All writes stop** | **Only its shards** need a new primary |

### When a region is lost

If Oregon goes dark, Dublin **keeps serving all reads**, from data that stops getting fresher. Writes to shards that were primary in Oregon fail, until those shards are failed over: a replica in another region is promoted to primary. Because replication is asynchronous, **the last moments of writes may be missing from it.** That is the stated price of not making every write wait for two continents.

### Reading the diagram

New boxes: a **replica region leader** and a **replica database**, with three labelled arrows: *forward writes*, *replication* and *refill · invalidate.* Put Aoife on the replica side and trace her read, and then her like. Which of the three arrows does each use?

### What an interviewer will push on

*"How does this work across regions?"* Each shard has one primary region. Reads are served entirely locally from regional caches and replicas, writes are forwarded to the primary leader and the response updates the local caches for read-after-write. Invalidations follow replication so caches don't refill with old data.

> **New words**
> - **Primary region:** the one region where writes for a given shard are committed.
> - **Failover:** promoting a replica to primary after the previous primary becomes unavailable.

### Check yourself

**1. A user in Singapore reads a post whose shard is primary in Oregon. Does the read cross the ocean?**
No. It is served from Singapore's caches or its replica database.

**2. Why is it acceptable for cross-region writes to be 150 ms slower?**
Writes are a very small share of traffic compared with reads, and the interface can reflect the action immediately while the write completes.

## 7
### Then a footballer posts

The design assumes that load spreads out: billions of objects, hashed over thousands of shards. **Social graphs do not cooperate.** Most accounts have a few hundred connections. A handful have **six hundred million followers.**

At 9:07 pm, one of them posts a photo from a dressing room with a trophy in it.

### Three different problems

It is worth separating them, because they have different fixes.

**Problem 1: one object, read by millions at once.**

The post object, object 5561, is read **two million times a second.** It lives on one shard. Within each follower tier, that shard is served by **one machine.** Ten tiers means ten machines sharing two million reads a second: 200,000 each, for one key. They saturate.

**Problem 2: one list, far too big to cache.**

`(footballer, followed_by)` has **600 million entries.** At even 16 bytes per edge, that is about **10 GB for a single list.** Caching it is out of the question, and so is returning it.

**Problem 3: one list, changing constantly.**

`(5561, liked_by)` is receiving **80,000 new likes a second.** Every one is a write through the same leader, an update to the same count row and a refill message to every tier in every region.

### Fixes for problem 1: spread the reads

- **Clone the hot shard** onto several servers within a tier, and spread requests for it over them
- **Cache the object in the web servers themselves**, for a few seconds. There are tens of thousands of web servers. If each fetches the post once every five seconds, **two million reads a second become a few thousand**
- **Detect hotness automatically.** The cache already counts accesses, and can tell clients *"this one is hot, keep a local copy for a bit."* No human knows in advance that it will be 9:07 and a trophy

```python
def get_object(oid):
    local = hot_cache.get(oid)
    if local is not None:
        return local
    obj, hint = follower.obj_get(oid)
    if hint.hot:
        hot_cache.set(oid, obj, ttl=5)
    return obj
```

### Fixes for problem 2: ask the question from the other end

This is the most elegant of them. The app wants to know: **does Aoife follow this footballer?**

The naive query searches the footballer's list of 600 million followers. **But the same fact is stored in the other direction**, because of inverse edges, in Aoife's list of accounts she follows, **which has 312 entries.**

```
✗  is aoife in (footballer, followed_by)?    600,000,000 entries
✓  is footballer in (aoife, follows)?                312 entries
```

Same answer. **Always query from the low-degree side.** The same trick answers *"which of my friends liked this?"*: do not scan the 3 million likers. Take my 400 friends and check which of them are in the set.

```python
def friends_who_liked(viewer, post):
    friends = tao.assoc_range(viewer, "friend")      # ~400
    return tao.assoc_get(post, "liked_by", friends)  # point lookups
```

And the screen never needs the big list itself. It needs **the count, which is one number, and the first few entries.**

### Fixes for problem 3: do less per like

80,000 likes a second on one counter means 80,000 transactions a second contending on one row.

- **Batch the increments.** The leader collects likes for 100 ms and applies `count += 8,000` once. Ten updates a second in place of 80,000
- **Coalesce the refill messages** the same way. Tiers get "count is now 3,481,220" a few times a second, and not 80,000 messages
- **Let the displayed number be approximate.** The screen says **3.4M.** Nobody can tell whether it is 3,481,220 or 3,479,904, so it does not need to be exact this second

The edges themselves are still stored individually, so that Aoife's own heart stays red. **It is the count that can be lazy.**

### The general pattern

All three fixes are versions of one question, and it is a good one to say out loud: **"what does the screen actually need?"**

| It seemed to need | It actually needs |
|---|---|
| The latest copy of the post, from the server | **A copy from the last five seconds** |
| The list of 600 million followers | **Yes or no, about one viewer** |
| An exact like count in real time | **A number to two significant figures** |

### Reading the diagram

No new boxes. Put the footballer's post on shard 9 and light up everything that the 9:07 traffic touches. Then apply the three fixes one by one, and for each say **which box stopped glowing.**

### What an interviewer will push on

*"What happens when a celebrity with 600 million followers posts?"* Separate the problems: hot object reads are spread with shard clones and short client-side caching, existence checks are answered from the viewer's small list via the inverse edge and the like counter is batched and displayed approximately.

> **New words**
> - **High-degree node:** a node with an extremely large number of edges.
> - **Hot key:** a single item receiving a disproportionate share of traffic.
> - **Write coalescing:** combining many updates to the same value into fewer writes.

### Check yourself

**1. How can you check whether user U follows an account with 500 million followers without touching the large list?**
Look for the account in U's own list of followed accounts, using the inverse association.

**2. A post receives 50,000 likes a second. How can the load on its count row be reduced?**
Accumulate increments for a short window and apply them in one update, accepting that the displayed count lags slightly.

## 8
### Things break

The last step is failure. Three of them, from most common to most subtle.

### Failure 1: a follower dies

A cache server in tier B loses power.

**Very little happens.** Its shards are picked up by other servers in the tier, or its web servers fail over to another tier. They miss, fetch from the leaders and warm up. No data is lost, because **a follower holds nothing that is not somewhere else.** It is the benefit of keeping them as pure caches.

### Failure 2: a leader dies

The leader for shard 9 stops responding. This one deserves more thought, because the leader had two jobs. Separate them.

**Reads that miss.** These used to go to leader 9. Followers detect the timeout and **read shard 9's database directly.** Hits were never affected. So reads continue, with somewhat higher database load and without the leader's herd protection.

**Writes.** These need something to serialise them and to notify the tiers. **A substitute leader is chosen**, another server in the leader tier, and writes for shard 9 are routed to it.

```python
def write(op):
    for server in leaders_for(op.shard):   # primary first, then substitutes
        if health.ok(server):
            return server.write(op)
    raise Unavailable(op.shard)
```

The substitute has one more responsibility. **When the original leader returns, its cache is out of date**: writes happened that it never saw. So the substitute records what it changed and sends invalidations, including to the returning leader, before that leader is trusted again. Otherwise the old leader would come back and serve, and propagate, stale lists.

So the user-visible effect of a dead leader is roughly: **a few seconds of slower likes on a small fraction of content.**

### Failure 3: half a fact

This one is not about a machine. Recall from step 2 that an edge and its inverse live on **different shards, written without a transaction.**

```
Rohan likes post 881

  step 1   write (77,  likes,    881)   shard 4    ✓ committed
           ── web server is restarted by a deploy ──
  step 2   write (881, liked_by, 77)    shard 9    ✗ never happened
```

The graph now contains half a like. **Rohan's activity log says he liked the post. The post's count does not include him, and Nisha will never get a notification.** And nothing will notice by itself, because each shard is internally consistent.

### Why not a distributed transaction?

The obvious fix is two-phase commit across shards 4 and 9. Price it: **every like, comment and follow would hold locks on two shards and wait for extra round trips, sometimes across an ocean**, and a slow or failed participant would block the other. At millions of writes a second, that is a high and permanent cost, paid to prevent a rare and mild error.

### Repair it afterwards

So TAO accepts the window and **closes it in the background.** A process scans recent associations and checks that each one's inverse exists.

```python
def repair_inverses(shard, since):
    for a in shard.assocs_written_after(since):
        inv = INVERSE.get(a.type)          # likes → liked_by
        if not inv:
            continue
        target = shard_of(a.id2)
        if not target.exists(a.id2, inv, a.id1):
            target.assoc_add(a.id2, inv, a.id1, a.time)   # idempotent
```

A minute later, post 881 learns that Rohan liked it.

Note what makes this safe: **adding an edge is idempotent**, so it does no harm if the second write had in fact happened and only the response was lost. The subtle case is a deletion, an unlike, which must leave enough of a trace that the repairer does not helpfully recreate it. It is the tombstone problem from the key-value store lesson.

### Know which data this suits

The judgement to voice: **eventual repair is right when a temporary inconsistency is cheap.** A missing like for a minute is cheap. *"A was debited and B was not credited, we'll fix it in a minute"* is not. Where the two halves must appear together, use a store with transactions.

### What this store is not

The callout closes the lesson. **TAO answers one-hop questions.** Consider:

> *"Suggest people I may know: friends of friends of mine, ranked by mutual friends."*

400 friends, each with 400 friends, is **160,000 lookups for one request**, followed by counting and sorting. Running that on the serving path would be absurd. Questions like it belong **in an offline job** that computes suggestions overnight and stores the results, or **in a specialised index** built for that query. Knowing where the boundary of a system lies is part of designing it.

### The whole answer, in one minute

> "The data is objects and typed associations, stored in sharded MySQL, with each source's edges grouped into time-ordered lists with counts on one shard. Reads are served by multiple follower cache tiers. Writes go through one leader per shard, which commits and then sends versioned refills or invalidations to the tiers, giving read-after-write to the writer and eventual consistency to others. Each shard has a primary region, with local reads everywhere. Inverse edges are written without a transaction and repaired asynchronously, and it deliberately does one hop only."

### Reading the diagram

The complete system, with one last box: **inverse repair**, pointing at the database. Delete the leader box and narrate a read and a write. Then restore it, cut a like in half and narrate the next minute.

### What an interviewer will push on

*"The forward edge is written and the process crashes before the inverse edge. What then?"* There is no cross-shard transaction, so the graph is temporarily inconsistent. A background job verifies recent edges and adds missing inverses idempotently. I accept that for likes and follows because the cost of 2PC on every write is far higher, and I wouldn't for payments.

> **New words**
> - **Substitute leader:** a server that temporarily takes over writes for a shard whose leader is unavailable.
> - **Read repair / background repair:** detecting and fixing inconsistencies after the fact, in place of preventing them with coordination.

### Check yourself

**1. A shard's leader is down. Can users still see posts stored on that shard?**
Yes. Followers serve cached data and can read the database directly on a miss.

**2. Why doesn't TAO use a distributed transaction for an edge and its inverse?**
It would add locking and extra round trips to every write at enormous volume, to prevent a rare inconsistency that is cheap to repair.

**3. "Find the shortest chain of friends between two users." Should this run on TAO?**
No. It is a multi-hop query that could touch a huge number of nodes. It belongs offline or in a purpose-built index.
