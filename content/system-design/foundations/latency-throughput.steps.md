## 1
### Start in a coffee shop

A coffee shop has one barista. Making a coffee takes her one minute.

Two completely different questions can be asked about this shop:

- *"If I walk in, how long until I have my coffee?"* About a minute, if nobody is ahead of me. That is **latency**.
- *"How many coffees can this shop sell in an hour?"* Sixty. That is **throughput**.

People blur these constantly, usually by saying "the system is slow" or "we need it to be faster". The first thing this lesson should do is make it impossible for you to blur them, because **they are fixed in different ways.**

### Change one without the other

Hire a second barista, with a second machine.

- Throughput doubles: 120 coffees an hour.
- Latency for your coffee has not changed at all. It still takes a minute to make.

Now instead give the one barista a machine that brews in 30 seconds.

- Latency halves: your coffee takes 30 seconds.
- Throughput also doubles here, because each coffee ties her up for less time.

And now imagine an oven that bakes 100 croissants at once, but takes 20 minutes. Throughput: 300 croissants an hour. Latency: 20 minutes for *any* croissant, even if you only want one. **High throughput and terrible latency, in the same system, at the same time.**

### Now in software terms

The checkout service in this lesson:

- takes about **20 ms** to handle one request. That is its latency when nothing else is going on.
- can finish **1,000 requests a second** at most. That is its maximum throughput.

You might notice that one worker taking 20 ms per request could only finish 50 a second. That is true. The service gets to 1,000 because it has about 20 workers running side by side, the equivalent of 20 baristas. Parallelism buys throughput. It does not make any single request faster.

### Which fix for which problem

| The complaint | It is a problem of | Things that help | Things that don't |
|---|---|---|---|
| "Each page takes 3 seconds, even at 4 am" | Latency | Fewer round trips, caching, a better query | Adding servers |
| "It's fine until 9 am, then errors" | Throughput | More servers, sharding, less work per request | A CDN for your logo |
| "The nightly report takes 6 hours" | Throughput | Parallelise, batch | A faster network handshake |

That first row is worth staring at. **If a single request is slow when the system is idle, adding servers does nothing whatsoever.** It is a common and expensive mistake.

### Reading the diagram

Shoppers on the left send 300 requests a second to a service that can do 1,000, so it is 30% busy. At the top you have p50 (the typical request, 20 ms), p99 (the slow tail, 130 ms) and in flight (how many requests are inside the system right now). Keep an eye on all of them as we turn the traffic up.

> **New words**
> - **Latency:** how long one request takes, from arriving to being answered.
> - **Throughput:** how many requests are completed per unit of time.
> - **Saturated:** working at full capacity, with no spare room.
> - **Utilisation:** the share of capacity in use. 300 req/s on a 1,000 req/s service is 30%.
> - **In flight:** started but not yet finished.

### Check yourself

**1. An API call takes 2 seconds even when you are the only user. A colleague proposes going from 4 servers to 16. What happens?**
Nothing. This is a latency problem. Your one request still runs on one server and takes 2 seconds.

**2. Can a system have excellent throughput and poor latency?**
Yes. Anything that works in big batches does: the croissant oven, or a data pipeline that processes a million rows at once every hour.

## 2
### The thing that surprises everyone

Here is a belief that feels obviously true and is false: *"A service that can handle 1,000 requests a second will be fine at 950."*

Let us see why it is false, using the barista.

She makes a coffee in one minute. Customers arrive at 57 an hour. She can do 60. She has spare capacity, so nobody should wait, right?

But customers do not arrive one every 63 seconds like soldiers. Four walk in together at 9:02. Nobody comes at 9:03 or 9:04. Six arrive at 9:05. **Arrivals are lumpy.** When four arrive together, the fourth waits three minutes. And the quiet minutes are gone for ever: she cannot pre-make coffee at 9:03 for the rush at 9:05.

