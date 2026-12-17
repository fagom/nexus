## 1
### What the product actually does

You have used one. Someone wants to put this on a poster:

```
https://conference.example/2027/bengaluru/register?utm_source=poster
```

and prints this:

```
https://sho.rt/x7Kp2Qa
```

When a person types the short one, your server looks up `x7Kp2Qa`, finds the long one and answers with an HTTP **redirect**:

```http
GET /x7Kp2Qa HTTP/1.1
Host: sho.rt

HTTP/1.1 302 Found
Location: https://conference.example/2027/bengaluru/register?utm_source=poster
```

`302 Found` with a `Location` header means "what you want is over there", and the browser goes there by itself. **That response is the entire core product.**

### Do not start drawing yet

This question is popular because it looks trivial, and interviewers use the first five minutes to see whether you find out what is being asked. So ask:

- *Can users choose their own code, like `sho.rt/diwali`?* Say: later
- *Do links expire?* Optional expiry
- *Do we need click statistics?* **Yes. That changes the design, as we will see**
- *How big?* Say 100 million new links a month

Then write down the requirements, and split them into **what it does** and **how well.**

| Functional | Non-functional |
|---|---|
| Create a short link for a URL | **A redirect takes under 50 ms** on our side |
| Redirect from the code to the URL | **Redirects stay up** even if creating links is down |
| Count clicks per link | A link, once given out, **is never lost** |
| | Codes are unique |

The second non-functional line is worth saying aloud. If link creation is broken for ten minutes, some marketers are annoyed. **If redirects are broken for ten minutes, every poster, email and QR code ever printed is broken.** They deserve different amounts of protection, which will justify separating them.

### Estimate, in one minute

```
new links     100M / month  ≈  40 writes/s
reads         100 per write ≈  4,000 redirects/s
peak          × 5           ≈  20,000 redirects/s

storage       100M × 500 bytes      = 50 GB / month
five years    60 months × 50 GB     = 3 TB
```

Now say what the numbers **tell you**, which is the part that scores:

- **40 writes a second is nothing.** One modest database could take it. We will not shard for write throughput
- **It is read-heavy, 100 to 1.** Caching will do most of the work
- **3 TB over five years is manageable** but more than one cache's memory, so we cache the popular part
- **Every read is a lookup by one key.** No joins, no search, no ranges. That is the shape a key-value store is built for

### The simplest thing that works

```
browser ──▶ redirect service ──▶ key-value store
                                  x7Kp2Qa → https://conference...
```

The service takes the code from the path, does one `GET` and returns a 302. The store keeps three copies of the data so that losing a machine loses nothing.

```python
@app.get("/{code}")
def redirect(code: str):
    url = links.get(code)
    if url is None:
        raise NotFound()
    return RedirectResponse(url, status_code=302)
```

That is a complete, correct URL shortener for a few thousand users. **Every later step will be a response to a specific problem with it**, and narrating the design that way, problem then component, is much stronger than producing the final diagram at once.

### Why a key-value store, and would Postgres do?

Postgres would do, for a long time: a table with the code as primary key. A key-value store such as DynamoDB fits the access pattern exactly and scales out without thought. **Either is a defensible answer if you give the reason.** What is not defensible is Cassandra plus Kafka plus Elasticsearch in minute six.

### Reading the diagram

Three boxes: browser, redirect service marked 302 and links KV marked "code → url · ×3". The ×3 is replication. There is not yet any way to *create* a link, which is the next problem.

### What an interviewer will push on

*"Where would you start?"* Requirements, then numbers, then the simplest design that serves them. Saying "reads are 100 times writes, so this is a caching problem with a key-value store underneath" in the first five minutes frames everything that follows.

> **New words**
> - **Redirect:** an HTTP response that tells the client to fetch a different URL, given in the `Location` header.
> - **Functional / non-functional requirement:** what the system does / how well it must do it.
> - **Key-value store:** a database optimised for storing and fetching a value by its key.

### Check yourself

**1. A service creates 50 links a second and serves 10,000 redirects a second. Which path would you spend your design effort on?**
The redirect path. It carries nearly all the traffic and it is the one whose failure breaks links already in the world.

**2. Why separate the requirement "redirects stay up" from "link creation stays up"?**
Their failure costs are very different, and separating them lets the read path avoid depending on components that only writes need.

## 2
### Where does `x7Kp2Qa` come from?

Somebody posts a long URL to us. We must produce a short string that **no other link has ever been given**, including links being created at the same instant on other servers. That uniqueness is the only hard part of this step.

### How long must a code be?

