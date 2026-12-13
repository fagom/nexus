## Questions to ask first

What is being completed, in which languages, how fresh must suggestions be, is personalisation wanted, and what must never be suggested?

## 1. Requirements

**Functional**

- As the user types into a search box, return the **top 5–10 completions** for the current prefix (e.g. "how to b" → "how to boil eggs", "how to buy bitcoin"…).
- Rank by popularity, with optional personalisation (recent searches) and locale.
- Filter offensive or unsafe suggestions.

**Non-functional**

- **Latency**: results must feel instant — < 50 ms p99 server-side, since a request fires on almost every keystroke.
- Scale: 500M searches/day; each search involves ~6 keystroke requests.
- Suggestions can be slightly stale (popularity updated every few minutes or hours), but trending queries should appear reasonably quickly.

## 2. Estimates

- Typeahead requests: 500M × 6 = 3B/day ≈ **35k QPS** average, ~100k peak.
- Distinct queries worth suggesting: keep the top ~100M query strings (long tail cut off).
- Index size: 100M queries × ~30 bytes ≈ 3 GB of strings; a trie with precomputed top-k per node is larger (tens of GB) but fits in memory across a few machines; replicate for QPS.

## 3. API

```
GET /v1/suggest?q=how%20to%20b&locale=en-GB&limit=8
→ {"suggestions": ["how to boil eggs", "how to buy bitcoin", ...]}
```

Client-side: **debounce** (e.g. wait 50–100 ms after the last keystroke), cancel in-flight requests when a new key is typed, and cache responses per prefix in the browser — this alone cuts server load substantially.

## 4. Data structure: trie with precomputed top-k

A **trie** (prefix tree) maps each prefix to a node; walking "h → o → w → ␣ → t…" reaches the node for a prefix in O(length).

Naively, answering a query means traversing the whole subtree below the node to find the most popular completions — far too slow for short prefixes like "a". Instead, **store the top-k completions at every node**, precomputed offline. A query becomes: walk to the node (≤ ~50 steps), return its stored list. Constant work regardless of how many completions exist.

Memory trade-off: each node stores k references; compress the trie (radix/Patricia trie merging single-child chains), and only store top-k lists for nodes up to a certain depth or popularity.

Alternative: a sorted list of (prefix → top-k) in a key–value store, keyed by prefix up to N characters — simpler, larger, easy to shard and cache.

## 5. Building and updating the index

Popularity comes from search logs:

1. Stream search events into a log (Kafka) → aggregate query counts per time window (hourly/daily), with **time decay** so recent popularity matters more (e.g. score = Σ counts × decay^age).
2. Batch job (e.g. every hour or day) builds a new trie / prefix table from the top queries, applies **filters** (blocklists, safety classifiers, removing personal data like emails and phone numbers that users sometimes type), and writes a versioned snapshot.
3. Serving nodes load the new snapshot in the background and atomically swap it in.

**Trending**: a separate streaming path detects fast-rising queries (count in last 10 minutes vs baseline) and injects them into a small overlay index merged at query time, so breaking news appears in minutes without rebuilding the whole trie.

## 6. Serving architecture

- Suggestion service nodes hold the trie in memory, replicated many times for QPS and availability.
- If the index is too big for one machine, **shard by prefix**: e.g. by first character(s), with care for skew — "s" and "c" are far more popular than "x". Use a range-based shard map based on measured traffic, not naive alphabet splits. Each shard is replicated.
- A **cache** in front (CDN or Redis) for the hottest short prefixes, which dominate traffic: 1–3 character prefixes are a tiny keyspace served almost entirely from cache.
- Locale-specific indexes (en-GB vs en-US vs de) — routing by locale.

## 7. Personalisation

Blend global suggestions with the user's own recent searches (stored per user, small, in a KV store) and maybe context (location): fetch both in parallel, merge with weights, de-duplicate. Keep it cheap — personalisation must not blow the latency budget.

## 8. Safety and quality

