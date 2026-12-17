## 1
### The twenty-line version

A search engine can only find pages it has already downloaded. The program that goes out and downloads them is a **web crawler**, and its core idea fits on a screen:

```python
queue = ["https://example.org/"]
seen = set(queue)

while queue:
    url = queue.pop(0)
    html = requests.get(url).text
    save(url, html)

    for link in extract_links(html, base=url):
        if link not in seen:
            seen.add(link)
            queue.append(link)
```

*Take a URL, download the page, find the links in it, add the ones you have not seen and repeat.* It is a breadth-first search over a graph in which pages are nodes and links are edges.

It genuinely works. Run it and it will crawl. **The whole interview question is what happens to each of those lines when the graph is the internet.**

### Interrogate the twenty lines

It is a good exercise to read them with scale in mind, because each problem is a later step:

| Line | At a billion pages |
|---|---|
| `queue = [...]` | **Billions of URLs do not fit in memory**, and they are not equally important. *Step 2* |
| `requests.get(url)` | We may hit one small website **with hundreds of requests a second and take it down.** And were we allowed to fetch this? *Step 3* |
| `save(url, html)` | A hundred terabytes. Where? *Step 4* |
| `seen = set()` | Ten billion URLs as strings is **around a terabyte of RAM.** And different URLs can be the same page. *Step 5* |
| `while queue:` | **It may never end**, because some sites generate new links for ever. *Step 6* |
| One loop, one machine | Too slow by orders of magnitude. *Step 8* |

### Scope

Pin down what is being built:

- Crawl **about 1 billion pages a month**, HTML only
- Store the pages for an indexer to use later
- **Be polite** to websites
- Revisit pages, because they change
- Out of scope: the search index and ranking, and rendering JavaScript, which is worth mentioning as a large extra cost

### Do the arithmetic

It takes a minute and it changes how the problem feels.

```
pages per second
  1,000,000,000 / (30 × 86,400)      ≈  400 pages/s

bandwidth
  400 × 100 KB per page              ≈  40 MB/s

storage
  1B × 100 KB                        =  100 TB a month
  compressed about 4:1               ≈  25 TB a month

requests in flight
  400/s × 2 s per fetch              ≈  800 at once
```

Read the results:

- **400 pages a second is not a large number.** A handful of machines can download that. This is not primarily a throughput problem
- **800 fetches in flight, almost all of them waiting on the network.** So the fetchers should be asynchronous, and CPU is not the constraint
- **Storage is large and simple.** Object storage
- The hard parts will therefore be **deciding what to fetch, being polite and not doing the same work twice.** That is a useful thing to conclude out loud in minute five

### Where does it start?

With **seed URLs**: a list of well-known, well-linked pages, from which most of the web is reachable in a few hops. And with **sitemaps**, the XML files that many sites publish listing their own pages, which is the site telling you what to crawl.

### The shape of the system

The twenty lines, pulled apart into components:

```
         ┌─────────────────────────────────┐
         ▼                                 │ new URLs
  URL frontier ──▶ fetchers ──▶ page store ──▶ parser + dedupe
  (what next?)     (download)   (save)        (find links)
```

It is a loop. Each box will scale and fail differently, which is why they are separate. The rest of the lesson goes around it.

### Reading the diagram

Seeds and sitemaps feed a **URL frontier**, which is the grown-up name for `queue`. It feeds fetchers, labelled with two things they will need, a robots cache and a DNS cache, and the fetchers talk to websites over an arrow labelled **polite.** That one word will turn out to shape the architecture more than any other.

### What an interviewer will push on

*"Design a web crawler."* Sketch the loop in thirty seconds, do the arithmetic and then say where the difficulty is: scheduling politely per host, deduplicating URLs and content and avoiding traps. It shows you are not going to spend the hour on download throughput.

> **New words**
> - **Crawler:** a program that systematically downloads web pages by following links.
> - **Seed URL:** a starting address for a crawl.
> - **URL frontier:** the collection of URLs waiting to be fetched, and the logic that decides their order.
> - **Sitemap:** a file in which a website lists its own pages for crawlers.

### Check yourself

**1. You must crawl 2.6 billion pages in 30 days. Roughly how many pages a second is that?**
About 1,000.

**2. Why are asynchronous fetchers a natural fit?**
A fetch spends nearly all its time waiting for a remote server. Asynchronous code keeps hundreds in flight without a thread for each.

## 2
### Which page next?

We have a huge pile of URLs waiting to be fetched, and can fetch 400 a second. **At that rate, a backlog of 5 billion URLs takes five months.** So the order matters enormously: whatever is at the back may effectively never be crawled.

The component that decides is the **frontier.**

### Why a plain queue is the wrong answer

First-in, first-out has two separate problems, and they need separate fixes.

**Problem 1: not all pages are worth the same.** In a FIFO, the front page of a national newspaper waits behind 40,000 pages of a defunct forum that happened to be discovered first.

