## 1
### The situation

An online shop runs on one web server. On an ordinary Tuesday it gets 800 requests a second, the server is about two thirds busy, and pages come back in 120 milliseconds.

At 10 am on Friday a sale begins. Within a minute, traffic is 2,400 requests a second. **The server can finish about 1,200.**

### Do the arithmetic second by second

It is worth seeing exactly what "overloaded" means, because it is not "everyone gets a slightly slower site".

- **Second 1:** 2,400 requests arrive. 1,200 are finished. 1,200 are waiting.
- **Second 2:** 2,400 more arrive. 1,200 are finished. **2,400** are waiting.
- **Second 10:** 12,000 requests are waiting. A request arriving now has 10 seconds of other people's requests ahead of it.
- **Second 30:** the queue is 36,000 long. Many browsers and clients have given up by now, so the server is carefully building pages **for people who have already left.**

That last line is the cruel part. An overloaded server does not do 1,200 requests' worth of useful work. It does much less, because a growing share of what it finishes is wasted. And the people who gave up press refresh, which adds more requests.

The server did not get slower at its job. **It was given more work than it can ever finish**, and the difference piles up.

### What are the options?

1. **Make each request cheaper.** Caching, better queries. Often right, and not something you do at 10:01 on Friday.
2. **Refuse some requests.** Serve 1,200 a second well and tell the rest "try again shortly". Far better than serving nobody, and it has a name, load shedding.
3. **Get a bigger server.** Works until the next size of sale, and it is still one power supply away from a total outage.
4. **Get more servers.** Three of these machines could do 3,600 a second between them, comfortably more than 2,400.

This lesson follows option 4, and the question it raises: **once there are three servers, how do requests find them?**

### Reading the diagram

Shoppers on the left, one web server in the middle, a database behind it. At the top: 2,400 requests a second, one server, p99 of 3.2 seconds, 6% errors. By step 3 you should be able to predict how each of those four numbers changes.

> **New words**
> - **Saturated:** working at full capacity, so new work has to wait.
> - **p99 latency:** the response time that 99% of requests beat. It shows how bad things are for the slowest 1%.
> - **Timeout:** giving up on a request because it has taken too long.
> - **Load shedding:** deliberately rejecting some requests so the rest can be served well.

### Check yourself

**1. A server finishes 500 requests a second and receives 600. How many are waiting after one minute?**
The queue grows by 100 every second, so 6,000. A new arrival waits about 12 seconds before being looked at.

**2. Why can an overloaded server do less useful work than a merely busy one?**
Because it spends effort on requests whose clients have already timed out, and because retries add duplicate work.

## 2
### Make copies

You start two more machines and put exactly the same code on them. web-1, web-2 and web-3 are clones: give any of them the same request and you get the same answer.

### Why that sentence is doing a lot of work

"Give any of them the same request and you get the same answer" is a property you have to **earn**. Consider what happens without it.

Meera logs in. Her request happens to go to web-1, and web-1 records "session abc123 is Meera" in its own memory. She clicks on her basket. That request goes to web-3. web-3 looks in *its* memory for abc123, finds nothing, and sends her to the login page.

So before you can run three copies, anything a later request needs has to live somewhere all three can reach:

| State | Where it cannot live | Where it goes instead |
|---|---|---|
| Who is logged in | A server's memory | A shared store such as Redis, or a signed token |
| Basket contents | A server's memory | The database |
| Uploaded photos | A server's local disk | Object storage such as S3 |
| "Send the daily report" timer | Inside each app copy | One scheduler, or a shared lock |

The step's first sentence, that sessions already live in a shared store, is saying this work has been done. That is what makes the rest of the lesson easy.

### Now the new problem

We have three healthy servers with three different addresses:

```
web-1   10.0.1.11
web-2   10.0.1.12
web-3   10.0.1.13
```

And we have a customer, who types `shop.example` into a browser. **Which of the three do they connect to?** Right now, nothing decides.

### "Can't DNS just return all three?"

This is the natural first idea, and it half works. You can publish all three addresses for `shop.example`, and different clients will pick different ones. Where it falls down:

