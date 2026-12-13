## Requirements

"Design the X home timeline" today means a **recommendation pipeline**, not just fan-out. Posts come from people you follow and from people you don't, and a model orders them.

**Functional:** a personalised, ranked feed; in-network and out-of-network posts; respect blocks and mutes; no repeats; refresh and infinite scroll.

**Non-functional:** p99 under a few hundred milliseconds; a new post eligible within seconds; degrade rather than fail; hundreds of millions of users.

## Numbers

Assume 250M daily users opening the feed 10 times: 2.5B requests a day, about 30k/s average, 90k/s at peak. If each request ranks 1,500 candidates, the ranker scores over 100 million candidate posts a second at peak. **The ranking model is the cost centre**, so the design is about how cheaply you can get to a good candidate set.

Posts: say 500M a day, 6k/s. Keeping two days of recent posts in memory at about 1 KB each is 1 TB, very affordable.

## Architecture: a pipeline of stages

1. **Query hydration:** who is asking, what they follow, what they recently did.
2. **Candidate sources**, in parallel.
3. **Hydration:** fetch post and author data.
4. **Filters:** age, duplicates, seen, blocked, muted.
5. **Scoring:** the model, then adjustments.
6. **Selection:** top N.
7. **Post-selection checks:** visibility and safety.
8. **Side effects:** record what was served.

Naming these as pluggable stages is what lets many teams work on one feed. X's open-sourced repository is structured exactly this way.

## Deep dive 1: in-network candidates

Fan-out on write builds a list per user; fan-out on read gathers at request time. There is a third option when recent posts fit in memory: keep **an in-memory store of recent posts indexed by author**, and at request time pull the newest from each followed account, in parallel across shards.

- No write amplification, no celebrity problem, no stale cached lists.
- Cost: a scatter-gather per request. Bounded by the number of accounts followed and by keeping everything in RAM.
- Shard by author; a request for 1,000 follows touches most shards, so keep shard count moderate and replicate for throughput.

The X repository describes such a component (Thunder). Contrast it with classic fan-out and say when each wins: push suits small follow graphs and very high read ratios; pull from memory suits ranked feeds where the list order would be recomputed anyway.

## Deep dive 2: out-of-network retrieval

Out of billions of posts, find a few hundred the user might like.

- **Two-tower model:** embed the user and each post; nearest-neighbour search finds candidates.
- **Graph sources:** what people similar to you engaged with.
- **Community clusters** and a global popular list for cold start.

New posts must be embedded and indexed within seconds, so the index accepts streaming inserts and ages entries out.

## Deep dive 3: ranking

A single model predicts many probabilities for each candidate: like, reply, repost, click, dwell, follow, and the negatives (block, mute, report). The score is a **weighted sum**:

```
score = Σ wᵢ · P(actionᵢ)        with negative weights for harm
```

Weights express product policy and can change without retraining. Then adjust: decay repeated authors, balance in-network against out-of-network, give new authors a chance.

Predicting probabilities for several actions beats predicting "engagement", because one blended label cannot be re-weighted afterwards.

## Deep dive 4: latency and degradation

Budget, for example: hydration 30 ms, sources 60 ms in parallel, filtering 10 ms, ranking 100 ms, the rest 50 ms.

- Each source has a deadline; missing one means fewer candidates, not an error.
- A light first-stage ranker trims thousands to hundreds before the heavy model.
- If ranking fails, serve in-network posts by time.
- Cache the ranked list briefly so scrolling doesn't re-rank; hold a cursor into it.

## API, data model and a request

```
GET /v1/timeline?cursor=&limit=     → {posts[], next_cursor}
post(id, author_id, text, media, created_at, language)
follow(follower, followee)          served(user_id, post_id, at)   — recently shown
user_embedding(user_id, vector)     post_embedding(post_id, vector)
```

A request: the gateway authenticates and calls the mixer. The mixer loads the follow list, recent actions and the served set. It asks the in-memory store and the retrieval service at once, merges a few thousand ids, hydrates text, author and counts in batches, drops everything filtered, ranks with the light model and then the heavy one, applies diversity, runs visibility checks, inserts ads, records what was served and returns a page with a cursor.

