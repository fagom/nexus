## Why estimate at all

Estimates aren't about precision. They tell you **which problems are real**. 50 writes per second fits on a laptop; 500,000 needs sharding. 2 GB fits in memory; 2 PB needs object storage and lifecycle policies. A good estimate takes two minutes and justifies (or kills) a design decision. Interviewers want to see you make reasonable assumptions quickly, compute order-of-magnitude numbers without fuss, and **use** them.

## Numbers to keep in your head

**Time**

- 1 day ≈ 86,400 s ≈ **10⁵ s** (rounding is fine).
- 1 month ≈ 2.6M s; 1 year ≈ 3 × 10⁷ s.
- So **1M per day ≈ 12 per second**; 100M/day ≈ 1,200/s; 1B/day ≈ 12k/s.

**Sizes**

- ASCII char 1 byte; UUID 16 bytes binary (36 as text); timestamp 8 bytes.
- A typical row or JSON record: 0.5–2 KB. A tweet-like post with metadata: ~1 KB.
- Photo: 200 KB–3 MB; 1 minute of HD video: ~50–100 MB at source, ~20 MB streamed.
- 1 KB × 1B = 1 TB; 1 MB × 1M = 1 TB.

**Throughput (rough, single node, order of magnitude)**

- A web/app server: 1k–10k simple req/s.
- Postgres/MySQL: ~10k simple reads/s per core-heavy box, a few thousand writes/s (much more with batching).
- Redis: ~100k ops/s per instance.
- Kafka: ~100 MB/s or more per broker.

**Latency**

- Memory reference ~100 ns; SSD random read ~100 µs; same-datacentre round trip ~0.5 ms; cross-continent round trip ~100–150 ms.

## The method

1. **State assumptions out loud** and round aggressively: "200M DAU, each views their feed 10 times a day."
2. **Compute per day, then per second**: 2B views/day ÷ 10⁵ ≈ 20k/s average.
3. **Peak**: × 2–3 for typical diurnal peaks, more for events: ~50k/s peak.
4. **Storage**: items/day × size × retention × replication.
5. **Conclude**: "So timeline reads dominate and must be served from cache; writes are modest."

Keep one significant figure. 23,148 is false precision; 20k is honest and fast.

## Drill 1: photo-sharing app

*500M users, 100M daily active; 10% post one photo a day; each user views 50 photos a day.*

- Uploads: 10M/day ≈ **~120/s**, peak ~300/s.
- Views: 100M × 50 = 5B/day ≈ **~60k/s**, peak ~150k/s → read-heavy, CDN essential.
- Storage: 10M × (2 MB original + 300 KB thumbnails) ≈ **23 TB/day**, ~8 PB/year → object storage with lifecycle tiers.
- Metadata: 10M rows/day × 1 KB = 10 GB/day, ~4 TB/year → fine for a sharded relational or wide-column store.

## Drill 2: URL shortener

*100M new links a month; read:write 100:1; keep links 5 years.*

- Writes: 100M ÷ 2.6M s ≈ **~40/s**. Reads: **~4k/s**, peak ~10k/s.
- Total links: 100M × 60 months = **6B**. Key space: base62 with 7 characters gives 62⁷ ≈ 3.5 × 10¹², plenty.
- Storage: 6B × ~500 bytes ≈ **3 TB**. It fits on a few nodes; a cache of the hot 20% (~600 GB in practice, much less for the hottest links) absorbs most reads.

## Drill 3: chat service

*50M DAU, 40 messages sent per user per day, average 100 bytes; average group of 5 recipients.*

- Messages sent: 2B/day ≈ **~23k/s**, peak ~60k/s.
- Deliveries (fan-out × 5): ~115k/s average, ~300k/s peak, which drives the gateway and pub/sub design.
- Storage: 2B × ~200 bytes with metadata ≈ **400 GB/day**, ~150 TB/year.
- Connections: if 20% of DAU are online concurrently, **10M open connections**, so ~50 gateway servers at 200k each.

## Drill 4: LLM assistant

*5M DAU, 8 requests each per day, 1,500 input + 400 output tokens per request.*

- Requests: 40M/day ≈ **~460/s**, peak ~1,200/s.
- Tokens: 40M × 1,900 ≈ **76B tokens/day**. Output tokens (16B/day) dominate GPU time.
- If one GPU replica generates ~2,500 output tokens/s with batching, 16B ÷ 86,400 ≈ 185k tokens/s average, so **~75 replicas**, ~200 at peak with headroom. Or, via an API: cost ≈ tokens × price, the line item to optimise with caching and smaller models.

## Common mistakes

- Spending ten minutes on arithmetic. Round and move on.
- Computing numbers and never using them. Always say "so…".
- Forgetting **peak** and **replication** factors.
- Mixing bits and bytes in bandwidth (Mbps vs MB/s, a factor of 8).

## What interviewers probe

- **Mid level:** QPS and storage within an order of magnitude.
- **Senior:** quick, assumption-driven estimates that drive concrete choices (cache sizing, shard counts, CDN).
- **Staff:** identifying the dominant resource or cost, sensitivity ("if engagement doubles, the database becomes the bottleneck first"), and translating numbers into money and headroom.
