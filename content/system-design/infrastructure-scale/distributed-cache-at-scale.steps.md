## 1
### A cache that is no longer optional

On a small site, a cache makes things faster. Switch it off and pages take 400 ms in place of 80. Annoying.

This lesson is about the other situation, described by Facebook in a paper called *Scaling Memcache at Facebook*. At that size, **the cache is what keeps the database alive.** Switch it off and there is no slow site. There is no site.

### Do the arithmetic

Loading a social feed is not one query. It is hundreds of small ones: each post, each author's name, each photo's metadata, each like count, each privacy setting. Multiply by the number of people scrolling:

```
reads                          1,000,000,000 per second
cache hit rate                 99%

served by the cache            990,000,000 per second
misses, which reach the DB      10,000,000 per second
```

The database fleet is built to serve **ten million a second.** It could not serve a billion, or a tenth of that.

### The sensitive number

Now change the hit rate by one point and watch.

| Hit rate | Reaches the database | Compared with 99% |
|---:|---:|---:|
| 99.5% | 5 million/s | half |
| **99%** | **10 million/s** | **1×** |
| 98% | **20 million/s** | **2×** |
| 95% | 50 million/s | 5× |
| 90% | 100 million/s | **10×** |

Look at the third row. **Losing one percentage point of hit rate doubles the load on the database.** A deploy that changes a key format, a batch of servers restarting empty, a bug that shortens a TTL: each can do that in seconds.

The reason is that the database sees the **misses**, and misses went from 1% to 2%. It helps to train yourself to think in miss rate and not hit rate. "99% to 98%" sounds like nothing. **"Misses doubled" sounds like a page.**

### So the problems are different

Once the cache is load-bearing, the interesting questions change. They are the outline of the lesson:

| Question | Step |
|---|---|
| How does a read and a write actually flow? | 2 |
| How does a **wrong** value get into the cache and stay there? | 3, 4 |
| What if the web server crashes before it invalidates? | 5 |
| What if a cache server dies, and its misses land on the database? | 6 |
| What if the database replica in this region is behind? | 7, 8 |
| What if the whole cache restarts empty? | 9 |

Every one is a way of either **serving wrong data** or **sending too much to the database.** Those are the only two ways this system fails, and it is a good organising sentence for an interview.

### What the cache is, physically

Thousands of machines running **memcached**: a hash table in memory, with `get`, `set` and `delete`. The servers know nothing about each other. All the intelligence is in the clients and in a routing layer in front.

A key is assigned to a server by **consistent hashing**, so that adding or losing a server moves only a small share of keys.

### One page, hundreds of keys

One more property to notice early. Because a page needs hundreds of values, and they are spread over hundreds of servers, **a single page load talks to a large part of the cache fleet.** That has two consequences: requests must be **batched and parallel**, and the page is as slow as the slowest server it waits for, which is the tail latency problem from the search engine lesson.

### Reading the diagram

Four boxes: **web servers**, a **cache router** marked *batch · hash*, a **cache pool** and the **primary database.** Note the two different arrows leaving the web servers. One is for *batched gets* and goes to the router. The other says *miss → read, write* and goes to the database. Put the numbers on them: a billion on the first and ten million on the second.

### What an interviewer will push on

*"Your cache hit rate dropped from 99% to 97%. How worried are you?"* Very. Misses went from 1% to 3%, so database load has tripled. Reason in miss rate, find what changed and be ready to shed load before the database saturates.

> **New words**
> - **Hit rate / miss rate:** the share of reads answered by the cache / the share that must go to the database.
> - **Load-bearing cache:** a cache without which the backing store cannot serve the traffic at all.
> - **memcached:** a widely used in-memory key-value cache server.

### Check yourself

**1. A system serves 2 million reads a second at a 98% hit rate. What is the database read load, and what is it at 96%?**
40,000 a second, rising to 80,000.

**2. Why is "the hit rate only fell by one point" a misleading reassurance?**
The database serves the misses. At 99%, one point is a doubling of its load.

## 2
### The three rules

The pattern is called **look-aside** caching, because the application looks to the side, at the cache, before going to the database. It fits in three rules.

1. **To read: ask the cache.** If it has the value, done
2. **On a miss: read the database, then put the value in the cache** for the next person
3. **To write: update the database, then delete the key from the cache**

```python
def get_user(user_id):
    key = f"user:{user_id}"
    value = cache.get(key)
    if value is not None:
        return value                         # rule 1

    value = db.query_user(user_id)           # rule 2
    cache.set(key, value)
    return value


def rename_user(user_id, name):
    db.update_user(user_id, name=name)       # rule 3
    cache.delete(f"user:{user_id}")
```

### Follow a name change

Sunita changes her display name to **Sunita Rao.**

```
1.  cache: user:42 → "Sunita"          db: "Sunita"
2.  UPDATE users SET name='Sunita Rao'  db: "Sunita Rao"
3.  DELETE user:42 from cache          cache: (empty)
4.  a friend loads her profile         miss
5.  read db, set cache                 cache: "Sunita Rao"
6.  next 10,000 views                  hits
```

One miss, and then the new name is served from memory.