When she is busy 30% of the time, a lump is cleared long before the next one arrives. When she is busy 95% of the time, **the next lump arrives before the last one has been cleared**, so queues build on queues.

### The three stages, with numbers

| Traffic | How busy | What a request experiences |
|---|---|---|
| 300 req/s | 30% | Almost always finds a free worker. p50 20 ms. |
| 700 req/s | 70% | Sometimes waits behind a few others. Noticeable at the tail. |
| 950 req/s | 95% | Nearly always joins a queue. p50 280 ms, **p99 1.8 seconds**. |

Look at the last row. The work still takes 20 ms. The slowest 1% of requests take 1,800 ms. That is 90 times the work, and **all of the difference is waiting.**

### The formula, which is easier than it looks

For a simple queue with random arrivals, there is a rule:

```
time in system = service time / (1 - utilisation)
```

Do not memorise it as algebra. Just plug in numbers once, with 20 ms of work:

- 50% busy: 20 / 0.50 = **40 ms**
- 80% busy: 20 / 0.20 = **100 ms**
- 90% busy: 20 / 0.10 = **200 ms**
- 95% busy: 20 / 0.05 = **400 ms**
- 99% busy: 20 / 0.01 = **2,000 ms**

The bottom of that fraction is your spare capacity. As spare capacity goes to zero, waiting goes to infinity. Going from 90% to 95% sounds like a 5% change. It is actually **halving your spare capacity**, and so it doubles the time.

(Real systems with many workers hold out a bit longer than this simple model before bending. The shape is the same.)

### What it looks like from the inside

This is why overload is so disorienting when you are on call. Nothing is broken. No deploy happened. CPU on each request is normal. Traffic rose 15% because of a newsletter, the service went from 80% to 92% busy, and latency more than doubled. Teams have spent hours looking for a "bug" that was arithmetic.

### And then it can get worse by itself

When requests take 2 seconds, users press refresh and clients time out and retry. **Those retries are new traffic**, arriving at a service that is already too busy. Utilisation rises, so latency rises, so there are more retries. This loop is called a retry storm, and it is why well-behaved clients wait longer between each retry.

### Reading the diagram

A new box has appeared between the shoppers and the service: the queue. It existed before, it was just empty. **In flight** has gone from 9 to 380. Those 380 requests are not being worked on. Almost all of them are standing in line, each holding a connection and some memory.

### What an interviewer will push on

*"CPU is at 60% but p99 latency is 3 seconds. How is that possible?"* Because CPU may not be the resource that is queueing. It could be a database connection pool of 20 with 20 queries in progress, or a lock, or a slow downstream service. Ask "what are requests waiting *for*?"

> **New words**
> - **Queue:** requests that have arrived and are waiting for a worker.
> - **Service time:** how long the actual work takes, excluding any waiting.
> - **Utilisation:** how busy the service is, as a percentage of its capacity.
> - **Retry storm:** clients retrying failed or slow requests, adding load to a system that is failing because of load.

### Check yourself

**1. Work takes 10 ms and the service is 90% busy. Using the formula, roughly how long does a request take?**
10 / 0.10 = 100 ms, of which 90 ms is waiting.

**2. At 2 pm your service is 85% busy and fine. One of its four servers dies. What happens?**
The same traffic now lands on three, so each goes to about 113% busy. That is more than 100%: the queue grows without limit and the service falls over. This is why you need headroom for failures.

## 3
### One picture worth memorising

Take the formula from the last step and draw it, with how busy the service is along the bottom and how long a request takes up the side.

For a long while, the line is nearly flat. From 10% to 50% busy, you can barely see it move. Around 70% it starts to lift. After 85% it turns sharply upward, and near 100% it is close to vertical. It looks like a hockey stick lying on the ground, and engineers call it that.

The point where it starts bending hard is called **the knee**.

### Why this picture changes how you plan

Imagine you are asked: *"Each server handles 1,000 requests a second. We expect 8,000 at peak. How many servers?"*

