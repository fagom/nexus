## 1
### Why an API needs a bouncer

You run a public API for currency exchange rates. A customer on the ₹2,000-a-month plan is allowed **100 requests a second.** At 2:13 am, a developer at that customer deploys a loop with a missing `sleep`, and their server begins sending you **40,000 requests a second.**

With nothing in the way, those requests take your workers, your database connections and your CPU. **Every other customer's requests slow down and then fail**, because of one customer's typo.

A **rate limiter** sits in front of the API and enforces the rule: this caller, at most this many requests in this period. Over the limit, it refuses quickly and cheaply.

### What it is for

It is worth naming the different jobs, because later they will want different answers:

| Job | Example | If the limiter is slightly wrong |
|---|---|---|
| **Protect the system** | No client may take more than its share | Fine. 110 or 90 instead of 100 |
| **Stop abuse** | 5 password attempts a minute per account | Should be fairly strict |
| **Enforce a plan** | Free tier gets 10,000 calls a month | **It is about money.** Needs to be accurate |

### The interview version

The question is usually posed at scale, and that is what makes it interesting. Pin the requirements:

- **1 million requests a second** pass through
- They arrive at **200 gateway servers** behind a load balancer
- Limits are **per user and per API endpoint**
- The check may add **at most a millisecond or two**
- If the limiter breaks, **the API should not go down with it**

Read those last two together. The limiter is on the path of **every single request.** Anything slow about it makes the whole product slow, and anything fragile about it makes the whole product fragile. That tension runs through the lesson.

### First, the algorithm, on one machine

Forget the 200 servers for a moment. How does one program decide "at most 100 a second"?

**The naive idea: a counter that resets each second.** It has a famous hole. A client sends 100 requests at 12:00:00.99 and another 100 at 12:00:01.01. **Both windows are within their limit, and the client has sent 200 requests in 20 milliseconds.** This is the boundary problem with fixed windows.

**The good default: a token bucket.** Picture a bucket that holds tokens.

- It holds at most **100** tokens
- Tokens drip in at **100 per second**
- **Each request takes one token**
- Empty bucket: the request is refused

```python
class TokenBucket:
    def __init__(self, rate, capacity):
        self.rate, self.capacity = rate, capacity
        self.tokens = capacity
        self.updated = time.monotonic()

    def allow(self) -> bool:
        now = time.monotonic()
        earned = (now - self.updated) * self.rate
        self.tokens = min(self.capacity,
                          self.tokens + earned)
        self.updated = now
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True
```

Notice that **no timer drips anything.** When a request arrives, we calculate how many tokens would have accumulated since we last looked. The whole state is two numbers per caller.

It has exactly the behaviour people want from a limit:

- A client that has been quiet can **burst** up to 100 at once
- A client sending steadily gets **100 a second** for ever
- A client sending 40,000 a second **gets 100 a second and 39,900 refusals**

### Know the alternatives by one line each

| Algorithm | Idea | Note |
|---|---|---|
| Fixed window | Count per calendar second or minute | Simple. Allows double at boundaries |
| Sliding window log | Keep a timestamp per request | Exact. **Memory grows with traffic** |
| Sliding window counter | Blend this window and the previous one | Good approximation, two numbers |
| **Token bucket** | Refill at a rate, spend per request | **Allows controlled bursts. The usual choice** |
| Leaky bucket | Queue and release at a fixed rate | Smooths output, adds delay |

In an interview: name token bucket, explain it in thirty seconds and mention the boundary problem as the reason you did not use a fixed window.

### Reading the diagram

A million requests a second, a load balancer, 200 gateways marked **local token buckets** and the API services behind them. The algorithm is solved. What is not solved is visible in the number on the gateways: **×200.** That is the next step.

### What an interviewer will push on

*"Which algorithm would you use and why?"* Token bucket: constant memory per key, allows short bursts up to the capacity and enforces the average rate. Contrast with a fixed window, which admits twice the limit around a boundary, and a sliding log, which is exact and expensive.

> **New words**
> - **Rate limiter:** a component that restricts how many requests a caller may make in a period.
> - **Token bucket:** an algorithm in which requests spend tokens that refill at a fixed rate up to a maximum.
> - **Burst:** a short period of traffic above the average rate.

### Check yourself

**1. A token bucket has capacity 50 and refills at 10 a second. A client that has been idle for a minute sends 200 requests at once. How many are allowed immediately?**
50. The bucket cannot hold more than its capacity, however long the client was idle.

**2. Why can a "100 per minute" fixed window admit 200 requests in two seconds?**
100 can arrive at the end of one minute and 100 at the start of the next, and each window sees only its own.