**Problem 2: URLs arrive in clumps by site.** Parse one page from a big encyclopaedia and you get 300 links, **all on the same host.** In a FIFO they sit next to each other, so the fetchers take 300 in a row and **hammer that one server**, while a million other sites wait.

The first is about **priority.** The second is about **politeness.** One structure handles both, and it has two layers.

### Layer 1: by importance

When a URL is discovered, give it a score and put it into one of a few priority queues. Cheap signals go a long way:

| Signal | Suggests |
|---|---|
| Many other sites link to it | **Important** |
| It is a home page or near the top of a site | Important |
| It is listed in a sitemap as recently changed | **Fetch soon** |
| It is 9 links deep in a site nobody links to | **Low** |
| Last three visits found it unchanged | Low for now |

```
high     nytimes.example/          gov.example/budget
medium   blog.example/post/77
low      oldforum.example/t/88123?page=41
```

The frontier draws mostly from `high`, some from `medium` and a trickle from `low`, so low priority is slow and not starved.

### Layer 2: by host

URLs drawn from the priority queues are then placed into **one queue per website host.**

```
en.wiki.example     [ /Tea, /Rice, /Salt, … 1,412 more ]
blog.example        [ /post/77 ]
nytimes.example     [ /, /world, /tech ]
shop.example        [ /sale ]
```

And alongside them, a small record per host: **the earliest time we are allowed to contact it again.**

```
en.wiki.example     next allowed at 10:41:07.5
blog.example        next allowed at 10:41:06.9
nytimes.example     next allowed at 10:41:06.2   ← ready now
```

### How a fetcher gets work

It asks: **which host is ready?** A min-heap ordered by "next allowed at" answers that instantly.

```python
def next_url():
    ready_at, host = heapq.heappop(hosts)
    wait_until(ready_at)
    return host, queues[host].popleft()

def done(host, fetch_seconds):
    delay = max(1.0, 10 * fetch_seconds)
    if queues[host]:
        heapq.heappush(hosts, (now() + delay, host))
```

Read the two functions together. **A host that has just been contacted is not in the heap at all** until its fetch finishes, so there is never more than one request to it in progress. And when it goes back in, it is with a delay.

The delay itself is a nice heuristic: **a multiple of how long the last fetch took.** A fast server that answered in 100 ms is revisited after a second. A struggling one that took 5 seconds is left alone for 50. **The crawler backs off automatically from sites that are having a bad day.**

So the 300 encyclopaedia links are no longer a problem. They sit in one host queue and drain at that host's pace, while fetchers work on other hosts.

### It does not fit in memory

Billions of URLs at 100 bytes each is hundreds of gigabytes. **The frontier lives on disk**, with the front of each active queue held in memory. An embedded key-value store such as RocksDB, or a partitioned log, does the job.

And it must be **durable.** If the process restarts and the frontier is gone, so are weeks of discovery.

### Reading the diagram

The boxes are unchanged and the frontier box now has an inside. Draw it in your head: priority queues on top, host queues underneath and a clock for each host. Then ask it a question: *a fetcher is free and the best URL in the system belongs to a host we contacted 200 ms ago. What does the fetcher get?*

(Something else, from a host that is ready.)

### What an interviewer will push on

*"How does the crawler decide what to fetch next?"* A two-level frontier: priority queues by importance feeding per-host queues, with a heap of hosts keyed by the next time each may be contacted. It gives priority and politeness at once.

> **New words**
> - **Priority queue:** a queue from which items are taken in order of importance and not of arrival.
> - **Min-heap:** a data structure that returns the smallest element efficiently.
> - **Starvation:** some work never being done because other work is always preferred.

### Check yourself

**1. Why keep a separate queue for each host?**
So that the delay between requests to the same site can be enforced, and a large number of URLs from one site cannot occupy all the fetchers.

**2. A host took 3 seconds to respond to the last request and the delay is 10 × the fetch time. When may it be contacted again?**
After 30 seconds.

## 3
### You are a guest

Picture a small bakery's website, running on the cheapest hosting plan there is. It comfortably serves its forty visitors a day.

Our crawler discovers it has 3,000 pages, because of a calendar and some product filters, and with 800 fetchers available it requests **all of them in ten seconds.**

**The bakery's site goes down.** It stays down over the weekend. Orders for a wedding cake go unanswered. On Monday their nephew looks at the logs and sees our name.

Done to many sites, this is indistinguishable from a denial of service attack. So **politeness is a functional requirement of a crawler**, and there are three parts to it.

### Part 1: ask what is allowed

Websites publish their wishes in a file at a well-known address: `/robots.txt`.

```
# https://bakery.example/robots.txt

User-agent: *
Disallow: /checkout/
Disallow: /admin/
Disallow: /calendar/

User-agent: greedybot
Disallow: /

Sitemap: https://bakery.example/sitemap.xml
```