### Why delete, and not update the cache?

This is a standard interview question and it has a proper answer. Why not have step 3 *write* the new value into the cache?

Because **two writes can arrive in different orders at the two systems.** Sunita changes her name twice in quick succession, handled by two web servers:

```
server A:  db ← "Sunita R"
server B:  db ← "Sunita Rao"         db is now "Sunita Rao"
server B:  cache ← "Sunita Rao"
server A:  cache ← "Sunita R"        cache is now "Sunita R"   ✗
```

A was slow between its two lines. **The database and the cache now disagree, and nothing will ever fix it.** Run the same interleaving with deletes and both servers leave the key empty, and the next reader fetches the right value.

> **A delete is idempotent and order does not matter.** Deleting twice, late or out of order is safe. Setting is none of those things.

### Why database first, then delete?

The other ordering question. Suppose we deleted first:

```
1.  delete user:42
2.              ← a reader misses, reads the db (still "Sunita"), caches "Sunita"
3.  db ← "Sunita Rao"
```

**The old value has been put back, before the write even happened**, and stays. Deleting after the commit closes that window. (It does not close every window. Step 3 is about the one that is left.)

### The router

At this scale there is a layer between the web servers and the cache machines, and the diagram draws it. Facebook's is called **mcrouter.** It does three jobs:

- **Hashes each key to a server**, so application code does not know the fleet's layout
- **Batches.** A page needs 400 keys, of which 30 live on server 17. Those go as one request and not thirty
- **Pools connections.** Without it, every web server would hold a connection to every cache server, which is millions of connections

In code, the application's habit changes from a loop to one call:

```python
# 400 round trips
names = [cache.get(f"user:{i}") for i in ids]

# a handful of parallel round trips
names = cache.get_many([f"user:{i}" for i in ids])
```

A subtler part of the same work: keys that depend on each other are arranged so that a page needs **as few sequential rounds as possible.** Fetch everything that can be fetched now, in parallel, and then whatever needed those answers.

### What the cache does not do

Look at what the cache servers know: nothing. They do not read the database, do not know that keys relate to rows and do not talk to one another. **All the correctness rules live in the clients and around them.** That keeps the servers extremely simple and fast, and it means that every race in the next step is a race between clients.

### Reading the diagram

The same four boxes, now with the three rules on them. Trace a read that hits, a read that misses and a rename, saying which arrows each uses and in which order. Then trace the rename with step 3's delete removed, and describe what Sunita's friends see next week.

### What an interviewer will push on

*"On a write, do you update the cache or delete from it?"* Delete, after the database commit. Concurrent writers can apply cache sets in a different order from their database writes and leave a stale value permanently, whereas deletes are idempotent and order-independent.

> **New words**
> - **Look-aside cache:** a cache that the application checks and fills itself, with the database as the source of truth.
> - **Invalidation:** removing a cached value because the underlying data has changed.
> - **Batching:** combining many small requests into fewer larger ones.

### Check yourself

**1. In look-aside caching, what are the steps on a miss?**
Read the value from the database, store it in the cache and return it.

**2. Two servers update the same row and each then sets the cache to its own value. What can go wrong?**
The sets can arrive in the opposite order to the database writes, leaving the older value in the cache indefinitely.

## 3
### Two bugs that only exist under load

The three rules are correct when you read them. Both problems in this step appear only when many clients run them at once, which is why they are never found in testing.

### Bug 1: the stale set

Sunita is renaming herself again, and at that moment her friend Dev opens her profile. Read the timeline slowly.

| | Dev's web server | Sunita's web server | DB | Cache |
|---|---|---|---|---|
| t1 | get `user:42` → **miss** | | Sunita | empty |
| t2 | read DB → `"Sunita"` | | Sunita | empty |
| t3 | *(pauses: GC, 300 ms)* | | Sunita | empty |
| t4 | | DB ← `"Sunita Rao"` | **Sunita Rao** | empty |
| t5 | | **delete** `user:42` | Sunita Rao | empty |
| t6 | *(wakes up)* **set** `"Sunita"` | | Sunita Rao | **Sunita** ✗ |

Every line followed the rules. Dev's server read on a miss and filled. Sunita's server wrote and then deleted. **And the cache now holds the old name, with the invalidation already in the past.** Nothing is going to remove it. Sunita will see her old name until a TTL expires or she edits her profile again.

The gap is between t2 and t6: **a reader is holding a value that it read before a write, and storing it after that write's delete.** Normally that gap is a millisecond and nothing happens in it. At a billion reads a second, a one-in-a-million interleaving happens **a thousand times a second.**

This is called a **stale set.**

### Bug 2: the thundering herd

The second bug is about volume. A very famous person posts, and the key `post:9981` is being read **50,000 times a second**, all hits.

They fix a typo.

```
t = 0 ms    write to DB
t = 1 ms    delete post:9981
t = 1 ms    ── every reader now misses ──
t = 1–50 ms 2,500 requests arrive. All miss.
            All 2,500 run the same query
            against the same database shard.
```