- **Plain DNS does not know a server has died.** web-2 crashes and DNS keeps handing out its address.
- **You cannot take an address back quickly.** You delete web-2 from DNS, and clients keep using their cached copy for minutes or longer.
- **The split is uneven.** One large mobile network's resolver caches an answer and sends a huge share of customers to web-1.
- **It knows nothing about load.** web-3 can be drowning in slow searches while web-1 idles.
- **Every server must face the internet.** Their addresses have to be public.

So we want something that decides **per request or per connection**, that **knows which servers are healthy**, and that sits behind **one stable address**. That is a precise description of the next component.

### Reading the diagram

Three web servers, all talking to the same database, and a question mark where the decision should be. p99 and errors at the top are blank. We have added capacity and it is not helping anyone yet, because traffic cannot reach it.

> **New words**
> - **Session:** what the server remembers about a logged-in user between requests.
> - **Stateless server:** one that keeps nothing between requests that another copy would need.
> - **Instance:** one running copy of your server.

### Check yourself

**1. You add a second server and users start losing their baskets at random. What is the likely cause?**
Baskets are stored in a server's memory, so whichever server did not create the basket cannot see it. Move them to shared storage.

**2. Give one reason DNS alone is a poor way to spread traffic over three servers.**
Clients cache DNS answers, so when a server dies they keep being sent to it until the cached answer expires.

## 3
### A receptionist

Walk into a large clinic and you do not pick a doctor's door at random. You go to the front desk. The receptionist knows which doctors are in and who is free, and sends you to one.

A **load balancer** is that front desk. It is a server whose job is to receive every request and pass it to one of the servers behind it.

### Follow one request, hop by hop

1. DNS now says `shop.example` is `203.0.113.7`, which is **the load balancer's** address.
2. Meera's browser connects to it and sends `GET /basket`.
3. The load balancer looks at its list: web-1, web-2 and web-3 are all healthy. It picks **web-2**.
4. It forwards the request to `10.0.1.12` over the private network. This hop takes around a millisecond or less.
5. web-2 builds the page and sends the response **back to the load balancer**.
6. The load balancer passes it to Meera.

Her browser never learns that web-2 exists. Her next click might be served by web-1.

### What a minimal one looks like

It is less magical than it sounds. This is the heart of a configuration for NGINX, a very common load balancer:

```nginx
upstream shop {
    server 10.0.1.11:8080;
    server 10.0.1.12:8080;
    server 10.0.1.13:8080;
}

server {
    listen 80;
    server_name shop.example;

    location / {
        proxy_pass http://shop;
    }
}
```

Read it as: "here are three servers, which we will call `shop`. When a request comes in for `shop.example`, pass it to one of them."

### Now check the numbers

2,400 requests a second, split three ways, is **800 each**. Each server can do 1,200, so each is about 67% busy, back on the flat part of the latency curve. p99 drops from 3.2 seconds to about 130 ms and errors go to zero. The extra hop cost about a millisecond. That is a superb trade.

### What else this one box gives you

Because every request now passes through a place you control:

- **Add capacity** by adding a line to that list. No customer notices.
- **Deploy without downtime**, by taking servers out of the list one at a time.
- **Handle HTTPS in one place.** The balancer holds the certificate and does the decryption.
- **See everything.** One place to log requests and measure error rates.
- **Hide your servers.** They can live on a private network with no public address at all.

### A detail that bites everyone once

From web-2's point of view, **every request comes from the load balancer's IP address.** So if your code rate-limits by IP, it will conclude that one very busy person is making 800 requests a second, and block your entire customer base.

The balancer can pass the real client address along in a header, usually `X-Forwarded-For`, and your app reads that. It should trust the header **only** when the request really came from your balancer, because a client can type anything into a header.

### Reading the diagram

The load balancer has appeared between shoppers and the three servers. One arrow comes in labelled `shop.example`, three go out. At the top, servers is 3, p99 is 130 and errors are 0.

### What an interviewer will push on

*"Haven't you just moved the single point of failure?"* Yes. Say so plainly, and add that the balancer is simple and easy to run in pairs. Step 6 is about exactly this.

> **New words**
> - **Load balancer:** a server that receives requests and forwards each to one of several backend servers.
> - **Backend (or upstream):** one of the servers behind the load balancer.
> - **Reverse proxy:** a server that accepts requests on behalf of other servers. A load balancer is one.
> - **TLS termination:** decrypting HTTPS at the balancer, so the servers behind it do not have to.
> - **X-Forwarded-For:** a header in which a proxy records the original client's IP address.

