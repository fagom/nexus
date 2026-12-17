## 1
### A normal Tuesday, and one bad loop

You run an API that 3,000 small businesses use to create invoices. Your servers can comfortably handle **5,000 requests a second**, and on a normal Tuesday they get 1,200. There is plenty of room.

At one of those businesses, an intern writes a script to export their invoices. It has a bug:

```python
while not done:
    page = client.get("/invoices", page=1)
    done = page.is_last          # never true
```

They run it on a fast machine, with 50 threads, and go to lunch.

### What happens

That script sends **8,000 requests a second.**

| Time | Event |
|---|---|
| 12:31 | Traffic jumps from 1,200 to 9,200 requests a second |
| 12:32 | API servers are at 100% CPU. The database's connection pool is exhausted |
| 12:33 | Requests from **the other 2,999 customers** start timing out |
| 12:34 | Their integrations do the reasonable thing and **retry**, adding load |
| 12:36 | Health checks fail. Servers are removed. **The API is down** |

Nobody attacked you. One customer, with one bug and no ill intent, took the service away from everybody else.

### Why scaling is not the answer

The first suggestion in the incident review is usually "autoscale". Think it through:

- New servers take minutes. This took five minutes end to end.
- The database is the real bottleneck, and it does not autoscale with them.
- **And if it had worked, you would be paying to serve an infinite loop.** The script would happily use whatever you provide.

The problem is not that capacity is too small. It is that **any single caller is allowed to use all of it.**

### The idea

Put a number on what one caller may do. *Each API key may make 100 requests a second.*

Replay 12:31 with that in place. The intern's script sends 8,000. **The first 100 each second are served and 7,900 are refused**, cheaply, before they touch the database. The other 2,999 customers notice nothing at all. The intern comes back from lunch to a log full of clear error messages.

That is **rate limiting.**

### It serves several purposes

Once you have it, it turns out to be useful for more than accidents, and these differ in how you would set them up:

| Purpose | Example limit | Keyed by |
|---|---|---|
| Fairness between customers | 100 requests/s | API key |
| Stopping password guessing | 5 failed logins per 15 min | **Account**, and IP address |
| Controlling an expensive operation | 10 PDF exports a minute | User |
| Protecting a paid dependency | 1 SMS per 30 s | Phone number |
| Product tiers | Free: 1,000 a day. Pro: 100,000 | Plan |

Look at the right-hand column. **Choosing what to count per is half the design.** Limit logins only by IP and an attacker with 10,000 addresses is unaffected, while an office of 400 people behind one address is locked out.

### What it is not

A rate limiter at your API is good against buggy clients, greedy clients and modest abuse. It is **not** a defence against a large DDoS attack, where the flood saturates your network before your code sees a byte. That needs protection at the edge, from a CDN or network provider.

### Reading the diagram

API clients on the left, API servers on the right and nothing in between. Every client can push as hard as it likes against the same servers. We are going to add the thing in between.

### What an interviewer will push on

*"What would you rate limit by?"* Give the trade-offs: API key or user id where callers are authenticated, since it follows the real customer. IP address for unauthenticated endpoints, knowing that many users can share one and one attacker can have many. Often both, with different numbers.

> **New words**
> - **Rate limiting:** capping how many requests a caller may make in a period of time.
> - **API key:** a secret string identifying the application or customer making a request.
> - **Connection pool:** a fixed set of open database connections shared by a server's requests.

### Check yourself

**1. You have capacity for 5,000 requests a second and 3,000 customers. Why not set each customer's limit to 5,000?**
Then any one of them can use all the capacity, which is the problem you were solving. The limit must be well below total capacity.

**2. You limit login attempts to 5 per IP address. Name one way this fails in each direction.**
An attacker using many addresses is barely slowed, and many real users behind one office or mobile carrier address are blocked together.

## 2
### Where does the check go?

We want to ask, for every request, "is this caller within their limit?" There are several places that question could be asked, and one is clearly best.

### Think about when you want to say no

Follow a request through the system and notice what it costs at each stage:

```
client ──▶ gateway ──▶ app server ──▶ business logic ──▶ database
            0.5 ms        5 ms            20 ms           30 ms
```

If we refuse the intern's request **after** the database query, we have already spent everything. The limiter would faithfully report that the request was over the limit, while the system fell over.

So the principle is: **reject as early as possible, because a rejection is only useful if it is much cheaper than serving the request.** The first place that can identify the caller is the right place. In most architectures that is the API gateway.