Refilling takes perhaps 50 ms. **In those 50 ms, thousands of web servers each independently conclude that they should fetch this value.** The shard receives 2,500 identical queries at once, slows down, so the refill takes longer, **so even more requests miss.**

One correct delete of one key has knocked over a database. This is a **thundering herd**, also called a cache stampede.

### Why the obvious fixes are not enough

| Suggestion | Problem |
|---|---|
| "Put a TTL on everything" | Bounds how long a stale set lasts, **and still serves wrong data until then.** Does nothing for the herd, and expiry causes herds of its own |
| "Delete again a second later" | Helps with the first bug most of the time. **A longer pause beats it.** And it doubles the deletes and the herds |
| "Take a distributed lock on every miss" | Correct, **and adds a round trip to another system on every miss**, plus the question of what happens when the lock holder dies |
| "Update the cache on write" | Recreates the ordering bug from step 2 |

### State the two requirements precisely

Looking at the two timelines side by side tells you what a fix must do:

1. **A fill must be refused if the key was deleted after the filler missed.** That kills the stale set
2. **Only one client per key should be allowed to fetch from the database at a time.** That kills the herd

It is rather satisfying that one mechanism does both, and it is the next step.

### How you would ever notice

A practical aside that interviewers appreciate. The herd announces itself: a shard's query rate spikes. **The stale set is silent.** There is no error, no slow query and no alert, only a user ticket saying "my name is wrong for some people."

So large systems run a **consistency checker**: a background job that samples keys, compares the cached value with the database and reports the disagreement rate. It turns an invisible class of bug into a graph. If asked "how would you know this is happening?", that is the answer.

### Reading the diagram

The boxes have not changed, which is the point: **both bugs live in the timing of arrows that already exist.** Act out bug 1 with two fingers on the diagram, one for Dev's server and one for Sunita's, and stop at the moment after which it can no longer be prevented.

### What an interviewer will push on

*"With look-aside caching and delete-on-write, can the cache ever hold stale data indefinitely?"* Yes. A reader can miss, read the old value, pause and set it after a concurrent writer has committed and deleted. Walk the interleaving. Separately, deleting a hot key causes a stampede of identical database reads. Both are addressed by leases.

> **New words**
> - **Stale set:** storing in the cache a value that was read before a newer write and its invalidation.
> - **Thundering herd (cache stampede):** many clients missing on the same key at once and all querying the backing store.

### Check yourself

**1. Which single interleaving produces a stale set?**
A reader misses and reads the old value, a writer then updates the database and deletes the key and the reader finally sets the old value into the cache.

**2. Why can deleting one popular key overload a database?**
Until the value is refilled, every request for it misses, and at high request rates thousands of clients query the database for the same row simultaneously.

## 4
### A ticket to fill

The fix is small. **When a `get` misses, the cache server hands the client a token along with the miss**, a random number called a **lease.** To store a value, the client must present it.

That is nearly the whole idea. Now run both bugs against it.

### Bug 1 again, with leases

| | Dev's web server | Sunita's web server | Cache server |
|---|---|---|---|
| t1 | get `user:42` | | miss. **Issues lease 7781** |
| t2 | read DB → `"Sunita"` | | lease 7781 outstanding |
| t3 | *(pauses, 300 ms)* | | |
| t4 | | DB ← `"Sunita Rao"` | |
| t5 | | delete `user:42` | **delete cancels lease 7781** |
| t6 | set `"Sunita"`, **lease 7781** | | **Refused. That lease is void** |

The stale set is rejected. **The delete left a mark that the late writer could not get past.** The next reader misses, gets a fresh lease and stores `Sunita Rao`.

Dev's page still shows the old name, once, which is fine: he asked before the rename. What matters is that **it did not poison the cache for everybody else.**

### Bug 2 again, with leases

The famous post is edited and its key is deleted. 2,500 requests arrive in 50 ms.

- **Request 1** misses and is given lease 9012: *"you fetch it"*
- **Requests 2 to 2,500** miss and are told: ***"someone is already fetching this. Ask again in 10 ms"***
- Request 1 reads the database, once, and sets the value with its lease
- **The others retry 10 ms later, and hit**

**2,500 database queries have become one.** The server enforces it by issuing a lease for a given key only occasionally. Facebook's paper describes one token per key every 10 seconds by default, and reports that for a set of keys prone to herds, **peak database queries fell from 17,000 a second to 1,300.**

### In code

The client's read path gains two branches:

```python
def get(key, loader):
    for _ in range(20):
        r = cache.get(key)
        if r.hit:
            return r.value
        if r.lease:                      # I am the chosen filler
            value = loader()
            cache.set(key, value, lease=r.lease)
            return value
        sleep(0.01)                      # someone else is filling
    return loader()                      # gave up waiting
```

And the server's logic, conceptually:

```python
def on_get(key):
    if key in values:
        return Hit(values[key])
    if recently_leased(key):
        return Wait()
    leases[key] = token = random_token()
    return Miss(lease=token)

def on_set(key, value, token):
    if leases.get(key) != token:
        return Refused()                 # cancelled or superseded
    values[key] = value
    del leases[key]

def on_delete(key):
    values.pop(key, None)
    leases.pop(key, None)                # this line fixes bug 1
```