The naive answer is 8. Look at what that means: at peak, every server is **100% busy**, at the vertical part of the curve. The site is down.

Do it properly, in three steps.

1. **Target 65% at peak**, comfortably left of the knee. That is 650 requests a second per server. 8,000 / 650 is about 12.3, so **13 servers**.
2. **Survive losing one.** If one of the 13 dies, the other 12 take 667 each. Still fine.
3. **Survive losing a whole zone.** If they are spread over three data centre zones and one zone goes dark, you lose about a third. If that must be fine too, you need roughly **19**, so that the remaining 13 can carry peak alone.

From 8 to 19, and every step has a reason you can say out loud.

### "Isn't 35% idle capacity just waste?"

You will be asked this, by interviewers and by finance. It is a fair question. The idle part is buying four specific things:

- **Low latency now.** At 65% requests rarely queue.
- **Room for spikes.** A push notification can raise traffic 30% in one minute. At 65% that takes you to 85%. At 90% it takes you down.
- **Room for failures.** When a server dies, its traffic has to go somewhere.
- **Time to react.** New servers take minutes to start. Headroom is what carries you through those minutes.

So the honest framing is not "waste versus efficiency". It is *"how much are we willing to pay so that a bad five minutes is not an outage?"*

### When running hot is fine

The curve matters when **somebody is waiting for the answer**. A nightly job that encodes videos has nobody waiting. Run those machines at 95%: the queue will be long and it does not matter, because the only thing you care about is throughput.

A useful design move follows from this: **take work that nobody is waiting for out of the request path**, put it on a queue, and run it on machines you keep busy. Sending the order confirmation email does not need to happen while the customer stares at a spinner.

### Autoscaling does not remove the problem

"We'll just autoscale" is a partial answer. Noticing the spike takes a minute, starting a machine takes another minute or three, and warming it up takes more. A spike that arrives in ten seconds is over, or has taken you down, before the first new machine is ready. Autoscaling handles the daily curve. **Headroom handles the sudden one.**

### Reading the diagram

This is the curve itself, for 20 ms of work. Find 50%, 70%, 90% and 95% and notice how much more each step to the right costs than the one before.

### What an interviewer will push on

*"How would you know you are approaching the knee in production, before users notice?"* Watch p99 latency and queue depth, which move before averages do. And load test: push a copy of the system until latency bends, so that you know where *your* knee is instead of assuming 70%.

> **New words**
> - **Knee:** the point on the latency curve after which latency rises steeply.
> - **Headroom:** capacity deliberately left unused.
> - **Autoscaling:** automatically adding or removing servers as load changes.
> - **Availability zone:** one of several independent data centres in the same region, so that one failing does not take out the others.
> - **Load test:** sending artificial traffic to a system to see how it behaves.

### Check yourself

**1. Peak traffic is 6,500 req/s and a server handles 1,000. How many servers do you need to sit at 65% at peak?**
Each should take 650, so 10. Then add more for failures.

**2. A team runs its video-transcoding workers at 97% CPU and someone raises an alarm. Should they worry?**
Probably not. No user is waiting on an individual job in real time. High utilisation is the goal for batch work, as long as the backlog is not growing for ever.

## 4
### Why the average lies

Ten people take the lift to their office. Nine wait 10 seconds. One waits 6 minutes because it got stuck.

The average wait is about 45 seconds. **Nobody waited 45 seconds.** The average describes an experience that did not happen, and it hides the one you would actually want to know about.

Request latencies behave exactly like this, because they are lopsided: most are fast and a few are very slow.

### Percentiles, built by hand

Take 100 requests. Sort them from fastest to slowest and line them up.

- The **50th** one in the line is the **p50**. Half were faster. This is the typical experience.
- The **95th** is the **p95**. One in twenty was slower than this.
- The **99th** is the **p99**. One in a hundred was slower.

That is all a percentile is. Now read the day in this step:

| | Value | In words |
|---|---|---|
| mean | 42 ms | "Looks great" |
| p50 | 25 ms | A typical request is very fast |
| p95 | 140 ms | 1 in 20 is noticeably slower |
| p99 | **900 ms** | 1 in 100 takes nearly a second |

If you serve 10 million requests a day, that "1 in 100" is **100,000 slow requests every day.** And they are often not random: the slowest requests tend to belong to the customers with the most data, who are frequently your biggest customers.

### Why the tail gets worse when you call many services

This is the part that changes how large systems are designed.

To draw one product page, you call 50 internal services at once, for price, stock, reviews, recommendations and so on. **The page is ready when the slowest of them answers.**

Suppose each service is fast 99% of the time. What is the chance that all 50 are fast?

- One service fast: 99%
- Two both fast: 0.99 × 0.99 = 98%
- Ten all fast: 90%
- **Fifty all fast: 0.99⁵⁰ = about 60%**

So **4 in every 10 page loads hit somebody's slowest 1%.** An event that is rare for each service is routine for the user. This is called tail amplification, and it is why teams at large companies care so much about p99 and even p99.9.

### What you can do about a bad tail

- **Set a deadline and degrade.** If recommendations have not answered in 150 ms, render the page without them. Nobody misses "you may also like".
- **Call fewer things on the critical path.** Every dependency you remove is one fewer chance to be unlucky.
- **Hedge.** If a read has not answered by its usual p95, send a second copy to another server and take whichever comes back first. It costs a few percent more traffic and can cut the tail dramatically. Only safe for requests that can be repeated.
- **Find out what the slow ones have in common.** A garbage collection pause, a cold cache, one huge account, one bad server.

### Two traps with percentiles

**You cannot average them.** If server A has a p99 of 100 ms and server B has a p99 of 900 ms, the p99 of both together is not 500. You have to compute it from the combined requests. Many dashboards get this wrong.

**Say what is being measured.** "p99 is 200 ms" is incomplete. Of which endpoint? Measured at the server, or in the user's browser? Including failed requests? A service that fails instantly has wonderful latency.

### Reading the diagram

One page load fans out to four services. Three have a p99 under 100 ms. Recommendations has a p99 of 900 ms, and the arrow to it is marked slowest. The page inherits that 900. Making the other three twice as fast would do nothing.

### What an interviewer will push on

*"Your average latency improved after a release, and support tickets about slowness went up. Explain."* The average can improve while the tail gets worse. For example, a new cache makes most requests faster and makes a miss much slower. Ask for p99 before and after.

> **New words**
> - **Mean:** the ordinary average.
> - **Percentile (p50, p95, p99):** the value that 50%, 95% or 99% of measurements come in under.
> - **Tail latency:** the latency of the slowest few percent of requests.
> - **Fan-out:** one request triggering calls to many other services.
> - **Hedged request:** sending a backup copy of a slow request and using whichever answer arrives first.

### Check yourself

**1. A page calls 10 services in parallel and each is slow 5% of the time, independently. Roughly what share of page loads are slow?**
The chance all ten are fast is 0.95¹⁰, about 60%. So about 40% of page loads are slow.

**2. Why is "our average response time is 80 ms" a weak thing to say in an interview?**
It says nothing about the slowest requests, which are what users notice and complain about. State p99 as well.

## 5
### A question that sounds hard and is not

*"We expect 2,000 requests a second and each takes 50 ms. How many database connections do we need?"*

It feels like you would need to simulate something. You do not. There is one formula, and it is the most useful piece of arithmetic in this track.

### See it with a restaurant first

A restaurant gets 30 diners arriving per hour. Each stays for 2 hours. On an average evening, how many people are sitting inside?

You can do it in your head: **60.** Thirty arrive each hour, and at any moment you have the last two hours' worth of arrivals still eating.

That is Little's Law. You just derived it.