## 2
### The algorithm is right and the system is wrong

We wrote a correct token bucket, put it in the gateway and deployed it to all 200 gateways. A customer's limit is **100 a second.** We test it by sending 5,000 a second with their key.

**All 5,000 get through.**

### Work out why

The load balancer's job is to spread requests evenly across gateways. So our test's 5,000 requests arrived as:

```
gateway 1     25 requests     bucket: 75 tokens left. allow
gateway 2     25 requests     bucket: 75 tokens left. allow
gateway 3     25 requests     bucket: 75 tokens left. allow
   ...
gateway 200   25 requests     bucket: 75 tokens left. allow
```

**Every gateway has its own bucket for this customer, in its own memory.** Each one looked, saw 25 requests in a second against a limit of 100 and correctly allowed all of them.

Every component behaved perfectly, and the customer got 50 times their limit. They could have had **200 × 100 = 20,000 a second** before anyone refused anything.

It is a restaurant with a rule of "two drinks per customer", enforced independently by twelve bartenders who do not talk to each other.

### "Divide the limit by 200"

The first fix everyone thinks of: give each gateway a bucket of 100 ÷ 200 = **0.5 a second.** Walk through why it fails:

- **Traffic is not perfectly even.** With HTTP keep-alive, a customer's server may hold one connection to one gateway and send everything through it. **They get 0.5 a second and are refused while well within their plan**
- **The number of gateways changes.** Autoscaling adds 100 at noon and every customer's effective limit changes
- **Small limits become nonsense.** "5 password attempts a minute" divided by 200

So it is wrong in both directions at once: too loose for some traffic, far too strict for other traffic.

### "Route each customer to one gateway"

Second idea: hash the API key, so that all of a customer's requests go to the same gateway. Now one bucket sees everything and the count is right. But:

- **A big customer's entire traffic lands on one machine.** The customer doing 80,000 a second legitimately will flatten it
- **Losing or adding a gateway** reshuffles customers and resets their buckets
- The load balancer now needs to understand API keys

It is a real technique, sometimes used. For a general API gateway, it gives up too much.

### State what we actually need

The failures point at the requirement:

> **The count for a customer is shared state.** All gateways must, in some way, be spending from the same bucket.

And immediately there is a tension with the other requirement. Sharing state means **communicating**, and we have a budget of about a millisecond per request at a million requests a second.

So the design space is a line between two ends:

```
  fully local                          fully shared
  ◀────────────────────────────────────────────▶
  0 network calls                 1 network call
  per request                     per request

  fast, but wildly                accurate, but slower
  inaccurate                      and a dependency
```

Step 3 goes to the right-hand end and makes it work. Steps 6 and 8 come back towards the middle, which is where the best answer is.

### Local limits are not useless

Before leaving this end entirely, keep one thing. A per-gateway limit that is deliberately generous is a good **safety net**: "no single API key may send more than 5,000 a second *to this gateway*". It needs no coordination, it stops the 40,000-a-second typo at once and **it keeps working when everything else is broken.** It will reappear as the fallback in step 6.

### Reading the diagram

The same picture, and read it with a finger: a customer's requests arrive at the load balancer and leave it in 200 directions. **There is no arrow between the gateways.** That missing arrow is the bug. What should they all be connected to?

### What an interviewer will push on

*"You have 50 servers, each with an in-memory limiter of 100 requests a second. What limit does a user actually have?"* Up to 5,000 a second, if their traffic spreads evenly, and 100 if it all lands on one server. The effective limit depends on routing, which is why the counter has to be shared or coordinated.

> **New words**
> - **Shared state:** data that several servers must read and update consistently.
> - **Keep-alive:** reusing one network connection for many HTTP requests.

### Check yourself

**1. A limit of 1,000 a minute is divided equally among 10 gateways. A client uses a single keep-alive connection. What limit do they experience?**
100 a minute, since all their requests reach one gateway.

**2. Is a per-gateway limiter worthless in a distributed system?**
No. It cannot enforce an accurate global limit, and it is a useful safety net against extreme traffic and a fallback when the shared store is unavailable.

## 3
### One place to count

If all gateways must spend from the same bucket, put the bucket somewhere all of them can reach. The standard choice is **Redis**: in memory, sub-millisecond and it has the atomic operations we are about to need.

For each request, a gateway asks Redis: *may key `acme` have a token?*

### The race that catches everyone

The bucket is two numbers, so the obvious code is: read them, do the arithmetic, write them back.

```python
tokens = redis.get(key)        # 1. read
if tokens >= 1:
    redis.set(key, tokens - 1) # 2. write
    allow()
```

Run it with two gateways and **one token left**, at the same instant:

| Time | Gateway A | Gateway B | Redis |
|---|---|---|---|
| 1 | reads **1** | | 1 |
| 2 | | reads **1** | 1 |
| 3 | writes 0, **allows** | | 0 |
| 4 | | writes 0, **allows** | 0 |

**One token, two requests allowed.** With 200 gateways and a client firing hard, dozens can read the same value before any of them writes. The limiter leaks most when it is needed most.

This is a check-then-act race, and recognising it on sight is valuable far beyond rate limiters.

### Do it in one step

The read, the calculation and the write must happen as **one indivisible operation.** Redis can run a small Lua script atomically: while it runs, no other command touches the data.

```lua
-- KEYS[1] bucket   ARGV: rate, capacity, now
local b = redis.call('HMGET', KEYS[1], 'tokens', 'ts')
local rate     = tonumber(ARGV[1])
local capacity = tonumber(ARGV[2])
local now      = tonumber(ARGV[3])

local tokens = tonumber(b[1]) or capacity
local ts     = tonumber(b[2]) or now

tokens = math.min(capacity, tokens + (now - ts) * rate)

local allowed = 0
if tokens >= 1 then
  tokens = tokens - 1
  allowed = 1
end

redis.call('HSET', KEYS[1], 'tokens', tokens, 'ts', now)
redis.call('EXPIRE', KEYS[1], 120)
return {allowed, math.floor(tokens)}
```

It is the token bucket from step 1, line for line, moved to where the data is. Replay the table: A's script runs completely, leaving 0, **and then** B's runs, sees 0 and refuses.

Two lines worth pointing at:

- **`EXPIRE`**: a key that has been idle for two minutes is deleted. Otherwise we keep a bucket for ever for every IP address that ever called us
- **`now`**: with 200 gateways, their clocks differ. In practice, take the time from Redis itself, with the `TIME` command, so that there is one clock

### Now, a million a second

A single Redis node handles on the order of **100,000 simple operations a second.** We need ten times that. So shard: **ten Redis nodes, with keys distributed by hash.**

```
hash("acme:/rates")    → shard 3
hash("globex:/rates")  → shard 7
```

This shards beautifully, because **no operation ever touches two keys.** Acme's bucket has no relationship with Globex's.

### What does the key contain?

The key is the policy. It is worth being explicit:

| Rule | Key |
|---|---|
| 100/s per customer | `rl:cust:acme` |
| 10/s per customer on the expensive endpoint | `rl:cust:acme:/convert/bulk` |
| 5/min login attempts | `rl:login:priya@example.com` |
| Anonymous traffic | `rl:ip:203.0.113.9` |

One request may have to pass **several** buckets, for example per user and per endpoint. They can be checked in one round trip if they are pipelined or, when they live on the same shard, in one script.

### The bill

We now have a correct distributed limiter, and it costs:

- **One network round trip on every request**, around 0.5 to 1 ms inside a data centre. That is most of our latency budget
- **A million Redis operations a second**, and the machines for them
- **A new dependency on the path of every request.** If Redis is slow, we are slow

For many companies, at 5,000 requests a second, **this design is the final answer and it is a good one.** At a million, the last two hurt, and steps 6 and 8 reduce them. The diagram's arrow already hints at how: **sync every 100 ms**, and not on every request.

### Reading the diagram

A new box: **Redis × 10 shards, global budgets**, with an arrow from the gateways. The arrow's label is the destination of the lesson. For now, imagine it as one call per request, and keep the label in mind for step 8.

### What an interviewer will push on

*"You read the counter from Redis, check it and increment it. Any problem?"* Yes, a race between the read and the write, so concurrent requests can all pass. Do the check and update atomically, with a Lua script or a single atomic command, and shard keys across nodes for throughput.

> **New words**
> - **Check-then-act race:** a bug in which the state checked changes before the action based on it is performed.
> - **Atomic operation:** an operation that completes entirely without other operations interleaving.
> - **Lua script (Redis):** a small program that Redis executes atomically on the server.

### Check yourself

**1. Why does sharding work so easily for rate limit counters?**
Each decision touches a single key, so keys can live on different nodes with no coordination between them.

**2. Why set an expiry on bucket keys?**
Otherwise memory grows for ever with every caller ever seen. An idle bucket would be full again anyway, so deleting it loses nothing.

## 4
### It is 2:13 am again

The limiter is live. At 2:13, a scraper discovers that your `/historical` endpoint runs a very expensive query, and starts calling it 90 times a second, politely under the 100 a second limit. **The database is melting.**

The on-call engineer knows the fix in ten seconds: limit `/historical` to 5 a second. **How long does it take them to apply it?**

