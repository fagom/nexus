## 1
### Tickets go on sale at noon

You run a site that sells concert tickets. On an ordinary day it handles 3,000 requests a second, and it can comfortably serve **25,000.** That feels like a lot of room.

At noon on Saturday, a very famous singer's tour goes on sale. At 12:00:00, **120,000 requests a second** arrive. Nearly five times what you can serve.

### What would you expect to happen?

Most people's intuition: the site serves its 25,000 a second, and the other 95,000 are slow or fail. Unfortunate, and about a fifth of fans get through each second.

**That is not what happens. Almost nobody gets through.** It is worth following why, second by second, because the whole lesson is a response to this.

### The collapse

- **12:00:00.** 120,000 requests arrive. The servers start on 25,000 and queue the other 95,000.
- **12:00:01.** Another 120,000. The queue is **190,000.**
- **12:00:05.** The queue is nearly **half a million.** A request joining it now has about **19 seconds** of queue in front of it.
- **12:00:10.** Browsers and load balancers give up on requests after **10 seconds.** So the fans see errors.
- **12:00:11.** **The servers do not know that.** They keep taking requests off the front of the queue and serving them, carefully, to people who left seconds ago.
- **12:00:12.** The fans who saw errors **press refresh.** Arrivals go *up*.
- **12:00:30.** Every request the servers complete has waited longer than 10 seconds. **They are running at 100% CPU and every single response goes to nobody.**

### The important distinction

There are two different numbers here, and the lesson lives in the gap between them.

- **Throughput**: requests the servers complete per second. **Still 25,000**
- **Goodput**: requests completed *while the caller was still waiting for them.* **Close to zero**

A restaurant kitchen that cooks every order in the sequence received, and takes two hours to reach yours, is working flat out and serving cold food to empty tables.

```
goodput
   │        ╭───╮
   │      ╭╯    ╰╮                    what people expect:
   │    ╭╯        ╰╮                  ────────────────
   │  ╭╯           ╰──╮
   │╭╯                 ╰─────────     what happens
   └──────────┬────────────────▶  offered load
          capacity
```

**Past capacity, useful work does not level off. It falls.** This is called congestion collapse.

### It does not end when the spike ends

The worst property. Suppose at 12:20 the real demand has dropped to 20,000 a second, which you can serve. **The site is still down.** There is a queue of millions of stale requests to grind through, and every failing client is retrying. The overload is now feeding itself. Systems in this state often need a human to cut traffic before they recover.

### Why not just add servers?

The first suggestion in every incident, and sometimes right. For this one:

- Autoscaling takes **minutes**. The collapse took **seconds**
- The bottleneck may be the database or the payment provider, **which do not scale with your web tier**
- There are only **20,000 seats.** Buying ten times the hardware so that 2 million people can learn in parallel that it is sold out is a poor use of money

### The idea of the lesson

If you cannot serve everyone, there is a choice to be made, and if you do not make it the system makes it for you, in the worst possible way.

> **Serve as many as you can, well, and refuse the rest quickly.**

Refusing requests on purpose feels wrong the first time. But compare: 25,000 people a second served in 200 ms and 95,000 told "busy, try again shortly" in 5 ms, **against nobody being served at all.**

The remaining steps are how: bound the queues, control who comes in, choose what to drop and get callers to cooperate.

### Reading the diagram

The simple version: 120k requests a second, a gateway and checkout, which is marked "P1 · never shed". There is nothing between the crowd and the thing that takes money. Hold on to the word *never* on that box. Everything added in later steps exists to make it true.

### What an interviewer will push on

*"Traffic jumps to 5× capacity. What happens to your system?"* Do not say "it slows down". Describe the collapse: queues grow, requests time out before they are served, servers do work nobody will read, retries add load and goodput goes to near zero. Then introduce bounded queues and load shedding.

> **New words**
> - **Throughput:** the amount of work a system completes per unit of time.
> - **Goodput:** the amount of completed work that is still useful to the caller.
> - **Congestion collapse:** a state in which increasing load causes useful output to fall towards zero.