It reads naturally. *All crawlers: stay out of checkout, admin and the calendar. A crawler called greedybot: stay out entirely. Here is a list of our real pages.*

Before fetching anything from a host, the crawler fetches this file, caches it for up to a day and checks each URL against it. Python has the parser built in:

```python
from urllib.robotparser import RobotFileParser

rp = RobotFileParser("https://bakery.example/robots.txt")
rp.read()

rp.can_fetch("MyCrawler", "https://bakery.example/cakes")
# True
rp.can_fetch("MyCrawler", "https://bakery.example/calendar/2031")
# False
```

robots.txt is a convention, standardised as RFC 9309. **Nothing technically forces a crawler to obey it.** A legitimate one does.

### Part 2: go slowly

Permission to fetch a page is not permission to fetch 800 at once. The rules from the previous step implement the manners:

- **One request at a time** to any host
- **A delay between requests**, typically a second or more, longer if the site is slow
- **Back off hard on 429 and 503**, which are the site saying "please stop", and honour `Retry-After`

### Part 3: say who you are

Send an honest `User-Agent`, with a URL where a site owner can read what the crawler is and how to reach you:

```
User-Agent: ExampleSearchBot/1.0 (+https://search.example/bot)
```

The nephew on Monday can now write "please slow down" to a person, and not block you.

### Why partitioning by host makes this easy

The callout points at an architectural decision worth seeing. Suppose we have 20 crawler machines and URLs are spread across them at random. To keep "one request per second to bakery.example", **all 20 would have to coordinate on every request**, through some shared lock or counter.

Instead, **assign each host to exactly one machine**, by hashing the hostname.

```
hash("bakery.example") % 20  = 7    → machine 7
hash("en.wiki.example") % 20 = 13   → machine 13
```

Every URL on the bakery's site goes to machine 7. **So the bakery's rate limit is a variable in machine 7's memory.** So is its cached robots.txt. No coordination at all. This is a good general pattern: **partition so that the thing you need to be consistent about lives in one place.**

### The bottleneck nobody predicts: DNS

The other half of the callout. Before connecting to `bakery.example`, a machine must resolve the name to an IP address. That is a network call, typically **tens of milliseconds and sometimes much more**, and many standard libraries perform it as a **blocking** call.

At 400 pages a second across millions of hosts, first versions of crawlers often find that their fetchers spend a large share of their time waiting on DNS, or that the resolver they are using starts refusing them. So:

- **Cache lookups**, respecting their TTL within reason
- Use an **asynchronous resolver**
- Run a **local caching resolver** next to the fetchers

It is a small detail, and mentioning it unprompted suggests you have run one of these.

### A word on what you keep

Being allowed to fetch a page is a different question from being allowed to use its content for anything you like. Copyright, terms of service and personal data law apply to what is stored and how it is used. In an interview, one sentence acknowledging it is enough, and it is a sentence worth having.

### Reading the diagram

Look at the fetchers' label, **robots · DNS cache**, and at the word on the arrow to the websites, **polite.** All three now mean something. Trace one URL from the frontier to the bakery and name the checks it passes on the way.

### What an interviewer will push on

*"How do you avoid overloading websites?"* Obey robots.txt, allow one request per host at a time with a delay that adapts to response times, back off on 429 and 503 and partition hosts across machines so each host's limit is enforced locally. Add DNS caching if asked about bottlenecks.

> **New words**
> - **robots.txt:** a file in which a website states which paths crawlers may and may not fetch.
> - **User-Agent:** an HTTP header identifying the client software making a request.
> - **DNS resolution:** looking up the IP address for a hostname.

### Check yourself

**1. Why assign all URLs of one host to the same crawler machine?**
The per-host rate limit and robots rules can then be kept in that machine's memory, with no coordination between machines.

**2. A site begins answering 503 with `Retry-After: 120`. What should the crawler do?**
Stop requesting from that host for at least two minutes, and resume slowly.

## 4
### Where do the pages go?

A fetcher has the bakery's home page: 84 KB of HTML and some headers. Two things must happen to it. **It must be kept**, and **its links must be found.** They are done by different components, and the order is deliberate.

### Save first, parse second

The tempting version does both in the fetcher:

```python
html = fetch(url)
links = extract_links(html)
frontier.add(links)
```

Consider what happens when, three weeks in, you discover that the link extractor had a bug and **ignored every link inside a `<nav>` element.** You want to rerun it over what you crawled. **The HTML is gone.** The only way to fix it is to download a billion pages again, which takes a month and bothers millions of websites twice.

So: **store the raw response, exactly as received, and parse from the store.**

```
fetchers ──▶ page store ──▶ parsers ──▶ new URLs ──▶ frontier
             (raw, safe)    (rerunnable)
```

Fetching is expensive, slow and imposes on other people. Parsing is cheap and local. **Put a durable boundary between them**, and every later mistake in processing can be fixed by reprocessing.