If the limits are constants in the gateway's code, the answer is: edit, open a pull request, find a reviewer at 2 am, wait for CI, deploy to 200 gateways. **Forty minutes.** The database will not last forty minutes.

### Limits are data

So the rules must live outside the code, where they can be changed in seconds.

```yaml
rules:
  - match: { plan: free }
    rate: 10/s
    burst: 20

  - match: { plan: pro }
    rate: 100/s
    burst: 200

  - match: { endpoint: /historical }
    rate: 5/s
    per: api_key
    burst: 10
```

These are held in a small **config service**, and gateways load them.

### How they reach 200 gateways

**Not by looking them up per request.** That would be another network call a million times a second. Each gateway keeps the full rule set **in memory**, and updates it in the background:

- **Poll**: every 10 seconds, ask "has anything changed since version 41?"
- **Or push**: keep a watch open, and receive changes within a second

The request path reads a local variable:

```python
rules = RuleSet.load_initial()        # at startup

def on_update(new):
    global rules
    validate(new)
    rules = new                       # atomic swap

def limit_for(request):
    return rules.match(request)       # memory only
```

Now the 2:13 incident: the engineer changes one value at 2:14 and **every gateway is enforcing it by 2:14:05.**

### What if the config service is down?

The pattern from the cells and service discovery lessons: **gateways keep using the last rules they received.** The config service is a control plane, and the request path must not depend on it being up.

One more case hides here: **a gateway that restarts while the config service is down** has no last rules. So each gateway also keeps a copy on local disk, or ships with safe defaults.

### The other 2 am incident

Making something changeable in seconds by one person cuts both ways. A tired engineer types:

```yaml
  - match: { plan: pro }
    rate: 1/s           # meant 100
```

and within five seconds, **every paying customer is being refused.** A config change has become the fastest way to take down the product. So the config service needs some manners:

| Safeguard | Catches |
|---|---|
| **Schema validation** | `rate: banana` |
| **Sanity bounds**, warn on a change of more than 5× | `1/s` for `100/s` |
| **Show the impact before applying**: "this would have refused 71% of pro traffic in the last hour" | Almost everything |
| **Dry-run mode**: evaluate and count, do not enforce | New rules of uncertain effect |
| **Roll out to 5% of gateways first** | The rest |
| **One-click revert, and an audit log** | Recovery, and "who changed this?" |

The third is especially good. **Replaying a proposed rule against recent traffic** turns a guess into a fact.

### Introduce new limits in shadow

That dry-run row is worth a paragraph, because it is how a limit should be introduced for the first time. You believe no legitimate customer sends more than 50 a second to `/convert`. **Deploy the rule in shadow for a week**: it counts who *would* have been refused. You discover that your largest customer does 300 a second every morning at 9, legitimately. You have just avoided an incident and an awkward phone call.

### Overrides for specific customers

It will be needed in the first month: *"Globex is running their year-end report tonight, give them 1,000 a second until Friday."* So rules support an override for a key, **with an expiry date**, because temporary exceptions without one are permanent.

### Reading the diagram

A new box: **rule config, pushed**, with an arrow into the gateways. Compare it with the Redis arrow. **One carries the rules and changes a few times a day. The other carries the counts and changes a million times a second.** They have completely different requirements, which is why they are different systems.

### What an interviewer will push on

*"How do you change a rate limit in production?"* Rules live in a config service and are pushed to gateways, which match them from memory, so changes apply in seconds and survive the service being down. Then add the safety: validation, staged rollout and shadow mode, since a bad limit is itself an outage.

> **New words**
> - **Control plane:** the part of a system that manages configuration, as opposed to serving requests.
> - **Shadow (dry-run) mode:** evaluating a rule on live traffic and recording the result without enforcing it.

### Check yourself

**1. Why keep the rules in each gateway's memory and not query the config service per request?**
It would add a network call and a critical dependency to every request. Rules change rarely, so a local copy refreshed in the background is correct.

**2. How can you learn whether a new limit would hurt legitimate customers before enforcing it?**
Run it in shadow mode on real traffic, or replay it against recent traffic, and look at who would have been refused.

## 5
### How to say no

A request is over the limit. We could close the connection, or return a 500. **What we return decides how the client behaves next**, and a badly designed refusal can create more load than the request would have.

### Imagine being the developer on the other end

Your integration suddenly receives this:

```http
HTTP/1.1 500 Internal Server Error
```

You conclude their API is broken. Your HTTP library **retries automatically**, immediately, three times. You open a support ticket.

Now imagine receiving this:

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 12
RateLimit-Limit: 100
RateLimit-Remaining: 0
RateLimit-Reset: 12
Content-Type: application/json

