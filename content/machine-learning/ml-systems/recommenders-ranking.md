## The problem

A video platform has 500 million videos and must show each user a feed of the 20 most relevant ones in under 200 ms. Scoring every video with a sophisticated model for every request is impossible: 500M scores × thousands of requests per second. Every large recommender — video, social feeds, e-commerce, ads, search — solves this with a **multi-stage funnel**: cheap methods narrow millions of candidates to thousands, then progressively more expensive models order fewer items more carefully.

## Stage 1: candidate generation (retrieval)

Goal: quickly find a few thousand plausibly relevant items, with high **recall**. Use several sources in parallel and merge them:

- **Two-tower embedding retrieval**: a user tower encodes user features and history into a vector; an item tower encodes items. Trained so that engaged user–item pairs have high dot products. Item vectors are precomputed and indexed with ANN search; at request time compute the user vector and fetch the nearest ~500–1,000 items in milliseconds.
- **Collaborative signals**: "users who watched X also watched Y" (item-to-item co-occurrence), matrix factorisation.
- **Content-based**: items similar in topic, creator or text to what the user liked.
- **Social / graph**: what friends or followed creators posted or engaged with.
- **Fresh and trending**: new uploads and trending items, so new content can surface at all.

## Stage 2: ranking

Goal: order the few thousand candidates precisely. A heavier model (gradient-boosted trees, or deep networks such as DLRM-style or Wide & Deep models with many features and feature crosses) scores each candidate using rich features: user history, item statistics, user × item affinities, context (time, device), and real-time signals.

Modern rankers usually predict **multiple objectives** — probability of click, of watching >50%, of like, share, follow, and of negative feedback (hide, report) — and combine them in a weighted **value model**:

score = w₁·P(long watch) + w₂·P(like) + w₃·P(share) − w₄·P(hide) …

The weights encode product strategy, and changing them is a product decision tested with A/B experiments.

Some systems add a light **pre-ranking** stage between retrieval and ranking to cut 10,000 candidates to 500 cheaply.

## Stage 3: re-ranking and business logic

The top-scored list is adjusted for things a pointwise model can't handle:

- **Diversity**: avoid ten videos from the same creator or topic in a row (maximal marginal relevance, per-creator caps).
- **Freshness and exploration**: reserve slots for new items or uncertain-but-promising ones.
- **Policy and integrity**: remove borderline or unsafe content; respect user blocks and preferences.
- **Business rules**: ads slots, promoted content, de-duplication of already-seen items.

## Hard problems

**Cold start.** New users have no history: use onboarding choices, context (location, device, referral) and popular items, then learn quickly from the first interactions. New items have no engagement: use content features (text, image, audio embeddings) and give them exploration traffic.

**Feedback loops and bias.** The model learns only from items it chose to show (exposure bias) and from positions users saw (position bias — top items get clicked more regardless of relevance). Mitigations: log propensities, add position as a training feature (set to a fixed value at serving time), randomised exploration traffic, inverse propensity weighting.

**Objectives that diverge from user value.** Optimising clicks or short-term watch time can promote clickbait and harm long-term satisfaction. Include satisfaction signals (surveys, long-term retention) and negative feedback; measure long-term effects with holdouts.

**Freshness.** User interests shift within a session. Real-time features (last 10 interactions) and frequent model updates (online learning or hourly retrains) help.

## Worked example: short-video feed

- 200M daily users; ~30 feed requests per user per day → 6B requests/day ≈ **70k QPS** average, ~150k peak.
- Retrieval: 6 sources (two-tower ANN 800, co-watch 400, followed creators 200, trending 100, fresh 200, topic exploration 100) → ~1,500 unique candidates in ~25 ms.
- Pre-ranking (small two-tower scorer) → top 400 in ~10 ms.
- Ranking: multi-task deep model on GPUs scoring 400 candidates with ~600 features each → ~40 ms; features fetched from the online feature store in batches (~15 ms).
- Re-ranking: diversity across creators and topics, 10% exploration slots, integrity filters → final 20 items. End-to-end p99 ≈ 150 ms.
- Learning: impressions and engagement logged with the features served; ranking models retrained daily, with online fine-tuning on the last hour's data.

## What interviewers probe

- **Senior:** the multi-stage funnel, two-tower retrieval with ANN, ranking features and multi-task objectives, cold start.
- **Staff:** value-model design as product strategy, feedback loops and bias correction, exploration, long-term vs short-term metrics, latency budgets per stage, and the data/training infrastructure (logging served features, retraining cadence).
