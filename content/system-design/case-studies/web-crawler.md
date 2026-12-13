## 1. Requirements

**Functional**

- Starting from seed URLs, fetch web pages, extract links, and keep discovering new pages.
- Store page content (for a search index or a dataset) with metadata.
- Re-crawl pages periodically to keep content fresh.

**Non-functional**

- Scale: **1 billion pages per month** (and growing).
- **Politeness**: never overload a website; obey `robots.txt` and crawl-delay; identify the crawler with a clear user agent.
- Robustness: malformed HTML, slow servers, crawler traps (infinite calendars, session IDs in URLs), redirects, huge files.
- Extensible: add new content types or processing steps later.

## 2. Estimates

- 1B pages/month ≈ **400 pages/s** average; plan for ~1,000/s.
- Average page ~100 KB (HTML, compressed less) → 1B × 100 KB = **100 TB/month** raw; ~25 TB compressed. Keep a few versions → petabyte scale over time; object storage.
- Bandwidth: 1,000 pages/s × 100 KB = 100 MB/s ≈ 0.8 Gbps.
- URL frontier: billions of discovered URLs; ~100 bytes each → hundreds of GB; must live on disk with an in-memory working set.
- Fetching is I/O-bound: with ~1 s average fetch latency, 1,000 pages/s needs ~1,000+ concurrent connections — easily handled by async fetchers across tens of machines.

## 3. High-level design

1. **URL frontier**: holds URLs to crawl, prioritised, and enforces politeness.
2. **Fetchers**: take URLs from the frontier, resolve DNS (with a local cache), check robots rules, download with timeouts and size limits.
3. **Content store**: raw pages in object storage (WARC-like files), metadata (URL, fetch time, status, content hash) in a database.
4. **Parser / extractor**: parses HTML, extracts text and links, normalises URLs.
5. **Duplicate detection**: skip URLs already seen; detect duplicate or near-duplicate content.
6. **New URLs** go back to the frontier; extracted content goes to downstream consumers (indexing) via a queue.

## 4. Deep dive: the URL frontier and politeness

The frontier balances two goals: **priority** (crawl important pages first) and **politeness** (one host at a time, with delays).

A classic design (from the Mercator crawler):

- **Front queues** by priority: a prioritiser assigns each URL to one of N priority queues (based on PageRank-like importance, freshness need, domain quality).
- **Back queues** by host: each back queue contains URLs for a **single host**; a mapping table assigns hosts to back queues. A min-heap keyed by "next time this host may be fetched" decides which back queue a fetcher takes from.
- After fetching from a host, set its next allowed time = now + crawl delay (from robots.txt, or adaptive: e.g. 10× the last response time).
- Fetcher threads pick the earliest-eligible host, fetch one URL, and reschedule — so each host gets at most one connection at a time while thousands of hosts are crawled in parallel.

Partition the frontier across crawler machines **by host hash**, so all URLs for a host are handled by one machine — politeness stays local, with no global coordination.

## 5. Deep dive: deduplication

- **URL-level**: normalise URLs (lowercase host, remove default ports and fragments, sort or strip tracking query parameters) and check a **seen set**. For billions of URLs use a **Bloom filter** (≈1.2 GB for 1B URLs at 1% false-positive rate, with 10 bits per entry) in front of an on-disk store. A false positive just means skipping a URL occasionally.
- **Content-level**: exact duplicates via content hash (SHA-256 of normalised text); **near-duplicates** (same article with different ads, mirrors) via SimHash or MinHash signatures, comparing within a small Hamming distance. Skip re-processing duplicates and lower the crawl priority of mirror sites.

## 6. Deep dive: freshness and re-crawl

Pages change at very different rates: news front pages every minute, archives never. Estimate each page's change rate from history (did the content hash change since the last crawl?) and schedule re-crawls proportionally to change rate × importance. Use conditional requests (`If-Modified-Since`, `ETag`) to save bandwidth. Sitemaps and feeds signal new and updated URLs cheaply.

## 7. Robustness and traps