### How to store a hundred terabytes

At 400 pages a second, one file per page is a bad idea: it would be a billion small objects a month, and object stores and filesystems are both unhappy with that.

The standard approach is to **append many pages into large files**, compressed, and keep a small index of where each one is.

```
crawl/2026-12-17/part-00881.warc.gz      1 GB, ~40,000 pages

index
url_hash    file         offset      length
9f2a81…     part-00881   44,120,331  21,480
```

To read one page back: look up the hash, do one ranged read. To process everything: stream the files. There is a standard format for this, **WARC**, used by the Internet Archive and by Common Crawl, and naming it is a small plus.

What to keep with each page: the URL, **the final URL after redirects**, fetch time, status code, response headers and the body.

### Then parse

Parser workers read newly stored pages and do a few things:

1. **Extract links** from `<a href>`
2. **Resolve them** against the page's URL, since most are relative
3. **Clean them** and drop what we do not want, such as `mailto:`
4. **Check whether we have seen them.** That is step 5
5. **Send the new ones to the frontier**

```python
from urllib.parse import urljoin, urldefrag, urlsplit

def extract(page):
    for a in page.soup.find_all("a", href=True):
        url, _ = urldefrag(urljoin(page.final_url, a["href"]))
        if urlsplit(url).scheme in ("http", "https"):
            yield url
```

Two details in there cause real bugs if missed. It joins against **`final_url`**, because after a redirect, relative links are relative to where we ended up. And `urldefrag` removes the `#section` part, since `page#reviews` and `page#top` are the same download.

### It is a loop, so mind the fan-out

One page yields perhaps 50 links. **The output of this stage is 50 times its input.** At 400 pages a second, that is 20,000 URLs a second into dedupe and the frontier, the great majority already known.

This shapes two things: the seen-check must be very cheap, and **the parsers need backpressure.** If the frontier is falling behind, parsing can slow down, because the pages are safely in the store and will wait.

### Treat the input as hostile

Everything being parsed was written by strangers. So:

- **Cap the size** of a response, say 10 MB. Some URLs stream for ever
- **Cap the decompressed size**, since a 1 MB gzip file can expand to gigabytes
- **Set a time limit** on parsing
- **Check the content type.** A link ending in `.html` may be a 4 GB video
- Run parsers isolated, so a crash in an HTML library takes down one worker and nothing else

### Other consumers

A last benefit of the store in the middle. The search indexer wants these pages. So might a team building a language detector, or a spam classifier. **They read the same store, at their own pace, and the crawler never knows they exist.**

### Reading the diagram

Two new boxes close the loop: **page store, compressed**, and **parser + dedupe**, with an arrow from the parser back to the frontier labelled *new URLs*. Trace the bakery's home page around the loop once: out of the frontier as one URL, and back into it as fifty.

### What an interviewer will push on

*"Why not parse links directly in the fetcher?"* Separating them with durable storage means fetching and parsing scale independently and, more importantly, pages can be reprocessed after a parser bug or for a new use without crawling again.

> **New words**
> - **WARC:** Web ARChive. A standard file format storing many fetched web responses together.
> - **Relative URL:** a link given relative to the page it appears on, such as `../cakes`.
> - **Fragment:** the part of a URL after `#`, which points within a page and is not sent to the server.

### Check yourself

**1. A bug in link extraction is found after a month of crawling. What makes the fix cheap?**
The raw pages were stored. The fixed parser is rerun over the stored pages without downloading anything.

**2. A page was requested at `/menu` and redirected to `/food/`. It contains a link to `cakes`. What URL should be added?**
`/food/cakes`. Relative links resolve against the final URL after redirects.

## 5
### Most of what we find, we already have

Every page on the bakery's site links to its home page. Every page of a news site links to the same forty sections. **The overwhelming majority of links a crawler extracts point at URLs it has seen before.** Without deduplication, the frontier fills with copies and the crawler fetches the same pages for ever.

There are three separate questions here, and they are solved differently.

### Question 1: is this the same URL, written differently?

All of these fetch the same page:

```
https://Bakery.example/cakes
https://bakery.example:443/cakes
https://bakery.example/cakes#reviews
https://bakery.example/./cakes
https://bakery.example/cakes?utm_source=newsletter
```

A set of strings sees five different URLs. So before anything else, **normalise**: rewrite each into one canonical form.

```python
TRACKING = {"utm_source", "utm_medium", "utm_campaign",
            "fbclid", "gclid"}

def normalise(url: str) -> str:
    p = urlsplit(url)
    host = p.hostname.lower()
    query = sorted((k, v) for k, v in parse_qsl(p.query)
                   if k not in TRACKING)
    path = posixpath.normpath(p.path or "/")
    return urlunsplit((p.scheme, host, path,
                       urlencode(query), ""))
```