Read the last line of `on_delete`. **The entire stale-set fix is that a delete also forgets the lease.**

### If you know compare-and-set, you know this

It may help to see the family resemblance. A lease is **a compare-and-set on the absence of a value**: *store this, provided nothing has invalidated the key since I looked.* It is the same shape as `WHERE status = 'free'` for a seat and `parent_version` in file sync.

### The awkward cases

Three questions that follow naturally:

- **What if the chosen filler crashes?** Its lease simply times out, and a later miss is given a new one. Nobody waits for ever, and the `return loader()` at the bottom of the client is the last resort
- **Isn't waiting 10 ms bad for those 2,499 requests?** It is far better than what they would have got, which was a slow answer from a database being crushed by all of them
- **Can we avoid waiting at all?** For many values, yes. **Keep the just-deleted value aside for a short time and let waiting clients use it**, marked as stale. For a like count, a number that is one second old is perfectly good. The paper describes this too, and it is opt-in per use, because for a privacy setting it would be wrong

### What leases do not solve

Leases assume that **the delete happens.** Look back at the write path: it is two steps, commit to the database and then delete the key. A web server that dies between them leaves a stale value, with no lease involved at all. That is the next step.

### Reading the diagram

The change on this step is marked **+ leases**, and no box was added. It is a protocol between the router, the cache servers and their clients. Narrate the famous post's typo fix along the arrows and count how many times the arrow to the database is used. (Once.)

### What an interviewer will push on

*"How do you prevent both stale sets and thundering herds?"* Leases. A miss returns a token that must be presented to set the value, a delete invalidates outstanding tokens so late fills are rejected and only one token per key is issued in a short window so other clients wait and retry.

> **New words**
> - **Lease:** a token issued on a cache miss, granting the right to fill that key unless it is invalidated in the meantime.

### Check yourself

**1. A client obtained a lease, then the key was deleted and then the client tries to set its value. What happens?**
The set is refused, because the delete cancelled the lease.

**2. 1,000 clients miss on the same key within 20 ms. With leases, roughly how many query the database?**
One. The others are told to wait briefly and then find the value in the cache.

## 5
### The line of code that may never run

Look at the write path once more:

```python
def rename_user(user_id, name):
    db.update_user(user_id, name=name)       # committed
    #  ← the process is killed here
    cache.delete(f"user:{user_id}")          # never runs
```

The database says *Sunita Rao.* **The web server was restarted by a deploy between the two lines**, so the cache says *Sunita*, and nothing in the system knows that anything is owed.

It is rare per request. **There are thousands of web servers and they are deployed several times a day**, so it is not rare. Other ways to lose the same delete: the cache server was unreachable for two seconds, the packet was dropped, the request timed out, or somebody fixed a row by hand in a SQL console and never thought about the cache at all.

### You have seen this problem

Two systems must both be changed, and there is no transaction across them. **It is the dual write problem**, from the sagas lesson, and the cure is the same: **make one of the writes the source of the other.**

### The database already keeps a list

Every change committed to MySQL is written, in order, to its **commit log**, the binlog, which is how replicas are kept up to date. So the list of "keys that need deleting" already exists, durably, and **a transaction is in it if and only if it committed.**

So run a small daemon next to each database that **reads the log and issues the deletes.** Facebook's is called **mcsqueal.**

```
  web server ──── UPDATE users … ────▶  database
                                          │
                                          │ commit log
                                          ▼
                                     log tailer
                                          │  "user:42 changed"
                                          ▼
                                     cache router
                                          │  delete user:42
                                          ▼
                                     cache servers
```

```python
def run(position):
    for event in binlog.follow(from_=position):
        for key in keys_for(event):           # user:42, …
            router.broadcast_delete(key)      # every cluster
        save_position(event.position)         # only after sending
```

### Walk the failures through it

| What goes wrong | Outcome |
|---|---|
| Web server dies right after commit | **Irrelevant.** It is in the log |
| A cache server is down for a minute | The tailer retries. **The delete is delivered late and not lost** |
| The tailer itself crashes | It restarts from its saved position and **re-sends a few deletes, which is harmless** |
| Somebody edits a row by hand in SQL | **It is in the log too.** The cache is invalidated |
| A bug sent wrong deletes for an hour | **Replay the log from an hour ago** |

Note the third row, and why it is safe: **deletes are idempotent.** At-least-once delivery, which is all a log reader can offer, is exactly good enough. That choice in step 2, deleting and not setting, is paying off again.

And note the last line of the code. **The position is saved after sending**, so a crash in between repeats work and never skips it.

### How does it know which keys?

A row changed. Which cache keys does that affect? `user:42`, obviously, and perhaps `user_friends_names:17` as well.

There are two usual answers. **The application attaches the keys to the transaction**, as a comment in the SQL statement, so they appear in the log with it. Or **the tailer derives them from rules** about tables and columns. Either way, the mapping from data to keys needs an owner, and a key that nobody remembers to list is a key that goes stale.

### Keep the fast delete too

A detail worth mentioning. The log path takes some time, from milliseconds to occasionally seconds. **Sunita reloads her own profile 100 ms after saving it, and she must see her new name.**