Use letters and digits: `a-z`, `A-Z`, `0-9`. That is **62 characters.** Count the codes:

| Length | Possible codes |
|---:|---:|
| 5 | 62⁵ ≈ 916 million |
| 6 | 62⁶ ≈ 57 billion |
| **7** | **62⁷ ≈ 3.5 trillion** |

We create 100 million a month, so 6 billion in five years. **Seven characters give us about 500 times more than we need.** Question of length settled, with arithmetic.

### Idea 1: hash the URL

Take SHA-256 of the long URL and keep the first 7 characters. It is stateless, which is attractive. Two problems:

- **Collisions.** Truncated to 7 characters, two different URLs will eventually produce the same code, so you must check and have a plan for when they do
- **The same URL always gets the same code.** Two companies shortening the same page would share one link, **and therefore share click statistics, and one could delete the other's**

The second is a product bug, and a good thing to notice.

### Idea 2: count

Keep a counter. The first link is 1, the next is 2. **Numbers from a counter cannot collide.** Then write the number in base 62, which is the same idea as writing it in hexadecimal with more digits:

```python
CHARS = ("0123456789"
         "abcdefghijklmnopqrstuvwxyz"
         "ABCDEFGHIJKLMNOPQRSTUVWXYZ")

def base62(n: int) -> str:
    out = []
    while n:
        n, r = divmod(n, 62)
        out.append(CHARS[r])
    return "".join(reversed(out)) or "0"

base62(125)            # "21"
base62(6_000_000_000)  # "6y69Ui"
```

*Divide by 62, the remainder is the last character, repeat.*

### But one counter is a bottleneck

With ten create servers, all asking one counter for the next number, every link creation waits for that counter and **if it is down, nobody can create links.**

The fix is a small, very reusable trick: **hand out numbers in blocks.**

```
range service
  server A asks  →  here are 1,000,000 to 1,009,999
  server B asks  →  here are 1,010,000 to 1,019,999
```

Server A now creates its next 10,000 links **without speaking to anyone**, incrementing a variable in memory. It comes back for another block when it runs low.

- The range service is called once per 10,000 links, so **it is almost idle**
- If it is down for ten minutes, **nobody notices**, because every server still has numbers
- If server A crashes having used 300 of its block, **9,700 numbers are wasted.** With 3.5 trillion available, we do not care

That last trade, giving up gap-free numbering to remove coordination, is worth stating explicitly.

### The problem with counting: codes are guessable

If my link is `sho.rt/6y69Ui`, then **`sho.rt/6y69Uj` is very probably somebody else's link, created a moment later.** A script can walk through all of them, and people shorten things they believe are private: a shared document, an invoice.

Two ways out:

- **Scramble the number before encoding it**, with a reversible keyed permutation, so consecutive numbers give unrelated codes and uniqueness is preserved
- **Idea 3: just pick at random**, and let the database refuse duplicates

### Idea 3: random, with a conditional write

```python
def create(url: str) -> str:
    while True:
        code = random_code(7)          # secrets module
        if links.put_if_absent(code, url):
            return code
```

With 6 billion codes used out of 3.5 trillion, **a random pick collides about once in 600 tries**, and then the loop runs once more. It is simple, needs no range service and gives unguessable codes. The important detail is `put_if_absent`: **check-then-insert as two calls would be a race**, so it must be one atomic operation.

### Choosing

| | Hash of URL | Counter in blocks | Random |
|---|---|---|---|
| Unique without checking | No | **Yes** | No |
| Extra component | No | Range service | **No** |
| Guessable | If you know the URL | **Yes, unless scrambled** | **No** |
| Same URL, separate links | No | Yes | Yes |

The lesson's diagram uses blocks. **Random is an equally good answer**, as the callout says. What matters is that you can compare them.

### Reading the diagram

Two new boxes: a create API and ID ranges, marked "blocks of 10k". Notice that the create API has its own path to the store and the redirect service has no arrow to either new box. **If everything new in this step fell over, redirects would keep working.** That is the separation we asked for in step 1.

### What an interviewer will push on

*"How do you generate unique short codes across many servers?"* Give two options with their trade-off: ranges of a counter, which never collide and are guessable unless scrambled, or random codes with an atomic insert-if-absent, which are unguessable and occasionally retry. Then pick one for a stated reason.

> **New words**
> - **Base62:** a way of writing numbers using the 62 characters 0-9, a-z and A-Z.
> - **Collision:** two different inputs being assigned the same code.
> - **Conditional write:** a write that succeeds only if a condition holds, such as the key not existing yet.

### Check yourself

