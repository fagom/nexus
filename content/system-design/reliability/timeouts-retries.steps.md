## 1
### One page, three phone calls

A customer opens the page for a pair of running shoes. To build that page, your server needs three things, and each lives in a different service:

- **Pricing**: what does it cost today? Usually answers in 40 ms.
- **Inventory**: is size 9 in stock? Usually 30 ms.
- **Recommendations**: "you might also like". Usually 120 ms.

The handler is short:

```python
def product_page(product_id):
    price = pricing.get(product_id)
    stock = inventory.get(product_id)
    recs  = recommendations.get(product_id)
    return render(price, stock, recs)
```

On a good day it takes about 190 ms. It has been fine for a year. **It also contains three ways for your site to go down**, and none of them is visible in those five lines.

### Every call across a network can do four things

When you call a local function, it returns or it throws. When you call another machine, there are more possibilities, and it is worth listing them because the whole lesson follows:

1. **It succeeds, quickly.** The case you wrote the code for.
2. **It fails, quickly.** "Connection refused." Annoying and easy to handle.
3. **It succeeds, slowly.** It answers after 9 seconds.
4. **It never answers.** No response and no error. **Silence.**

Most people design for 1 and 2. **Outages are mostly made of 3 and 4.** A dependency that is down is far less dangerous than one that is slow, for a reason the next step makes vivid.

### Your reliability is borrowed

Look at what the page needs in order to render, as written: all three services, working.

If each is up 99.9% of the time, the page is up at most 99.9% × 99.9% × 99.9%, which is **99.7%.** You have gone from 43 minutes of downtime a month to about **two hours**, without any of your own code failing.

And latency adds up too. The calls are sequential, so the page takes the **sum** of the three. Making them in parallel is an easy improvement, after which it takes the time of the **slowest.**

### Ask what the customer actually needs

This question will do a lot of work later, so ask it now:

| Dependency | Without it, can we show the page? |
|---|---|
| Pricing | **No.** A shoe with no price is not a product page |
| Inventory | Mostly. We could show the page and check stock at checkout |
| Recommendations | **Completely.** Nobody came here for them |

Now look back at the code. **As written, a failure of the least important service takes down the whole page.** The five-line handler has silently declared all three to be equally essential.

### A time budget

One more idea to set up. Decide how long the customer should wait in the worst acceptable case. Say **800 ms.** That is the page's **budget**, and every decision about the calls inside it, how long to wait for each and whether there is time to retry, has to fit in it.

### Reading the diagram

The product page on the left, labelled with its 800 ms budget, and the three services it calls. Right now nothing says how long it will wait for any of them. In the next step, one of them stops answering.

### What an interviewer will push on

*"A request fans out to 10 services, each with a p99 of 100 ms. What's the p99 of the request?"* Worse than 100 ms. With 10 parallel calls, the chance that **at least one** hits its slowest 1% is about 10%. So roughly one request in ten is as slow as some service's p99. Fan-out amplifies tail latency.

> **New words**
> - **Dependency:** another service or system that your code needs in order to do its work.
> - **Latency budget:** the total time allowed for an operation, divided among its steps.
> - **p99:** the latency that 99% of requests are faster than. The slowest 1% take longer.

### Check yourself

**1. A page needs four services, each available 99.5% of the time. Roughly how available is the page?**
About 98%, which is roughly 15 hours of downtime a month.

**2. Which is usually more dangerous to a caller: a dependency that refuses connections or one that accepts them and never responds?**
The one that never responds. A refusal fails in milliseconds. Silence holds the caller's resources for as long as it waits.

## 2
### Friday, 6:52 pm

Someone on the recommendations team ships a change. Their service does not crash. It just starts taking **30 seconds to answer.**

Recommendations is the least important thing on the page, a strip of four shoes near the bottom. **In six minutes it will take down the entire store.** Watch how.

### The mechanism

Your product page server has **200 worker threads.** Each request occupies one from start to finish. Traffic is **100 page views a second.**

**On a normal day**, a page takes 0.2 seconds. So at any moment about 100 × 0.2 = **20 threads are busy.** 180 are idle. Loads of room.

**Now each page takes 30 seconds**, because it is waiting for recommendations.

| Time | Requests arrived | Requests finished | Threads busy |
|---|---|---|---|
| 6:52:00 | 0 | 0 | 20 |
| 6:52:01 | 100 | 0 | 120 |
| **6:52:02** | 200 | 0 | **200. All of them** |
| 6:52:03 | 300 | 0 | 200, and 100 requests queued |
| 6:52:30 | 3,000 | 200 | 200, and ~2,800 queued |