### Follow two requests

**A normal request from a bakery:**

1. It arrives at the gateway with `Authorization: Bearer bk_live_...`
2. The gateway identifies the key: customer 512, plan Pro, 100 requests a second
3. It asks the limiter: **may 512 make a request now?** → yes
4. It forwards the request to an API server

**The intern's 8,000th request this second:**

1. It arrives at the gateway. Customer 1877
2. **May 1877 make a request now?** → no
3. The gateway responds `429 Too Many Requests` itself
4. **No API server, no database query, no business logic.** Total cost: under a millisecond

### Where the count lives

There is a catch hiding in step 3. You do not have one gateway. You have, say, **ten**, behind a load balancer. If each keeps its own counter in memory:

```
intern's requests, spread by the load balancer

gateway 1   counted 100 → allows 100
gateway 2   counted 100 → allows 100
...
gateway 10  counted 100 → allows 100
                          ─────────
                        1,000 allowed
```

**Each gateway correctly enforced a limit of 100, and the customer got 1,000.** It is the stateless services lesson again: a counter in one process's memory is state.

So the count goes in **a store that all the gateways share.** Redis is the usual choice: a lookup takes a fraction of a millisecond, it can update a value atomically and keys can expire by themselves.

```
gateway 1 ─┐
gateway 2 ─┼──▶  Redis   ratelimit:1877 → 100 used
  ...      │
gateway 10 ┘
```

### The cost of that

Every request now makes one extra network call, around half a millisecond. For most APIs that is nothing. At very high volume, there are standard ways to reduce it:

- **Give each gateway a share**: limit 100 over 10 gateways means 10 each. No shared store, and inaccurate if traffic is uneven
- **Take tokens in batches**: a gateway claims 20 at a time from Redis and hands them out locally. Far fewer calls, slightly loose at the edges
- **Count locally and sync every second**: cheapest and least precise

It is a trade between **accuracy and cost**, and the right question is how much it matters if a customer gets 110 instead of 100. For fairness, not at all. For "one SMS per 30 seconds, because each costs money", more.

### Limits at more than one layer

Real systems often have several, each doing a different job:

| Layer | Example | Protects against |
|---|---|---|
| CDN or edge | 10,000 req/s per IP | Floods |
| **Gateway** | 100 req/s per API key | One customer hogging |
| Endpoint | 10 exports/min per user | One expensive operation |
| Before a dependency | 500 calls/s to the SMS provider | Breaking their limit and your bill |

### Reading the diagram

A gateway now stands between clients and servers, labelled with a token bucket per key, and beside it the limiter store holding two numbers per key. The arrow to Redis says "atomic check", and the arrow to the servers says "allowed". What the two numbers are, and why atomic, is the next step.

### What an interviewer will push on

*"Doesn't Redis become a bottleneck and a single point of failure?"* Both are fair. For throughput, the keys shard naturally by customer, and batching reduces calls. For failure, run it replicated, put a very short timeout on the call and decide in advance what the gateway does without it, which is the last step of this lesson.

> **New words**
> - **API gateway:** a server in front of your services that handles cross-cutting work such as authentication and rate limiting.
> - **429:** the HTTP status code for "too many requests".
> - **Shared store:** a data store that several servers read and write, so they see the same values.

### Check yourself

**1. Four gateways each keep an in-memory limit of 50 requests a second per user. What is the effective limit?**
Up to 200 a second, since each counts separately.

**2. Why check the limit at the gateway and not in the business logic?**
By the time the business logic runs, most of the cost of the request has been paid. Rejecting early is what protects the system.

## 3
### "100 requests a second" is underspecified

We know where to check. Now, what exactly is the rule? The naive version is a counter that resets every second, and it has a famous hole.

Limit: 100 per minute. A client sends:

```
10:00:59   100 requests    ✓  (minute 10:00: 100 used)
10:01:00   100 requests    ✓  (new minute, counter reset)
```

**200 requests in about one second, under a limit of 100 a minute**, and every one was allowed. This is the problem with a **fixed window**: the boundary is a free refill.

And there is a second, opposite wish. Real clients are bursty for good reasons. Someone opens a dashboard and it fires 15 requests at once, then nothing for a minute. **We would like to allow short bursts and still hold the long-run average.**

### The token bucket

One small algorithm does both. Picture it literally.

Each customer has a bucket.