**1. Why does handing out ids in blocks of 10,000 improve availability?**
Each server can keep creating links from its block without contacting the range service, so a short outage of that service has no visible effect.

**2. A colleague checks `if not exists(code)` and then calls `insert(code)`. What is wrong?**
Two requests can both pass the check before either inserts. The check and the insert must be a single atomic operation.

## 3
### Twenty thousand lookups a second

Creating links is solved. Turn to the busy path: at peak, **20,000 redirects a second**, each of which currently reads the database.

The database could probably be scaled to take it. But look at *what* is being read.

### Link traffic is extremely uneven

A link in a cricket board's tweet about a final is clicked 3 million times today. A link that somebody made in 2024 for a birthday party will never be clicked again. **A small fraction of codes receives most of the clicks.** A typical shape: the most popular 1% of links get 90% or more of the traffic.

So we are asking a database the same question, *what is `x7Kp2Qa`?*, thousands of times a second and receiving the same answer every time. **That is the definition of something to cache.**

### Put Redis in front

The pattern is cache-aside, from the caching lesson. On a redirect:

1. Ask Redis for the code. **Found: redirect.** About 1 ms
2. Not found: ask the key-value store. About 5 to 10 ms
3. **Put the answer into Redis**, with an expiry, and redirect

```python
def resolve(code: str) -> str | None:
    url = redis.get(f"link:{code}")
    if url:
        return url

    url = links.get(code)
    if url:
        redis.set(f"link:{code}", url, ex=86_400)
    return url
```

### How big does it need to be?

People guess here, and it takes twenty seconds to calculate. Suppose we want the 20 million most active links in memory, at about 500 bytes each including overhead:

> 20,000,000 × 500 bytes = **10 GB**

One ordinary Redis node. **A surprisingly small machine serves almost all of the traffic for a service with billions of links.** Eviction takes care of choosing which: with an LRU policy, links that stop being clicked fall out on their own.

### What it changes

With a 95% hit ratio at peak:

| | Without cache | With cache |
|---|---:|---:|
| Requests reaching the store | 20,000/s | **1,000/s** |
| Typical lookup time | 8 ms | **1 ms** |
| Store capacity needed | 20,000/s plus headroom | A twentieth of that |

### Invalidation is almost free here

The famous hard problem with caches is stale data. Notice how mild it is for this product: **a short link's destination essentially never changes.** The value for `x7Kp2Qa` today is its value next year. So a long TTL is fine.

The exceptions are worth naming: a link that is **deleted**, or **disabled because it points at a phishing page.** Those cannot wait a day. For those, the write path deletes the cache key explicitly:

```python
def disable(code: str):
    links.mark_disabled(code)
    redis.delete(f"link:{code}")
```

### What if Redis is down?

Ask it before the interviewer does, and do the arithmetic. **All 20,000 requests a second arrive at a store sized for 1,000.** If it falls over, redirects are down, so the cache has quietly become critical.

Reasonable answers, combined:

- Run Redis **replicated, with automatic failover**
- Keep a **small in-process cache** in each redirect server for the few thousand hottest codes. It absorbs a large share even with Redis gone
- Give the store **enough headroom, or a pay-per-request mode**, to survive a cold cache
- **Cap concurrency to the store** and fail some requests fast, so it degrades and does not collapse

### Reading the diagram

A new box between the service and the store: **Redis, marked 95% hits.** Put a number on each arrow at peak. 20,000 a second go into Redis and about 1,000 come out of the other side. That ratio is the step.

### What an interviewer will push on

*"Your cache hit ratio drops from 95% to 75%. What happens to the database?"* Its load goes from 5% to 25% of traffic, **five times as much.** Small changes in hit ratio are large changes in miss ratio, which is what the database feels. That is why hit ratio deserves an alert.

> **New words**
> - **Cache-aside:** the application checks the cache first and, on a miss, loads from the store and fills the cache.
> - **Hit ratio:** the share of lookups answered by the cache.
> - **LRU:** least recently used. An eviction policy that removes the entries unused for longest.

### Check yourself

**1. At 40,000 requests a second and a 98% hit ratio, how many reach the database each second?**
800.

**2. Why is a long TTL acceptable for this cache, and what is the exception?**
A link's destination rarely changes. Deleted or disabled links must be removed from the cache explicitly.

## 4
### The speed of light is still in the way

Our servers now answer in a millisecond or two. Our servers are in Mumbai. A person in São Paulo scans a QR code on a bus shelter, and **their request spends about 300 ms travelling to Mumbai and back.** We optimised 8 ms down to 1, and the user is waiting 300.

### Answer from nearby