{
  "error": "rate_limit_exceeded",
  "message": "Limit of 100 requests/second on plan 'pro' exceeded. Retry in 12s.",
  "docs": "https://docs.example/rate-limits",
  "request_id": "req_8fk2"
}
```

You know **what happened, that it is on your side, what the limit is, when to try again and where to read more.** There is no ticket, and your code can handle it without you.

### Line by line

- **`429`** is the status code that means exactly this. Clients and libraries treat it differently from a 5xx
- **`Retry-After: 12`** is the important header. **It tells a well-behaved client to stop for 12 seconds**, which is load we do not receive
- **The `RateLimit-*` headers** state the budget. Send them **on successful responses too**, so a client can see `Remaining: 7` and slow down before hitting the wall
- **A machine-readable `error` code**, so code can branch on it
- **A `request_id`**, so that if they do write to support, the conversation is short

### Computing Retry-After

With a token bucket it falls out of the state. If the bucket has 0.2 tokens and refills at 5 a second, a full token exists in:

```python
retry_after = math.ceil((1 - tokens) / rate)
```

One refinement: if ten thousand clients are all told "retry in 12", **ten thousand clients return in the same second.** A little randomness in the value spreads them out.

### 429 or 503?

A distinction that interviewers sometimes probe:

| | Meaning | Whose situation |
|---|---|---|
| **429** | **You** have sent too many requests | The caller's. Slowing down fixes it |
| **503** | **We** are overloaded or unavailable | Ours. They did nothing wrong |

If we are shedding load during an incident, a customer who is well within their plan should get a 503 and not be told that they exceeded a limit.

### Refusing must be cheap

During an attack, the refusal path is **the hot path**: it may be 95% of all responses. So it must cost almost nothing.

- **Check the limit early**, before parsing a large body, before loading the user's profile and before any database work
- **Do not log every refusal in full.** A million log lines a second is its own outage. Count them, and sample
- **Cache the decision locally for a moment.** If `acme` was just told to wait 12 seconds, the gateway does not need to ask Redis about `acme` again for the next second. **The worst clients become the cheapest**

### Order of checks

Some limits have to come before we know who is calling, since verifying identity costs something:

1. **A coarse per-IP limit**, before authentication. Stops floods, including of bad API keys
2. Authenticate
3. **The per-customer and per-endpoint limits**
4. Then, and only then, the work

And be careful with per-IP limits on their own: an office or a mobile network can put thousands of real people behind one address. Keep them generous.

### A special case: login

For password attempts, friendliness changes. **Do not tell an attacker exactly how many guesses remain or confirm that the account exists.** The same 429 for existing and non-existing accounts, and limits keyed both by account and by IP, since attackers vary one or the other.

### Reading the diagram

A new exit from the gateways: **429 + Retry-After.** Look at where it leaves the diagram: at the gateway, **without touching the API services.** That is the purpose of the whole system in one arrow.

### What an interviewer will push on

*"A client is over its limit. What does your API return?"* 429 with `Retry-After` and rate limit headers, produced at the gateway before any expensive work. Mention the difference from 503, and that clients should back off with jitter.

> **New words**
> - **429 Too Many Requests:** the HTTP status indicating the client has exceeded a rate limit.
> - **Retry-After:** a header telling the client how long to wait before retrying.

### Check yourself

**1. During a database incident the API refuses 30% of all requests to protect itself. Should those responses be 429 or 503?**
503. The service is overloaded. The callers have not exceeded their own limits.

**2. Why send `RateLimit-Remaining` on successful responses?**
It lets clients slow down before they are refused, which avoids both the errors and the retries.

## 6
### Look at what we are spending

The design from step 3 is correct. At a million requests a second, look at its costs:

- **1 million Redis calls a second**
- **About 1 ms added to every request**
- **If Redis has a bad minute, so does every request in the company**

This step is about buying those back, and the currency is **accuracy.**

### First ask how accurate it needs to be

That is the callout, and it is the question to raise before optimising anything. Go back to the three jobs from step 1.

- **Protecting the servers**, "about 100 a second per customer". If a customer briefly gets 112, **absolutely nothing bad happens**
- **A billing quota**, "10,000 calls a month on the free plan". Giving 12,000 is **giving away revenue**, and it matters
- **Password attempts**, "5 a minute". Allowing 40 is **a security problem**

So there is no single right accuracy. **The first is most of the traffic and can tolerate a lot of error**, and that is where the savings are.

### The trick: take tokens in handfuls

Instead of asking Redis for one token per request, a gateway asks for **a batch**, and then serves requests from it locally.

It is like change in a shop. A cashier does not walk to the safe for every coin. **They take a float in the morning, spend from the drawer and go back when it runs low.**

```python
def allow(key):
    lease = leases.get(key)
    if lease and lease.tokens > 0:
        lease.tokens -= 1           # memory. No network
        return True

    granted = redis_take(key, want=20)   # one call
    if granted == 0:
        return False
    leases[key] = Lease(tokens=granted - 1,
                        expires=now() + 1.0)
    return True