*Lowercase the host, drop the default port and the fragment, resolve dots, remove tracking parameters and sort the rest.* All five become one.

Be conservative: paths are case-sensitive, and some query parameters matter a great deal. `?id=7` and `?id=8` are different pages.

### Question 2: have we seen this URL before?

Now it is a set membership test. The difficulty is size.

> 10 billion URLs × ~100 bytes = **1 terabyte**

and it is queried 20,000 times a second. A terabyte of RAM is expensive. A disk lookup for every one of those queries is slow.

The tool for this is a **Bloom filter**, and the idea is worth understanding. It is an array of bits. To add a URL, hash it several ways and **set those few bits to 1.** To check a URL, hash it the same ways and **look at those bits.**

```
add "bakery.example/cakes"   → set bits 3, 9, 14

 0 0 0 1 0 0 0 0 0 1 0 0 0 0 1 0
       ▲           ▲         ▲

check "bakery.example/cakes" → bits 3, 9, 14 all 1  → probably seen
check "bakery.example/pies"  → bits 3, 6, 11 not all 1 → definitely new
```

It can give two answers:

- **"Definitely not seen."** Always right
- **"Probably seen."** Occasionally wrong, because other URLs happened to set those bits

At a 1% false positive rate it needs about **10 bits per URL**, so 10 billion URLs take **about 12 GB instead of a terabyte.** It fits in memory.

Now decide what a wrong answer costs. A false "probably seen" means **we skip a page we have never fetched.** Two ways to live with that:

- Accept it. Missing a small fraction of pages may be fine, and they are often found again by another route
- **Use the filter in front of a real store.** "Definitely new" skips the disk. "Probably seen" is confirmed with an exact lookup

And since hosts are assigned to machines, **each machine holds the filter for its own hosts.**

### Question 3: is this the same content, at a different URL?

Two URLs can be genuinely different and serve identical pages: `/cakes` and `/products?category=cakes`. Or a thousand sites republish the same press release. Indexing all of them wastes storage and fills search results with duplicates.

**Exact copies** are easy: hash the body and keep a set of hashes.

**Near copies** are the interesting case. The same article with a different date in the footer has a completely different SHA-256, because cryptographic hashes are designed so that one changed byte changes everything.

For this there is a family of hashes with the opposite property. **SimHash** produces a 64-bit fingerprint such that **similar documents get fingerprints that differ in only a few bits.**

```
article, Monday's footer    1011 0110 1101 0010 …
article, Tuesday's footer   1011 0110 1101 0110 …   1 bit differs → duplicate
a recipe for dal            0100 1001 0011 1101 …   31 bits differ → different
```

Comparing two fingerprints is an XOR and a count of the set bits. Google has described using this technique for crawling at scale.

### Where each check sits

```
link found
   │
   ├─ normalise                        before anything
   ├─ URL seen?  (Bloom filter)        before queueing
   │
 fetch
   │
   └─ content seen?  (hash / SimHash)  before indexing
```

The order follows from cost: **URL checks prevent a download. Content checks can only happen after one.**

### Reading the diagram

The parser box has carried the answer since the previous step: **parser + dedupe, Bloom filter · SimHash.** Match each of the two names to its question. Then ask which of the three problems neither of them solves by itself. (Writing the same URL differently, which is normalisation.)

### What an interviewer will push on

*"How do you check whether a URL has been crawled when there are 10 billion of them?"* Normalise it, then check a Bloom filter, about 10 bits per URL for a 1% false positive rate, backed by an exact store if misses are unacceptable. If asked about duplicate content, separate it from duplicate URLs and mention SimHash.

> **New words**
> - **URL normalisation:** rewriting equivalent URLs into a single canonical form.
> - **Bloom filter:** a compact probabilistic set that can say "definitely not present" or "probably present".
> - **SimHash:** a fingerprint in which similar documents produce values differing in few bits.

### Check yourself

**1. A Bloom filter says a URL is not present. Can it be wrong?**
No. It can produce false positives and never false negatives.

**2. Two pages are identical except for a "generated at" timestamp. Will a SHA-256 of the body catch them as duplicates?**
No. Any changed byte changes the hash completely. A near-duplicate fingerprint such as SimHash would.

## 6
### Pages that never end

The crawler is running nicely. Then someone notices that for three days, one machine has been fetching pages from a village hall's website. **It has downloaded 4 million of them.** The village has 600 residents.

The website has a bookings calendar. Each month's page has a link: **next month.** Our crawler is currently reading the availability of the badminton court for **August of the year 335,000.**

### Spider traps

Nobody did this on purpose. A program generated a page for any date it was asked for. Each URL is new, so dedupe passes it, and each contains a link to another new URL. **The set of URLs on that site is infinite.**

The same shape appears all over the web:

| Trap | Why it is endless |
|---|---|
| Calendars | There is always a next month |
| Product filters | `?colour=red&size=m&sort=price&page=2`, in every combination |
| Search result pages | Any query is a page |
| Session ids in links | `?sid=8fk2`, different on every visit |
| Broken relative links | `/a/b/a/b/a/b/a/…` |
| Deliberate traps | Pages generated to catch badly behaved bots |

You cannot detect "this is infinite" in general. **So you bound it.**

### Budgets and limits

A few blunt rules handle almost all of it.

```python
def should_enqueue(url, depth, host):
    if depth > 15:                              # too deep
        return False
    if len(url) > 500:                          # suspiciously long
        return False
    if repeated_segments(url) > 3:              # /a/b/a/b/a/b
        return False
    if host.pages_this_month >= host.budget:    # had its share
        return False
    return True
```

The last one is the most important. **Every host gets a budget of pages**, proportional to how much it seems to matter. A major encyclopaedia may get millions. A village hall gets 5,000. Whatever trap it contains, **the damage is capped at 5,000 fetches.**

On top of that, soft signals: if the last 500 pages from a site were near-identical by SimHash, stop going deeper there. And humans keep a list of known bad patterns.

### The crawl is never finished

The second half of the step. Suppose we have fetched everything worth fetching. **By next week it is out of date.** The bakery added a Christmas menu. The newspaper has changed its front page four hundred times.

So a crawler also decides **when to come back**, and it cannot revisit everything constantly. At 400 fetches a second, a full pass over a billion pages is a month.

The insight is that **pages change at wildly different rates, and you can learn each page's rate by visiting it.**

```python
def next_visit(page, changed: bool):
    if changed:
        page.interval = max(MIN, page.interval / 2)
    else:
        page.interval = min(MAX, page.interval * 1.5)
    return now() + page.interval
```

*It had changed: come back twice as soon. It had not: wait half as long again.* Run it on three pages for a few months and they sort themselves:

| Page | Settles at roughly |
|---|---|
| A newspaper's front page | **Every 10 minutes** |
| The bakery's menu | Every week or two |
| A university thesis from 2009 | **Every six months** |

No configuration, and fetches go where freshness is to be gained.

### Make revisits cheap

HTTP has a feature made for this. When we fetched the page before, the server may have sent an `ETag`, a version tag. On the next visit we send it back:

```http
GET /menu HTTP/1.1
If-None-Match: "8fk2a1"

HTTP/1.1 304 Not Modified
```

**304, with no body.** The server spent almost nothing, we downloaded almost nothing and we learned that the page has not changed. `If-Modified-Since` does the same with a date.

### Do the arithmetic in front of them

The callout on this step asks for it: **a billion pages a month is about 400 per second.** It is worth practising, because producing it on demand reframes the discussion:

```
1,000,000,000 pages
÷ 30 days       ≈ 33 million a day
÷ 86,400 s      ≈ 400 a second
```

And then the follow-on: if 40% of that capacity is revisits, **we discover about 240 new pages a second**, and that split between fresh and new is a knob the business owns.

### Reading the diagram

A new box on the right: **to indexing.** The crawler's output leaves the loop here. And notice an arrow that is implied and worth imagining: from the store back to the frontier, saying *this page is due again.* Trace the village hall through the diagram and say which rule finally stops it.

### What an interviewer will push on

*"How do you stop the crawler getting stuck in an infinite site?"* Depth and URL-length limits, a per-host page budget and detection of repetitive patterns or near-duplicate content. Then add recrawl scheduling: adjust each page's revisit interval by whether it changed, and use conditional requests.

> **New words**
> - **Spider trap:** a set of pages that generates an effectively unlimited number of distinct URLs.
> - **Crawl budget:** the number of pages a crawler is willing to fetch from one site in a period.
> - **Conditional request:** an HTTP request that asks for the content only if it has changed, answered with 304 if not.

### Check yourself

**1. A page has been unchanged on its last six visits. What should happen to its revisit interval?**
It should have grown, for example by half again each time, so the page is visited much less often.

**2. Why doesn't URL deduplication protect against a calendar trap?**
Every month's URL is genuinely new. A depth limit or per-host budget is what stops it.

## 7
### Before every fetch, a few questions

We covered robots.txt as manners. This step returns to it as a **component with failure modes**, and then adds the security problem that candidates almost never raise and interviewers are delighted to hear.

### robots.txt, done properly

The rules are fetched per host and cached. The interesting part is the edge cases: **what if fetching robots.txt itself fails?**

| Fetching `/robots.txt` returned | Meaning | The crawler should |
|---|---|---|
| **200** with rules | The site's wishes | Follow them |
| **404** | There is no file | Crawl, politely. No restrictions were stated |
| **500, 503** | **The site is unwell** | **Not crawl it for now.** Retry the file later |
| **Timeout** | Unknown, probably unwell | **Not crawl it for now** |
| 429 | Too many requests | Back off |