### Check yourself

**1. A server completes 1,000 requests a second, and every one finishes after the client's timeout. What are its throughput and goodput?**
Throughput is 1,000 a second. Goodput is zero.

**2. Why can an outage caused by a spike continue after the spike is over?**
Backlogged queues and client retries keep the load above capacity, so the system never catches up on its own.

## 2
### The queue was the problem

Look back at the collapse and find the component that turned "too busy" into "completely down". It was not the servers, which worked perfectly. **It was the queue, which accepted half a million requests it had no hope of serving.**

So the first fix is the simplest, and it is a change of attitude: **a queue must be allowed to say no.**

### What a queue is for

A queue is excellent at one job: **absorbing a short burst.** 30,000 requests arrive in one second against a capacity of 25,000, a lull follows and the extra 5,000 are served a moment later. Lovely.

It is useless against **sustained** overload. If arrivals exceed capacity for a minute, no queue length is long enough. A longer queue only means that everyone waits longer before failing.

### Pick the limit with arithmetic

How long should it be? Work backwards from how long a caller will wait.

- We want to answer within **500 ms**
- We serve **25,000 a second**
- In 500 ms we can get through **12,500 requests**

**So the 12,501st request in the queue cannot be answered in time.** Accepting it is making a promise we know we will break. Reject it now:

```python
if queue.depth() >= 12_500:
    return Response(
        status=503,
        headers={"Retry-After": "5"},
    )
queue.put(request)
```

That is the whole idea. The fan receives a polite answer **in 5 milliseconds** and not a spinner for ten seconds. And the server spent almost nothing producing it.

### Then check again on the way out

The second rule in the step. A request may have been admitted in time and still be stale by the time a worker picks it up, for instance because the database slowed down. **So look at the clock before doing the work:**

```python
req = queue.get()
if now() > req.deadline:
    metrics.incr("dropped_expired")
    continue            # nobody is waiting. Don't do it
handle(req)
```

It is three lines and it directly removes the most absurd part of the collapse, where servers at full CPU were answering people who had gone.

Where does `deadline` come from? From the caller, ideally, passed along with the request: *"I will wait until 12:00:03.5."* In a chain of services each hop forwards it, so that a service four calls deep does not start an expensive query for a request whose user gave up.

### Replay noon with both rules

| | Unbounded queue | Bounded + deadline check |
|---|---|---|
| Queue at 12:00:05 | 475,000 and growing | **12,500, flat** |
| Wait for an admitted request | 19 seconds and rising | **Under 500 ms** |
| Fans served per second | **About 0** | **25,000** |
| Fans refused per second | All, slowly | 95,000, **in 5 ms** |
| Memory used by the queue | Grows until the process is killed | Constant |
| When the spike ends | Still down | **Recovered within a second** |

Same hardware. **Two small rules took it from nothing to full capacity.**

### Find all your queues

The one you named `queue` is rarely the only one. Requests pile up in:

- the operating system's **listen backlog**
- the web server's **pending connections**
- a **thread pool's** work queue, which in several popular libraries is unbounded by default
- the **database connection pool**, where requests wait for a connection
- **goroutines or async tasks**, each of which is a queue entry that does not look like one

One unbounded queue anywhere in the path recreates the problem. So the audit question for a service is: **"where can a request wait, and what is the limit in each place?"** A timeout on acquiring a database connection is a queue limit.

### Another way to say it: limit what is in flight

In practice, the bound is often expressed as a cap on **concurrent** requests, which is a semaphore:

```python
slots = asyncio.Semaphore(200)

async def handler(req):
    if slots.locked():
        return too_busy()
    async with slots:
        return await work(req)
```

*At most 200 requests being worked on. The 201st is told to come back.* It has a nice property: if the database slows down, requests hold their slots longer and **the service automatically admits fewer.**

### What the refusal should look like