```

With batches of 20, **19 out of every 20 requests never touch Redis.** A million calls a second become 50,000, and the typical request pays nothing in latency. The diagram's "sync every 100 ms" is the same idea expressed in time and not in count.

### What it costs

Be precise about the error, because you will be asked. A customer's limit is 100 a second. Each of 200 gateways might, at some moment, **be holding up to 19 unspent tokens for that customer.**

So in the worst case, tokens already handed out can let a burst exceed the limit by up to **200 × 20 = 4,000 requests.** That is very loose for a 100 a second limit, and it tells you something useful: **batch size must scale with the limit.**

| Customer's limit | Sensible batch | Behaviour |
|---:|---:|---|
| 5 a minute, login | **1. No batching** | Exact |
| 100 a second | 1 to 5 | Tight |
| 50,000 a second | **200** | A rounding error, and a huge saving |

Which is very convenient: **the customers who generate most of the calls to Redis are exactly the ones for whom large batches are harmless.**

### The second question: Redis is down

Now the failure case. At 4:40 pm the Redis cluster is unreachable. Every gateway must do *something* with every request, and there are only three choices:

| Policy | What happens | Verdict |
|---|---|---|
| **Fail closed**: refuse everything | The limiter has taken down the API it exists to protect | **No**, for general traffic |
| **Fail open**: allow everything | The API works, with no protection at all, until someone notices | Risky |
| **Fall back to local limits** | Each gateway enforces an approximate limit from memory | **Yes** |

The third is the answer. Each gateway reverts to the local token bucket from step 1, with a limit set to something sensible for one gateway. It is inaccurate, as step 2 showed, **and it is far better than either extreme.**

```python
def allow(key):
    try:
        return distributed_allow(key, timeout=0.005)
    except (RedisError, TimeoutError):
        metrics.incr("ratelimit.fallback")
        return local_allow(key)
```

Note the **5 ms timeout.** A Redis that is slow is more dangerous than one that is down, because without a timeout every request waits for it.

And the choice can differ by rule. **For login attempts, failing closed may well be right**: better that nobody can log in for five minutes than that anyone can guess passwords without limit.

### Billing is a different system

For the monthly quota, do not stretch this design to be exact. **Count usage from the request logs or events**, asynchronously and durably, aggregate it and flip a flag on the account when the quota is reached. Enforcement can lag by a minute, and the invoice is computed from the accurate numbers. Separating "protect the servers, fast and approximate" from "bill the customer, slow and exact" is a strong thing to say.

### Reading the diagram

The arrow to Redis, **sync every 100 ms**, is now explained. Gateways decide locally and settle with Redis in the background. Cross out Redis and narrate the next request: which box decides, and what is lost?

### What an interviewer will push on

*"Do you really make a Redis call per request?"* Not at this scale. Gateways lease tokens in batches sized to the limit and spend them locally, trading a bounded overshoot for far fewer calls. If Redis fails, they fall back to local limits, except for security-sensitive rules that fail closed.

> **New words**
> - **Token lease:** a batch of tokens taken from a shared bucket to be spent locally.
> - **Fail open / fail closed:** allowing requests / refusing requests when a check cannot be performed.

### Check yourself

**1. A limiter leases 100 tokens at a time and serves 800,000 requests a second. Roughly how many calls does it make to Redis?**
About 8,000 a second.

**2. The shared store is down. What would you do for a "5 password attempts per minute" rule?**
Fail closed or apply a strict local limit. Allowing unlimited guesses is worse than temporarily blocking logins.

## 7
### A limit that is respected, and a system that still falls over

The rate limiter is finished, and then there is this incident.

A customer with a limit of **100 requests a second** calls `/reports` **20 times a second.** Comfortably inside the limit. Each `/reports` call normally takes 200 ms.

Today the reporting database is slow, and each call takes **30 seconds.**

### Do the multiplication

How many of this customer's requests are **running at the same time**?

> 20 per second × 0.2 seconds = **4 in flight**, normally
>
> 20 per second × 30 seconds = **600 in flight**, today

Each in-flight request holds a worker, memory and probably a database connection. We have 500 workers. **One customer, well inside their rate limit, is now occupying every worker we own**, and all other customers are getting timeouts.

The rate limiter is working perfectly. **It was measuring the wrong thing.**

(That multiplication has a name, Little's Law: work in progress = arrival rate × time each takes. It is worth knowing by name.)

### Three different questions

The incident shows that "is this too much?" is really three questions, and each needs its own mechanism.

### 1. How often? A rate limit

*How many requests may start per second?*

This is what we have built. It stops the loop with the missing `sleep` and the scraper. **It knows nothing about how long requests take.**

### 2. How many at once? A concurrency limit

*How many of this caller's requests may be running right now?*

```python
async def handle(req):
    slot = slots_for(req.customer)        # e.g. 25 slots
    if not slot.try_acquire():
        return too_many_concurrent()      # 429
    try:
        return await process(req)
    finally:
        slot.release()