A CDN has locations in hundreds of cities. It can cache our **redirect responses** as it would cache an image:

```
first person in São Paulo
  phone ──▶ CDN São Paulo   miss ──▶ Mumbai   302   ~320 ms
            └─ stores the 302 for this code

everyone after them
  phone ──▶ CDN São Paulo   hit                     ~15 ms
```

For a viral link, nearly all clicks are answered in the clicker's own city **and never reach us at all.** It is both the latency fix and the best protection against a spike.

### And now the question this product is famous for: 301 or 302?

HTTP has more than one kind of redirect, and the choice has product consequences. Interviewers like it because it rewards actually understanding the response.

**301 Moved Permanently** says: this has moved for good. **The browser is allowed to remember it.** Next time that person clicks the link, their browser goes straight to the destination **without contacting us.**

**302 Found** says: it is over there, for now. The browser asks us again next time.

| | 301 | 302 |
|---|---|---|
| Load on our servers | Lower | Higher |
| Second click by the same person | **Fastest**, no request | A request |
| **Can we count that click?** | **No. We never see it** | **Yes** |
| **Can we disable a phishing link?** | **Not for browsers that cached it** | **Yes** |
| Can the owner change the destination? | Not reliably | Yes |

We said in step 1 that click statistics are a requirement, so **302.** And notice the fourth row: even without statistics, giving up the ability to kill a malicious link is a serious thing for a company that redirects strangers.

### But then how does the CDN cache it?

A careful listener will ask, since we just said the CDN caches a 302. **What the CDN may do and what the browser may do are controlled separately:**

```http
HTTP/1.1 302 Found
Location: https://conference.example/...
Cache-Control: private, max-age=0
CDN-Cache-Control: max-age=60
```

*Browsers: do not keep this. CDN: keep it for 60 seconds.*

A short edge TTL is a neat compromise. For a link getting 1,000 clicks a second, **the origin sees about one request a minute per location**, and a change or a takedown takes effect within a minute.

### Then who counts the clicks served by the edge?

The next careful question. If the CDN answered, our service never ran. There are two usual answers:

- **Count from the CDN's logs.** Providers stream request logs, and our analytics pipeline consumes them. Counts arrive a little late, which is fine
- **Run a few lines of code at the edge**, an edge function, which returns the redirect and emits the click event

Only cache at the edge what you can still count.

### Deleting something that is at the edge

A link is reported as phishing. It may be cached in 300 locations. The takedown sequence:

1. Mark it disabled in the store
2. Delete it from Redis
3. **Purge the path from the CDN**, through its API
4. And if any of that fails, **the 60-second TTL is the backstop**

That is why the TTL is short. Purges are an optimisation, and the expiry is the guarantee.

### Reading the diagram

A new first hop: **edge cache, hot codes.** The read path is now a series of filters: edge, then Redis, then the store, each catching what the one before missed. Follow 1,000 clicks on a viral link from the left and estimate how many survive to each box.

### What an interviewer will push on

*"Would you return a 301 or a 302?"* 302, because we need to count clicks and to be able to disable or change a link, and a 301 lets browsers skip us permanently. If we had no analytics and immutable links, 301 would save traffic. Giving the condition under which you would choose the other one is the strong form of the answer.

> **New words**
> - **301 / 302:** HTTP status codes for a permanent / temporary redirect.
> - **Edge cache:** a cache at CDN locations close to users.
> - **Purge:** instructing a CDN to drop a cached response before it expires.

### Check yourself

**1. After switching to 301, reported clicks fall by a third while traffic to destinations is unchanged. Why?**
Browsers cached the permanent redirect and now go straight to the destination on repeat visits, so those clicks never reach the shortener.

**2. How can a CDN cache a 302 for a minute while browsers do not cache it at all?**
Send separate directives: `Cache-Control` for browsers and a CDN-specific header such as `CDN-Cache-Control` for the edge.

## 5
### "How many times was my link clicked?"

The marketer who made the poster wants a graph: clicks per day, by country. So every redirect must be counted.

### The obvious implementation

```python
@app.get("/{code}")
def redirect(code: str):
    url = resolve(code)
    db.execute(
        "UPDATE stats SET clicks = clicks + 1 "
        "WHERE code = %s AND day = current_date", code)
    return RedirectResponse(url, 302)
```

One line. Look at what it did to the system we have built.

- **We turned a read path into a write path.** 20,000 reads a second served from memory are now also **20,000 database writes a second**
- **Every redirect waits for a database write**, so our 1 ms is 10 ms or worse
- **A viral link means thousands of updates a second to one row.** Each locks it, so they queue behind each other. This is a hot row
- **If the stats database is down, redirects fail.** A graph for a marketer can now break every QR code we have ever issued