So the web server **still deletes the key itself, immediately**, in its own region. That gives read-your-own-write in the common case. **The log is the guarantee behind it.** Fast path for latency, durable path for correctness, which is the same layering as webhooks and reconciliation in the payments lesson.

### Fan-out

At scale, one changed row may need deleting from **many clusters in several regions**, and there are a great many writes. Sending each delete as its own packet to each server would be an enormous number of packets, so the tailer **batches deletes to the routers**, and the routers fan them out to the right servers. Each region's tailers read that region's copy of the database, which also means a remote cache is invalidated **after** its local replica has the new data. Hold that thought for step 7.

### Reading the diagram

A new box: **log tailer, invalidations**, with *commit log* coming in from the database and *delete keys* going out to the router. Kill the web server immediately after its write and trace how Sunita's old name still disappears from the cache.

### What an interviewer will push on

*"The application updates the database and crashes before invalidating the cache. How do you handle it?"* Derive invalidations from the database's commit log with a tailing process, so every committed change produces its deletes, retried until delivered and replayable. Keep an immediate local delete as well for read-your-own-write.

> **New words**
> - **Commit log (binlog):** the database's ordered record of committed changes.
> - **Change data capture:** producing events for other systems by reading a database's commit log.

### Check yourself

**1. Why is at-least-once delivery sufficient for cache invalidations?**
Deleting a key twice has the same effect as deleting it once.

**2. An engineer corrects 5,000 rows with a SQL script. How do the corresponding cache entries get invalidated in this design?**
The changes appear in the commit log, so the log tailer issues deletes for them, with no action from the application.

## 6
### Server 17 is gone

Among thousands of cache machines, several fail every day. Follow one failure.

Server 17 held, by consistent hashing, about **0.1% of the keys.** At 2:14 pm its power supply dies. A billion reads a second means **a million reads a second were going to that one server**, and were hits. They are now misses.

### Option 1: let them go to the database

A million extra queries a second, against a database fleet sized for ten million in total, **and concentrated on the shards that own those keys.** One dead cache box has become a database incident.

### Option 2: rehash

This is the textbook answer, and it is worth seeing why it is dangerous here. Remove 17 from the ring, so its keys move to the surviving servers.

On average that spreads nicely. **But keys are not equally popular.** Among 17's keys is `post:9981`, the famous person's post, which alone receives **400,000 reads a second.** After rehashing it belongs to **server 18**, which was already busy.

```
2:14:00   17 dies
2:14:02   post:9981 rehashes to 18
2:14:05   18 is overloaded and stops responding
2:14:07   18 is removed. post:9981 rehashes to 19
2:14:11   19 is overloaded and stops responding
2:14:13   20 ...
```

**The hot key walks around the ring, killing each server it lands on.** A single failure has become a cascading one, and automatic rehashing was the mechanism that spread it.

### Option 3: a spare pool that takes the hit

What Facebook describes is a small set of machines that normally do nothing, about **1% of the fleet**, which they call **Gutter.** The rule is simple:

> If a cache server does not respond, **do not rehash. Retry the request against the gutter pool.**

```python
def get(key):
    try:
        return pool.server_for(key).get(key, timeout=0.05)
    except Unreachable:
        r = gutter.server_for(key).get(key)
        if r.hit:
            return r.value
        value = db.read(key)
        gutter.server_for(key).set(key, value, ttl=10)
        return value
```

Replay 2:14. Requests for 17's keys time out and go to the gutter. **The first request for `post:9981` misses there, reads the database once and fills the gutter. The next 400,000 are hits.** The database sees a brief bump. Servers 18, 19 and 20 see nothing at all, because nothing was moved to them.

### Two details that make it work

**A short TTL, around 10 seconds.** Normally, stale values are removed by deletes from the log. Broadcasting every delete to the gutter as well would double that traffic, for machines that are usually idle. **So gutter entries simply expire quickly.** The price is that a value served from the gutter can be up to ten seconds stale, which during a hardware failure is an easy trade.

**The gutter uses its own hashing.** 17's keys are spread over all the gutter machines, so no single one of them inherits the whole load.

### And then

A few minutes later, automation replaces server 17. The new machine takes its place, fills from misses over a short period **and traffic drains out of the gutter by itself.** Nobody was paged at 2:14.

### Hot keys deserve their own answer

The story depended on one key being far hotter than the rest, and that is worth addressing even when nothing has failed. **A single key at 400,000 reads a second can saturate a healthy server's network card.** The standard responses:

- **Replicate the key** to several servers, and have clients pick one at random
- **Cache it in the web servers' own memory** for a second. With thousands of web servers, that absorbs nearly all of it
- **Detect hot keys automatically**, from sampled traffic, since nobody knows in advance which post will be the one

### The general principle

It is worth extracting, because it applies well beyond caches: **when a component fails, be careful about automatically moving its load onto its peers.** If the load is what is dangerous, moving it spreads the danger. Sending it to reserved capacity, or shedding some of it, contains the failure. The same reasoning appeared with health checks in the ticketing lesson.