```

*Take a slot to start, give it back when done.* Replay the incident: after 25 slow `/reports` calls are running, the 26th is refused at once. **The customer is contained to 25 workers out of 500.** Nobody else notices.

It is self-adjusting in a pleasing way. When the backend is fast, 25 slots allow plenty of throughput. **When it is slow, the same 25 slots automatically admit fewer requests.** It is especially valuable for expensive, variable calls: reports, exports, search, anything that calls a language model.

### 3. How full are we? A load shedder

*Is the whole system near its capacity, whoever is asking?*

A third incident: nobody is misbehaving at all. It is a big sale day, and **10,000 customers are each sending a perfectly reasonable 30 a second**, all at once. No per-customer limit of any kind will fire. The sum is still more than we can serve.

This needs a decision based on **the state of the system** and **the importance of the request**:

```python
def admit(req):
    load = system_load()
    if load > 0.95:
        return req.priority == "critical"
    if load > 0.80:
        return req.priority != "low"
    return True
```

*As we fill up, refuse background work first and keep payments flowing.* This is the load shedding from the backpressure lesson, and its refusals are **503s**, since the callers did nothing wrong.

### Side by side

| | Rate limit | Concurrency limit | Load shedder |
|---|---|---|---|
| Question | How many per second? | How many at once? | How full are we? |
| Counts | Request starts | Requests in flight | System load |
| Scope | Per caller | Per caller or endpoint | **Everyone** |
| Stops | Bursts, loops, scrapers | **Slow calls piling up** | Aggregate overload |
| Misses | Slow requests | Many fast, cheap requests | One bad caller, until late |
| Refusal | 429 | 429 | **503** |

Read the "misses" row. **Each one's blind spot is covered by another**, which is why a serious API gateway has all three. Stripe has written publicly about running a similar combination.

### Not all requests cost the same

A refinement to the first mechanism that is worth a sentence. If `/ping` costs 1 ms and `/convert/bulk` costs 2 seconds, then "100 requests" is not a meaningful unit. So **charge different numbers of tokens**: `/ping` takes 1 and `/convert/bulk` takes 50. APIs for language models do exactly this, limiting tokens per minute as well as requests.

### Reading the diagram

No new boxes. Take the three incidents, the missing sleep, the slow reports and the sale day, and for each say what the gateway checks and what it returns. If one mechanism seems to handle all three, look again.

### What an interviewer will push on

*"A client is under its rate limit but has taken down your service. How?"* Their requests became slow, so requests in flight grew, by Little's Law, until they held all the workers. Add a per-client concurrency limit, and for aggregate overload a priority-based load shedder.

> **New words**
> - **Concurrency limit:** a cap on the number of requests being processed at the same time.
> - **Little's Law:** the average number of items in a system equals the arrival rate multiplied by the average time each spends in it.
> - **Load shedder:** a mechanism that refuses lower-priority work when the system as a whole is near capacity.

### Check yourself

**1. A client sends 50 requests a second and each takes 4 seconds. How many are in flight?**
200.

**2. Every client is within its rate and concurrency limits and the service is still overloaded. Which mechanism is needed?**
A load shedder, which decides based on total load and request priority.

## 8
### One key, one shard, one very big customer

The last problem comes from success. Your largest customer is a travel site. They pay for a limit of **200,000 requests a second.**

Look at where their bucket lives. Keys are sharded across ten Redis nodes by hash, so **`rl:cust:travelco` lives on exactly one of them.** Every check for that customer goes there.

One Redis node does about 100,000 operations a second. **This one customer needs twice that.** Shard 3 is at 100% CPU, the other nine are idle and every other customer whose key happens to live on shard 3 is seeing slow checks.

Adding more shards does nothing: **a single key cannot be split by hashing.** This is a hot key, and it appears in caches, counters and databases too.

### Lease the quota out

We have already met the tool in step 6. Here it becomes essential.

Give each gateway **a slice of the customer's budget, to spend on its own for a short time.**

```
every 100 ms, for travelco:

  gateway 1  ──▶ redis: "I'll take 500"   ◀── granted 500
  gateway 2  ──▶ redis: "I'll take 500"   ◀── granted 500
  ...
  each gateway serves travelco from its 500, in memory,
  and comes back when they are used up or expire
