## Questions to ask first

What is the content, what does a good session mean, how fast must the feed react, and what safety limits apply to younger users?

## 1. Requirements

**Functional**

- A personalised feed of short videos; each request returns about 10.
- Reacts to what the user just watched.
- New creators get a fair chance.

**Non-functional**

- 100M daily active users; 50M videos, 1M new each day.
- Each request within **200 ms**.
- **Goal: long-term satisfaction**, not just clicks.

## 2. Estimates

- 100M × ~40 feed requests/day = 4B/day ≈ **46k/s**, ~100k/s peak.
- Ranking 500 candidates per request = **50M item scores/s** at peak → batched GPU or highly optimised CPU inference.
- Item embeddings: 50M × 128 floats ≈ 25 GB — fits in an ANN index with replicas.
- Events: ~10 per video watched, hundreds of billions a day, into a streaming log.

## 3. Framing

Predict several outcomes per (user, video, context): P(watch to completion), P(like), P(share), P(follow), P(skip fast), P(report). Combine them with a **value function** whose weights express product strategy.

## 4. High-level design

1. **Retrieval** from several sources: two-tower embedding search, followed creators, similar to recently watched, trending, **fresh content pool** → ~1,500 candidates.
2. **Pre-ranking** with a light model → ~500.
3. **Ranking** with a multi-task deep model using the feature store.
4. **Re-ranking**: diversity, freshness, policy filters, exploration slots.
5. **Logging** of impressions, outcomes and the features actually served.
6. **Training** daily or continuously from those logs.

Latency budget: features 20 ms, retrieval 30 ms, pre-rank 15 ms, rank 60 ms, re-rank 10 ms.

## 5. Deep dive: real-time signals

Interest shifts within a session. A streaming job maintains the last N interactions and short-window counts in the online store, so the next request reflects the last video watched. Item popularity and quality counters update within seconds.

## 6. Deep dive: new videos and creators

No engagement data means content-based features (visual, audio and text embeddings, creator history). Give each new video a **small guaranteed exposure** to a likely-interested audience, then expand or stop based on the response (a bandit-style funnel). Without this, the system only promotes what is already popular.

## 7. Objectives and feedback loops

- Watch time alone rewards clickbait and compulsion. Include satisfaction signals (surveys, "not interested", reports) and measure retention over weeks.
- The model learns from what it showed. Correct **position and exposure bias** and keep a slice of exploration traffic.

## 8. Evaluation

Offline AUC and NDCG filter candidates; **A/B tests** decide, with guardrails (reports, diversity, creator distribution, latency) and long-term holdouts.

## 9. Failure and degradation

If ranking is slow, serve pre-ranked results; if features are missing, use defaults that match training; if everything fails, serve cached popular videos. Never show an empty feed.

## 10. Staff-level concerns