### Reading the diagram

A new box: **spare pool, short TTL**, with an arrow from the router labelled *on timeout.* It is dark on a normal day. Kill the cache pool's hottest server and trace one request for the famous post, first and then second. Which arrows does each use?

### What an interviewer will push on

*"A cache server dies. Why not just rehash its keys to the others?"* A hot key moves with them and can overload its new server, which fails and passes the key on, a cascade. Send requests for the dead server's keys to a small spare pool with a short TTL, and leave the healthy servers' key sets unchanged.

> **New words**
> - **Spare (gutter) pool:** reserved cache servers that handle requests for keys whose normal server is unavailable.
> - **Cascading failure:** a failure that spreads because each failure increases the load on the remaining components.

### Check yourself

**1. Why do entries in the spare pool have a short TTL?**
They are not reached by the normal invalidation broadcasts, so expiry is what bounds how stale they can become.

**2. A key receives 500,000 reads a second on a healthy server. Name one way to reduce the load on that server.**
Replicate the key to several servers, or cache it briefly in each web server's memory.

## 7
### Two data centres and an ocean

The system now runs in two regions. The **primary** database is in Virginia. Singapore has a **read replica** of it, and its own cache. All writes go to Virginia. Reads are served locally, which is why the site is fast in Singapore.

Replication across the Pacific is asynchronous, and usually takes **a few hundred milliseconds.** On a bad day, seconds.

That delay creates a bug that is new, and survives everything we have built so far.

### Follow it slowly

Wei lives in Singapore. He changes his privacy setting from **public** to **friends only.** His cached setting is `privacy:wei`.

```
t = 0 ms     Wei presses Save, in Singapore
t = 90 ms    write commits in Virginia:        primary  = friends
t = 90 ms    Wei's web server deletes
             privacy:wei in Singapore          SG cache = (empty)

t = 100 ms   a stranger opens Wei's profile
             cache miss. Read the LOCAL replica
             ── replication hasn't arrived ──  replica  = public
t = 102 ms   fill the cache                    SG cache = public   ✗

t = 450 ms   replication arrives               replica  = friends
```

At the end of this, **the primary says friends, the replica says friends and the Singapore cache says public.** Wei was told his setting is saved. Strangers can see his photos.

### Check that nothing we built prevents it

Run through the defences one at a time, because it is instructive that they all pass:

- **Delete after commit?** Yes, that was done
- **Leases?** The stranger's server missed *after* the delete, so it got a perfectly valid lease. **No delete happened between its miss and its set.** The fill is legitimate by the rules
- **Read the database on a miss?** It did. It read the database **that is nearest**

The value was read from the right place, at the right time, under the right protocol. **The database it read was simply behind.**

### Name the general problem

The invalidation travelled faster than the data. **A delete is only useful if, by the time someone refills, the source they refill from is up to date.** In one region that is automatic. With asynchronous replicas it is not.

This is **replication lag** meeting cache invalidation, and the combination is worse than either alone: lag by itself would show the old value for 450 ms, **whereas the cache takes that momentary staleness and makes it permanent.**

### Half of the fix is ordering

For readers who did not make the write, there is a neat answer, and it was planted in step 5. **Drive each region's invalidations from that region's own replica log.**

The Singapore log tailer reads the Singapore replica's commit log. So it issues `delete privacy:wei` **at t = 450, at the moment the replica has the new value.** Any bad fill from t = 102 is removed, and the next fill reads `friends`.

```
t = 102 ms   bad fill: public
t = 450 ms   replica applies the change
t = 451 ms   SG log tailer: delete privacy:wei
t = 460 ms   next read: miss → replica → friends   ✓
```

The stale value existed for **about 350 ms and no longer.** For other people seeing Wei's profile, that is the promise we can make: **your change reaches everyone shortly.**

### The other half is Wei himself

One case remains, and users notice it more than any other. **Wei reloads his own settings page at t = 200.**

He misses, or worse, hits the bad fill, **and his setting says public.** He just changed it. He concludes that the Save button is broken, and presses it four more times, or he concludes that the company ignores his privacy.

For the person who made the change, "eventually" is not good enough. They need **read-your-own-writes**, and that is the next step.

### Why not make replication synchronous?

The question that usually comes. Have Virginia wait for Singapore to acknowledge before confirming the write. It would fix this, **at the price of adding a trans-Pacific round trip, around 200 ms, to every write in the company, and making writes fail whenever that link does.** For a social product, that is the wrong trade. It is good to name it and decline it.

### Reading the diagram

Two new boxes: a **replica region** fed by a *replication* arrow from the primary, and a **remote marker** next to the router. Trace Wei's save and the stranger's read, and find the exact moment at which the replication arrow has not finished and the delete has. The marker is the next step.

### What an interviewer will push on

*"You add a second region with an async read replica. What breaks in your caching?"* After a write, a reader in the remote region can miss and refill from the replica before replication arrives, caching the old value. Invalidate from the replica's own log so a delete follows the data, and give the writer read-your-writes separately.

> **New words**
> - **Read replica:** a copy of a database that serves reads and receives changes from the primary.
> - **Replication lag:** the delay before a change committed on the primary is visible on a replica.