### Check yourself

**1. Traffic grows to 4,800 requests a second and each server comfortably takes 800. How many servers do you want?**
Six for the traffic, and at least a seventh so that losing one does not overload the rest.

**2. After adding a load balancer, your per-IP rate limiter starts blocking all users. Why?**
Every request now appears to come from the balancer's address. Read the client address from `X-Forwarded-For`, trusting it only from the balancer.

## 4
### The question: which server?

There are four answers worth knowing, and the interesting part is **when each one goes wrong.**

### Round robin: take turns

1, 2, 3, 1, 2, 3. That is the entire algorithm.

```python
def pick(servers):
    global i
    i = (i + 1) % len(servers)
    return servers[i]
```

It is fair **if every request costs about the same.** Now suppose most requests take 20 ms, but some are searches that take 2 seconds, and by bad luck the searches keep landing on web-3.

After a few seconds web-1 has 3 requests in progress, web-2 has 4, and **web-3 has 60.** Round robin looks at this and says "it is web-3's turn". It will keep feeding the drowning server, because it never looks.

### Least outstanding requests: look first

Keep a count of how many requests each server is working on, and send the next one to the lowest.

```python
def pick(servers):
    return min(servers, key=lambda s: s.in_flight)
```

Now web-3 with its 60 gets nothing new until it has caught up. **This adapts by itself** to slow requests, to a slow machine, and to a server having a bad minute. It is a very good default.

It has one famous trap. Suppose web-2 is broken in a particular way: it returns an error **instantly**. Because it finishes immediately, it always has the fewest requests in flight, so it looks like the best server in the fleet, and **it attracts a large share of the traffic and fails all of it.** This is why the algorithm has to be paired with checks on error rate.

### Power of two choices: look, but cheaply

With 500 servers and many balancers, keeping an exact view of who is least busy is expensive. And if ten balancers all see that web-42 is idle, all ten send it traffic at once.

The fix is lovely. **Pick two servers at random, and use the less busy of the two.**

```python
def pick(servers):
    a, b = random.sample(servers, 2)
    return a if a.in_flight < b.in_flight else b
```

You might expect this to be much worse than checking all 500. It is nearly as good. With pure random choice, some unlucky server gets chosen again and again. With two choices, a busy server is only picked if the *other* random option was even busier. That one comparison removes most of the imbalance.

### Hashing: the same key to the same place

Sometimes you *want* the choice to be predictable. Suppose each server keeps recently viewed products in its own memory. If requests for product 42 go to a random server, all three end up caching product 42. If they always go to web-2, each server caches a different third of the catalogue and **the hit rate goes up.**

```python
def pick(servers, product_id):
    return servers[hash(product_id) % len(servers)]
```

Two ways it hurts. A **hot key**, the product on the front page, sends all its traffic to one server. And with this simple formula, adding a fourth server changes the answer for most keys at once, so most cached data is suddenly on the wrong machine. Consistent hashing, a lesson in the Data module, fixes the second.

### On one page

| Algorithm | Looks at load? | Best when | Breaks when |
|---|---|---|---|
| Round robin | No | Requests are uniform | Some requests are much slower |
| Least outstanding | Yes, at all servers | Request costs vary | A server fails fast |
| Power of two | Yes, at two | Large fleets, many balancers | Rarely. A strong default |
| Hashing | No | Servers benefit from seeing the same keys | A key is hot, or the fleet resizes |

### Reading the diagram

The layout has not changed: one balancer, three servers. Only the rule for choosing an arrow has. In most real balancers, changing algorithm is one line of configuration.

### What an interviewer will push on

*"You have round robin, and CPU is 95% on one server and 30% on the others. Why?"* Offer a mechanism: requests differ in cost, or connections are long-lived so the split was decided when they opened, or one client sends far more than the rest. Then say what you would change and how you would confirm it.

> **New words**
> - **In flight (outstanding):** requests a server has received and not yet answered.
> - **Fleet:** all the servers running the same service.
> - **Hash:** a function that turns a key into a number, the same number for the same key.
> - **Hot key:** one key that receives a disproportionate share of traffic.

### Check yourself

**1. A new server returns 500 errors in 2 ms. Your balancer uses least outstanding requests. What happens?**
It looks idle, so it attracts traffic and fails it. You need the balancer to eject servers with a high error rate.

