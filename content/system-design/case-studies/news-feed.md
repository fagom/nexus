## 1. Requirements

**Functional**

- Users create posts (text, images, links).
- Users follow other users.
- The home feed shows recent posts from followed accounts, ranked, paginated with infinite scroll.

**Non-functional**

- 300M daily active users; feed load p99 < 300 ms.
- Availability over strict consistency: a post may take a few seconds to appear in followers' feeds.
- Follower counts are highly skewed: most users have hundreds of followers, some celebrities have tens of millions.

## 2. Estimates

- Posts: 300M DAU × 0.5 posts/day = 150M/day ≈ **1,700 writes/s** (peak ~5k/s).
- Feed reads: 300M × 10 loads/day = 3B/day ≈ **35k reads/s** (peak ~100k/s).
- Fan-out: average 300 followers → 150M posts × 300 = **45B feed insertions/day** (~500k/s) if we push every post to every follower.
- Feed cache: keep the latest ~500 post IDs per user (8 bytes each + score) ≈ 6 KB/user → 300M × 6 KB ≈ **1.8 TB** in memory across a Redis cluster (only active users need cached feeds).
- Posts storage: 150M/day × 1 KB ≈ 150 GB/day of metadata; media separately in object storage + CDN.

## 3. API

```
POST /v1/posts                 {text, media_ids[]} → {post_id}
GET  /v1/feed?cursor=&limit=20                      → {posts[], next_cursor}
POST /v1/follows               {followee_id}
DELETE /v1/follows/{followee_id}
```

## 4. Data model

- `posts`: post_id (time-sortable, Snowflake-style), author_id, text, media refs, created_at — sharded by post_id or author_id.
- `follows`: (follower_id, followee_id) and the reverse index (followee_id → followers) — a graph store or two wide-column tables.
- `feed:{user_id}`: per-user list of (post_id, score) in Redis (sorted set), capped at ~500 entries.
- Engagement counters (likes, comments) in a separate counter service.

## 5. High-level design

- **Write path**: post service stores the post, publishes `PostCreated` to Kafka. **Fan-out workers** read the author's followers and insert the post ID into each follower's cached feed.
- **Read path**: feed service reads the user's cached post IDs, merges in posts from celebrities they follow (see below), hydrates post content from a post cache, applies ranking, and returns a page.
- Media is served from a CDN.

## 6. Deep dive: fan-out on write vs read

**Fan-out on write (push)**: precompute each user's feed when posts are created.

- Reads are fast and cheap — just read a list.
- Writes are amplified (×followers); wasted work for inactive followers; and a celebrity post with 50M followers means 50M inserts — minutes of work and a hot spot.

**Fan-out on read (pull)**: at read time, fetch recent posts from everyone the user follows and merge.

- No write amplification, always fresh.
- Reads are expensive: following 500 accounts means 500 lookups per feed load × 100k reads/s.

**Hybrid (the standard answer):**

- Push for ordinary authors (below, say, 100k followers).
- Pull for celebrities: their posts are not fanned out; at read time, the feed service fetches recent posts from the few celebrities the user follows (cached per celebrity, since millions read the same list) and merges them.
- Skip fan-out to inactive users (no login in 30 days); rebuild their feed on demand when they return.

## 7. Deep dive: ranking

Reverse-chronological is simple, but most products rank:

1. **Candidates**: the ~500 cached post IDs + celebrity posts + possibly recommended posts from non-followed accounts.
2. **Ranking model**: predicts engagement probabilities (like, comment, share, dwell, hide) from features of the post, author, viewer and their relationship; combined into a score (see the recommenders lesson).
3. **Re-ranking**: diversity (not 5 posts in a row from one author), freshness boosts, integrity filters, ads insertion.

Ranking adds latency (a model call over hundreds of candidates, ~30–60 ms) and requires features from a feature store; keep a chronological fallback if the ranker is down.

**Pagination**: rank a session's candidate set once, cache it, and serve pages from it with a cursor, so new posts don't shuffle items between pages.

## 8. Failure and consistency