Look at the difference between the second row and the third. It is easy to write code that treats both as "no rules found", **and that code responds to a website being overloaded by crawling it with no restrictions at all**, including the paths it asked us never to touch. The callout puts it in one line: **errors mean slow down, not go ahead.** RFC 9309 says much the same for server errors.

```python
async def rules_for(host):
    cached = robots_cache.get(host)
    if cached and not cached.stale:
        return cached

    res = await fetch(f"https://{host}/robots.txt", timeout=10)
    if res.status == 200:
        return robots_cache.put(host, parse(res.body))
    if res.status == 404:
        return robots_cache.put(host, ALLOW_ALL)

    if cached:
        return cached               # keep the old rules
    raise HostUnavailable(host)     # try this host later
```

Note the second-to-last branch: **if we have yesterday's rules and today's fetch fails, keep using yesterday's.**

### Now, the security problem

Think about what a crawler is, from a certain angle. **It is a program inside our network that makes HTTP requests to whatever URL a stranger tells it to.**

So a stranger writes a web page containing this link:

```html
<a href="http://169.254.169.254/latest/meta-data/iam/security-credentials/">
  our summer menu
</a>
```

That address is special. On major cloud providers, **`169.254.169.254` is the metadata service**, which answers requests from the machine itself, and among its answers can be **temporary credentials for our cloud account.**

Our crawler extracts the link, queues it, fetches it from inside our network, **receives our credentials, stores them as a web page and hands them to the search indexer.** They may end up searchable.

The same trick reaches `http://10.0.3.7:9200/`, an internal database, or `http://localhost:8080/admin`. This is **server-side request forgery**, SSRF, and a crawler is about the most natural victim of it that exists.

### Defending against it

**Refuse to connect to private addresses.** And the details matter, because the naive version is bypassable.

```python
import ipaddress, socket

def safe_ip(host: str) -> str:
    infos = socket.getaddrinfo(host, None)
    ips = {ipaddress.ip_address(i[4][0]) for i in infos}
    for ip in ips:
        if not ip.is_global:
            raise Blocked(f"{host} -> {ip}")
    return str(next(iter(ips)))
```

Three traps in the obvious implementation, each handled on purpose:

- **Checking the URL string is not enough.** `http://innocent.example/` can have a DNS record pointing at `10.0.3.7`. **Check the resolved address**
- **Checking and then connecting by name is not enough.** The attacker's DNS can answer with a public address for your check and a private one a moment later, for your connection. This is DNS rebinding. **Connect to the exact IP you checked**
- **Checking the first URL is not enough.** A public page can answer `302 Location: http://169.254.169.254/`. **Disable automatic redirects, and run the same check on every hop.** That is the second line of the callout

And then defence in depth, outside the code: run fetchers in **their own network segment with no route to internal systems**, with **no cloud credentials attached** and with an egress firewall that denies private ranges. If the code has a bug, the network says no.

### While we are refusing things

A short list that belongs in the same function:

- Only `http` and `https`. **No `file://`, no `ftp://`, no `gopher://`**
- Only expected ports, typically 80 and 443
- A cap on redirects, say 5
- A cap on size and on total time per fetch

### Reading the diagram

The boxes are the same. Look at the fetchers and draw a wall around them in your head. **Everything that arrives at them from the right was written by someone else, and everything behind them on the left is ours.** This step is the list of what may cross.

### What an interviewer will push on

*"Any security concerns with running a crawler?"* SSRF. It fetches attacker-controlled URLs from inside our network, so it must block private and link-local addresses after DNS resolution and on every redirect, connect to the validated IP and run in an isolated network without credentials.

> **New words**
> - **SSRF:** server-side request forgery. Causing a server to make requests to destinations chosen by an attacker.
> - **Metadata service:** an internal endpoint on cloud machines that serves instance information, including credentials.
> - **DNS rebinding:** changing what a hostname resolves to between a security check and the actual connection.

### Check yourself

**1. A host's robots.txt returns 503 and you have no cached copy. Do you crawl the site?**
No. Treat it as temporarily unavailable and retry later. A server error is not permission.

**2. Your crawler checks that a URL's host resolves to a public address and then calls a normal HTTP library with redirects enabled. Name one remaining hole.**
A redirect can point to a private address, which the library will follow without the check. DNS rebinding between the check and the connection is another.

## 8
### From one machine to fifty

Everything so far could run on one computer. The last step distributes it, and the question is **what to split on**, because one choice makes the system easy and the obvious one makes it hard.

### The obvious split, and why it hurts

Put all URLs in one big shared queue and have 50 machines take from it. It is how you would scale most job-processing systems. Now walk through a minute:

- Machines 4, 19 and 33 each take a URL. **All three are on bakery.example**
- Each needs to know whether it is allowed to contact the bakery now, so **each must check a shared per-host lock, over the network**
- Each needs the bakery's robots.txt, so **each fetches and caches its own copy**
- Each resolves the bakery's DNS
- Each finds links and must check **a global seen-set, over the network**, 20,000 times a second