```
L  =  λ  ×  W

L = how many are inside, on average
λ = how many arrive per unit of time
W = how long each one stays
```

(λ is the Greek letter lambda, traditionally used for an arrival rate.)

### Now answer the question

2,000 requests arrive per second. Each stays 50 ms, which is 0.05 seconds.

**L = 2,000 × 0.05 = 100.**

On average, 100 requests are in progress at any instant. If each needs a database connection while it runs, you need at least 100 connections, plus headroom for the lumpy moments. Say 150.

The one place people slip is **units**. If the rate is per second, the time must be in seconds. 2,000 × 50 would give you 100,000.

### Where it becomes powerful: when something slows down

Now suppose nothing about your traffic changes, but the database has a bad day and queries go from 50 ms to **500 ms**.

L = 2,000 × 0.5 = **1,000.**

You suddenly need a thousand connections and you have 150. So 150 requests are being served and the rest queue for a connection. Then they time out.

Look at what just happened. **Traffic did not increase at all. A slowdown downstream multiplied the resources needed by ten.** This is the mechanism behind a huge number of real outages, and it explains a symptom that otherwise looks impossible: "all our requests are timing out and CPU is at 12%". Of course it is. Nobody is computing. Everybody is waiting.

### You can run it in any direction

- **How many workers?** A queue gets 500 jobs a second and each takes 0.2 s. L = 100 workers.
- **What throughput can this pool give?** You have 40 connections and queries take 20 ms. λ = L / W = 40 / 0.02 = **2,000 queries a second**, and no more, however big your servers are.
- **How long are things taking?** Your dashboard shows 600 requests in flight at 3,000 a second. W = L / λ = **200 ms**.

### In code, so the pool is concrete

```python
rate = 2000        # requests per second
time_each = 0.050  # seconds per request

in_flight = rate * time_each       # 100
pool_size = int(in_flight * 1.5)   # 150, with headroom
```

### "Then why not set the pool to 10,000 and never worry?"

Because the pool also **protects the database**. A database with 16 cores does not do 10,000 things at once. Hand it 10,000 simultaneous queries and each one crawls, locks pile up, and it may run out of memory. A bounded pool makes the excess wait *outside*, where it is cheap. Pool sizing has two sides: big enough for normal L, small enough that the thing behind it survives.

### Reading the diagram

Arrivals of 2,000 a second on the left, the worker pool in the middle with 100 busy, and the database on the right taking 50 ms. Those are λ, L and W, in that order. **In flight** at the top reads 100.

### What an interviewer will push on

*"A downstream API you call slowed from 100 ms to 5 seconds and your whole service went down, including endpoints that never call it. Why?"* Little's Law: requests to that API now stay 50 times longer, so they occupy 50 times more threads, until the shared thread pool is full and there is nobody left to serve the unrelated endpoints. The fixes are a short timeout and a separate, bounded pool for that dependency.

> **New words**
> - **Little's Law:** average number in a system = arrival rate × average time spent in it.
> - **Worker / thread:** one unit that can handle one request at a time.
> - **Downstream:** a service or database that your service calls.
> - **Bounded:** having a fixed maximum size.

### Check yourself

**1. An endpoint gets 400 requests a second and takes 250 ms. How many are in flight?**
400 × 0.25 = 100.

**2. You have a pool of 20 connections and each query takes 10 ms. Product wants to support 5,000 queries a second. Will the pool do?**
No. 20 / 0.01 = 2,000 queries a second at most. You need 50 connections plus headroom, or faster queries.

## 6
### Two ways to take the lift

A lift in a busy office can leave the moment one person steps in. That person's trip is as short as it can be, and the lift moves one person per trip.

Or it can wait ten seconds for more people to arrive and take eight at once. **Each person's trip is now up to ten seconds longer, and the lift moves eight times as many people.**

That is batching, and it is the clearest example of latency and throughput pulling against each other on purpose.

### The same thing with a disk

