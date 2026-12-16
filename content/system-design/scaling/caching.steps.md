## 1
### What is actually happening

Imagine an online shop. Someone opens the page for a pair of headphones. Their browser sends a request to one of your servers, and to draw the page your code has to ask the database four things:

1. What is this product called, and what does it cost?
2. How many are left in stock?
3. What is its average rating?
4. What are the ten most recent reviews?

The database does real work for each one. It reads the question, decides how to answer it, finds the right rows (some in memory, some on disk), computes the average across a few thousand ratings, sorts the reviews by date, and sends the result back. All together, say 45 milliseconds.

A second later another person opens the same page. Your code asks the same four questions, the database does all of that work again, and it returns **exactly the same answer**. Nobody changed the price. Nobody wrote a review. The average rating is what it was a second ago.

Now repeat that 20,000 times a second. That is the whole problem. No single query is slow. The database is being asked to **recompute an answer it already gave**, thousands of times over.

### Why this gets worse all at once, not gradually

It is tempting to think that a database at 90% is simply "a bit busier" than one at 50%. It is not, and the reason is queues.

Think of a supermarket till. If a cashier is busy half the time, you usually walk straight up. If they are busy 90% of the time, there is nearly always someone in front of you, and often four people. The cashier is no slower. **You are spending your time waiting for your turn.**

A database behaves the same way. As a rough guide, if a query takes 10 ms of actual work:

| How busy the database is | Time spent waiting | Total time you see |
|---|---|---|
| 50% | about 10 ms | about 20 ms |
| 80% | about 40 ms | about 50 ms |
| 90% | about 90 ms | about 100 ms |
| 99% | about 1 second | about 1 second |

So a system at 90% is one small traffic spike away from feeling completely broken. This is why "pinned at 90% CPU" on this slide is an emergency.

### It is also very lopsided

The second line of the step matters as much as the first: 80% of traffic goes to 5% of the products. If you sell a million products, that means about **50,000 products account for 16,000 of your 20,000 requests a second**.

This is what makes caching work. If every request were for a different product, remembering answers would be useless, because nobody would ask for the same one twice. Because traffic is lopsided, remembering a small number of answers covers most of the traffic. Almost all real traffic looks like this: a few videos get most of the views, a few posts get most of the reads.

### "Why not just..."

**...buy a bigger database?** You can, and it is often the right first move. But each size up costs more than the last, there is a largest machine you can buy, and you would be paying to do useless work faster.

**...add an index?** If a query is slow because the database is scanning a whole table, yes, fix that first. An index makes *one query* cheaper. It does nothing about being asked the same cheap query 20,000 times.

**...add read replicas?** A replica is a second copy of the database that answers reads. That is a real option, and large systems use both. But a replica still recomputes every answer. A cache skips the work entirely.

### Reading the diagram

The box on the left is your application. The **4** badge means four identical servers running it. The cylinder on the right is the database. Every request travels the full length of the arrow and back, and the red on the database means it is close to its limit. Watch this arrow as you go through the next steps: the goal of the whole lesson is to make less traffic travel along it.

> **New words**
> - **Query:** one question sent to a database, such as "what is the price of product 42?"
> - **CPU at 90%:** the database's processor is busy 90% of the time.
> - **req/s:** requests per second.
> - **Latency:** how long one request takes from start to finish.
> - **p50 latency:** line up every request from fastest to slowest and take the one in the middle. p50 = 45 ms means half of all requests finished in 45 ms or less. You will also see **p99**: the time that 99% of requests beat, which tells you how bad it is for the unlucky ones.
> - **Index:** an extra structure the database keeps so it can find rows without reading the whole table, like the index at the back of a book.
> - **Read replica:** a copy of the database that is kept up to date and only answers reads.

### Check yourself

**1. A query takes 45 ms and runs fine in testing, but the site crawls at peak time. Why might that be?**
In testing, the database was idle, so you measured only the work. At peak it is nearly fully busy, so most of the time is spent waiting in the queue.

**2. Would a cache help a service where every user only ever reads their own bank statement, once a month?**
Very little. Nobody asks for the same answer twice in a short period, so there is nothing to reuse.

## 2
### The idea