**2. Why is "pick two at random, take the less busy" so much better than "pick one at random"?**
An already busy server is chosen only if the other sampled server is even busier, so load cannot keep piling onto the same machine.

## 5
### 3:12 am

web-3 runs out of memory and its process dies. Nobody is awake.

If the load balancer does nothing about this, it keeps sending web-3 every third request, and **one in three customers sees an error page until somebody wakes up.** You would have built a system where adding a server added a new way to fail.

### How the balancer finds out

It asks. Every few seconds it sends each server a tiny request:

```
GET /healthz   →   web-1   200 OK
GET /healthz   →   web-2   200 OK
GET /healthz   →   web-3   (no answer)
```

And it keeps score:

| Time | web-3's answer | Balancer's decision |
|---|---|---|
| 03:12:05 | no answer (1st failure) | Keep it. Might be a blip. |
| 03:12:10 | no answer (2nd) | Keep it. |
| 03:12:15 | no answer (3rd) | **Remove it from rotation.** |
| 03:14:40 | 200 OK (1st success) | Note it. Not yet. |
| 03:14:45 | 200 OK (2nd) | **Put it back.** |

Requiring three failures stops one dropped packet from removing a healthy server. Requiring a couple of successes before readmitting it stops a crash-looping server from bouncing in and out.

### The timing is a trade-off

With checks every 5 seconds and three strikes, a dead server receives traffic for up to about **15 seconds**. Check every second and you cut that to about 3, at the price of being twitchier. Good balancers also do **passive** checks: if real requests to a server start failing, they react without waiting for the next probe.

### What should `/healthz` actually check?

There are two ways to get this wrong.

**Too shallow:** it returns 200 if the process is running. But the process is running with a broken configuration and every real request fails. The balancer thinks all is well.

**Too deep:** it returns 200 only if the database answers. Now the database has a bad 20 seconds, **every server fails its check at the same moment, the balancer removes all of them, and a partial slowdown becomes a total outage.**

A good rule: check the things that are **specific to this server**, such as its own process, configuration and disk. Do not fail on a dependency that every server shares, because removing servers cannot fix that.

```python
@app.get("/healthz")
def healthz():
    if not app_loaded or disk_full():
        return Response(status_code=503)
    return {"ok": True}   # deliberately no DB call
```

### The same machinery, on purpose: draining

On Wednesday you deploy a new version. You do not want to kill web-1 while it is halfway through taking someone's payment. So:

1. Tell the balancer web-1 is **draining**. It gets no new requests.
2. Requests already in progress are allowed to finish.
3. Restart web-1 on the new code.
4. Wait for its health checks to pass, and put it back.
5. Repeat for web-2, then web-3.

That is a **rolling deploy**, and it is how you ship in the middle of the day with no downtime.

### The part people forget: can the survivors cope?

Back to 3:12. web-3 is out, and its 800 requests a second go to the other two. **They now take 1,200 each**, which is the most they can do. If they cannot hold it, web-2 tips over next, its traffic goes to web-1, and web-1 gets all 2,400 and dies instantly. One failure became three. This is a **cascading failure**.

So the number of servers is not "enough for the traffic". It is **enough for the traffic with one missing**, with a margin. That is called N+1.

### Reading the diagram

web-3 is out and the health check to it is failing. Traffic flows only to web-1 and web-2. At the top: servers 2, p99 up to 180 ms because the survivors are busier, and **errors still 0**. That last number is the whole point.

### What an interviewer will push on

*"Your database hiccupped for 10 seconds and the entire site was down for 10 minutes. What happened?"* A health check that included the database removed every server at once. Then, as they came back, they were hit by all the retried traffic and fell over again. The fix is a shallower check, plus a balancer that refuses to remove more than a set fraction of the fleet.

> **New words**
> - **Health check:** a periodic request used to decide whether a server should receive traffic.
> - **In rotation:** currently eligible to receive requests.
> - **Draining:** letting a server finish its current requests while giving it no new ones.
> - **Rolling deploy:** updating servers one or a few at a time.
> - **Cascading failure:** one failure overloading other components so that they fail too.
> - **N+1:** provisioning one more server than the load requires, so one can fail.

### Check yourself

**1. Checks run every 10 seconds and need 3 failures. Roughly how long can a dead server receive traffic?**
Up to about 30 seconds.