**It took two seconds to run out of threads.** Every one of them is now sitting idle, waiting for a list of shoes.

### And then it spreads

From 6:52:02:

- A customer requests the **checkout** page, which does not use recommendations at all. **There is no thread to serve it.** Checkout is down.
- The **health check** endpoint gets no thread either. The load balancer concludes the server is dead and removes it.
- Its traffic moves to the other servers, **which are in the same state**, and they fail faster.
- Customers see spinners, so **they press refresh**, adding requests.

By 6:58, the store is completely down. And look at the dashboards: **CPU is at 3%.** Nothing is computing. Everything is waiting. The on-call engineer's first instinct, add more servers, will produce more servers that wait.

### Name what happened

The resource that ran out was not CPU or memory. It was **the capacity to wait.** Threads, or connections, or whatever your server has a fixed number of.

There is a formula behind it, Little's Law from the queues lesson:

> **requests in flight = arrival rate × time each takes**

At 100 a second and 0.2 seconds, 20 in flight. At 100 a second and 30 seconds, **3,000 in flight.** The traffic did not change at all. **Latency went up 150 times, so the resources needed went up 150 times.**

That is why slow is worse than down. Had recommendations refused connections, each request would have failed in 5 ms and no thread would have been held.

### What was missing

One line. Find the call:

```python
recs = recommendations.get(product_id)
```

**There is no timeout.** We told the program it was acceptable to wait for ever for a strip of shoes. And many HTTP clients wait for ever by default, or for minutes. Python's `requests` has **no timeout at all** unless you pass one.

### "Use async, so waiting is free"

A reasonable thought. An async server does not use a thread per waiting request, so it survives much longer. But the 3,000 requests still each hold memory, a socket and probably a database connection, and **the customers are still waiting 30 seconds.** Async raises the ceiling and does not remove the problem. You still need a timeout.

### Reading the diagram

Recommendations is now labelled with a p50 of 2 seconds and climbing. Note what is not red: pricing and inventory are perfectly healthy. A diagram of service health during this incident would show one unhappy, unimportant box, while the store is down.

### What an interviewer will push on

*"Your service's CPU is low, its error rate is low and it's timing out for users. What do you suspect?"* Saturation of a fixed pool: threads, database connections or HTTP client connections, caused by a slow dependency. Check in-flight requests, pool usage and the latency of each downstream call.

> **New words**
> - **Thread pool:** the fixed set of threads a server uses to handle requests.
> - **In flight:** started and not yet finished.
> - **Resource exhaustion:** running out of a limited resource such as threads, connections or memory.

### Check yourself

**1. A server has 100 threads and receives 50 requests a second. At what per-request duration does it run out of threads?**
2 seconds. 50 a second × 2 seconds = 100 in flight.

**2. CPU is at 5% and the service is not responding. Why is adding servers unlikely to fix this?**
The requests are blocked waiting on something else. New servers will fill their threads with the same waiting.

## 3
### The fix for Friday

Give every call a limit on how long we are willing to wait.

```python
recs = recommendations.get(product_id, timeout=0.3)
```

Replay 6:52 with that line in place. Recommendations is taking 30 seconds. **After 300 ms, we stop waiting**, the call raises an exception and the thread is free. Threads in use: 100 a second × about 0.35 s = **35 out of 200.** The store is fine. Some customers do not see the strip of shoes.

That is the entire incident, prevented by eleven characters.

### But what number?

"Add a timeout" is easy advice. Choosing it is the actual skill, and the method is: **look at how long the call normally takes, at the slow end.**

For recommendations, from the dashboards:

| Percentile | Time | Meaning |
|---|---|---|
| p50 | 120 ms | Half of calls are faster |
| p95 | 200 ms | |
| **p99** | **270 ms** | 99% of calls are faster |
| p99.9 | 600 ms | |

Now consider the candidates:

- **Timeout 150 ms:** we would cut off a third of perfectly healthy calls. Too tight.
- **Timeout 30 s:** we would have had Friday's outage. Useless.
- **Timeout 300 ms, just above p99:** healthy calls finish, and about 1 in 100 is cut short. When the service misbehaves, we let go quickly.

So the starting rule: **a little above the dependency's p99**, then check it against the question "and can the caller afford to wait this long?"

### Fit them into the budget

The page has 800 ms. Set each call with both facts in mind:

| Dependency | p99 | Timeout | If it times out |
|---|---|---|---|
| Pricing | 100 ms | 250 ms, one retry allowed | Error page. We need it |
| Inventory | 90 ms | 200 ms | Show "check availability at checkout" |
| Recommendations | 270 ms | 300 ms | **Hide the strip** |

Run them in parallel and the worst case is a pricing timeout plus its retry, about 500 ms. **Inside the 800 ms budget, with room to render.**

Notice the last column. **A timeout is only half a decision. The other half is what you do when it fires.**

### Pass the deadline down

There is a subtler problem once calls are nested. Recommendations itself calls a ranking service, which calls a feature store:

```
page ──300 ms──▶ recommendations ──5 s──▶ ranking ──5 s──▶ features
```

At 300 ms the page gives up and renders. **Recommendations does not know that.** It carries on for another 4.7 seconds, calling ranking, which calls features, all to compute an answer that will be thrown away. During an incident, a large share of a system's work can be this.

The fix is to send the remaining time along with the request:

```python
def call(service, req, deadline):
    remaining = deadline - time.monotonic()
    if remaining < 0.02:
        raise DeadlineExceeded()     # not worth starting
    return service.send(req, timeout=remaining,
        headers={"X-Deadline-Ms": int(remaining * 1000)})
```

Each service reads the header and uses the smaller of its own timeout and what is left. **Nobody works on an answer that is already too late.** gRPC does this automatically, which is one of the better reasons to use it.

### There is more than one timeout

HTTP clients usually have several, and they do different jobs:

- **Connect timeout:** how long to establish a connection. Should be short, perhaps 100 ms inside a data centre. If a machine does not answer a handshake, it is not going to.
- **Read timeout:** how long to wait for data once connected. This is often *per chunk*, so a service dribbling one byte a second never trips it.
- **Total timeout:** how long for the whole call. **This is the one you actually care about.**
- **Pool timeout:** how long to wait for a free connection from your own client's pool. Easy to forget, and it can be where all the waiting happens.

And give your database queries one too, such as Postgres's `statement_timeout`.

### A timeout does not mean it failed

One warning before retries. If a call to `payments.charge` times out, **you do not know whether the charge happened.** You stopped listening. The other side may have completed it a millisecond later. For reads this is harmless. For writes it shapes the whole next step.

### Reading the diagram

Each dependency now carries its timeout: pricing 250 ms with one retry, inventory 200 ms. Check them against the 800 ms on the page box. A diagram with timeouts on the arrows is a much stronger thing to draw in an interview than one without.

### What an interviewer will push on

*"How would you pick a timeout for a new dependency with no traffic history?"* Start from what the caller can afford, set it there, measure p99 as traffic arrives and tighten. Make it configuration and not a constant, so it can be changed during an incident without a deploy.

> **New words**
> - **Timeout:** the maximum time a caller will wait for an operation before giving up.
> - **Deadline propagation:** passing the remaining time for a request on to the services it calls.
> - **Percentile (p50, p99):** the value below which that percentage of measurements fall.

### Check yourself

**1. A dependency has p50 50 ms and p99 400 ms. A colleague proposes a 100 ms timeout because "it's twice the median". What happens?**
A large share of healthy requests would be cut off. Timeouts are set from the tail, around or above p99, and not from the median.

**2. Service A gives B 500 ms. B has already spent 450 ms when it needs to call C, whose usual timeout is 1 s. What timeout should B use for C?**
At most the 50 ms that remain, and possibly it should not start the call at all.

## 4
### Retrying is obviously good

A call to pricing fails. These things are often momentary: a server was restarting or a packet was lost. **Try again 50 ms later and it will very likely work.** One retry can turn a failed page into a page the customer never knew was in danger.

So the team adds retries. Three attempts, everywhere. It feels like pure reliability. **It is one of the most reliable ways to turn a small incident into a large one.**

### The multiplication

Your system has layers, and each team added its three attempts independently:

```
browser ──▶ web app ──▶ product service ──▶ pricing ──▶ database
 3 tries     3 tries        3 tries
```

The database has a bad moment and starts failing. Count what one customer click becomes:

- The browser tries 3 times
- Each of those makes the web app try 3 times: **9**
- Each of those makes the product service try 3 times: **27**

**One click has become 27 requests to a database that was already struggling.** With four layers it would be 81. At the exact moment the database needs less traffic to recover, we multiply its traffic by 27.

This is a **retry storm**, and it has a nasty property: the system can stay down **after the original cause is gone**, because the retries themselves are now enough to keep it overloaded.

### Rule 1: retry at one layer

Choose the layer closest to the failure that has enough context, and have the others pass the error up. **27 becomes 3.**