The last one is the sentence to say. **We let a non-critical feature into the critical path.**

### Ask what the user is waiting for

The person scanning the code is waiting for a page to open. **They are not waiting for us to update a graph.** And the marketer will look at the graph tomorrow. So the counting can happen after the response, somewhere else.

### Record the fact, and return

The redirect publishes a tiny event to a log such as Kafka, without waiting:

```python
@app.get("/{code}")
def redirect(code: str, request: Request):
    url = resolve(code)
    events.emit_nowait({
        "code": code,
        "at": time.time(),
        "country": request.headers.get("cf-ipcountry"),
    })
    return RedirectResponse(url, 302)
```

`emit_nowait` puts the event in an in-memory buffer that is flushed in batches in the background. **It costs microseconds. If Kafka is unreachable, the buffer fills and events are dropped, and the redirect still works.** That priority is deliberate.

### Count in batches, elsewhere

A separate consumer reads the events and aggregates them in memory for, say, ten seconds:

```
10 seconds of events, 200,000 clicks
          │
          ▼  group by (code, day, country)
x7Kp2Qa  2026-12-17  IN   31,402
x7Kp2Qa  2026-12-17  BR    4,118
q9Lm3Xe  2026-12-17  IN        7
          │
          ▼
a few thousand upserts into daily_clicks
```

**200,000 clicks became a few thousand writes.** And the viral link's row is updated once every ten seconds with `+31,402`, not 31,402 times with `+1`. The hot row is gone.

### What we accept in exchange

Every one of these is a fine trade for click statistics, and each should be said:

- **The graph is some seconds behind.** Nobody minds
- **A few clicks can be lost**, if a server dies with events in its buffer. For a chart, fine. **If we billed advertisers per click, this design would not be acceptable**, and we would need durable, deduplicated events
- **A few can be counted twice**, if a consumer crashes after writing and before committing its position. Making the upsert idempotent per batch closes that

### Keep the raw events, or not?

Aggregates answer the questions you thought of. If someone later asks "clicks by device type", daily counts cannot say. So it is common to **also archive the raw events to object storage**, which is cheap, with personal data such as IP addresses dropped or truncated first and a retention period set.

### What goes in the store

```sql
CREATE TABLE daily_clicks (
  code    text,
  day     date,
  country text,
  clicks  bigint NOT NULL,
  PRIMARY KEY (code, day, country)
);
```

The dashboard query for a link is a range scan over its own rows. At larger scale this moves to a columnar store such as ClickHouse, and nothing upstream changes.

### Reading the diagram

A new branch leaves the redirect service: click events, an aggregator and daily clicks. Look at the direction of the arrows. **Nothing flows back.** Cover that whole branch with your hand and redirects still work, which is the property the step was designed for.

### What an interviewer will push on

*"Add click analytics without increasing redirect latency."* Emit an event asynchronously after resolving the code, aggregate in batches in a consumer and serve dashboards from the aggregates. Then volunteer the trade: approximate and slightly delayed counts, and what you would change if clicks were billable.

> **New words**
> - **Hot path / critical path:** the code a user's request must wait for.
> - **Hot row:** a single database row receiving so many writes that they contend with each other.
> - **Pre-aggregation:** combining many events into summary rows before storing them.

### Check yourself

**1. A link receives 5,000 clicks a second. Compare the writes to its counter row with synchronous counting and with 10-second batching.**
5,000 writes a second against one write every 10 seconds.

**2. Kafka is down for five minutes. What should happen to redirects?**
They should keep working. Click events are buffered or dropped. Analytics must not be able to break the redirect path.

## 6
### The design works. Now operate it.

We have a clean read path, a write path and analytics off to the side. This step is about the things that happen in the first year of running it. In an interview, this is where you move from "can produce the standard diagram" to "has run something".

### Problem 1: the link that goes viral

A link is posted by someone with 80 million followers. Traffic to that one code goes from 0 to **50,000 a second in a minute.**

Walk it through the layers:

- **The edge** absorbs most of it, after the first request in each location
- What reaches us is **all for one key.** In Redis, one key lives on one node, so **that node takes everything** while its siblings idle. This is a hot key
- The fix is the in-process cache from step 3: **each redirect server keeps that entry in its own memory for a few seconds**, so the load divides by the number of servers

```python
@ttl_cache(maxsize=10_000, ttl=5)
def resolve(code: str) -> str | None:
    ...   # Redis, then the store
```

One decorator, and 50,000 requests a second for one code become a trickle to Redis.