Saving a record durably means waiting for the disk to confirm it really has it. Say that confirmation takes about 1 ms, **and it costs nearly the same whether you are confirming one record or a hundred**. That fixed cost is the entire reason batching works.

**One at a time:**

- write record, wait 1 ms, write next record, wait 1 ms...
- latency per record: 1 ms
- throughput: **1,000 records a second**

**In batches of 100:**

- collect 100 records, write them all, wait about 2 ms once
- throughput: **50,000 records a second**
- latency: a record may wait for the batch to fill, up to 10 ms

We made throughput 50 times higher and made latency up to 10 times worse.

### The second rule, which you must not forget

"Wait until there are 100 records" has a nasty failure. At 3 am, one record arrives. There are not 100. **It waits until morning.**

So every batcher has two triggers, and sends when *either* is true:

```python
def should_flush(batch, oldest):
    full = len(batch) >= 100
    old = now() - oldest >= 0.010   # 10 ms
    return full or old
```

Under heavy traffic, batches fill instantly and the size limit fires. Under light traffic, the timer fires and latency stays bounded. **The size limit protects throughput. The time limit protects latency.** In Kafka this time limit is a setting called `linger.ms`, and now you know what it is for.

### Where you will meet it

| System | What is batched | The fixed cost being shared |
|---|---|---|
| Databases ("group commit") | Transactions from different users | One wait for the disk |
| Kafka producers | Messages | One network request |
| Analytics events from a phone | Taps and page views | One request, and waking up the radio |
| Serving a language model | Prompts from different users | Reading the model's weights from GPU memory |
| Bulk inserts | Rows | One query parse and one round trip |

### How to choose

Ask: **is a human waiting for this particular item, and for how long would they not notice?**

- Saving a page view for analytics: nobody is waiting. Batch for seconds. Huge batches are fine.
- Delivering a chat message: somebody is watching. A 20 ms batch window is invisible. A 2 second one is a broken product.
- A stock exchange matching an order: microseconds matter. You may not batch at all.

### What goes wrong

- **A crash loses what is in the buffer.** If you told the user "saved" while their record was still sitting in memory waiting for its batch, you lied. Acknowledge only after the batch is written.
- **One bad record can fail the whole batch.** You need to decide whether to retry the other 99 without it.
- **Huge batches block others.** A 50,000-row insert can hold locks long enough that ordinary requests time out.

### Reading the diagram

A producer on the left, a buffer in the middle labelled with both rules, "10 ms or 100 records", and the disk on the right receiving one big write. At the top: 50,000 a second, p50 6 ms, p99 11 ms. The p99 sits just above the 10 ms timer, which is exactly what you would predict.

### What an interviewer will push on

*"You need to ingest 500,000 events a second into a database that does 10,000 writes a second. Is it hopeless?"* No. 10,000 writes a second of 100 events each is a million events a second. Put a log or queue in front, batch into the database, and state the price out loud: events become visible some hundreds of milliseconds later, so this suits analytics and would not suit a bank balance.

> **New words**
> - **Batch:** several items processed together in one operation.
> - **Buffer:** memory where items wait before being processed.
> - **Flush:** send or write everything currently in the buffer.
> - **Durable:** saved in a way that survives a crash or power cut.
> - **Fixed cost:** a cost you pay once per operation, regardless of how much is in it.

### Check yourself

**1. An operation has a fixed cost of 5 ms plus 0.01 ms per item. How long for 1 item, and how long for a batch of 500?**
1 item: 5.01 ms. 500 items: 10 ms. Twice the time for 500 times the work.

**2. A batcher only flushes when it has 1,000 events. Users of a quiet, small customer say their dashboard is hours out of date. What is missing?**
A time limit. A small customer may take hours to produce 1,000 events. Flush on size or age, whichever comes first.

**3. In one sentence: when does batching make a system worse?**
When someone is waiting for an individual result and the wait to fill the batch is long enough for them to notice.