**2. You have 4 servers, each able to take 1,000 requests a second, and peak traffic is 3,500. Are you N+1?**
No. Lose one and three servers can take 3,000, less than 3,500. You need five.

## 6
### The awkward question

Look at the picture we have built. Three web servers, so any one of them can die. And in front of all three, **one load balancer.**

If it loses power, it does not matter how healthy the web servers are. No request can reach them. We spent the last step removing a single point of failure, and we are standing behind a new one.

### Answer 1: two of them, one waiting

Run a second load balancer, configured identically. Give the pair a **floating IP**: an address that can be moved from one machine to the other in seconds. DNS points at the floating IP.

Follow a failure:

1. LB-A holds the address and serves all traffic. LB-B does nothing but listen.
2. LB-A sends LB-B a **heartbeat** every second: "I'm alive."
3. LB-A's power supply fails. The heartbeats stop.
4. After about 3 seconds of silence, LB-B **takes over the floating IP.**
5. New requests arrive at LB-B. Customers saw a few seconds of errors, and connections that were open have to reconnect.

This is **active/standby**. On Linux it is commonly done with a tool called keepalived.

### The nasty case

What if LB-A is perfectly healthy, and only the **link carrying the heartbeats** breaks? LB-B hears silence, concludes LB-A is dead, and claims the address. LB-A, which is fine, also claims it. **Two machines now believe they own the same address.** This is called split brain, and it is the classic hazard of any "if I can't hear you, I take over" design. Real setups use more than one heartbeat path, or a third party to break the tie.

### Answer 2: several, all working

A standby is a machine you pay for that does nothing. The alternative is **active/active**: run four balancers, all serving traffic, and lose a quarter of your capacity when one dies.

How does traffic reach four of them? A common answer at scale is **anycast**: all four announce the *same* IP address to the network, and routers deliver each client to one of them, typically a nearby one. When one stops announcing, traffic flows to the others.

### Answer 3: make it somebody else's problem

In practice, most teams create a managed load balancer in AWS, Google Cloud or similar. What you get is already redundant, spread over several data centres, behind one stable name. **For most systems this is the right answer**, and in an interview it is fine to say so, as long as you can explain what it is doing for you.

### And when a whole region goes down?

Both balancers are in Mumbai and Mumbai has a serious outage. One level up, you need something that chooses between **regions**:

- **GeoDNS** gives a user in Chennai the Mumbai address and a user in Paris the Frankfurt one. When Mumbai is unhealthy, it stops handing that address out. Failover takes minutes, because of DNS caching.
- **Anycast** can do the same at the routing level, and faster.

So a large system has layers: something picks the region, then a load balancer picks the server.

### How much of this do you need?

Match it to what an outage costs.

| System | Reasonable answer |
|---|---|
| An internal tool for 40 people | One balancer. If it dies, someone restarts it. |
| A growing online shop | A managed balancer across two or three zones |
| Payments for a whole country | Multiple regions, plus regular failover drills |

Offering the third answer for the first system is a mistake too.

### Reading the diagram

Two balancers now, one active and one standby, with a heartbeat link between them and a floating IP on the incoming arrow. The three web servers are all healthy again.

### What an interviewer will push on

*"How do you know the standby works?"* You do not, until you have failed over to it. An untested standby often turns out to have an expired certificate or a config from last year, and you discover it during the outage. The answer is to fail over deliberately, on a schedule, in working hours.

> **New words**
> - **Floating IP:** an IP address that can be moved between machines.
> - **Active/standby:** one component serves traffic while an identical one waits to take over.
> - **Active/active:** several components serve traffic at the same time.
> - **Split brain:** two components each believing they are the one in charge.
> - **Anycast:** announcing one IP address from many locations, so each client reaches one of them.
> - **GeoDNS:** DNS that gives different answers depending on where the client is.

### Check yourself

**1. Both load balancers in an active/standby pair start answering for the same IP. What is this called and what likely caused it?**
Split brain. The standby stopped hearing heartbeats, probably because of a network fault, and took over while the active one was still alive.

**2. You run three balancers active/active, each at 80% busy. One fails. What happens?**
The other two get 120% of what they can handle and fail too. Active/active still needs headroom for a missing member.

## 7
### How much of the letter do you read?