- It holds **up to 20 tokens.**
- A tap drips tokens into it at **5 per second.** When the bucket is full, the extra spills.
- **Each request takes one token.** If there is none, the request is refused.

That is all of it. Two numbers define the behaviour: **the capacity is how big a burst you allow, and the refill rate is the average you allow.**

### Watch it run

Capacity 20, refill 5 a second, starting full.

| Time | What the client does | Tokens before | Result | Tokens after |
|---|---|---|---|---|
| 0 s | Opens dashboard: 15 requests | 20 | **All 15 served** | 5 |
| 1 s | 8 requests | 5 + 5 = 10 | All 8 served | 2 |
| 2 s | 12 requests | 2 + 5 = 7 | **7 served, 5 refused** | 0 |
| 3 s | Nothing | 0 + 5 = 5 | | 5 |
| 10 s | Nothing for 7 s | 5 + 35 → **capped at 20** | | 20 |

Read the first row: a burst of 15 was fine, because tokens had been saved up. Read the third: sustained pressure above 5 a second gets cut to the rate. Read the last: idling restores the allowance, and **cannot save up more than 20.**

### You do not need a tap

A natural worry: does something have to add tokens to millions of buckets every second? No, and this is the neat part. **Store two numbers, the token count and when you last looked, and work out the drip when the next request arrives.**

```python
def allow(b, now, rate=5, cap=20):
    b.tokens = min(cap, b.tokens + (now - b.ts) * rate)
    b.ts = now
    if b.tokens < 1:
        return False
    b.tokens -= 1
    return True
```

*How long since I last looked? Add that many seconds' worth of tokens, up to the cap. Is there one? Take it.* A customer who has been silent for a week costs nothing. That is why the diagram says the store holds `(tokens, ts)` per key.

### Why "atomic" is written on that arrow

Now run that code on two gateways at once, against Redis. The bucket has **one** token left.

```
gateway A: read tokens → 1
gateway B: read tokens → 1
gateway A: 1 >= 1, allow. write 0
gateway B: 1 >= 1, allow. write 0
```

**Two requests spent the same token.** It is the read-then-write race from the transactions lesson, and under heavy load, which is exactly when the limiter matters, it happens constantly.

The fix is to make read, compute and write **one indivisible operation.** In Redis, that is a short Lua script, which Redis runs without interleaving anything else:

```lua
local t   = tonumber(redis.call('HGET', KEYS[1], 't'))
-- refill from elapsed time, as above
if t < 1 then return 0 end
redis.call('HSET', KEYS[1], 't', t - 1)
return 1
```

And use one clock, such as Redis's own, since the gateways' clocks differ.

### The other algorithms, in one table

Interviewers sometimes ask for alternatives. Four is enough:

| Algorithm | Idea | Bursts | Memory per key | Note |
|---|---|---|---|---|
| Fixed window | Counter per minute | 2× at boundaries | Tiny | Simple and leaky |
| Sliding log | Keep every timestamp, count the last 60 s | Exact | **Large** | Precise and expensive |
| Sliding window counter | Blend this window's count with the previous one's | Smooth | Tiny | A good approximation |
| **Token bucket** | Tokens refill over time | **Allowed, up to the cap** | Tiny | **The usual default** |

(You will also hear **leaky bucket**: requests queue and leave at a constant rate. It smooths output and does not allow bursts through.)

### Reading the diagram

The gateway is labelled "token bucket per key" and the store holds "(tokens, ts)". After this step, both labels should read as a complete description of the implementation.

### What an interviewer will push on

*"Implement a rate limiter."* Write the eight-line function above, state the two parameters and then, without being asked, raise the concurrency problem and say how you make it atomic. That last move is most of what they are looking for.

> **New words**
> - **Token bucket:** a rate limiting algorithm in which tokens accumulate at a fixed rate up to a cap, and each request spends one.
> - **Burst:** a short period of traffic well above the average rate.
> - **Fixed window:** counting requests in calendar intervals that reset at each boundary.
> - **Atomic:** performed as a single step that other operations cannot interleave with.

### Check yourself

**1. Capacity 10, refill 2 a second, bucket empty. A client waits 3 seconds and sends 10 requests at once. How many succeed?**
6. Three seconds at 2 a second is 6 tokens.

**2. Why can two gateways let through more requests than the bucket holds, and what fixes it?**
Both can read the same token count before either writes. Do the read and the update as one atomic operation in the store.

## 4
### Refusing is half the job