- Offensive, hateful or defamatory completions are a real risk (autocomplete has caused public incidents and legal complaints). Blocklists, classifiers, human review queues for trending suggestions, and a fast kill-switch to remove a suggestion everywhere within minutes.
- Don't suggest personal information or queries that reveal private data.

## 9. Trade-offs

- Precomputed top-k = fast reads, slower updates; acceptable because popularity changes slowly, plus a trending overlay for speed.
- Sharding by prefix creates hot shards; measured range partitioning and caching hot prefixes mitigate.
- Freshness vs cost of rebuilding: hourly full rebuilds may be expensive at huge scale → incremental updates of affected nodes' top-k lists.

## Worked capacity

5B searches a day with 6 characters typed on average is up to 30B suggestion requests, about 350,000 per second. Debouncing keystrokes and caching results for common prefixes in the browser and CDN removes most of them. The response budget is around 100 ms including the network, so server time is a few milliseconds.

## API

```
GET /suggest?q=wea&lang=en&region=IN  → ["weather", "weather today", …]   cacheable for minutes
```

## Deep dive: why precompute top-k

Walking a subtree at query time for a two-letter prefix visits millions of nodes. Storing the top 10 at each node makes a lookup proportional to the prefix length. The cost is memory and rebuild work, which is why it is built offline and swapped in whole.

Shard by prefix range, but weight ranges by traffic, since letters are unevenly used; replicate each shard for throughput.

## Deep dive: trending without wrecking the index

Keep the large base index rebuilt daily and a small fresh index rebuilt every few minutes from a stream of recent queries. Merge at serve time with a boost that decays. Require a minimum number of distinct users before a query can surface, which blocks both noise and private strings.

## Deep dive: typos

Tolerating one typo can use an edit-distance walk over the trie or a separate spelling model. It multiplies work, so apply it only when exact prefixes return too little.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Bad index build | nonsense suggestions | validate, atomic swap, rollback |
| Offensive suggestion | public harm | blocklist applied at serve time |
| Shard down | missing prefixes | replicas; empty response is acceptable |
| Manipulation | gamed suggestions | distinct-user thresholds |

## Rollout and cost

Compare a new ranking by acceptance rate and characters typed. The serving tier is memory; the offline tier is a batch job over query logs.

## Debugging a bad suggestion

An offensive or nonsensical completion appears. There must be a way to remove it within minutes without rebuilding the index: a blocklist applied at serving time. Then trace why it ranked: an unusual burst of queries, automated traffic or a gap in filtering. Require a minimum number of distinct users before a query becomes eligible, which also prevents one person's private search from being suggested to others.

## Measuring and rolling out

Judge by keystrokes saved, share of searches using a suggestion, position of the chosen one, and the rate of searches that return nothing. Latency is part of quality, since suggestions that arrive after the next keystroke are wasted; measure it at the client, cancel superseded requests and debounce lightly. Build the new index offline, verify it against reference prefixes, swap it in atomically and keep the previous one. A small separate index for recent trends, merged at query time, gives freshness without rebuilding everything, and can be switched off if it misbehaves.

## Harder follow-ups, answered

**Personalise without blowing up the index.** Keep the global suggestions shared and merge a small per-user list of recent searches on the client or at serving.

**The whole thing must work in thirty languages.** Separate indexes per language, proper segmentation where there are no spaces, and input method awareness so partial characters still match.

**One prefix is extremely hot.** Precompute its answer and cache it at the edge; short prefixes are few and highly reusable.

## The two-minute answer

"Query logs are filtered and aggregated offline into top suggestions per prefix, stored in a compact trie or key-value form, sharded and replicated in memory and cached at the edge. A small fresh index adds trends. The client debounces and cancels. Privacy thresholds and a serving-time blocklist protect users, and new builds are verified and swapped atomically."

## What interviewers look for

- **Mid level:** trie, prefix lookup, ranking by frequency, client debouncing.
- **Senior:** precomputed top-k per node, offline build from logs with decay, snapshot swapping, sharding with skew, caching short prefixes, latency budget.
- **Staff:** trending overlay pipeline, safety and legal risks with kill-switches, personalisation within latency limits, multi-locale strategy, cost of rebuilds vs freshness.