A postal sorting office routes letters by looking at the address on the envelope. It is extremely fast, and it has no idea whether a letter is a love letter or a tax demand.

A secretary opens the letter, reads it, and decides: invoices to accounts, complaints to support. Much smarter, and much slower per letter.

Those are the two kinds of load balancer. **L4 reads the envelope. L7 opens the letter.** The numbers come from the layers of the network stack: 4 is transport (TCP), 7 is application (HTTP).

### What each one can see

For one and the same request, an L4 balancer sees this:

```
from 49.37.12.8:51544  to 203.0.113.7:443  TCP
(encrypted bytes)
```

And an L7 balancer, after decrypting, sees this:

```
POST /api/checkout HTTP/1.1
Host: shop.example
Cookie: session=abc123
User-Agent: ShopApp/4.2 (Android)
```

Look at how many decisions are possible in the second case and impossible in the first.

### What that buys you

| You want to... | L4 | L7 |
|---|---|---|
| Spread connections over servers | Yes | Yes |
| Send `/images` to one pool and `/api` to another | No | Yes |
| Send 5% of requests to a new version | Only roughly | Yes |
| Retry a failed request on another server | No | Yes |
| Rate-limit by user or API key | No | Yes |
| Balance a database protocol or a game server | Yes | Usually not |
| Handle millions of connections cheaply | Yes | Costs much more CPU |

Common L4 balancers: AWS NLB, IPVS. Common L7: NGINX, Envoy, AWS ALB. HAProxy does both.

### The trap with long-lived connections

This one is a favourite in interviews, and it follows directly from the definitions.

An L4 balancer decides **once per connection**. With short connections, that is fine. But gRPC opens one connection and sends thousands of requests down it, for hours.

So picture it. You have 3 servers, and your clients each hold a gRPC connection to one of them. Traffic grows, so you add 3 more servers. **The new servers receive nothing.** Every connection was assigned before they existed, and nothing will reassign them. Your dashboard shows three servers at 95% and three at 0%.

The fixes: put an L7 balancer in front, which balances each *request* inside the connection; or balance in the client; or have servers close connections every few minutes so clients reconnect and spread out.

### "Which should I choose?"

A useful default: **L7 for web traffic and APIs**, because routing by path, retries and good metrics are worth a great deal. **L4 when the traffic is not HTTP**, or when you need to move enormous volumes as cheaply as possible.

Large companies use both, stacked. An L4 layer at the front spreads raw connections over a fleet of L7 proxies, and the L7 proxies do the clever part. That is the shape in the diagram.

### What L7 costs you

- **CPU and latency.** It decrypts and parses every request.
- **It can read your traffic.** It holds the TLS keys, so it is a very sensitive component.
- **It is more configuration, and configuration is where outages live.** One wrong routing rule pushed to every L7 proxy at once can take down the whole site.

### Reading the diagram

Clients hit an L4 balancer first, which splits connections between two L7 proxies. The L7 proxies read each request and send `/api` to one pool of servers and `/images` to another. Trace a request for a product photo and a request to check out, and say which boxes each touches.

### What an interviewer will push on

*"Design the load balancing for a chat app with 2 million open WebSockets."* The key observation is that connections live for hours. So: L4 in front, since holding connections cheaply matters most; a plan for uneven load after scaling, such as periodic reconnects; and a plan for deploys, since restarting a server disconnects a great many people at once, so you drain gradually and have clients reconnect after a random delay.

> **New words**
> - **L4 (transport layer):** balancing based on IP addresses and ports, without reading the content.
> - **L7 (application layer):** balancing based on the content of the request, such as the URL or headers.
> - **gRPC:** a protocol for calls between services that keeps connections open and sends many requests over each.
> - **Proxy:** a server that receives traffic and passes it on to another server.

### Check yourself

**1. You need `/video` to go to machines with GPUs and everything else to ordinary machines. L4 or L7?**
L7. The decision depends on the URL path, which L4 cannot see.

**2. After scaling a gRPC service from 4 to 12 pods behind an L4 balancer, the 8 new pods are idle. Why?**
Existing clients hold long-lived connections to the original 4, and L4 only balances when a connection is opened. Use L7 or client-side balancing, or cap connection lifetime.

**3. Name one thing an L4 balancer does better than an L7 one.**
It handles very large numbers of connections with far less CPU, and it works for protocols that are not HTTP.