We have turned every one of the crawler's cheap local decisions into a distributed coordination problem.

### Split by host

Instead: **every host belongs to exactly one machine.**

```python
def owner(url: str, machines: int) -> int:
    host = urlsplit(url).hostname
    return stable_hash(host) % machines
```

Now replay the minute. All of the bakery's URLs go to machine 7, and machine 7 has, **in its own memory and on its own disk**:

- the bakery's queue of URLs
- **when the bakery was last contacted**
- the bakery's robots.txt
- its DNS entry
- **the seen-set for the bakery's URLs**
- its page budget

**There is no lock, no shared counter and no coordination**, for any of it. Politeness, which sounded like a hard distributed problem, is a timestamp in a local dictionary.

### One thing crosses between machines

A page on the bakery's site links to the flour supplier. Machine 7 parses it and finds `https://flour.example/rye`. **That host belongs to machine 31.**

So each machine hashes the links it discovers and **forwards the foreign ones to their owners**, in batches:

```
machine 7 parsed 1,000 pages, found 48,000 links
  41,200  own hosts            → local seen-check
   6,800  other machines' hosts → batched and sent
```

Most links on a page point to the same site, so most never leave. The rest are sent through a partitioned log such as Kafka, keyed by host, and the receiving machine does its own dedupe. **That is the only communication in the system.**

### When machines come and go

`hash % 50` has the usual problem: change 50 to 51 and nearly every host moves, with its frontier and its history. So use **consistent hashing**, or hash into a fixed number of partitions, say 4,096, and assign partitions to machines. Adding a machine then moves only some partitions.

When a machine dies, its partitions are reassigned to others, which load the frontier from durable storage and carry on. **The new owner should wait a polite interval before contacting any of those hosts**, since it does not know when the dead machine last did.

### The hot host

Every partitioning scheme needs this question asked: **what does the biggest key look like?** One host, a huge user-content platform, may have 500 million URLs, and they all belong to one machine.

Its frontier can be large, and that is a disk problem. Its *fetch rate* is limited by politeness anyway, so it does not overload the machine. Where a site explicitly permits a high rate, it can be given a dedicated machine, or split by path prefix with its rate budget divided.

### What limits throughput

The callout: **politeness limits throughput. Add hosts, not requests per host.** It is a slightly counter-intuitive property, and it makes a good closing observation. If we allow one request every 2 seconds per host:

> to fetch 400 pages a second, we need **at least 800 hosts with work ready at any moment**

So if the crawl is too slow, **buying faster machines does nothing when the frontier only contains URLs from 100 sites.** The fix is breadth: more distinct hosts in progress. It also explains why the tail of a crawl is slow: at the end, the remaining work is concentrated in a few big sites, each draining at a polite pace.

### What to watch

- **Pages fetched per second**, and how many hosts are active
- **Error rate by host**, especially 429 and 503
- Frontier size and the age of its oldest high-priority URL
- **Share of fetches that found new or changed content**, which is the real measure of whether the crawl is useful
- Blocked SSRF attempts

### The whole answer, in one minute

> "It's a loop: frontier, fetch, store raw, parse, dedupe, back to the frontier. A billion pages a month is only 400 a second, so the hard parts are scheduling and dedupe. The frontier has priority queues feeding per-host queues with a next-allowed time. URLs are normalised and checked against a Bloom filter, content against SimHash, and traps are capped with per-host budgets. I'd partition by host, so politeness, robots rules and the seen-set are all local to one machine and only cross-host links move between machines. Fetchers run isolated and refuse private addresses, because this is an SSRF target."

### Reading the diagram

The complete loop. Now imagine fifty copies of it side by side, each owning a slice of the world's hostnames, with thin arrows between them carrying discovered links. **That picture, and the sentence "one machine owns a host", is the answer to "how does it scale?"**

### What an interviewer will push on

*"How do you distribute the crawler over many machines without violating per-site rate limits?"* Partition by hostname so exactly one machine owns each host and enforces its delay locally. Forward cross-host links to the owning machine. Use consistent hashing so adding machines moves few hosts.

> **New words**
> - **Partition by host:** assigning all work for a hostname to a single machine.
> - **Consistent hashing:** a hashing scheme in which adding or removing a machine reassigns only a small share of keys.

### Check yourself

**1. The crawler allows one request per host every 4 seconds and must fetch 500 pages a second. How many hosts must have work available at once?**
About 2,000.

**2. A page owned by machine 3 links to a host owned by machine 9. Who checks whether that URL has been seen?**
Machine 9. It owns the host and therefore its seen-set. Machine 3 forwards the link.

**3. Why partition by host and not by full URL?**
Partitioning by URL would spread one site over all machines, so the per-host delay, robots rules and DNS cache would all need cross-machine coordination.