Interview pacing: give the stage list first, then let the interviewer choose a stage to deepen.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| A source times out | thinner feed | proceed with the rest |
| Ranker overloaded | slow feed | fewer candidates, lighter model |
| Post store shard down | missing authors | replicas |
| Deleted or blocked content cached | trust breach | filter at serve time |
| Feedback loop | narrow feed | exploration, diversity rules |

Safety filters run **after** ranking as well as before: the final list is what users see.

## Rollout, evaluation and cost

Every change is an A/B test with guardrail metrics (hides, reports, session quality), not only engagement. Keep a long-term holdout. Cost levers: fewer candidates into the heavy model, batching on accelerators, quantisation, caching user embeddings, smaller models for low-activity users.

## In production

X's public repository `xai-org/x-algorithm` shows the home mixer, the candidate-pipeline stages, the in-memory in-network store, embedding-based out-of-network retrieval, a multi-action transformer ranker and post-ranking visibility filtering.

## Going deeper: features, training and cold start

**Features** come in three speeds. Static or slow ones (account age, language) are computed daily. Near-real-time ones (likes on a post in the last five minutes, authors you touched this session) come from stream aggregation and matter most for freshness. Request-time ones (device, time of day) are computed on the spot. Log the exact feature values used to serve each request and train on those logs, otherwise the model learns from values it will never see in production.

**Training** uses impressions as examples and subsequent actions as labels, so wait long enough for slow actions before closing a label. Negative actions are rare: down-sample the no-action examples and correct the probabilities afterwards. Items shown near the top get more engagement just for being there, so feed position to the model during training and set it to a constant when serving.

**Cold start** has two sides. A new user has no history: use signup interests, locale and popular posts, then adapt within the session. A new author has no engagement: content embeddings plus a small, capped share of exploration traffic.

## Capacity, worked

At 90k requests a second with 1,500 candidates, a light ranker that costs microseconds per candidate on CPU cuts to 300; the heavy model then scores 27M candidates a second. If one accelerator scores 200k a second in batches, that is about 135 accelerators before redundancy. Halving candidates into the heavy stage halves the fleet, which is why teams spend so much on the light ranker.

## Debugging "my feed got worse"

A user complaint is a sample of one, so combine it with data. For that user, show the candidates from each source, what was filtered and why, the scores and the final order. Typical findings are a source that returned nothing because a job failed, an over-aggressive filter such as "already seen" covering too much, a stale interest profile, or one topic crowding out the rest after a few accidental clicks. Keeping this trace for a sample of requests makes such investigations take minutes.

At the population level, watch the share of impressions per source, diversity of authors and topics, fraction of fresh posts, and negative actions such as hides and reports, alongside engagement. Engagement can rise while these worsen, and that usually predicts a later loss.

## Feedback loops

The feed trains on what it showed. Items never shown get no data, and interests the system stopped serving appear to have disappeared. Reserve a controlled share of slots for exploration, log which items were exploration, and use that unbiased slice to check the model. Offer users direct controls such as "show less like this" and apply them immediately in the re-ranking step, without waiting for retraining; a control with no visible effect destroys trust.

## Failure and degradation in order

Define a ladder before it is needed: reduce the number of candidates, skip the heavy ranker in favour of the light one, drop out-of-network sources, serve a cached previous ranking with new posts from close connections on top, and finally fall back to reverse chronological order from followed accounts. Each step should be automatic on latency or error thresholds and visible on a dashboard. A feed that shows something reasonable is always better than a spinner.

## Cost

Ranking dominates. Spend where it changes outcomes: rank fewer candidates with the heavy model, cache user-side computation across a session, precompute for the most active users just before they usually open the app, and skip precomputation for those who rarely do. Present each as a trade between freshness, quality and money, with an experiment that would settle it. Saying that not every user needs the same pipeline is a strong senior signal.

## Follow-up questions

**How does a brand new post get seen?** It reaches followers through the in-network path immediately; for others it needs an embedding from its content and a little exploration traffic before engagement exists.

**Why separate retrieval from ranking?** The expensive model can only afford hundreds; retrieval must be cheap per item and tuned for recall.

**How do you stop the same post twice across refreshes?** Keep a compact set of recently served ids per user (a Bloom filter is enough) and filter on it.

**Where do ads go?** A separate auction returns ads that a blender inserts at allowed positions with spacing rules; organic ranking does not depend on them.