### Problem 2: abuse

This is the one that can end the business, and candidates often miss it. **A URL shortener is, by construction, a service for hiding where a link goes.** That is extremely useful to people running phishing campaigns. If enough of them use `sho.rt`, browsers and email providers block the domain, **and every legitimate customer's links die with it.**

So:

| When | Defence |
|---|---|
| **At creation** | Rate limit per account and per IP. Check the destination against a threat list such as Google Safe Browsing |
| **After creation** | **Re-scan**, because a favourite trick is to shorten a clean page and replace it with a phishing page a week later |
| **On report** | A takedown path that disables the code, clears caches and purges the edge in seconds |
| **At redirect** | For suspicious links, show an interstitial page: *"You are leaving for example-bank-login.xyz"* |

### Problem 3: we redirect to whatever we are told

Validate the destination on creation, because the value will later go into a `Location` header and into our dashboard's HTML:

- Allow only `http` and `https`. **No `javascript:` or `data:`**
- Refuse control characters and newlines, which could inject headers
- If we ever fetch the page ourselves, for a title or a preview, **block private addresses**, or a user can make our servers request `http://169.254.169.254/` and read cloud credentials. That is SSRF

### Problem 4: links accumulate for ever

Most links are dead within months. Options, in increasing order of care:

- An optional `expires_at`, checked at read time, with a background job deleting expired rows
- Move links with no clicks in two years to cheaper storage
- **Never reuse a code.** This is the important one. If `x7Kp2Qa` is deleted and later handed to somebody else, **a QR code printed on a medicine leaflet in 2026 now opens a stranger's page.** Deleted codes stay reserved

### Problem 5: what do we alert on?

A short list, chosen to match the requirements from step 1:

| Signal | Because |
|---|---|
| Redirect success rate and p99 | This is the product |
| Cache hit ratio | It predicts database trouble before it happens |
| Rate of 404s | A spike means a bad deploy or someone scanning codes |
| Lag of the click pipeline | It fails silently otherwise |
| Abuse reports and time to takedown | Domain reputation |

And one that is cheap and very good: **a synthetic check that resolves a known link from several countries every minute.**

### The callout's two questions

The step asks you to have answers to these.

*What happens when the cache is down?* In-process caches keep serving the hot codes, the store takes the rest up to a concurrency cap and some cold lookups fail fast while Redis fails over. Degraded, not down.

*How do you delete a link that is already cached at the edge?* Disable in the store, delete from Redis, purge at the CDN, with a 60-second edge TTL as the guarantee if the purge fails. In-process caches clear themselves within their 5 seconds.

### Reading the diagram

No new boxes, on purpose. Point at each existing box and say how it fails and what the user sees. Edge down? Redis down? Store down? Kafka down? **Only one of those four should stop redirects for popular links, and it is worth checking that you believe the answer is none of them.**

### What an interviewer will push on

*"What could get this company shut down?"* Abuse. Phishing and malware links damage the domain's reputation until it is blocked everywhere, so scanning, re-scanning, rate limits and fast takedown are core features. Raising this unprompted is a strong signal.

> **New words**
> - **Hot key:** a single cache or database key receiving a disproportionate share of traffic.
> - **SSRF:** server-side request forgery. Tricking a server into making requests to addresses the attacker chooses, often internal ones.
> - **Synthetic check:** an automated request that exercises a real user path on a schedule.

### Check yourself

**1. A code belonging to a deleted link becomes available. Why not give it to the next customer?**
The old link may still exist in print, emails or QR codes, and people following it would land on someone else's destination.

**2. One code is receiving 50,000 requests a second and a single Redis node is saturated. What helps?**
A short-lived in-process cache on each redirect server, so most requests for that key never reach Redis.

## 7
### A bug that needs success to appear

Everything is running well. A link for a festival's ticket page is doing **8,000 clicks a second**, all answered from Redis. Its cache entry has a TTL and, at 7:42:00 pm, **the TTL expires.**

### One second in slow motion

- **7:42:00.000.** The key is gone.
- **7:42:00.001.** A request for it checks Redis. Miss. It starts a query to the store, which will take **20 ms.**
- **7:42:00.002.** Another request. Redis? **Still a miss**, because the first one has not finished. It queries the store too.
- **7:42:00.003 to .020.** At 8,000 a second, **about 160 more requests arrive in those 20 ms. Every one misses and every one queries the store.**
- The store, hit by 160 simultaneous queries for the same row, slows down. The query now takes 200 ms. **So 1,600 requests pile in before the cache is refilled.**
- Which slows the store further.