Use the status codes that tell clients what happened: **429** for "you are sending too much" and **503** for "I am too busy", both with `Retry-After`. And make the rejection path cheap. **If saying no requires a database query and a rendered template, you can be overloaded by your own refusals.**

### Reading the diagram

The boxes have not changed. This step is a rule that applies inside each of them. Point at the gateway and at checkout and ask of both: where can a request wait here, and what happens to the 12,501st?

### What an interviewer will push on

*"We increased our queue size to handle spikes and incidents got worse. Why?"* A longer queue adds waiting time, so under sustained overload more requests exceed their deadline before being served and the servers do useless work. Size the queue from the latency target and service rate, reject beyond it and drop expired requests on dequeue.

> **New words**
> - **Bounded queue:** a queue with a maximum length, which rejects new items when full.
> - **In-flight requests:** requests that have been accepted and not yet completed.
> - **429 / 503:** HTTP statuses for too many requests and service unavailable.

### Check yourself

**1. A service handles 2,000 requests a second and callers time out after 1 second. What is the largest sensible queue?**
About 2,000 requests, and usually less, since some of the second is needed to do the work. Anything beyond that cannot be served in time.

**2. Why check the deadline when a request is taken off the queue, if the queue is already bounded?**
Conditions can change while it waits, for example a slow dependency. The check prevents work for callers who have already given up.

## 3
### A better no

Bounded queues keep the site alive. Now look at the experience. It is 12:00 and a fan who has waited eight months presses refresh and gets "busy". Refresh: busy. Refresh: in. Selects seats, goes to pay: **busy.** Starts again.

The system is healthy and the experience is a slot machine. It rewards whoever refreshes hardest, **which means it rewards bots**, and every refresh is another request.

### Move the waiting to somewhere cheap

Airports solved this. When more people want to fly than the gate can board at once, nobody lets all of them run at the aircraft door. **They wait in the lounge and are called in groups.**

The software version is a **virtual waiting room.** It sits in front of the site and does two things: it holds people, and it lets them in at a rate the site can serve.

```
120,000/s          25,000/s
 ───────▶  waiting  ───────▶  gateway ──▶ checkout
            room
```

This is **admission control**: deciding how much work to accept at the door, before any of it is started.

### How it works

1. A fan arrives at 12:00:00. The waiting room gives them **a place in line**, say number 48,213, in a signed cookie
2. It shows a static page: *"You're in line. About 2 minutes."* **The page is served by a CDN.** It costs nearly nothing
3. The page polls a tiny endpoint every 15 seconds: *what number are we serving?*
4. When the counter passes 48,213, the fan receives an **admission token**, valid for 10 minutes
5. The gateway lets requests through **only with a valid token**

The counter that decides the pace is almost trivial:

```python
every_second:
    if checkout_is_healthy():
        now_serving += 25_000
```

and the check at the gateway is a signature verification, with no database involved:

```python
def admit(request):
    token = verify(request.cookies.get("admit"))
    if not token or token.expired:
        return redirect("/waiting-room")
    return forward(request)
```

### Why this is so much better

- **The site never sees the spike.** It sees 25,000 a second, the load it was built for
- **It is fair.** Your place is kept. Refreshing gains nothing, so people stop
- **It is honest.** "About 2 minutes" is a far better experience than an error
- **Once you are in, you stay in.** The token covers the whole purchase, so nobody is thrown out between choosing seats and paying
- **It can end early.** When the seats are gone, the waiting page says *sold out*, and a million people learn that from a CDN without touching a server

### Set the rate by the slowest part

A detail that matters. 25,000 requests a second is what the web servers can do. If the **payment provider** accepts 2,000 payments a second, and every admitted fan will eventually pay, then admitting fans at 25,000 a second simply **moves the collapse to the payment step.**

Admission is set by the tightest constraint in the journey, converted into people: if 2,000 payments a second is the limit and one fan in three completes a purchase, admit about **6,000 fans a second.** Asking "what is the real bottleneck?" before choosing the number is a strong interview move.

### And there are only 20,000 seats