A request is over the limit. You could drop it, return a 500 or return an empty page. All three are bad, for the same reason: **the client cannot tell what happened**, and a client that does not know what happened usually does the worst possible thing, which is retry immediately.

### What a good refusal looks like

HTTP has a status code for exactly this:

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 12
Content-Type: application/json

{
  "error": "rate_limited",
  "message": "Limit is 100 requests per minute for this key.",
  "retry_after_seconds": 12
}
```

Each part is doing something:

- **429** says: your request was fine, you are sending too many. Compare 500, which says "we broke" and invites a retry, or 403, which says "never".
- **`Retry-After: 12`** says when to come back. A client that honours it goes quiet for 12 seconds.
- **The message** is for the developer who will read this at 6 pm trying to work out why their export failed. It names the limit and the scope.

### Better still, warn before you refuse

Many APIs include the state of the limit on **every** response, so a well-written client can slow down before it hits the wall:

```http
HTTP/1.1 200 OK
RateLimit-Limit: 100
RateLimit-Remaining: 7
RateLimit-Reset: 23
```

*You have 7 left, and the window resets in 23 seconds.*

### What the client should do

If you are on the other side of this, and in an interview you may be asked, the behaviour is:

```python
for attempt in range(6):
    resp = client.send(request)
    if resp.status != 429:
        return resp
    wait = resp.headers.get("Retry-After")
    if wait is None:
        wait = min(60, 2 ** attempt)
    time.sleep(float(wait) + random.random())
raise GiveUp()
```

Four decisions are in there:

1. **Obey `Retry-After`** if the server gave one.
2. **Otherwise back off exponentially**: 1 s, 2 s, 4 s, 8 s.
3. **Add jitter**, that `random.random()`, so a hundred clients refused at the same moment do not return at the same moment.
4. **Give up eventually.** An unbounded retry loop is how we got the intern's script.

### A subtlety: do not charge for refusals in the wrong way

Consider a client that ignores all of this and keeps hammering. If refused requests also consumed tokens, its bucket would **never refill**, and it would be locked out permanently. Usually that is not what you want for an ordinary API: refuse without spending, and it gets 5 a second again as soon as it has tokens. For login attempts, you may want exactly the opposite, a lockout that extends while the guessing continues. **Decide per endpoint.**

### Some requests deserve different treatment

Not all traffic over the limit is equally unimportant. Two common refinements:

- **Weight by cost.** `GET /invoice/42` takes 1 token and `POST /reports/annual` takes 50, since it costs the system fifty times as much.
- **Protect what matters most.** When a customer is at their limit, you might still accept a payment webhook and refuse a dashboard refresh.

### Make it visible to humans

A limiter generates support tickets if customers cannot see it. The things that prevent them: document the limits, show usage in the customer's dashboard, email them at 80% of a daily quota and alert your own team when a large customer is suddenly being refused a lot. **A spike in 429s for one key is often the first sign of a bug on their side or a wrong limit on yours.**

### Reading the diagram

A new exit from the gateway: "429 + Retry-After". There are now two arrows out of that box, one labelled allowed and one going back to the client, and the second is as much a part of the API's design as the first.

### What an interviewer will push on

*"A partner complains that your rate limiter broke their nightly sync. Their job makes 50,000 calls at midnight."* Treat it as a product problem as well as a technical one. Options: a bulk endpoint that replaces 50,000 calls with 50, a higher limit for that key with a smoother schedule or an asynchronous export. And check they honour `Retry-After`, because a paced client would have finished.

> **New words**
> - **Retry-After:** an HTTP header telling the client how long to wait before trying again.
> - **Exponential backoff:** increasing the wait between retries, typically by doubling it.
> - **Jitter:** randomness added to a wait so that clients do not retry in unison.
> - **Quota:** an allowance over a longer period, such as requests per day or month.

### Check yourself

**1. An API returns 500 when a client is over its limit. Why does this make an overload worse?**
500 suggests a temporary server fault, so clients retry at once. A 429 with `Retry-After` tells them to wait.

**2. 1,000 clients are refused at the same moment with `Retry-After: 10`. What should each add?**
A random extra delay, or they will all return in the same second 10 seconds later.

## 5
### The question nobody asks until the incident

The design works. Every request asks Redis for permission. **At 2:13 am, Redis stops responding.** A request arrives at the gateway. It asks "is this customer within their limit?" and there is no answer.

**What should the gateway do?** There are only two basic choices, and both are bad in a different way.

### Fail closed

*If I can't check, I refuse.*

- **The good:** nothing gets through unchecked. Every protection the limiter offers is intact.
- **The bad:** every request to your API now fails. **A problem with a helper component has become a total outage of the product.** You built something to protect availability and it has destroyed availability.

### Fail open

*If I can't check, I allow.*

- **The good:** customers notice nothing. Most requests were going to be allowed anyway.
- **The bad:** for as long as Redis is down, **there is no rate limiting at all.** The intern's script, or someone guessing passwords, has a clear run. And an attacker who can make your limiter fail has just turned it off.

### The answer depends on what the endpoint protects

This is why "which would you choose?" has no single answer. Ask: **what is the worst thing that happens if this endpoint is unlimited for twenty minutes?**

| Endpoint | Unlimited for 20 minutes means | Choose |
|---|---|---|
| `GET /products` | Somewhat more load | **Fail open** |
| `POST /invoices` | Some risk of one noisy customer | Fail open, with a backstop |
| `POST /login` | **Unlimited password guessing** | **Fail closed**, or a strict local limit |
| `POST /sms/send-code` | **A very large SMS bill**, and people spammed | **Fail closed** |
| `POST /ai/generate` | Each call costs real money | Fail closed, or a low local cap |

One system, different answers per route. Saying that is most of the point.

### The middle path most teams take

For the fail-open routes, do not go from "precise shared limit" to "nothing". **Fall back to a rough limit in each gateway's own memory.**

```python
def check(key, route):
    try:
        return redis_bucket.allow(key, timeout=0.02)
    except RedisError:
        metrics.increment("limiter.degraded")
        if route.fail_closed:
            return False
        return local_bucket.allow(key)
