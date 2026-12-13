## What ML design interviews test

"Design a system to recommend videos", "detect fraudulent transactions", "rank search results", "predict ETA". These rounds test whether you can turn a vague business goal into an ML system that works in production: framing, data, metrics, modelling choices, serving and iteration. Strong answers spend surprisingly little time on model architecture and a lot on **framing, data and evaluation**.

A structure for a 45–60 minute round:

## 1. Clarify the goal and frame the problem (5–8 min)

- **Business objective**: what are we really trying to improve? "Increase watch time", "reduce fraud losses without blocking good customers", "make search results more relevant so users find items faster".
- **Is ML needed?** Would rules or heuristics do for a first version? Strong candidates ask.
- **ML task**: binary classification (fraud or not), multi-class, regression (ETA in minutes), ranking (order candidates), retrieval, generation.
- **Prediction target and label**: what exactly does the model predict, and where do labels come from? "Probability the user watches >50% of the video" vs "probability of a click" — choices like this shape everything.
- **Constraints**: latency budget, scale (QPS, number of items), freshness, fairness or regulatory requirements, explainability.

## 2. Metrics (5 min)

- **Offline metrics**: AUC, log loss, precision/recall at a threshold, precision@k, nDCG for ranking, MAE for regression, calibration.
- **Online metrics**: the business outcome measured in A/B tests — watch time, conversion, fraud loss in dollars, user retention.
- **Guardrail metrics**: things that must not get worse — latency, complaints, diversity, false-positive rate for good customers.

Explain how the offline metric relates to the online goal, and where they can disagree (e.g. optimising clicks can increase clickbait while reducing satisfaction).

## 3. Data and labels (8–10 min)

- **Sources**: user events, item metadata, transactions, context (time, device, location).
- **Labels**: explicit (ratings, chargebacks) vs implicit (clicks, watch time); delays (a chargeback arrives weeks later); noise; bias (we only observe outcomes for items we showed).
- **Sampling**: class imbalance (fraud ≈ 0.1%), negative sampling, time-based train/validation splits to avoid leakage.
- **Privacy and governance**: consent, retention, sensitive attributes.

## 4. Features (5–8 min)

- Entity features (user, item), cross features (user × item category affinity), context features, and real-time features (activity in the last hour).
- Representation: embeddings for IDs and text, normalisation, bucketing.
- Infrastructure: batch vs streaming features, **point-in-time correctness**, a feature store for consistency (see the feature-stores lesson).

## 5. Model (5–8 min)

- **Start with a baseline**: heuristics, logistic regression, or gradient-boosted trees — strong on tabular data, fast to iterate.
- **Then justify complexity**: deep models for large-scale sparse features and embeddings (two-tower retrieval, deep ranking models), sequence models for user histories, LLMs for text understanding.
- **Multi-stage systems** for large candidate sets: candidate generation → ranking → re-ranking (see recommenders).
- Training details worth mentioning: loss function, handling imbalance, calibration, regularisation.

## 6. Serving and system design (8–10 min)

- **Online vs batch prediction**: precompute daily scores vs score at request time.
- Latency budget split across feature fetching, model inference and post-processing.
- Scaling: model replicas, caching, GPU vs CPU inference, fallback when the model service fails.
- Logging predictions and features served for future training and debugging.

## 7. Evaluation, deployment and iteration (5 min)

- Offline evaluation on a time-based holdout; slice analysis (new users, regions).
- **Shadow mode** and **A/B testing** before full rollout.
- **Monitoring**: data drift, prediction distribution, feature freshness, online metrics; retraining cadence.
- Feedback loops and their risks (the model influences its own future training data).

## Worked mini-example: fraud detection framing

- Objective: minimise fraud losses + cost of blocking legitimate customers.
- Task: binary classification → probability of fraud per transaction; actions by threshold (approve / step-up authentication / block / review).
- Labels: chargebacks (30–90 days delay) + manual review outcomes; heavy imbalance (0.2% positive).
- Offline metrics: precision–recall AUC, recall at 1% false-positive rate, dollar-weighted recall. Online: fraud loss rate, approval rate, review queue size.
- Baseline: rules + gradient-boosted trees on transaction, card-history and merchant features; real-time velocity features from a stream; <50 ms latency.

## What interviewers look for

- **Mid level:** correct task framing, sensible metrics, a reasonable model and features.
- **Senior:** label quality and delays, leakage and point-in-time correctness, offline/online metric alignment, serving and monitoring.
- **Staff:** questioning whether ML is the right tool, business-level trade-offs (costs of false positives vs negatives), feedback loops, platform reuse (feature stores, training pipelines), iteration strategy and team ownership.