### Check yourself

**1. Why don't leases prevent a stale fill from a lagging replica?**
A lease only detects a delete that happens between the miss and the set. Here the delete happened before the miss, and the problem is that the source being read is old.

**2. Why should a region's cache invalidations be driven by that region's replica?**
The delete is then issued after the new data is available locally, so a subsequent refill reads the new value.

## 8
### "I just changed that"

People are very forgiving of seeing other people's updates a second late. They are not forgiving at all of **not seeing their own.** So we want a specific guarantee, and only that one:

> After Wei changes something, **Wei's reads of it are correct immediately.** Everybody else's can catch up in a moment.

### Leave a note

The mechanism is pleasantly low-tech. When Wei's web server performs the write, it first **leaves a marker** in the Singapore region that says: *this key has a fresh write that our replica may not have yet.*

The write path becomes:

```python
def write(key, change):
    marker = f"remote:{key}"
    region_cache.set(marker, 1)           # 1. leave the note
    primary.execute(change, clear=marker) # 2. write in Virginia
    region_cache.delete(key)              # 3. invalidate locally
```

And the read path checks for it **only on a miss**:

```python
def read(key):
    value = region_cache.get(key)
    if value is not None:
        return value

    if region_cache.get(f"remote:{key}"):
        return primary.read(key)     # slow and correct: Virginia
    return replica.read(key)         # fast and normal: Singapore
```

When replication delivers the change to Singapore, **the log tailer deletes the key and the marker together.** From that moment, reads are local again.

### Run Wei's afternoon

```
t = 0     Save. Marker set.                  marker: present
t = 90    committed in Virginia
t = 200   Wei reloads. Miss. Marker present
          → read Virginia, +200 ms.          "friends only"   ✓
t = 450   replication arrives. Tailer
          deletes key and marker.            marker: gone
t = 9 s   Wei reloads. Miss. No marker
          → read Singapore, 2 ms.            "friends only"   ✓
```

He saw the right answer both times. **One read cost him an extra 200 ms, once**, and he did not notice.

### Look at who pays

This is why the design is good. The expensive path, a cross-ocean read, is taken only when **three things are all true**: the cache missed, there is a marker for this key and the marker has not been cleared yet.

That is a tiny share of reads. **Every other read in Singapore, the billions, is served from Singapore as before.** We bought a strong guarantee for the few reads that need it and charged nothing to the rest.

### The alternatives, briefly

It is worth being able to place this among the other ways to get read-your-writes:

| Approach | How | Cost |
|---|---|---|
| **Marker on the key** | As above | An extra write and, occasionally, a remote read |
| **Pin the user to the primary** for a few seconds after any write | A cookie with a timestamp | Simple. **All** their reads go remote for a while, including unrelated ones |
| **Version token** | The write returns a log position, the client sends it with reads and a replica answers only if it has reached it | Precise. Needs positions plumbed through every layer |
| **Read everything from the primary** | | Correct, **and gives up the reason for having the region** |

If asked for the simple answer first, give the second row. It is what most companies actually do.

### Say what each person is promised

The callout is the most transferable advice in the lesson. **State the consistency model in terms of people.** Not "eventual consistency with markers", but:

> "If you change your privacy setting, **you** see the change immediately. **Other people in your region** see it within a second or so. **People on another continent** see it within a few seconds. We never show you an older value of your own data after you've seen a newer one."

A product manager can agree or disagree with that sentence, and an interviewer knows exactly what you have designed. It also exposes the cases that deserve a stronger rule. **A privacy setting that others see as public for 400 ms might be unacceptable**, in which case that one check reads from a path with stronger guarantees. Different data can get different promises.

### Edges

- **The marker itself can be evicted or lost.** Then Wei may briefly see the old value. It is a best-effort guarantee, which is appropriate for most data here
- **A second write to the same key while the first is replicating**: the marker must not be cleared by the first one's arrival. Real implementations tie the marker to the write it belongs to
- **Wei's request lands in another region** because he is travelling: the marker is in Singapore and will not help. A session-level token covers that, if it matters

### Reading the diagram

The **remote marker** box now has a job. Draw three reads through the diagram: one that hits, one that misses with no marker and one that misses with a marker. They should end in three different boxes, at about 1 ms, 3 ms and 200 ms.

### What an interviewer will push on

*"How do you give users read-your-own-writes with async cross-region replicas?"* On write, set a marker for the key in the local region. A miss that sees the marker reads from the primary, and the marker is cleared when replication catches up. Mention pinning the user to the primary briefly as the simpler alternative.

> **New words**
> - **Read-your-writes:** the guarantee that a client sees the effects of its own earlier writes.
> - **Remote marker:** a flag indicating that a key was recently written in the primary region and the local replica may be stale.

### Check yourself

**1. When does a read in the replica region go to the primary under this scheme?**
Only when it misses the cache and a marker exists for that key.

**2. Why is reading every miss from the primary a poor fix?**
It would add a cross-region round trip to a large number of reads that are perfectly fine on the local replica, removing the benefit of the region.

## 9
### Turning it back on