A single expired key has become an incident. This is a **cache stampede**, or thundering herd. Note that nothing is misconfigured: it is what naive cache-aside does when a key is hot.

### The fix: one of you go, the rest wait

Imagine a hundred people discovering at once that the office coffee pot is empty. **You do not want a hundred people brewing coffee.** One brews and the rest wait two minutes.

That is **request coalescing**, also called single-flight: for each key, allow one refill in progress, and have everyone else wait for its result.

```python
inflight: dict[str, asyncio.Future] = {}

async def resolve(code: str):
    url = await redis.get(code)
    if url:
        return url

    if code in inflight:                 # someone is on it
        return await inflight[code]

    fut = asyncio.get_running_loop().create_future()
    inflight[code] = fut
    try:
        url = await links.get(code)
        if url:
            await redis.set(code, url, ex=86_400)
        fut.set_result(url)
        return url
    except Exception as e:
        fut.set_exception(e)
        raise
    finally:
        del inflight[code]
```

Replay 7:42. The first request misses and starts the query. The next 160 find an entry in `inflight` and wait on it. **One query reaches the store**, and 20 ms later all 161 are answered.

This version coalesces within one server, so with 30 servers the store sees at most 30 queries, which is fine. Coordinating across servers needs a short lock in Redis and is rarely worth it.

### Two refinements

- **Jitter the TTLs.** If a campaign created 50,000 links at once and they were all cached at once, they all expire at once. `ex = 86_400 + random.randint(0, 3600)` spreads them out
- **Refresh before expiry.** For a key that is clearly hot and near the end of its TTL, refresh it in the background while still serving the old value. It never expires under load at all

### The other door: codes that do not exist

The callout on this step points at the second half. Consider a request for `sho.rt/aaaaaaa`, which is not a link.

1. Check Redis. Miss
2. Check the store. Not found
3. **Return 404, and cache nothing**, because there was nothing to cache

So the next request for `aaaaaaa` does the same. **A request for a non-existent code goes to the database every single time.** Now point a bot at us, guessing random codes at 10,000 a second. **Our 95% hit ratio is irrelevant**: none of its traffic can hit, and the store receives all of it. This is called cache penetration.

### Cache the absence

The fix is to remember that the answer was "nothing":

```python
url = await links.get(code)
if url:
    await redis.set(code, url, ex=86_400)
else:
    await redis.set(code, MISSING, ex=30)
```

This is **negative caching.** Two details:

- **The TTL is short**, 30 seconds. The code might be created a moment from now, and we do not want to insist for a day that it does not exist
- **It does not fully stop a bot that never repeats a guess.** For that, add a rate limit on 404s per client, and if it matters a Bloom filter of existing codes, which can answer "definitely not a link" from memory

### Why this step impresses

Neither problem appears in a test environment. Both need either real concurrency or a hostile user. So a candidate who says, unprompted, *"a hot key expiring will stampede the database, so I'd coalesce refills, and I'd negative-cache unknown codes because otherwise guessing bots bypass the cache"* has told the interviewer that they have been on call.

### Reading the diagram

The same boxes. Trace the two failure paths with a finger: first 160 arrows going through Redis to the store at once for one code, then a stream of arrows for codes that do not exist going all the way through. Then say what stops each.

### What an interviewer will push on

*"A very popular link's cache entry expires. What happens?"* Concurrent misses all hit the store for the same key and can overload it. Coalesce so one request refills, add jitter to TTLs and refresh hot keys ahead of expiry.

> **New words**
> - **Cache stampede (thundering herd):** many requests missing the cache at once for the same key and all loading it from the backing store.
> - **Request coalescing (single-flight):** combining concurrent requests for the same key into one backend call.
> - **Cache penetration:** repeated lookups for keys that do not exist, which bypass the cache.
> - **Negative caching:** caching the fact that a key was not found.

### Check yourself

**1. A key is requested 5,000 times a second and its refill takes 40 ms. Without coalescing, roughly how many database queries does one expiry cause?**
About 200, the requests that arrive during the 40 ms, and more if the extra load slows the refill.

**2. Why give a cached "not found" a much shorter TTL than a cached URL?**
The code may be created shortly afterwards, and a long negative entry would make the new link appear broken.

## 8
### The last requirement: the whole world, and a region can fail

The service is now used internationally, and leadership asks two things: redirects should be fast everywhere, including links that are not popular enough to be in an edge cache, **and they must survive the loss of our Mumbai region.**

### Look at the data's shape first

Before designing replication, notice how unusually kind this dataset is:

- **A link is written once** and then essentially never changes
- It is **read millions of times**
- **Nothing relates two links to each other.** No transaction ever spans them