One more product observation. There is no reason to admit 2 million people to compete for 20,000 seats. Admitting perhaps **60,000**, enough to allow for those who change their minds, and telling the rest honestly where they stand is kinder and cheaper.

### You do not need a concert to use this

Admission control is a general idea, and it appears in quieter forms:

| System | Admission control looks like |
|---|---|
| A report generator | At most 10 reports run at once, others show "queued" |
| An LLM product | A per-user limit on concurrent generations |
| A database | A connection pooler admitting 100 queries at a time |
| CI | A fixed number of runners |

The common shape: **limit the number of expensive things in progress, and make the rest wait outside.**

### The waiting room must be the easy part

It receives the full 120,000 a second, so it had better be something that can. That is why it is a static page on a CDN, a tiny cacheable polling endpoint and stateless token checks. **If your waiting room queries the main database, you have moved the outage forward by one box.** Services such as Cloudflare Waiting Room and Queue-it exist, and buying one is a reasonable answer.

### Reading the diagram

A new box between the crowd and the gateway: **waiting room, admits 25k/s.** Read the two arrows either side of it. On the left, demand, which you do not control. On the right, load, which you now do.

### What an interviewer will push on

*"Design ticket sales for a stadium show."* Separate the problems: a waiting room for admission, sized from the slowest dependency, a seat-hold with an expiry in a strongly consistent store so a seat cannot be sold twice and idempotent payments. Naming the waiting room early shows you have thought about the first ten seconds.

> **New words**
> - **Admission control:** limiting how many requests or users are allowed to begin work, based on available capacity.
> - **Virtual waiting room:** a page that holds users in a queue and admits them to a site at a controlled rate.

### Check yourself

**1. Your web tier handles 10,000 checkouts a second and the payment provider handles 500. What should the admission rate be designed around?**
The payment provider's 500 a second, adjusted for the share of admitted users who actually pay.

**2. Why must the waiting room page avoid the main application and database?**
It receives the entire spike. If it depends on them, it delivers the overload to the components it exists to protect.

## 4
### Not all requests are equal

The waiting room controls how many people come in. Now consider a different day. Sales are open, traffic is within plan and at 12:40 **the database becomes slow**: a query plan has changed and capacity has suddenly dropped by 40%.

You must refuse some work. A bounded queue alone will refuse **whichever requests happen to arrive when it is full.** Look at what that means:

- A request to load "fans also liked" recommendations: **admitted**
- A request from a fan who has chosen seats, entered their card and pressed **Pay**: **refused**

The system has just protected a carousel and dropped a ₹12,000 sale. It had no way of knowing better, **because nobody told it that one matters more than the other.**

### Rank the work

So rank it. This is a short exercise, done on a calm afternoon with the product team in the room.

| Priority | What | If we drop it |
|---|---|---|
| **P1** | Checkout and payment, for people already buying | **We lose the sale and may have a charged, confused customer** |
| **P2** | Event pages, seat maps | Fans are annoyed. A cached copy is nearly as good |
| **P3** | Recommendations, reviews, "people viewing now" | **Nobody notices** |

This idea has an old name from medicine: **triage.** With more patients than doctors, you decide who is seen first, and you do not do it in order of arrival.

### Shed from the bottom

Now give each request its priority at the gateway, and tie admission to how loaded the system is:

```python
THRESHOLD = {        # shed when load is above this
    "P3": 0.70,
    "P2": 0.85,
    "P1": 0.98,
}

def admit(req):
    if load() > THRESHOLD[req.priority]:
        return shed(req)
    return forward(req)
```

Watch it as the database degrades:

| Load | Recommendations (P3) | Event pages (P2) | Checkout (P1) |
|---:|---|---|---|
| 60% | served | served | served |
| 75% | **shed** | served | served |
| 90% | shed | **served from cache** | served |
| 97% | shed | served from cache | **served** |

As things get worse, the site **sheds weight from the bottom.** At 90% it looks a little bare and it is still selling tickets at full speed. That is called **graceful degradation.**

### "Shed" can mean several things