- Fan-out is asynchronous via Kafka; if workers lag, posts appear late but nothing is lost. Monitor consumer lag.
- Deletions and privacy changes must propagate: a deleted post is filtered at hydration time (post cache returns tombstones), so feeds never show it even if the ID lingers.
- Unfollow: filter at read time against the follow set, and clean lists lazily.
- Cache loss: rebuild a user's feed from the pull path (follows + recent posts) on demand — slower but correct.

## 9. Trade-offs and staff-level concerns

- Threshold for celebrity handling is a tunable cost/latency trade-off; measure fan-out queue time and read latency.
- Cost is dominated by the feed cache memory and ranking compute; cap feed length, evict inactive users, and use cheaper ranking for low-engagement sessions.
- Multi-region: per-region feed caches built from a replicated post stream; users are served from their home region.
- Organisational: feed infrastructure, ranking, integrity and ads are separate teams with clear contracts (candidate sources, ranking API, policy filters).

## In production

X publishes the code of its For You feed. The open repository describes a pipeline that gathers in-network posts from followed accounts and out-of-network posts from retrieval, scores them with a transformer-based model and applies visibility filtering. See [xai-org/x-algorithm](https://github.com/xai-org/x-algorithm). The social graph behind such reads is served by systems like [TAO](https://www.usenix.org/system/files/conference/atc13/atc13-bronson.pdf), a read-optimised graph cache over sharded databases.

## Worked capacity

200M daily users opening the feed 10 times is 2B reads a day, about 23,000 per second and several times that at peak. 500M posts a day with an average of 200 followers is 100B timeline insertions, over a million per second. That number is why pure fan-out on write fails and why celebrity accounts are pulled at read time instead.

Store per-user timelines as lists of post ids only: 800 entries × 16 bytes is about 13 KB per user, a few terabytes for active users, in a replicated in-memory store. Skip inactive users and rebuild their timeline when they return.

## Deep dive: pagination

Offset pagination repeats and skips items while new posts arrive. Use a **cursor** holding the last seen position, and for ranked feeds keep a short-lived session of already served ids so a re-rank does not show the same post twice.

## Deep dive: deletes, blocks and edits

Fan-out copies ids, not content, so deleting a post needs no timeline rewrite: hydration finds it gone and drops it. Blocks, mutes and privacy changes are applied at read time for the same reason, and must be checked on every read.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Fan-out queue backed up | new posts appear late | priority lanes, pull as fallback |
| Ranking service down | no ordering | serve reverse chronological |
| Timeline store node lost | empty feeds | rebuild from recent posts |
| Celebrity post | read hot spot | cache the post and replicate it |

## Rollout and cost

Test ranking changes with holdouts and guardrails such as hides and reports. Most cost is ranking inference and timeline memory; rank fewer candidates for quiet sessions.

## Debugging a stale or missing post

Trace the write: stored, fan-out event published, consumed by a worker, inserted into each follower's timeline or left to be pulled for a high-follower author, then read, filtered and ranked. Lag in the fan-out queue is the usual cause of delayed posts, and it shows as a backlog on particular partitions. Privacy changes and blocks must be applied at read time, since a timeline built yesterday does not know about today's block.

Track time from publish to visibility at the tail, separately for authors with few and many followers. Averages hide the large accounts, which are exactly the ones that cause trouble.

## Rebuilding timelines

Precomputed timelines are a cache. When the cache is lost, or a user returns after months, rebuild from followed authors' recent posts on demand and make that path fast enough to use. Skip fan-out to inactive users altogether and build theirs when they come back; this often removes a large fraction of the write load. Plan for a cold start of the whole cache by warming active users first and limiting concurrent rebuilds, so that recovery does not overload the post store.

## Harder follow-ups, answered

**A celebrity posts and everyone refreshes.** Serve their recent posts from a heavily replicated cache merged at read time.

## What interviewers look for

- **Mid level:** posts, follows and feed tables, caching, pagination.
- **Senior:** quantified fan-out, push vs pull with the hybrid for celebrities, async fan-out via a queue, ranking pipeline, deletion handling.
- **Staff:** cost of memory and compute with levers, ranking objectives and integrity, degradation modes, multi-region strategy and team boundaries.
