## 1
### The situation

You run a video site. All your servers are in Virginia, on the east coast of the United States. A woman in Sydney, about 15,000 km away, opens it on a Sunday evening.

A message from her laptop to your servers and a reply back takes about **200 milliseconds**. That is the round-trip time. It does not sound like much. Let us see what it does to a page.

### Count the trips

| What her browser needs to do | Round trips | Time |
|---|---|---|
| Open a TCP connection | 1 | 200 ms |
| Set up encryption (TLS 1.3) | 1 | 200 ms |
| Fetch the HTML | 1 | 200 ms |
| Fetch the stylesheet and scripts the HTML mentions | at least 1 | 200 ms |
| Fetch the thumbnails the scripts ask for | at least 1 | 200 ms |
| **Before the page looks finished** | **5 or more** | **1 second or more** |

A full second, and we have assumed your servers think for **zero** milliseconds and her connection is infinitely wide. Someone in New York, 10 ms away, gets the same page in about 50 ms.

Then she presses play. Video is delivered in small files of a few seconds each, so **every few seconds another file has to cross the Pacific.** When one is late, she sees the spinning circle.

### "Can't we make the servers faster?"

No, and this is the important idea. Light in an optical fibre travels about 200,000 km a second. Sydney to Virginia and back is 30,000 km even in a straight line, so **150 ms is the floor set by physics**, and real cables do not run in straight lines. You could replace your servers with infinitely fast ones and her page would still take a second.

When the problem is distance, there are only two fixes: **make fewer trips, or make the trips shorter.**

### The second problem: you are sending the same bytes millions of times

A new episode of a popular show comes out. A million people watch it tonight. The file they download is **identical, byte for byte**, for every one of them.

And your servers in Virginia are personally sending all million copies. The step puts a number on it: 40 Gbit/s leaving your origin, constantly. That is several servers doing nothing but pushing out the same files, plus a very large bill, because cloud providers charge for data leaving their network.

So we have two problems with one shape: **far-away users are slow, and our servers repeat themselves.** Both would be solved by having a copy of the file sitting in Sydney.

### Reading the diagram

Two users on the left, in Sydney and London, each with a long arrow all the way to one origin server in the US, labelled with the round-trip time. At the top: 200 ms RTT, 40 Gbit/s of load on the origin, and a cache hit rate of 0%.

> **New words**
> - **Round-trip time (RTT):** the time for a message to reach a server and the reply to come back.
> - **Origin:** your own server or storage, where the original copy of a file lives.
> - **Gbit/s:** gigabits per second, a measure of how much data is being sent.
> - **Egress:** data leaving your systems for the internet, which cloud providers usually charge for.

### Check yourself

**1. A user is 250 ms away and a page needs 6 sequential round trips. What is the minimum load time?**
1.5 seconds, before counting any server work or download time.

**2. Would upgrading that user's connection from 100 Mbit/s to 1 Gbit/s fix it?**
No. Bandwidth is how much fits in the pipe. The delay here is how long the pipe is.

## 2
### The idea: keep a copy near the user

A company like Cloudflare, Fastly or Akamai has already put servers in hundreds of cities, Sydney included. A **CDN** is you renting space on all of them. Each of those locations is called an **edge**, and each one is a cache.

It is the same reasoning as a supermarket. You do not drive to the farm for milk. The milk is moved once, in bulk, to a shop near you.

### Follow the first viewer in Sydney

A new episode was uploaded an hour ago. Its first file is `/v/8812/seg-0001.ts`.

1. Her player asks for the file. DNS or anycast routes the request to the **Sydney edge**, 15 ms away.
2. The edge looks in its cache. It does not have the file. **Miss.**
3. The edge fetches it from your origin in Virginia. This takes the full 200 ms and more.
4. The edge keeps a copy, and sends the file to her.

She was not helped at all. She paid the long trip.

### Now follow the second viewer

Ten seconds later, a man two suburbs away presses play on the same episode.