Data with that shape is about the easiest there is to put in many places. **The hard problem of multi-region, two regions changing the same row, barely exists.**

### Write in one place, read in all

```
                    ┌──────────────────┐
     create ───────▶│  Mumbai (home)   │
                    └────────┬─────────┘
                 replicate   │  ~100-300 ms
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
         Frankfurt       Virginia       São Paulo
              ▲              ▲              ▲
          redirects      redirects      redirects
```

- **Creating a link** goes to the home region. It is 40 writes a second, and a marketer waiting an extra 200 ms does not matter
- **The new row is replicated asynchronously** to the other regions
- **A redirect is served entirely by the nearest region**: its own servers, its own Redis, its own replica

DynamoDB global tables or a database with cross-region read replicas will do the replication for you.

### The one race, and it is a good one

The callout asks: what does a user see if a link was created one second ago on another continent? Play it.

1. **19:04:00.000** A marketer creates `sho.rt/Qx81bZt`. It is written in Mumbai
2. **19:04:00.050** They paste it into a chat with a colleague in São Paulo
3. **19:04:00.120** **The colleague clicks it.** The request goes to the São Paulo region
4. São Paulo's replica **has not received the row yet.** It answers: not found
5. **The colleague sees a 404 for a link that was made a moment ago**, and tells the marketer the product is broken

It is read-after-write inconsistency, and the fix fits in four lines: **on a miss, ask the home region before saying 404.**

```python
url = local.get(code)
if url is None:
    url = home.get(code)        # slow path, rare
if url is None:
    raise NotFound()
```

The colleague waits 300 ms once and lands on the page.

### Then protect the slow path

That fallback is a gift to the guessing bot from the previous step: every made-up code now causes **a cross-ocean call.** So the defences combine: negative caching in front of it, a rate limit on misses per client and a cap on concurrent fallbacks. **It is worth noticing how a fix in one place reopens a problem from another.** Saying so unprompted is a good moment.

An elegant alternative: **put a hint in the code.** If the first character identifies the home region, or codes are time-ordered so you can tell that one is seconds old, only plausible codes take the slow path.

### Now lose Mumbai

Run the requirement.

- **Redirects in other regions continue**, untouched. They never depended on Mumbai except for the rare fallback
- **Indian users' redirects move** to the next nearest region, which needs the capacity to take them
- **Creating links stops**, until another region is promoted to home. We decided in step 1 that this is the less critical path, so a human-approved failover in fifteen minutes is acceptable
- **Links created in the last second or two before the failure may be missing.** That is our RPO, and it should be stated

If blocks of ids are in use, the new home must not reissue numbers: give each region its own range space from the beginning. With random codes and a conditional write, check that only one region accepts creates at a time.

### The whole answer, in one minute

This is what the eight steps compress to, and it is worth being able to say without notes:

> "It's read-heavy, about 100 to 1, and every read is a lookup by key. Codes are seven base62 characters, random with an atomic insert-if-absent. Redirects go edge cache, then Redis, then a replicated key-value store, and return a 302 so we can count clicks and take links down. Clicks are emitted asynchronously and aggregated in batches, so analytics can't slow or break a redirect. I'd coalesce cache refills, negative-cache unknown codes and scan destinations for phishing. Writes go to one home region, reads are served from replicas in every region, with a fallback to home for links created a moment ago."

### Reading the diagram

The complete system. A useful last exercise: take each box in turn and say **which problem caused it to be added.** If you can do that for all of them, you can rebuild this diagram in an interview from nothing, in order, which is far more valuable than remembering it.

### What an interviewer will push on

*"A user creates a link and immediately shares it with someone on another continent. It 404s. Why, and what do you do?"* Replication lag: the local replica has not received the row. Fall back to the home region on a miss, protected by negative caching and rate limits. Naming the lag first and the fix second is the shape of a good answer.

> **New words**
> - **Read replica:** a copy of the data that serves reads and receives changes from the primary.
> - **Replication lag:** the delay between a write on the primary and its appearance on a replica.
> - **Read-after-write inconsistency:** failing to see data that was just written, because the read was served by a copy that has not caught up.

### Check yourself

**1. Why is multi-region much easier for a URL shortener than for a bank?**
Links are written once and are independent of each other, so there are almost no conflicting writes and slightly stale reads are harmless. A bank's balances change constantly and have invariants.

**2. After adding "on a miss, ask the home region", what new abuse becomes possible and what stops it?**
Requests for random codes cause expensive cross-region lookups. Negative caching, per-client limits on misses and a cap on concurrent fallbacks contain it.