```

Count the load on shard 3 now. It is no longer proportional to the customer's traffic:

| | Calls to shard 3 for this customer |
|---|---:|
| One call per request | **200,000 a second** |
| Leases of 500 | **about 400 a second** |

A five-hundred-fold reduction, and the hot key has cooled completely.

### The central script barely changes

It grants up to what is asked for and never more than the bucket holds:

```lua
-- ARGV[4] = how many the gateway wants
tokens = math.min(capacity, tokens + (now - ts) * rate)
local granted = math.min(math.floor(tokens),
                         tonumber(ARGV[4]))
tokens = tokens - granted
redis.call('HSET', KEYS[1], 'tokens', tokens, 'ts', now)
return granted
```

That "never more than the bucket holds" matters. **The sum of all leases granted cannot exceed the tokens that exist.** The error comes only from *when* leased tokens are spent.

### Quantify the overshoot

That is the callout, and being able to do this on a whiteboard is the point of the step. The worst case is that every gateway is sitting on a full lease and all spend them in the same instant:

> **maximum overshoot ≈ number of gateways × lease size**
>
> 200 gateways × 500 tokens = **100,000 requests**

For a customer limited to 200,000 a second, that is **half a second's worth of traffic, as a one-off burst.** Probably acceptable. Averaged over a minute, it is under 1%.

Now you can reason about it as an engineer and not hope:

| Want less overshoot? | Then |
|---|---|
| Smaller leases, 100 | Overshoot 20,000. Calls to Redis rise 5× |
| Leases that **expire after 1 second** | Unspent tokens cannot be saved up for a later burst |
| **Fewer gateways serve this customer** | 20 gateways × 500 = 10,000 |
| Size the lease to each gateway's **recent usage** | A gateway that sees 10 a second asks for 10 and not 500 |

The last is what a good implementation does.

### The opposite failure: stranded tokens

There is a mirror-image problem to mention. A gateway takes 500 tokens and then the load balancer stops sending it this customer's traffic. **The 500 sit unused**, and the customer can be refused elsewhere while part of their budget is stranded. Short expiry and usage-based sizing address this too.

### Another option: split the key

For completeness, the other standard answer to a hot key is to **split it into several**: `travelco#0` to `travelco#9`, each with a tenth of the rate, on different shards, with gateways picking one at random. It spreads load well and reintroduces unevenness between the sub-buckets. Leasing is usually the better fit here, and knowing both is good.

### The whole answer, in one minute

> "Token buckets, one per customer and endpoint, with rules pushed from a config service and matched in memory at the gateways. The shared state is in sharded Redis, updated atomically with a script. At a million requests a second I wouldn't call Redis per request: gateways lease tokens in batches sized to the limit, so hot customers cost a few hundred calls a second, and overshoot is bounded by gateways times lease size. If Redis is unavailable we fall back to local limits, failing closed only for things like login. Refusals are 429 with Retry-After, and I'd pair the rate limit with a concurrency cap for slow endpoints."

### Reading the diagram

The finished system. Trace one request from the travel site and notice that **it touches no shared component at all**: balancer, gateway, a number in that gateway's memory, API. Then trace what happens once every few hundred requests. That difference is how a million requests a second get a global limit.

### What an interviewer will push on

*"Your biggest customer's counter is saturating one Redis shard. What do you do?"* It is a hot key, so more shards won't help. Lease blocks of tokens to gateways so they spend locally, size the lease to their usage and give leases a short expiry. State the cost: overshoot up to gateways times lease size.

> **New words**
> - **Hot key:** a single key receiving so much traffic that the node holding it becomes a bottleneck.
> - **Overshoot:** the amount by which actual admitted traffic can exceed the configured limit.

### Check yourself

**1. 50 gateways lease 200 tokens each for one customer. What is the worst-case burst above the limit?**
About 10,000 requests.

**2. Why doesn't adding more Redis shards fix a hot key?**
Sharding spreads different keys over nodes. One key still lives on one node, so all its traffic still goes there.

**3. A gateway leased 1,000 tokens and then received no traffic for that customer. What is the problem, and one mitigation?**
The tokens are stranded while other gateways may refuse the customer. Expire leases quickly or size them to recent usage.