1. His player asks for `/v/8812/seg-0001.ts`. It reaches the Sydney edge.
2. The edge looks in its cache. **It has it.**
3. It sends the file. **15 ms.** Virginia never hears about this request.

So do the next forty thousand people in Sydney tonight.

### The numbers in this step

With a **95% hit rate**:

- 95 requests in 100 are answered at the edge, in about 15 ms instead of 200. **More than ten times faster.**
- Only 5 in 100 reach your origin. 40 Gbit/s of outgoing traffic becomes **2 Gbit/s**, a 20-fold reduction.

And London has its own edge with its own cache, doing the same thing for Londoners.

### How does her request find the Sydney edge?

Two common ways, and it is worth knowing both names:

- **DNS-based:** when her device asks for the address of `cdn.example`, the CDN's DNS looks at roughly where the question came from and answers with an edge near there.
- **Anycast:** every edge announces the *same* IP address, and the internet's routers naturally deliver her packets to a nearby one.

You do not build either. You point a hostname at the CDN and it happens.

### What makes a file a good fit

One question: **will many different people request exactly the same bytes?**

| Content | Good fit? | Why |
|---|---|---|
| Video segments of a popular show | Excellent | Millions of identical requests |
| Product photos, logos, fonts, scripts | Excellent | Same for everyone, change rarely |
| A news article for logged-out readers | Good | Same for everyone, for a minute or so |
| Search results | Poor | Millions of different queries |
| "Your order history" | **Never, in a shared cache** | Different per person, and private |

### Why the hit rate is so high

Same reason caching works anywhere: **requests are lopsided.** A site might have two million videos, and most of tonight's viewing is of a few thousand. Those sit permanently in the edge caches. The long tail misses, and that is fine.

### Reading the diagram

Each user now has a short arrow to an edge in their own city. A thinner arrow runs from each edge to the origin, labelled "miss only". At the top: RTT 15, origin load 2, hit rate 95%. Compare all three with the previous step.

### What an interviewer will push on

*"Your hit rate is 40% and you expected 95%. What do you check?"* Look at the cache key and the headers. Very common causes: a tracking parameter in the URL (`?utm_source=...`) making every URL unique, a cookie being included in the key, or the origin sending `Cache-Control: no-cache` by default.

> **New words**
> - **CDN (content delivery network):** a network of servers in many locations that serves cached copies of your content from near the user.
> - **Edge:** one of those locations.
> - **Hit / miss:** the edge had the file / it had to fetch it from the origin.
> - **Hit rate:** the share of requests answered from the cache.
> - **Anycast:** many locations announcing the same IP address, so each user reaches one of them.

### Check yourself

**1. Origin traffic is 100 Gbit/s with no CDN. You add one and get a 90% hit rate. Roughly what reaches the origin?**
About 10 Gbit/s.

**2. You put a CDN in front of a site where every page is personalised for a logged-in user. What improvement do you expect for the pages?**
Very little from caching, since no two people want the same bytes. You may still gain from shorter handshakes, and the images and scripts will benefit.

## 3
### A problem hiding in the previous step

"Each edge fetches the file once and then serves it from cache." That sounded great. Now remember that the CDN has **300 edges**.

A new episode drops at 8 pm. Within a minute, someone in each of 300 cities presses play. Each edge checks its cache. **Each edge has never seen this file.** So each edge, independently and correctly, fetches it from your origin.

Your origin receives **300 requests for the same file in one minute.** And the episode is not one file. At 6 seconds per file, a 45-minute episode is 450 files, in perhaps 5 qualities. That is 2,250 files × 300 edges: **675,000 requests to your origin**, at the exact moment your most popular content launches.

You added a cache and built a stampede.

### The fix: a cache for the caches

Put one more layer between the edges and the origin. It is called an **origin shield**, or a mid-tier cache.

```
  Sydney    London    New York   ...300 edges
     \         |         /
      \        |        /
            shield           one (or a few)
               |
            origin           your storage
```