Refusing with an error is only the bluntest option. Usually there is something between full service and none:

| Instead of | Serve |
|---|---|
| Live recommendations | **Nothing.** The page renders without the section |
| A fresh event page | **The cached copy from a minute ago** |
| Exact seats remaining, "1,847 left" | **"Selling fast"** |
| A personalised home page | The same popular events for everyone |
| High resolution seat map | A simple list of sections |
| Sending the receipt email now | Queue it for later |

The design question for each feature is: **what is the cheapest acceptable version of this?** And then make sure it can actually be switched on, with a flag or an automatic fallback that someone has tested.

### Where the priority comes from

It must be decided by **you**, from things you trust: the route, whether the session is already in a purchase or the type of client. **If clients can declare their own priority with a header, every bot is P1.**

And it should travel with the request into downstream services, so that the database pool or the search service can make the same choice.

### Isolate, so that shedding can work

One more piece, without which the table above may not hold. Suppose recommendations and checkout **share a database connection pool.** A slow recommendations query can hold all the connections, and checkout fails although it is "P1".

So give critical work **its own resources**: its own pool, its own workers or its own instances. This is the bulkhead idea from the reliability module. **Priority decides who should be served. Isolation makes sure they can be.**

### Reading the diagram

The full layout now. Below the gateway, marked priority shedding, are three services: checkout at P1, product pages at P2 served from cache and recommendations at P3, shed first. Look at the label on the arrow to recommendations: **503 fast.** The second word matters as much as the number.

### What an interviewer will push on

*"Your database has lost half its capacity in the middle of a sale. What do you do?"* Shed by priority: switch off recommendations and other non-essential reads, serve cached pages, reduce the waiting room's admission rate and keep checkout's resources reserved. Point out that the ranking and the switches must exist before the incident.

> **New words**
> - **Load shedding:** deliberately refusing or degrading some work so that the rest can be served.
> - **Graceful degradation:** continuing to provide core functionality with reduced features when under stress.
> - **Triage:** ordering work by importance when there is not capacity for all of it.

### Check yourself

**1. Checkout is marked highest priority and still failed during a spike, because search queries had taken every database connection. What was missing?**
Isolation. Checkout needs a connection pool of its own, or a reserved share, so lower-priority work cannot exhaust it.

**2. Give a degraded version of "show the exact number of items left in stock".**
Show a coarse label such as "in stock" or "selling fast", from a cached value.

## 5
### The other half is the caller

Everything so far happened on the receiving side. But a refusal is a message, and **what the sender does with it decides whether it helps.**

### A refusal that makes things worse

The ticket site's mobile app has this code, written on a quiet day by a reasonable person:

```python
while True:
    res = api.get_seats(event)
    if res.ok:
        break
```

*Keep trying until it works.* Now the server says 503, "I am too busy". **And the app asks again, immediately, hundreds of times a second.** Multiply by two million phones. Every rejection has become the cause of more requests, and the cheapest possible response now generates the most traffic.

It is like a busy phone line where everyone redials the instant they hear the tone.

### Backpressure

What we want is the opposite: **when the receiver is struggling, the sender slows down.** That property is called **backpressure**, pressure transmitted backwards, from the overloaded part towards the source.

You have seen it in a physical form. When a factory's packing station falls behind and the conveyor in front of it fills, the machine feeding the conveyor **stops.** Nobody produces boxes for a belt with no room.

### What a well-behaved client does

Four rules, and they fit in a dozen lines:

```python
def get_seats(event):
    for attempt in range(3):                   # 1. give up
        res = api.get_seats(event)
        if res.ok:
            return res
        if res.status not in (429, 503):       # 2. only retry
            raise ApiError(res)                #    what may pass
        wait = res.retry_after or 2 ** attempt # 3. back off
        sleep(wait + random.uniform(0, wait))  # 4. add jitter
    raise Busy()
```

