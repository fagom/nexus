## Questions to ask first

How fresh must each feature be, over which windows, at what read latency, and how will training get historical values?

## Requirements

"The model needs 'videos watched in the last five minutes'. Build the feature platform." The hard part is not computing features; it is computing the **same** values for training and serving, quickly.

**Functional:** define features once; batch, streaming and request-time features; low-latency lookup; training datasets with point-in-time correctness.

**Non-functional:** reads in a few milliseconds for hundreds of features; freshness in seconds where needed; no silent skew.

## Numbers

100k ranking requests/s, each reading 1 user row and 500 item rows: 50M item-feature reads a second. That demands batched multi-get, **in-process caching of item features**, and co-locating features used together.

## Three kinds of feature

| Kind | Example | Computed |
|---|---|---|
| Batch | 30-day watch time | daily job |
| Streaming | clicks in last 5 min | stream processor |
| Request | time of day, device | at serving |

## API and data model

```
feature_view(name, entity, source, transform, ttl, owner)
get_online(entities, features) → values
build_training_set(events_with_ts, features) → table
online: kv (entity → feature vector)    offline: append-only history with timestamps
```

## Architecture

One definition compiles to a batch job and a stream job. Both write the **online store** (latest value) and the **offline store** (every value with its time).

## Deep dive 1: training–serving skew

Causes: different code paths, late events that training includes but serving did not have, and default values that differ. The most reliable defence is **log what was served**: write the exact feature vector with each impression and train on that. It cannot disagree with production.

For new features with no logs, do a point-in-time join: for each past event, take the value that existed **then**.

## Deep dive 2: windows at scale

"Count in the last hour" per user over millions of users: keep per-minute buckets and sum at read, or use tiles that combine a precomputed coarse part with a fresh tail. Exact sliding windows cost state; approximate is normally fine, as long as training saw the same approximation.

Hot entities need pre-aggregation; late events need a policy.

## Deep dive 3: freshness versus cost

Real-time features are expensive. Measure the lift from reducing staleness for each, and leave the rest in batch. Offering this trade-off is a strong signal.

## Online training

The Monolith paper describes training continuously from live feedback, with a collision-free embedding table that expires and filters rare ids to control memory. It closes the loop from action to model in minutes, at the price of operational risk: a burst of bad data goes straight into the model, so keep checkpoints and guards.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Stream job behind | stale features | freshness SLO per view |
| Missing values | model sees zeros | explicit defaults, alert |
| Schema change | silent corruption | versioned features |
| Hot key | slow reads | cache, replicate |
| Backfill differs from live | skew | same transform code |

Monitor feature **distributions**, not only job health. A pipeline can run perfectly and emit nonsense.

## Rollout, operations and cost

Add a feature by logging it in shadow, checking coverage and distribution, training with it, then A/B testing. Retire unused features; they cost storage and latency forever. Cost is online store memory and streaming compute.

## Going deeper: ownership

A shared platform needs owners, documentation, lineage and a way to see which models use a feature before it is changed. Without these, teams copy features rather than reuse them, which defeats the purpose.

## Interview pacing

Skew first, then the two stores and one definition, then freshness tiers and monitoring.

## Worked example

Feature: "videos this user watched in the last 10 minutes, by category". The stream job keys events by user, keeps per-minute buckets for 10 minutes and writes the summed map to the online store whenever it changes. The model server reads it with the user's other features in one batched get. When the ranker scores, it logs the exact map used. Training reads that log; no join is needed.

If the stream job stops, values go stale. Store the computation time with each value, expose staleness as a metric, and define what the model receives past a limit, for example an explicit "unknown" the model has seen during training.

## Choosing the online store

It needs fast batched reads, high write rates from streams and expiry. An in-memory or SSD-backed key-value store works; size it by entities × features × bytes, and separate user and item stores because their access patterns differ.

## Debugging a feature that is wrong

"The model got worse on Tuesday" often turns out to be one feature. Build the ability to answer three questions quickly. What value did serving return for this entity at this moment? What value would the offline pipeline compute for the same moment? What raw events went into it? Logging served feature values with each prediction answers the first, and replaying the event log answers the others. Without served-value logs you can only guess.

Common causes are late events that arrived after the window closed, a producer that changed a field's meaning, duplicate events from retries inflating counts, a stream job that fell behind so every value is stale, and timezone or unit mismatches between the batch and stream implementations. Monitor freshness (age of the newest event reflected), null rate, and the distribution of each important feature, and page on the features the model depends on most, not on all of them equally.

## Backfills and new features

A new aggregate such as "clicks in the last seven days" has no history on the day it is defined. Waiting a week to train is one option. The better one is to compute it from the retained event log for past timestamps, using the same definition as the live job, and join it point in time. This is the argument for declaring a feature once and generating both the batch and streaming computations: two hand-written versions drift, and the drift appears as skew that no unit test catches.

Changing a feature's definition is a breaking change. Publish it under a new version, run both, retrain on the new one, switch, then delete the old. Editing in place silently changes the inputs of models already in production.

## Cost and capacity

Every feature has a price: state in the stream processor, writes to the online store, bytes read per request. Window state grows with the number of keys times the window length, so a thirty-day sliding window at one-second precision over hundreds of millions of users is not a casual request. Bucket the window (per minute for the last hour, per hour for the last day, per day beyond) and sum buckets at read time. Accuracy drops slightly at the edges and memory drops by orders of magnitude.

Review features periodically. Models accumulate inputs that no longer move any metric, and each one is an operational dependency. Removing a feature and confirming nothing changes is real engineering work.

## Arguing the alternative

Not everything needs streaming. If a value changes meaningfully over days, a batch job is simpler, cheaper and easier to debug. If it matters within seconds, such as the items viewed in this session, pass it in the request from the client or a session service rather than through a pipeline. Reserve stream processing for aggregates that are both fresh and shared across requests. Making that three-way distinction out loud usually removes half of the proposed real-time features.

## Harder follow-ups, answered

**The stream job is down for an hour. What does the model see?** Stale or missing values. Decide beforehand: serve last values with their age, fall back to defaults the model was trained with, or switch to a model without those features. On recovery, replay from the log and watch that catch-up does not overload the online store.

**How do you join a feature to a label without leaking the future?** Join on the value as it was at the moment of prediction, preferably by logging the served value. Recomputing later with all events includes information that did not exist yet and inflates offline results.

## The two-minute answer

"I split features three ways. Slow ones come from batch jobs. Ones describing the current session travel with the request. Only fresh aggregates shared across requests go through a stream processor, which reads an event log, keeps bucketed window state and writes to a low-latency online store. Each feature is defined once and both the offline and online values are generated from that definition, with point-in-time joins for training, and served values logged so skew can be measured. I monitor freshness, null rate and distribution for the features the model leans on, decide in advance what the model sees when the job is down, and version any change in meaning. Cost is state size and reads per request, so I prune features that no longer move a metric. The classic failures are leakage in training data, a silent upstream change and lag during a traffic spike, and each has a specific alarm."

## Follow-up questions

**Do you need a feature store for one model?** Usually not: logging served features is enough.

**How do you backfill a new 90-day feature?** Recompute from raw events with the same transform, as of each training timestamp.

**What is the latency budget?** A few milliseconds for the fetch, in parallel with retrieval.