Put a second, much faster store between the application and the database, and keep recent answers in it.

It is faster for two separate reasons. First, **it keeps everything in memory**, and reading memory is thousands of times faster than reading a disk. Second, **it does almost no thinking**. A database has to parse your query, plan it, join tables and sort. A cache does one thing: you give it a name, it returns whatever was saved under that name. It is a dictionary, or a hash map, that lives on its own server.

### Follow one request

Say someone opens product 42 and nobody has looked at it today.

1. The app asks the cache: *do you have `product:42`?*
2. The cache says no. This is a **miss**. (cost: about 1 ms)
3. The app asks the database instead. (cost: about 45 ms)
4. The app saves the answer in the cache under `product:42`, with a note saying "throw this away in 5 minutes". (cost: about 1 ms)
5. The app returns the page. **Total: about 47 ms.**

Notice that this request was *slower* than it would have been with no cache at all. A miss pays for the check and the save on top of the query. Now a second person opens product 42, ten seconds later.

1. The app asks the cache: *do you have `product:42`?*
2. The cache says yes and returns it. This is a **hit**. **Total: about 1 ms.**
3. There is no step 3. The database never hears about this request.

So the deal is: make the first visitor 2 ms slower, and make everyone for the next five minutes 44 ms faster.

### The same thing as code

This is genuinely all there is to it. Read it against the steps above.

```python
def get_product(product_id):
    key = f"product:{product_id}"

    saved = cache.get(key)
    if saved is not None:
        return saved                 # hit

    product = db.load_product(product_id)  # miss
    cache.set(key, product, ttl=300)       # keep 5 min
    return product
```

### How the name is chosen

The key deserves more thought than it looks. The rule is: **everything that can change the answer must be in the key.**

Suppose the page shows prices in the visitor's currency. If the key is just `product:42`, then the first visitor, from India, fills the cache with rupees, and the next visitor, from Germany, is shown rupees. The key needs to be `product:42:EUR`.

The dangerous version of this bug is personal data. If you cache "my orders page" under the key `orders`, the second user to open it sees the first user's orders. That is a data leak caused by one missing word in a string. It should be `orders:user:8812`.

### Where the 1,000 comes from

There are 20,000 reads a second and 95% of them are hits. That leaves 5% that miss, and 5% of 20,000 is 1,000. So the database goes from 20,000 queries a second to 1,000, without being changed at all.

You can do the same arithmetic for how fast it feels. On average:

- 95 requests out of 100 take 1 ms
- 5 requests out of 100 take 47 ms
- the average is (95 × 1 + 5 × 47) ÷ 100, which is **about 3.3 ms**, down from 45

### Why it is called "cache-aside", and what the alternatives are

The cache sits *to the side*. It never talks to the database itself. Your application talks to both and decides what to put in. In the diagram, that is why both arrows start at the app servers: the solid one is the check that happens every time, and the dashed one is used only on a miss.

The main alternative for reads is **read-through**. There, your app only ever talks to the cache, and on a miss *the cache* goes and fetches from the database. Your code gets simpler, but the cache now has to know how to load your data.

Cache-aside is the usual default for one very practical reason. If the cache server dies, your code already knows how to get the answer from the database. It gets slower, but it still works.

### What an interviewer will push on

*"You said 95% hit rate. Where did that number come from?"* This is a very common follow-up, and "it's typical" is a weak answer. A strong one reasons from the data: how much of the traffic goes to how few items, whether those items fit in the cache's memory, and how long an entry lives compared with how often it is read. A product read 100 times a minute with a 5-minute TTL misses once and hits about 499 times. A product read once an hour misses nearly every time.