### Rule 2: only retry what is safe to repeat

A timeout means "unknown". So ask what happens if the first attempt actually succeeded.

| Call | Safe to retry? |
|---|---|
| `GET /price/42` | Yes. Reading twice changes nothing |
| `PUT /cart/items/42 {qty: 2}` | Yes. Setting it to 2 twice is still 2 |
| `POST /cart/items` (add one) | **No.** You get two |
| `POST /charges` | **No**, unless it carries an idempotency key |

With an idempotency key, the server recognises the second attempt and returns the first result, and the call becomes safe.

### Rule 3: only retry what might succeed

A 503 or a timeout may work next time. **A 400 "invalid product id" will fail identically for ever.** Do not retry 4xx errors, with the exception of 429, which means "later".

### Rule 4: wait, longer each time, and not in unison

```python
def with_retry(call, attempts=3, base=0.05):
    for n in range(attempts):
        try:
            return call()
        except Retryable:
            if n == attempts - 1:
                raise
            time.sleep(random.uniform(0, base * 2 ** n))
```

Read the sleep from the inside out. `2 ** n` is 1, then 2, then 4, so the window grows: up to 50 ms, up to 100 ms. That is **exponential backoff**: each failure is evidence that the problem is not momentary, so we back further off. And `random.uniform` picks a random point in the window. That is **jitter**: if 5,000 requests failed at the same instant and all waited exactly 100 ms, they would all come back at the same instant too.

### Rule 5: cap retries as a share of traffic

Even with all that, imagine pricing is completely down. Every request fails and every request retries twice, so it receives **three times** its normal traffic while down. A **retry budget** prevents this: allow retries only while they are below, say, 10% of requests.

- A few random failures: retries are 1% of traffic. All allowed
- Pricing is down: retries would be 200% of traffic. **After the first 10%, stop retrying**

It gives you the benefit on ordinary days and switches itself off on the bad ones.

### Rule 6: respect the deadline

A retry has to fit in the time that is left. If the page's budget is 800 ms and 750 have gone, there is nothing to retry into. Check the deadline from the previous step before sleeping.

### Reading the diagram

Pricing is labelled "timeout 250 ms · 1 retry". Inventory and recommendations have no retry, deliberately: one can degrade and the other can be hidden, so a second attempt is not worth the load. **Not retrying is a choice you can draw.**

### What an interviewer will push on

*"The database recovered after 2 minutes, but our site stayed down for 40. Why?"* Retries and queued work. Once it came back, the accumulated retries from every layer exceeded its capacity and pushed it over again. Fixes: retry budgets, jittered backoff, retrying at one layer and shedding requests whose deadline has already passed.

> **New words**
> - **Retry storm:** a surge of retried requests that overloads a system and can keep it down.
> - **Exponential backoff:** increasing the wait between attempts multiplicatively.
> - **Jitter:** randomising retry delays so clients spread out.
> - **Retry budget:** a cap on retries as a fraction of total requests.

### Check yourself

**1. Four layers each make up to 3 attempts. The bottom dependency is failing every call. How many calls does it get for one user request?**
Up to 81.

**2. `POST /transfers` times out. A colleague wants to retry it automatically. What must be true first?**
The endpoint must be idempotent, typically through an idempotency key sent with every attempt. The first attempt may have succeeded.

## 5
### The case retries and timeouts do not cover

Recommendations is properly broken. It will be broken for the next twenty minutes while its team rolls back.

We have a 300 ms timeout, so the store is up. But look at what we are still doing, **a hundred times a second, for twenty minutes:**

1. Call recommendations
2. Wait the full 300 ms
3. Time out
4. Hide the strip

Every page view is 300 ms slower, to discover something **we already knew after the first fifty.** And we are sending 100 requests a second to a service that is trying to get back on its feet.

What would a person do? After ringing a number ten times with no answer, **they would stop ringing it for a while.**

### The circuit breaker

It is named after the switch in your house that cuts the power when something is wrong. It wraps calls to one dependency and has three states.

```
              too many failures
   ┌────────┐ ────────────────▶ ┌────────┐
   │ CLOSED │                   │  OPEN  │
   └────────┘ ◀──────┐          └────────┘
    calls pass       │               │ wait 30 s
                     │               ▼
              probe succeeds   ┌───────────┐
                     └──────── │ HALF-OPEN │
                               └───────────┘
                                 probe fails → OPEN
```