1. **A limited number of attempts.** Then tell the user
2. **Retry only what might succeed later.** A 400 will be a 400 for ever
3. **Wait longer each time**, and obey `Retry-After` if the server sent one
4. **Add randomness.** Without it, everyone rejected at 12:00:05 comes back together at 12:00:07, in one synchronised wave

And on top, for services, a **retry budget**: retries may be at most, say, 10% of traffic. When everything is failing, the client stops retrying altogether.

### Retries multiply through layers

The calculation to know. The app retries 3 times. The gateway retries 3 times. The checkout service retries 3 times against the database.

> 3 × 3 × 3 = **27 attempts at the database, for one tap.**

At the moment the database is least able to take it. So: **retry in one layer**, usually the outermost that knows the request is safe to repeat, and let the others fail fast.

### Backpressure inside your system

The same idea applies between your own components, and it takes a few standard forms:

| Between | Backpressure looks like |
|---|---|
| Two services over HTTP | 429 or 503 with `Retry-After`, and clients that obey |
| A producer and a consumer in one process | **A bounded channel**: `put` blocks when it is full |
| Kafka and a consumer | The consumer **pulls at its own pace**, and the backlog waits in Kafka. Watch the lag |
| A file upload and slow storage | TCP flow control: the receiver stops reading and the sender stops sending |
| A database and an app | A connection pool with a limit and a timeout |

A useful review question for any pipeline: **"if the last stage becomes ten times slower, what stops the first stage?"** If the answer is "nothing", there is an unbounded buffer somewhere, filling up memory.

### Shedding or backpressure?

They are partners, and it helps to be clear on the difference.

- **Backpressure** says *slow down*. It suits work that **can wait**: a batch import, an event consumer, a sync job
- **Load shedding** says *no*. It suits work that is **worthless if late**: a page load, an autocomplete, a live price
- A person cannot be slowed down by a protocol, so **demand from the public is handled with admission control**, the waiting room

### Before the incident

The callout: rank your features before the incident, not during it. At 12:03 on the day of the sale is the wrong time to debate whether seat maps matter more than reviews. What should exist in advance:

- the priority list, agreed with product
- switches for each degraded mode, **tested**
- the admission rate, **from a load test** and not a guess
- a dashboard showing **goodput, rejections and queue depth**, since CPU and throughput will both look busy and tell you nothing
- a rehearsal

### The answer in thirty seconds

> "I'd put a waiting room in front, admitting at the rate the slowest dependency can sustain. Every queue is bounded by the latency target and expired requests are dropped. Under pressure we shed by priority: recommendations first, then serve cached pages, with checkout on its own connection pool. Rejections are fast 503s with Retry-After, and clients retry with backoff, jitter and a budget, in one layer only. I'd alert on goodput, because throughput looks fine during a collapse."

### Reading the diagram

The complete system. Run noon on Saturday through it from left to right and say what each box does about the 95,000 requests a second that cannot be served. Then run it right to left: recommendations returns a 503. What should the sender of that request do next?

### What an interviewer will push on

*"A dependency had a 30-second blip and our whole platform was down for two hours. Explain."* Retries. Callers retried without backoff, multiplied across layers, so load on the dependency stayed far above capacity after it recovered. Fixes: backoff with jitter, retry budgets, retries in one layer, circuit breakers and shedding at the dependency.

> **New words**
> - **Backpressure:** a signal from an overloaded component that causes upstream components to slow down.
> - **Exponential backoff with jitter:** increasing the delay between retries, with a random component so clients do not retry in step.
> - **Retry budget:** a cap on retries as a share of total requests.
> - **Retry storm:** a surge of retries that keeps a system overloaded.

### Check yourself

**1. Three layers each retry a failed call up to 4 times. How many calls can reach the bottom layer for one user action?**
4 × 4 × 4 = 64.

**2. A nightly import is overwhelming the database. Shedding or backpressure?**
Backpressure. The work can wait, so slow the producer down. Dropping rows of an import would be wrong.

**3. During a collapse, CPU is at 100% and requests per second look normal. Which metric reveals the problem?**
Goodput: the rate of requests completed within the caller's deadline.