- Timeouts (connect 5 s, total 30 s), max page size (e.g. 10 MB), max redirects (5).
- Crawler traps: limit URL length and path depth, cap pages per host per crawl cycle, detect repeating path patterns, strip session IDs.
- Respect `robots.txt` (cache per host for ~24 hours), `nofollow`, `noindex` meta tags, and HTTP 429/503 by backing off.
- DNS is a common bottleneck: run a local caching resolver.
- Handle content types: skip binaries you don't need; render JavaScript only for high-value pages with a headless browser pool (expensive — ~10× the cost of plain fetches).

## 8. Fault tolerance

- Frontier state is persisted (disk-backed queues, checkpointed); a crashed machine's host partition is reassigned and resumes.
- Fetch jobs are idempotent: re-fetching a page is harmless.
- Downstream processing via queues so slow indexing doesn't stall crawling.

## 9. Staff-level considerations

- **Ethics and legal**: honour robots.txt and site terms, provide a contact URL in the user agent, offer opt-out, handle personal data and copyright according to your use case (search index vs ML training data has different implications).
- **Priority policy** is product strategy: what's worth crawling given finite bandwidth and storage?
- **Cost**: storage dominates; keep compressed raw pages only as long as needed; store derived text separately.
- **Geographic distribution**: crawl from regions close to the hosts to reduce latency and cost.

## Worked capacity

1B pages a month is about 400 pages per second. At 500 KB average, that is 200 MB/s of download and about 500 TB of raw HTML a month before compression. Connections are mostly waiting, so a modest fleet of asynchronous fetchers suffices; politeness, not CPU, sets the pace.

## Deep dive: robots rules

Fetch and cache robots.txt per host before crawling it. Google's [documentation](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt) shows the details that matter: rules apply per host, protocol and port; the file is typically cached for up to a day; a missing file (most 4xx) means no restrictions, while server errors make the crawler back off; and the most specific matching rule wins.

## Deep dive: frontier internals

Two layers of queues. Front queues hold URLs by priority. Back queues hold one host each, and a scheduler picks a host whose next allowed time has passed. This guarantees one outstanding request per host while keeping thousands of hosts busy. Partition hosts across crawler machines by hash so politeness is enforced in one place.

## Deep dive: DNS and fetch hygiene

DNS becomes a bottleneck: cache aggressively and resolve asynchronously. Set timeouts, size limits and redirect limits; a slow or endless response must not hold a worker. Block requests to private address ranges so a malicious page cannot make the crawler probe your own network.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Spider trap | infinite URLs | depth and per-host caps, URL patterns |
| Frontier lost | recrawl from scratch | durable queues, checkpoints |
| One huge host | starves others | per-host budgets |
| Duplicate mirrors | wasted storage | content fingerprints |

## Rollout and cost

Start with a small seed set and watch error rates and complaints; publish a user agent and contact. Bandwidth and storage dominate cost, so skip unwanted content types early and recrawl by observed change rate.

## Debugging the frontier

A crawler's problems appear as a shape: the queue grows without end, a few hosts dominate, or new content is found days late. Inspect the mix of addresses by host and pattern. Infinite calendars, session identifiers in paths and faceted filters generate unlimited distinct addresses with the same content. Cap depth and pages per host, normalise addresses, and detect near-duplicate content so that a trap is abandoned. Track useful new documents per thousand fetches; when it falls, the crawler is busy without being productive.

## Being a good citizen

One misconfiguration can overload a small site and get your address ranges blocked. Enforce per-host delays centrally, adapt them to response time, back off on errors and honour robots rules and retry hints. Identify the crawler with a clear name and a contact page, and provide a way to block a site immediately on request. Store when each rule file was fetched and refresh it, since a site may have just disallowed what you are fetching.

## Operating it

Checkpoint the frontier so a crash does not restart from the seeds. Watch DNS latency, which is an easily forgotten bottleneck, and run a local caching resolver. Isolate the parsers, which handle hostile input, from the rest of the system, with limits on page size, redirects and time.

## What interviewers look for

- **Mid level:** fetch–parse–enqueue loop, a frontier queue, storing pages, a seen-set.
- **Senior:** politeness per host with back queues and delays, partitioning by host, Bloom filters, near-duplicate detection, robots.txt, traps, quantified estimates.
- **Staff:** freshness scheduling by change rate, JS rendering cost trade-offs, ethics and legal constraints, priority as product policy, cost and fault tolerance at petabyte scale.