Edges are told: **on a miss, do not go to the origin. Ask the shield.**

Now replay the launch:

1. Sydney misses and asks the shield. The shield misses too, and fetches the file from the origin.
2. London misses and asks the shield. **The shield has it.** (If Sydney's fetch is still in progress, the shield makes London wait for it and does not start a second one. That is request coalescing.)
3. New York asks the shield. It has it.
4. All 300 edges are served. **The origin was asked once.**

2,250 requests instead of 675,000.

### The numbers in this step

| | Edges only | Edges + shield |
|---|---|---|
| User's RTT | 15 ms | 15 ms |
| Hit rate overall | 95% | **98%** |
| Traffic reaching the origin | 2 Gbit/s | **0.5 Gbit/s** |

The user's experience for a cached file is unchanged. What the shield protects is **you**.

### What it costs

- A miss now has one more hop: edge, then shield, then origin. A rarely watched video gets slightly slower for its first viewer.
- You usually pay the CDN something extra for it.
- The shield should be **located near your origin**, so its own misses are cheap. A shield in Singapore for an origin in Virginia would be a poor choice.

For a large library with big launches, it is an easy yes. For a small marketing site, it hardly matters.

### "What is the origin, actually?"

For video and images, very often it is not a server at all. It is **a bucket in object storage** such as S3. An uploaded episode is cut into segments, the segments are written to the bucket, and the CDN fetches from the bucket. Your application servers never touch video bytes. That is a very standard and very good architecture, and worth drawing in an interview for any media product.

### Going one further: fill the cache before anyone asks

You know the episode launches at 8 pm. So at 7:30, request its first few minutes through the major edges yourself. When the first real viewer arrives, it is already a hit. This is called **pre-warming**, and it is standard before big scheduled events.

### Reading the diagram

Three edges on the left, all pointing at a single shield in the middle, and one thin arrow from the shield to the origin bucket labelled "once per file". That label is the whole idea.

### What an interviewer will push on

*"A live cricket final has 20 million viewers, and a new video segment appears every 4 seconds. What happens at the origin?"* Every few seconds, all edges want a file that did not exist a moment ago, so every segment is a fresh stampede. You need coalescing at both the edge and the shield, so that each new segment costs the origin about one request, and probably several shields so that no single one is overwhelmed.

> **New words**
> - **Origin shield (mid-tier cache):** a cache between the edge servers and your origin, which absorbs their misses.
> - **Request coalescing:** merging simultaneous requests for the same thing into one upstream request.
> - **Bucket:** a container for files in an object storage service.
> - **Pre-warming:** loading content into a cache before users ask for it.

### Check yourself

**1. A CDN has 200 edges and no shield. A new 1 GB file becomes popular everywhere at once. Roughly how much does the origin send?**
Around 200 GB, one copy per edge. With a shield, about 1 GB.

**2. Where should the shield be located: near your users or near your origin?**
Near the origin. Users talk to edges. The shield's job is to sit in front of the origin.

## 4
### The question a cache always raises

A CDN will happily keep a copy of your file and hand it out. So two questions decide whether it is a help or a disaster: **for how long may it keep this, and who may it give it to?**

You answer both with one HTTP header on the response: `Cache-Control`.

### Reading the header

```
Cache-Control: public, max-age=31536000, immutable
```

Word by word:

- `public`: any cache may store this and give it to anyone.
- `max-age=31536000`: it is fresh for this many seconds. That number is **one year.**
- `immutable`: it will never change, so do not even bother checking back.

And the ones you need at the other end of the scale:

- `private`: only the user's own browser may keep it. **A CDN must not.**
- `no-store`: nobody keeps it at all.
- `s-maxage=60`: shared caches such as a CDN may keep it for 60 seconds, whatever browsers do.

### What to use for what

| Response | Header | Why |
|---|---|---|
| `app.3f9a2c.js` | `public, max-age=31536000, immutable` | The name changes when the content does |
| Video segment `/v/8812/seg-0004.ts` | Same | A published segment never changes |
| News article, logged out | `public, s-maxage=60` | At most a minute out of date |
| The HTML shell of your app | `no-cache` or a very short age | It points at the newest scripts |
| `/api/my/orders` | `private, no-store` | **It belongs to one person** |

(`no-cache`, confusingly, means "you may store it, but check with me before each use". `no-store` is the one that means do not keep it.)

### How do you change something cached for a year?

This looks like a contradiction. You cached `app.js` for a year, and today you found a bug in it.

The answer: **you never change that file. You publish a new one with a new name.**

```html
<!-- yesterday -->
<script src="/app.3f9a2c.js"></script>

<!-- today, after the fix -->
<script src="/app.b71e08.js"></script>
```

The `3f9a2c` is a fingerprint computed from the file's contents. Change one character of the code and the build produces a different name. To the CDN, `app.b71e08.js` is a file it has never seen, so it fetches it immediately. The old one sits harmlessly until it falls out.

This is called a **versioned URL**, and every modern front-end build tool does it for you. It gives you both things at once: cache for ever, and deploy instantly.

### "Why not just purge the CDN?"

CDNs do have a purge button. It is a poor primary strategy:

- It takes time to reach hundreds of locations.
- It does nothing about copies already in **users' browsers**.
- Right after a big purge, everything misses at once and your origin takes the full load.

Keep purging for emergencies, such as taking down something that should never have been published.

### The disaster worth knowing by heart

Someone wants the dashboard to load faster, and adds `Cache-Control: public, max-age=300` to all responses. Now:

1. Priya opens `/dashboard`. The CDN misses, fetches the page **rendered for Priya**, with her name, address and last order, and stores it under the URL `/dashboard`.
2. Rahul opens `/dashboard` a minute later.
3. The CDN has `/dashboard`. **Hit. It sends Rahul Priya's page.**

Nothing was hacked. No error was logged. You have a serious data breach caused by one header, and variants of this have happened at real companies. The URL is the same for both people and the contents are not.

The rule: **anything behind a login defaults to `private` or `no-store`, and you opt individual responses into shared caching deliberately.**

### Reading the diagram

Two columns: things you cache for ever, and things you cache briefly or not at all. Try sorting these in your head before reading the labels: a company logo, a bank balance, a font file, a shopping cart, episode 3 of a show.

### What an interviewer will push on

*"After a deploy, some users get a blank page for ten minutes."* Think about mismatched versions: they have new HTML pointing at a script that is not on the CDN yet, or cached HTML pointing at a script you deleted. The fixes: upload new assets before the HTML that references them, and keep old assets around for a while after a deploy.

> **New words**
> - **Cache-Control:** the HTTP header that tells browsers and CDNs whether and for how long they may cache a response.
> - **Versioned (fingerprinted) URL:** a file URL containing a hash of the file's contents, so new content gets a new URL.
> - **Purge:** instruct a CDN to delete its cached copies of something.
> - **Cache key:** what the cache uses to decide two requests are for the same thing. By default, mostly the URL.

### Check yourself

**1. You ship a new logo under the same filename, `/logo.png`, which was cached for a year. What do users see?**
The old logo, potentially for a year. Give the new file a new name.

**2. Which header for `/api/me`, which returns the logged-in user's profile?**
`private, no-store`. It is personal and must not be kept by a shared cache.

## 5
### Once everyone's traffic passes through a server near them...

So far the edge has been a box of cached files. But notice the position it is in: **every request from a user reaches it first**, a few milliseconds from that user, before it reaches you. A server in that position can do several other useful things.

### 1. Make even uncacheable requests faster

Take a request that can never be cached: "add this to my cart". It has to reach Virginia. You might think the CDN is useless here. Count the round trips for the woman in Sydney, on a new connection.

**Without a CDN:**

- TCP handshake with Virginia: 200 ms
- TLS handshake with Virginia: 200 ms
- The request and response: 200 ms
- **Total: 600 ms**

**With the edge in front:**

- TCP handshake with the Sydney edge: 15 ms
- TLS handshake with the Sydney edge: 15 ms
- The edge forwards the request over a connection to Virginia that **it already has open**: 200 ms
- **Total: about 230 ms**

Nothing was cached and it is more than twice as fast, because the handshakes happened locally. The long trip was made once instead of three times.

### 2. Absorb attacks

Someone points a botnet at your site and sends 5 million requests a second. If that arrives at your servers, you are offline in seconds. It does not arrive at your servers. **It arrives at hundreds of edge locations whose combined capacity is enormous**, each taking the share from bots near it, and most of it is dropped there.

This protection is one of the main reasons companies put a CDN in front of sites that have hardly any cacheable content at all. It only works if attackers cannot go around it, so **your origin should accept traffic only from the CDN.**

### 3. Filter bad requests

A **web application firewall** (WAF) runs rules at the edge: block requests that look like SQL injection, block a list of abusive addresses, challenge clients that behave like scrapers. It is useful as a first layer. It is not a substitute for writing safe code.

### 4. Run a little code

CDNs let you run small functions at the edge. Good uses are things that are **quick and need little or no data**:

```javascript
export default function handle(request) {
  const url = new URL(request.url);
  if (url.pathname === "/" &&
      request.country === "DE") {
    return Response.redirect(url + "de/", 302);
  }
  return fetch(request);   // everything else as usual
}
```

Redirects by country, assigning a user to an A/B test, rejecting requests with no auth token. A bad use is anything that needs to query your main database, because then the function in Sydney makes several trips to Virginia and you have made it slower.

### What it costs and what can go wrong

- **A dependency in front of everything.** When a major CDN has a bad hour, thousands of well-known sites go down together. Some companies use two.
- **Another place for configuration mistakes**, and these apply globally within seconds.
- **Harder debugging.** "Is it cached? At which edge? With which headers?" becomes part of every investigation. Learn to read the CDN's cache status response header.
- **The CDN can see your traffic**, since it terminates TLS. That is a trust and compliance decision.

### A summary you can say in thirty seconds

> "I'd put a CDN in front. Static assets get fingerprinted names and are cached for a year, video goes through an origin shield backed by object storage, and anything personalised is marked private. Even for the uncached API calls it helps, because TLS terminates near the user, and it gives us DDoS protection."

That is a complete, senior answer to "how would you use a CDN here?".

### Reading the diagram

Users make a short hop to the edge, and the edge talks to your API over a warm, already-open connection. There is no cache in this picture at all, deliberately: these benefits do not depend on one.

### What an interviewer will push on

*"Would you put a CDN in front of an internal API that only your own servers call?"* No. The benefits come from being close to far-away users and from shielding you from the public internet. Servers in the same data centre have neither problem, and you would be adding a hop.

> **New words**
> - **DDoS:** distributed denial of service. Flooding a service with traffic from many machines to take it offline.
> - **WAF:** web application firewall. Rules that inspect HTTP requests and block suspicious ones.
> - **Edge function:** a small piece of your code that runs on the CDN's servers.
> - **Warm connection:** a connection that is already open, so no handshake is needed.

### Check yourself

**1. An API response can never be cached. Can a CDN still make it faster for a user 200 ms away?**
Yes. The TCP and TLS handshakes finish with a nearby edge, which forwards over an open connection, saving roughly two long round trips on a new connection.

**2. You enabled DDoS protection at the CDN, and an attack still took the site down. Name a likely reason.**
The origin's own address is reachable from the internet, so the attackers bypassed the CDN. Allow traffic to the origin only from the CDN.

**3. Good or bad candidate for an edge function: rendering a page that needs five database queries?**
Bad. The function is far from the database, so each query is a long round trip. Keep that work next to the data.