```

Look at each line of the except branch:

- **The timeout is 20 ms.** This is as important as the fallback. A Redis that is slow and not dead would otherwise add seconds to every request, which is its own outage.
- **It increments a metric**, so someone is paged. A limiter that silently fails open can stay open for a month.
- **Sensitive routes refuse.**
- **The rest use a local bucket.** With 10 gateways it is inaccurate, a customer might get several times their limit, and it still stops 8,000 requests a second from one script.

### Make failing less likely

- Run Redis with a replica in another zone and automatic failover
- Keep the limiter's Redis separate from the cache's, so a cache incident does not remove your protection
- Add a circuit breaker: after repeated timeouts, stop trying for a few seconds and go straight to the fallback
- **Test it.** Block Redis in staging and watch what the gateway does

### This is a general question

It is worth noticing that "fail open or fail closed?" applies to far more than rate limiting: a fraud check that times out, a feature flag service that is down, a permissions service that is unreachable. For an authorisation check, the answer is almost always closed. For a recommendations call, open. **Having the reflex to ask it about every dependency is a senior habit.**

### The whole design in thirty seconds

> "A token bucket per API key, enforced at the gateway, with state in Redis and the check done atomically in a Lua script. Over the limit we return 429 with Retry-After. If Redis doesn't answer within 20 ms we alert and fall back to a per-gateway local bucket, except on login and SMS endpoints, which fail closed because being unlimited there is worse than being unavailable."

### Reading the diagram

The finished system. Put a cross through the limiter store and narrate what happens to three requests: a product listing, a login and a request from a runaway script. You should get three different stories.

### What an interviewer will push on

*"You have gateways in three regions. Is the limit global?"* A truly global counter means a cross-region round trip on every request, which is usually unacceptable. The practical answers: give each region a share of the limit, or keep per-region buckets and reconcile asynchronously, accepting that a customer spread over regions can briefly exceed it. State the inaccuracy you are accepting.

> **New words**
> - **Fail open:** allow the operation when the check cannot be performed.
> - **Fail closed:** refuse the operation when the check cannot be performed.
> - **Backstop:** a cruder protection that takes over when the main one is unavailable.
> - **Circuit breaker:** a guard that stops calling a failing dependency for a while.

### Check yourself

**1. The limiter store is down. Should the password reset endpoint fail open?**
No. Unlimited resets allow abuse of accounts and of the email or SMS channel. Fail closed or apply a strict local limit.

**2. Why is a 20 ms timeout on the limiter call as important as the fallback itself?**
Without it, a slow store makes every request slow while waiting, and the fallback is never reached.

**3. What should happen, besides serving traffic, the moment a limiter starts failing open?**
An alert. Otherwise the protection can be absent for a long time without anyone knowing.