- **Closed**: all is well, calls go through. The breaker counts failures.
- **Open**: failures crossed a threshold, say over 50% of the last 20 calls. **Calls fail instantly, without touching the network.**
- **Half-open**: after a pause, say 30 seconds, let **one or a few** calls through as a test. If they work, close. If not, open again.

(The naming is electrical and trips people up: **closed is good**, because a closed circuit conducts.)

### Replay the twenty minutes

| Time | Breaker | What a page view does |
|---|---|---|
| 6:52:00 | Closed | Calls recommendations, times out after 300 ms |
| 6:52:03 | **Opens** | **Fails in under 1 ms.** Page renders without the strip |
| 6:52:33 | Half-open | One probe times out. Opens again |
| ... | Open | Fast pages, no strip, almost no load on the sick service |
| 7:12:10 | Half-open | **Probe succeeds. Closes** |
| 7:12:11 | Closed | The shoes are back |

Nobody toggled anything. Pages were fast for the whole incident and the broken service was given quiet in which to recover.

### In code

Libraries exist for this, such as Resilience4j, and service meshes can do it for you. The core is small enough to read:

```python
def call(self, fn, fallback):
    if self.state == OPEN:
        if now() < self.retry_at:
            return fallback()
        self.state = HALF_OPEN
    try:
        result = fn()
    except (Timeout, ServerError):
        self.record_failure()     # may set OPEN
        return fallback()
    self.record_success()         # may set CLOSED
    return result
```

### The fallback is the interesting part

Notice the second argument. **A breaker only helps if there is something sensible to do instead**, and deciding what is product design as much as engineering:

| Dependency | Fallback when the breaker is open |
|---|---|
| Recommendations | Hide the strip, or show a cached list of bestsellers |
| Inventory | Show the page and check stock at checkout |
| Reviews | Show the star rating from cache, hide the text |
| **Pricing** | **None.** Show an honest error. Never guess a price |
| **Fraud check at checkout** | **None that allows the sale.** Queue it or refuse it |

The last two rows matter. Some dependencies are essential, and for those the job is to fail quickly and clearly. **The design goal is that optional features can never take down the core path.**

### One more tool: separate the pools

A close companion to the breaker. On Friday, one dependency consumed all 200 threads. You can prevent that structurally by **giving each dependency its own limit**: recommendations may have at most 20 calls in flight at once. If it hangs, 20 get stuck and the other 180 threads carry on. This is called a **bulkhead**, after the walls that stop one hole from flooding a whole ship.

### All of it, together

The tools stack, and each answers a different question:

| Question | Tool |
|---|---|
| How long will I wait for one call? | **Timeout** |
| How long for the whole request? | **Deadline**, propagated |
| It failed once. Try again? | **Retry**, with backoff, jitter and a budget |
| It keeps failing. Keep calling? | **Circuit breaker** |
| How much of me may it use up? | **Bulkhead** |
| What does the user see? | **Fallback** |

### The answer in thirty seconds

> "Every outbound call gets a timeout set from its p99 and bounded by the request's 800 ms deadline. Only idempotent calls retry, once, with jittered backoff and a retry budget, at one layer. Each dependency has a circuit breaker and a concurrency limit. Recommendations degrades to hidden and inventory to 'check at checkout'. Pricing has no fallback, so if it's down we show an error quickly."

### Reading the diagram

The finished page. There is a new box between the page and recommendations: the circuit breaker, marked open, with "fail fast → hide widget" on the arrow. Retell Friday evening over this picture and say what the customer sees at each minute.

### What an interviewer will push on

*"Should the circuit breaker be shared across all your instances or per instance?"* Usually per instance. It is simple, needs no coordination and each instance detects the problem within seconds from its own traffic. A shared one reacts in unison, but adds a dependency and can cut off a service for everyone because of one instance's bad network path.

> **New words**
> - **Circuit breaker:** a guard that stops calls to a failing dependency for a period, and probes to detect recovery.
> - **Half-open:** the breaker state in which a few test calls are allowed through.
> - **Fallback:** what the caller does when the real call is unavailable.
> - **Bulkhead:** a separate resource limit per dependency, so one cannot exhaust what the others need.

### Check yourself

**1. In a circuit breaker, which state lets traffic through normally: open or closed?**
Closed.

**2. A service already has a 300 ms timeout on a dependency that has been down for an hour. What does adding a breaker improve?**
Requests stop waiting 300 ms for a call that will fail, and the failing service stops receiving a full load of requests while it tries to recover.

**3. Give a dependency that should not have a "degrade gracefully" fallback, and say why.**
A payment or fraud check. Proceeding without it risks taking money wrongly or accepting fraud, so it should fail clearly.