> **New words**
> - **Redis:** a widely used program that stores key-value pairs in memory. It is the usual first choice for a cache. Memcached is another.
> - **Key and value:** the name you save something under (`product:42`) and the thing you saved (the product's details).
> - **Hit / miss:** the cache had the answer / it did not.
> - **Hit rate:** the share of reads that were hits.
> - **TTL (time to live):** how long a saved value is allowed to stay before the cache deletes it. The "throw this away in 5 minutes" note above is a TTL of 5 minutes, or `ttl=300` seconds in the code.
> - **Read-through:** a setup where the cache itself fetches from the database on a miss.

### Check yourself

**1. You add a cache and the hit rate is 3%. Is your site faster or slower?**
Probably slower. 97% of requests now pay for a cache check and a cache write *and* the database query.

**2. A search page shows different results to logged-in admins. The cache key is `search:laptops`. What goes wrong?**
Whoever misses first decides what everyone sees. If it is an admin, ordinary users get admin-only results. The role has to be part of the key.

## 3
### The new problem we just created

Until now there was one copy of the price, so it was impossible for it to be wrong. There are now **two copies**: one in the database and one in the cache. The moment someone changes one, they disagree.

Follow it with real numbers:

- **11:58** A customer opens the headphones page. Miss. The cache is filled with ₹5,000, to be kept for 5 minutes.
- **12:00** You start a sale and change the price to ₹4,000 in the database.
- **12:01** Another customer opens the page. The app checks the cache, gets a hit, and shows **₹5,000**.
- **12:02** You open the page to check your sale is live. You also see ₹5,000. You change the price again, confused.
- **12:03** The TTL runs out. The next visitor finally sees ₹4,000.

Nothing crashed and no error was logged. This is what makes cache bugs unpleasant: the system is doing exactly what you told it to.

So every cache needs an answer to one question: **when the data changes, what happens to the copy?** There are four common answers.

### Answer 0: do nothing, and wait for the TTL

This is a real option and people forget it. If the value is "number of people who liked this video", being five minutes out of date harms nobody. Set a TTL and write no invalidation code at all. Always ask *how wrong is this allowed to be, and for how long?* before reaching for anything cleverer.

### Answer 1: delete on write

Change the database, then delete the copy.

```python
def change_price(product_id, price):
    db.update_price(product_id, price)
    cache.delete(f"product:{product_id}")
```

The next visitor misses, reads ₹4,000 from the database and puts that in the cache. You do not try to fix the copy, you just remove it and let the normal read path rebuild it. This is the one to reach for first.

Why delete rather than update the copy? Imagine two price changes a millisecond apart, ₹4,000 then ₹3,500. If each one *writes* its value to the cache, the network can deliver them in the wrong order and leave ₹4,000 there. Two *deletes* in the wrong order are harmless, because the result of both is "empty".

And why database first, then cache? Try the other order. You delete the copy. Before you have updated the database, a reader misses, reads the old ₹5,000 from the database and caches it. Now you update the database. The cache has the old price and nothing is coming to remove it.

### Answer 2: write-through

Change the database *and* put ₹4,000 into the cache, as part of the same operation, before telling the user it is saved. The next visitor gets a hit with the right price and nobody pays for a miss.

The costs: every change is slower, because it waits for two systems; you fill memory with things that were written and may never be read; and you now have to decide what to do when the first write succeeds and the second fails.

It fits data that is read straight after it is written, such as a user's own profile settings.

### Answer 3: write-back

Write to the cache only, tell the user "done", and copy to the database a few seconds later, often many changes in one go.

Think of a video getting 10,000 views a second. Updating a database row 10,000 times a second would hurt. Adding 1 to a number in memory is trivial, and writing the total to the database every 5 seconds turns 50,000 database writes into one.

The price is real: if the cache machine dies before that copy happens, those changes are **gone**, and the user was already told they were saved. Fine for a view counter. Never for a price, an order or a payment.

### Side by side

| | A read right after a change | Cost of a write | Can you lose data? | Good for |
|---|---|---|---|---|
| TTL only | May be old | Nothing extra | No | Like counts, rankings |
| Delete on write | Right, after one miss | One cheap delete | No | Most things |
| Write-through | Right, already warm | Two writes, slower | No | Profile settings |
| Write-back | Right in the cache | Very fast | **Yes** | View counters |

### About that warning on this step

"A slow reader can put an old value back" sounds abstract. Here it is, moment by moment, with delete on write working perfectly:

| Time | Request A (a customer) | Request B (your price change) | Database | Cache |
|---|---|---|---|---|
| 1 | Misses. Reads ₹5,000. | | ₹5,000 | empty |
| 2 | Gets held up for 200 ms | Changes the price | ₹4,000 | empty |
| 3 | Still held up | Deletes the key | ₹4,000 | empty |
| 4 | Wakes up. Saves what it read. | | ₹4,000 | **₹5,000** |

Every line of code did its job, and the cache now holds the old price *after* the delete. This is why you keep a TTL even when you delete on write: it puts a limit on how long a mistake like this can live.

A **versioned write** closes the gap properly. Each value carries a number that goes up on every change. Request A read version 7. When it tries to save at time 4, the product is already on version 8, so the save is refused.

### What an interviewer will push on

*"What if the database update succeeds and the delete fails?"* Then the cache is stale until the TTL. Say that first. Then offer the fixes in increasing order of effort: retry the delete; put the delete on a queue so it survives a crash; or have a separate process read the database's log of changes and invalidate from that, so no application code can forget.

> **New words**
> - **Stale:** a copy that no longer matches the real data.
> - **Invalidate:** remove or mark a cached copy so it will not be used again. Deleting the key is invalidating it.
> - **Race condition:** a bug that depends on the order in which two things happen to run. The table above is one.
> - **Flush:** copy data that is waiting in one place to its permanent home.
> - **Versioned write:** a write that says "only save this if nobody has saved anything newer".

### Check yourself

**1. You are caching a user's account balance, shown just before they confirm a transfer. Which answer do you pick?**
Probably none of them: read it from the database. When a stale value can cause a wrong decision about money, the right amount of staleness is zero. Not everything should be cached.

**2. A colleague suggests deleting from the cache first and updating the database second. What do you say?**
A reader can slip in between the two, miss, and re-cache the old value from the database. Update the database first, then delete.

## 4
### Why anything has to be thrown out

Memory costs far more than disk, so the cache is much smaller than the database. Say each product takes 5 KB. A million products is 5 GB in the database, and you have given the cache 100 MB, which holds 20,000 of them.

Sooner or later a miss comes in, you want to save the answer, and there is no space. Something already in there has to go. The rule for choosing is the **eviction policy**.

The perfect rule would be "throw out whichever item will not be needed for the longest time". That requires knowing the future. So every real policy is a way of **guessing the future from the past**, and they differ in what they look at.

### The two rules, on a tiny cache

Give the cache room for just three products. It currently holds:

| Product | Last opened | Times opened today |
|---|---|---|
| Headphones | 1 second ago | 900 |
| Phone case | 10 seconds ago | 3 |
| Charger | 2 minutes ago | 600 |

Someone opens a keyboard. One of the three must leave.

- **LRU** asks *who has gone longest without being used?* That is the charger, at 2 minutes. The charger goes, even though it is popular.
- **LFU** asks *who is used least often?* That is the phone case, with 3 opens. The phone case goes, even though it was opened ten seconds ago.

Same cache, same moment, different victim.

### When each one gets it wrong

**LRU is fooled by a scan.** At 3 am a search engine's crawler visits every one of your million product pages, once each. Every visit is "recently used", so each one pushes something out. By morning the cache is full of products no human wants and your best sellers are all gone. The first customers of the day all miss.

**LFU is fooled by the past.** A Christmas jumper was opened 2 million times in December. It is now March. Nobody wants it, but its count is enormous, so it sits in the cache for months while this week's popular products are evicted. Real implementations fix this by letting counts decay over time.

LRU is the usual default because "used recently" is a good guess for "will be used again soon" and it is cheap to track. Move to LFU when you have stable favourites and can see scans hurting you.

(Redis, as it happens, does neither exactly. It picks a handful of keys at random and evicts the best candidate among them, which gets close to LRU without the cost of keeping every key in order.)

### TTL is a different question

LRU and LFU answer *"I am full, what goes?"* A TTL answers *"this is old, should I still trust it?"* It removes things whether or not there is room. You normally use both.

Choosing the TTL is choosing between two costs. Take a product read 10 times a second:

| TTL | Times it goes back to the database, per day | Longest a missed update can stay wrong |
|---|---|---|
| 10 seconds | 8,640 | 10 seconds |
| 5 minutes | 288 | 5 minutes |
| 1 hour | 24 | 1 hour |

Going from 10 seconds to 5 minutes removes almost all the database work. Going from 5 minutes to an hour saves very little more and makes mistakes last twelve times longer. That is why so many TTLs in real systems are a few minutes.

### Why 90% to 97% is a bigger deal than it sounds

It looks like a 7% improvement. But the database does not see the hits. It sees the misses. At 20,000 reads a second:

- 90% hits means 10% miss: **2,000** queries a second reach the database.
- 97% hits means 3% miss: **600** queries a second reach the database.

The database's work fell by 70%. The same effect works against you: if a bug drops the hit rate from 97% to 90%, the load on your database more than triples in an instant. This is why hit rate is one of the first graphs to put an alarm on.

### How big should the cache be?

Do not size it from how much data you *have*. Size it from how much data is *being asked for*, which is the **working set**.

You have a million products, 5 GB. But you look at an hour of traffic and find only 60,000 distinct products were opened. Your working set is 60,000 × 5 KB, or about 300 MB. A 500 MB cache will give you a high hit rate, a 50 MB cache will evict things seconds before they are needed again, and a 5 GB cache is mostly money spent holding products nobody opens.

### What an interviewer will push on

*"How would you know the cache is too small?"* Name what you would look at: evictions per second climbing, hit rate falling while traffic is flat, and entries being evicted long before their TTL would have removed them. That last one is the clearest sign.

> **New words**
> - **Evict:** remove an item from the cache to make room.
> - **LRU:** least recently used.
> - **LFU:** least frequently used.
> - **Working set:** the part of your data that is actually being asked for over some period.
> - **Scan:** reading through a large amount of data once, start to end.
> - **Crawler:** a program that visits web pages automatically, such as Google's.

### Check yourself

**1. Hit rate is 99% all day and drops to 40% every night at 2 am. A report job runs at 2 am. What is happening?**
The job is a scan. It reads a huge number of rows once, and LRU evicts the useful entries to make room for them. Have the job read from the database or a replica without going through the cache.

**2. At 50,000 reads a second, hit rate falls from 99% to 98%. It is only 1%. Do you care?**
Very much. Misses went from 500 to 1,000 a second. Your database load just doubled.

## 5
### How a healthy cache takes the site down

This one is counter-intuitive, because nothing fails and nobody deploys anything. Follow the clock. The home page shows a "trending products" list. Computing it is a heavy query, 50 ms. It is read 5,000 times a second.

- **11:59:59** The list is in the cache. All 5,000 reads a second are hits. The database is doing nothing for this page. Everything is perfect.
- **12:00:00.000** The TTL runs out and the cache deletes the list.
- **12:00:00.001** A request arrives, misses, and starts the 50 ms query. It will have an answer at 12:00:00.051.
- **12:00:00.002** More requests arrive. The first query **has not finished**, so the cache is *still empty*. They miss too, and each one starts the same query.
- **12:00:00.025** Halfway through. About 125 copies of the same query are now running.
- **12:00:00.050** 5,000 a second is 5 every millisecond, so after 50 ms **about 250 requests have missed**. The database is running the same heavy query 250 times at once.

The code from step 2 did this. Look at it again: between `cache.get` returning nothing and `cache.set` saving the answer, there is a 50 ms gap, and nothing stops other requests from walking into it.

### Why it does not recover by itself

You might expect this to be a bad 50 ms and then fine. Here is why it is not.

1. The database was sized for a trickle of misses. 250 heavy queries at once is far more than it can run in parallel, so they **slow each other down**. They now take 500 ms instead of 50.
2. But the cache is only refilled when a query *finishes*. So the cache now stays empty for 500 ms instead of 50.
3. In 500 ms, **2,500** requests arrive and miss. Ten times as many.
4. 2,500 queries make the database slower still. Perhaps 5 seconds each. In 5 seconds, **25,000** requests arrive.
5. Requests start timing out. A request that times out never saves its answer, so **the cache is never refilled**. And the users who got an error press refresh.

Each turn of the loop makes the next turn worse. This shape is called a **feedback loop**, and it is how a cache expiry at noon becomes an outage that is still going at 12:40. It is also why restarting the app servers does not help: they come back and do the same thing.

### The sentence to remember

The cause is the gap between *"the value is gone"* and *"the new value is ready"*. **During that gap, every reader independently decides that it is their job to refill the cache.**

If you hold on to that sentence you do not need to memorise the fixes, because you can derive them:

- *Every reader decides it is their job.* So make it one reader's job.
- *There is a gap at all.* So refill before the value is gone.
- *Many keys have their gap at the same moment.* So stop them expiring together.

Those are the fixes in the next step.

### Other things that cause the same stampede

Expiry is the classic trigger, but anything that empties the cache under traffic does it:

- **The cache server restarts.** Every key is gone at once.
- **A deploy changes the key format.** `product:42` becomes `product:v2:42`. The data is all still there, under names nobody asks for any more. Effectively an empty cache.
- **Someone clears the cache to fix a bug.** A reasonable-looking command, run at peak time.
- **You add cache servers.** With a naive way of assigning keys to servers, most keys suddenly belong to a different server, which does not have them. (Consistent hashing, a later lesson, exists to prevent this.)

### What an interviewer will push on

*"Your cache goes down entirely. What happens?"* The junior answer is "requests fall back to the database". The senior answer finishes the thought: "...which is sized for 1,000 queries a second and is about to receive 20,000, so it falls over too. I'd limit how many requests are allowed through to the database and fail the rest quickly, so that some users are served instead of none."

> **New words**
> - **Cache stampede:** many requests missing the same key at once and all going to the database together. **Thundering herd** is the general name for many waiters rushing at one resource at the same moment.
> - **Hot key:** one key that gets a very large share of the traffic, like this trending list.
> - **Feedback loop:** a problem whose effects make the problem worse.
> - **Timeout:** giving up on a request because it took longer than you are willing to wait.

### Check yourself

**1. Which is more dangerous to let expire: a key read 5,000 times a second whose query takes 5 ms, or a key read 500 times a second whose query takes 2 seconds?**
The second. What matters is how many requests arrive *during the gap*. The first gets 25 (5,000 × 0.005). The second gets 1,000 (500 × 2), all running a much heavier query.

**2. Would a longer TTL fix a stampede?**
No. It makes stampedes less frequent, and each one is exactly as bad when it comes.

## 6
There are four fixes here, for four slightly different problems. Take them one at a time, and for each one notice which part of the previous step it attacks.

### 1. Request coalescing: make it one reader's job

*The problem: 250 requests all do the same refill.*

When a request misses, before going to the database it tries to take a small lock that says "I am fetching this". Exactly one request gets it.

- The one that gets the lock runs the query, fills the cache and releases the lock.
- The other 249 see the lock is taken, wait a moment, and read the answer from the cache when it appears.

One query instead of 250. It is what you do when a colleague says "I'm ordering lunch for everyone" and you do not place your own order.

```python
def get_trending():
    value = cache.get("trending")
    if value is not None:
        return value

    with lock_for("trending"):
        # Look again: someone may have filled
        # it while we waited for the lock.
        value = cache.get("trending")
        if value is None:
            value = db.compute_trending()
            cache.set("trending", value, ttl=300)
        return value
```

The second `cache.get` is the important line. Without it, all 250 requests still run the query, just politely one after another.

Two questions you should be ready for. **What if the one holding the lock crashes?** The lock needs its own expiry, so it frees itself after a few seconds. **Is one lock enough with four app servers?** A lock in one server's memory gives you up to four queries, one per server, which is usually fine. If it must be exactly one, the lock has to live somewhere shared, such as Redis.

### 2. Refresh early: make sure there is no gap

*The problem: there is a moment when the value does not exist.*

Keep two times for each value instead of one:

- **after 4½ minutes** it is considered *old*: still served, but time to fetch a new one
- **after 5 minutes** it is considered *dead*: not served at all

A request at 4:40 finds the value old. It returns it immediately, so the user waits 1 ms, and starts a refresh in the background. By 5:00 a new value is already in place. For a popular key, **no user ever experiences a miss**.

You will see this called *stale-while-revalidate*: serve the stale copy while you go and check for a new one.

### 3. Jitter: stop keys expiring together

*The problem: not one gap, but ten thousand gaps at the same second.*

You deploy at 9:00 and the top 10,000 products are all loaded into the cache in the first minute, each with a TTL of exactly 5 minutes. So they all expire between 9:05 and 9:06. They are refilled together, which means they expire together again at 9:10, and at 9:15. You have built a stampede that runs on a timer.

The fix is one line. Add a random amount to each TTL.

```python
ttl = 300 + random.randint(0, 60)
cache.set(key, value, ttl=ttl)
```

One product gets 5:07, another 5:48, another 5:23. The same refills are now spread over a minute, and after a few cycles they are spread out completely.

### 4. Hot keys: put a copy even closer

*The problem: one key is so popular that reading it, even as a hit, is too much.*

This one is different from the others, because nothing is missing. A cache is usually several machines, and any given key lives on **one** of them. Say you have ten cache servers and a celebrity posts something that gets 500,000 reads a second. All 500,000 go to the one server holding that key. It is overwhelmed while the other nine do nothing, and adding more cache servers does not help at all.

So add one more layer. Each app server keeps that value in its own memory for one second.

- Before: 500,000 requests a second reach one cache server.
- After, with 100 app servers each asking once a second: **100** requests a second reach it.

The cost is that a change can take an extra second to show up, which for a post is nothing.

### A fifth, related problem: keys that do not exist

*The problem: a request the cache can never help with.*

A bot asks for product 99999999. It is not in the cache, so you ask the database. It is not in the database either, so there is nothing to save, and the next request for it goes to the database again. Someone sending random ids gets a direct line to your database, straight through your cache. This is **cache penetration**.

Two fixes. The simple one is to cache the absence: save "there is no product 99999999" with a short TTL, say 30 seconds. But an attacker can use a different id every time. For that, put a Bloom filter in front: a few megabytes of memory that holds all your real product ids in compressed form and can say "that one definitely does not exist" without asking anybody.

### Putting it together

In an interview you will be given a symptom, so practise going from symptom to fix.

| What you observe | What is probably happening | Reach for |
|---|---|---|
| Database spikes every time one popular page's TTL ends | Stampede on one key | Coalescing, refresh early |
| Database spikes on a regular beat, many keys at once | Keys expiring together | TTL jitter |
| One cache server at 100%, the rest idle | A hot key | In-process cache |
| High database load, hit rate low, many "not found" results | Penetration | Cache the absence, Bloom filter |
| Database falls over right after a cache restart | Cold start | Limit traffic to the database, pre-fill the cache |

Do not recite all of them when asked about caching. Name the symptom, the cause, then the one fix: *"If the risk is one popular key expiring, I'd coalesce the refills, because the problem is many readers doing the same work."* Matching the fix to the cause, and saying why, is what is being assessed.

> **New words**
> - **Coalesce:** merge several identical requests into one.
> - **Lock:** a marker that only one worker can hold at a time. Others wait until it is released.
> - **Stale-while-revalidate:** keep serving the old value while a new one is fetched in the background.
> - **Jitter:** a small random amount added to a timer so that many timers do not fire together.
> - **In-process cache:** data kept in the application's own memory. Reading it needs no network call at all.
> - **Cache penetration:** traffic that passes straight through the cache because what it asks for does not exist.
> - **Bloom filter:** a very compact structure that answers "have I seen this id?" with either *definitely not* or *probably yes*. The *definitely not* is what makes it useful here.
> - **Cold start:** the period after a restart when the cache is empty, so nearly everything misses and lands on the database.

### Check yourself

**1. You added coalescing, and the database still spikes hard every five minutes, across thousands of different products. Why did it not help?**
Coalescing merges requests for the *same* key. These are thousands of different keys expiring at the same moment, so each still needs its own query. You need jitter.

**2. In the code for coalescing, a reviewer deletes the second `cache.get` because "we already checked". What breaks?**
Every waiting request, once it gets the lock, runs the database query again. You still get 250 queries, now one after another.

**3. Design question, no single right answer: a flash sale starts at exactly 10:00 on one product and you expect a million people. What do you do at 9:55?**
A good answer covers: fill the cache before 10:00 so nobody hits a cold key; keep a short in-process copy because it will be a hot key; give it a TTL that will not expire during the rush, or refresh it early; and do **not** serve the remaining stock count from a cache for the purchase itself, because that decision needs the real number.