Cost of ranking at this QPS (candidate count, model size, caching a session's ranked list), integrity and minors' safety, explainability ("why am I seeing this"), regulatory options such as a non-personalised feed, and team boundaries between retrieval, ranking and integrity.

## In production

The building blocks are published: sampling-bias-corrected [two-tower retrieval](https://research.google/pubs/sampling-bias-corrected-neural-modeling-for-large-corpus-item-recommendations/) at YouTube, [multi-gate mixture-of-experts](https://research.google/pubs/modeling-task-relationships-in-multi-task-learning-with-multi-gate-mixture-of-experts/) for multi-objective ranking, and online training with collisionless embeddings in [Monolith](https://arxiv.org/abs/2209.07663). X publishes its [For You pipeline](https://github.com/xai-org/x-algorithm).

## Worked capacity

500M daily users requesting 50 feed pages each is about 290,000 requests per second. Ranking 500 candidates each would be 145M scores a second, so a light ranker trims to 100 before the heavy model, and each page serves several videos.

## API and data model

```
GET /feed?session=…&cursor=… → items with tracking ids
POST /events [{tracking_id, type, watch_ms, ts}]
impression(tracking_id, user, item, position, model, features_served)
```

## Deep dive: session adaptation

The strongest signal is the last minute. Stream events into a per-user sequence within seconds and let retrieval and ranking read it, so three skips change the next page. Prefetch a few videos for smooth swiping, but not so many that they ignore new signals.

## Deep dive: repetition and diversity

Track what was shown (a compact filter per user), limit consecutive items per creator and topic, and keep some exploration so interests can widen.

## Rollout and cost

A/B test with long-term retention and hides or reports as guardrails, and keep a holdout. Cost is ranking inference and video delivery; prefetched but unwatched videos are pure waste, so tune prefetch depth.

## Debugging a bad session

A user sees the same kind of video repeatedly. Replay the session: what the candidate sources returned after each interaction, how the session features changed, and how the ranker and diversity rules treated them. Often one signal dominates, such as a video watched to the end because the user had walked away. Treat weak signals weakly, combine several, and let explicit feedback take effect at once.

At the platform level, watch concentration: the share of watch time on the top creators and topics, the number of distinct categories per session and the fraction of new uploads that get an initial audience. These move slowly and predict health better than daily watch time.

## Safety in the loop

An engagement-optimised system can lead a vulnerable user from a mild topic into a harmful spiral. Apply limits on concentration in sensitive categories, exclude borderline content from recommendation even when it is allowed to exist, respect age restrictions at candidate generation, and monitor outcomes for these cohorts specifically. Raising this unprompted matters at senior level.

## Client and delivery

The model is only part of the experience. Prefetch the next few videos so a swipe plays instantly, which means deciding ahead; refresh the queue when session signals change strongly. Balance wasted bandwidth from unwatched prefetches against stalls. The first video after opening the app decides whether the session continues, so serve a precomputed safe choice while the fresh ranking runs.

## Rolling out a ranking change

Offline replay catches obvious failures. Online, run long enough to see beyond novelty, with guardrails for session quality, creator distribution, reports and latency, and hold out a small group for months to measure cumulative effect. A change that raises watch time today and lowers weekly returns next month should not ship, and only a holdback reveals it.

## Arguing the simpler system

Popularity within interest categories, plus recent follows, produces a usable feed with little machinery and gives the training data for later models. Each added stage (learned retrieval, sequence models, multi-task ranking) should arrive with a measured gain and an operational owner. Describe the order in which you would build it, since interviewers often ask what ships first.

## Harder follow-ups, answered

**Traffic is ten times higher tomorrow. What breaks first?** The heavy ranker, since its cost grows with requests times candidates. Reduce candidates reaching it, lean on the light ranker, and raise batch sizes while latency allows. The feature store comes next, because every candidate reads several features; cache popular item features in the ranking service. Candidate retrieval scales by adding index replicas. Precomputed slates for returning users buy time, at the price of freshness. State which of these is automatic and which needs a person.

**How do you know the recommendations are good, not just sticky?** Watch time is not satisfaction. Add signals that are harder to fake: explicit ratings from short surveys on a sample, shares, returns after a week, "not interested" actions and session regret proxies such as very long late-night sessions followed by absence. Train some objectives on survey answers, and keep a long holdback to see whether optimising the short-term score erodes the long-term one.

**A creator says the system buried their video. What do you do?** Look at its delivery: how many initial impressions it received, to whom, and its early engagement compared with similar new uploads. If exploration gave it too few or badly matched viewers, that is a system fault worth fixing for everyone. If it had a fair trial and viewers skipped it, the system worked. Being able to show this data is both a debugging tool and a trust feature.

**Where would you cut latency by half?** Run candidate sources in parallel with a deadline and drop stragglers, fetch features in one batched call, rank fewer candidates, and prefetch the next slate while the current video plays.

## The two-minute answer

"Several sources produce a few thousand candidates, a light ranker cuts them, a multi-task model predicts watch, finish, share and negative feedback, a value formula combines them, and re-ranking adds diversity, freshness and safety limits. Session signals update within seconds, so the feed reacts while the user is watching. New videos get a bounded exploration budget, which also feeds training data. I serve with prefetch and a fallback ladder so there is always something to play. I measure satisfaction and returns as well as watch time, keep a long holdback, and monitor concentration across creators and topics. The risks I would raise are feedback loops, narrowing and harmful spirals, each with a concrete control rather than a promise."

## What interviewers look for

- **Mid level:** candidate generation plus ranking.
- **Senior:** multi-stage funnel, multi-task objectives, features in real time, cold start, latency budget.
- **Staff:** value-function design, feedback loops, long-term measurement, ecosystem health and cost.