The last scenario is the one that goes wrong for teams that have handled everything else. A new cache cluster is brought online, **or an existing one restarts after a power event.** It comes up healthy, fast and **completely empty.**

### Watch it

Route traffic to it. A hundred million reads a second arrive at a cache with nothing in it.

```
hit rate                      0%
reads reaching the database   100,000,000 / s
what the database can serve    10,000,000 / s
```

**Ten times its capacity, instantly.** The database falls over in seconds. And now notice the trap: **the cache can only fill from the database**, which is down, so the hit rate stays at zero. Restart the database and it is flattened again before it has filled anything.

The system has two stable states: warm cache and healthy database, **or empty cache and dead database.** It will not move from the second to the first by itself. This is a metastable failure, and *"have you tried turning it off and on again"* is precisely what causes it.

### Case 1: a new cluster, while others are healthy

If there is another cluster serving the same data, **fill from it and not from the database.** On a miss, the cold cluster asks a warm sibling:

```python
def get(key):
    r = cold.get(key)
    if r.hit:
        return r.value

    r = warm.get(key)                 # a neighbour's cache
    value = r.value if r.hit else db.read(key)
    cold.add(key, value)              # add: only if still absent
    return value
```

The warm cluster absorbs the misses, and **the database barely notices that anything happened.** Over a few hours the cold cluster's hit rate climbs, and then the fallback is switched off. Facebook calls this **cold cluster warmup**, and reports that it brings a cluster to full service **in hours in place of days.**

There is a race hiding in it, and it is the stale set again: a delete might hit the cold cluster just before we store a value read from the warm one, which has not received the delete yet. Their answer is to **refuse sets for a key for a couple of seconds after it is deleted** in the cold cluster.

### Case 2: everything is cold

No sibling to copy from. Now the only tool is **admission control**: deliberately serve only a fraction of traffic while the cache fills.

```
serve  5% of requests     misses fit within DB capacity
       → cache fills with the hottest keys first
       → hit rate 60%
serve 20% of requests     → hit rate 90%
serve 50% of requests     → hit rate 97%
serve 100%                → hit rate 99%. Done
```

It works quickly, because of the shape of traffic: **a small number of keys account for a large share of reads**, so even the first 5% of requests fills the cache with most of what matters. Each increase is gated on the database's health.

For the 95% turned away at the start, that means an error page or a simplified page for a while. **It is the right choice, because the alternative is 100% turned away for much longer.**

### This has to exist before the day

Neither mechanism can be written during the incident. So: a **load shedding control** that works and has been tested, a **runbook** that says *do not restart the cache tier all at once* and deploys that **roll through cache servers a few at a time**, so that the hit rate never drops far. Some teams also snapshot cache contents to disk, so that a restart is warm.

### What is the fleet sized by?

The callout ends the lesson with a capacity point that surprises people. Ask "how many cache servers do we need?" and the natural answer is to divide the data by the memory per server. **Often that is not the binding limit.**

```
working set         200 TB      at 128 GB each   →  ~1,600 servers
request rate        1B /s       at 500k/s each   →  ~2,000 servers
network, 1 KB vals  1 TB/s      at 1 GB/s each   →  ~1,000 servers
```

Here **request rate** decides. With larger values it would be the network. With a large and rarely read data set it would be memory. **Do all three and say which limit you hit first**, because it changes what an optimisation is worth: compressing values helps a network-bound fleet and does nothing for a request-bound one.

### The whole answer, in one minute

> "Look-aside caching with delete-on-write, behind a router that hashes and batches. At this scale the cache is load-bearing, so I design for miss rate. Leases stop stale sets and stampedes, invalidations are driven from the database commit log so they can't be lost and a small spare pool absorbs a failed server's keys instead of rehashing them. Across regions, deletes follow the replica's log, and a marker gives writers read-your-writes. Cold clusters warm from a sibling, and a fully cold tier comes back behind admission control."

### Reading the diagram

The complete system. Cover the cache pool with your hand, all of it, and lift your hand: it is back and empty. Narrate the next sixty seconds with no mitigations, and then with each of the two.

### What an interviewer will push on

*"Your entire cache tier restarts. What happens and how do you recover?"* The miss rate goes to 100% and the database is overwhelmed, and it won't recover by itself because the cache can only fill from the database. Warm from a sibling cluster if there is one, otherwise shed most traffic and ramp up as the hit rate climbs.

> **New words**
> - **Cold / warm cache:** a cache that is empty / one that already holds the frequently read data.
> - **Admission control:** deliberately limiting the traffic accepted so that the system stays within capacity.

### Check yourself

**1. Why won't a system with an empty cache and an overloaded database recover on its own?**
The cache fills from database reads, and the database cannot complete reads while it is overloaded, so the hit rate stays low and the overload persists.

**2. Why does serving only 5% of traffic fill a cache surprisingly fast?**
Reads are heavily skewed towards a small set of popular keys, so those are requested and cached almost immediately.

**3. A cache fleet is limited by requests per second. Will compressing cached values reduce the number of servers needed?**
No. Compression helps with memory and network. The binding limit here is the request rate.
