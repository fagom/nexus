## Questions to ask first

How long are histories, how quickly does intent change, what events are reliable, and what serving budget does the sequence model have?

## Requirements

"Recommend the next item from what the user just did." Recent behaviour is the strongest signal, and order matters.

**Functional:** use the sequence of actions; react within the session; handle new items.

**Non-functional:** serve within the ranking budget; sequences of hundreds to thousands of events.

## From averaging to attention

The old approach pools past item embeddings: simple, and blind to order. **SASRec** applies self-attention over the action sequence, weighing which past actions matter for the next one; its paper reports beating recurrent and convolutional baselines while being much more efficient.

Training is next-item prediction, like language modelling: tokens are items.

## Generative retrieval

Instead of embedding each item and searching, give every item a short code of several tokens (a **semantic ID**) derived from its content, and train a sequence-to-sequence model to **generate** the code of the next item. The paper on this approach reports gains over strong baselines and better handling of items with no interaction history, since similar content shares code prefixes.

Challenges: the model may generate codes that match no item; several items can collide on one code; the catalogue changes, so codes must be assigned to new items without retraining; and decoding costs more than a vector lookup.

## Numbers

A user with 1,000 events × 64-dimension embeddings is small to store (256 KB as floats) but attention over long sequences is quadratic. Typical tricks: keep the last few hundred events at full detail, summarise older history, or retrieve only the past events relevant to the candidate.

## API and data model

```
append_event(user_id, {item_id, action, dwell, ts})
get_sequence(user_id, n) → events         kv store keyed by user, ring buffer
next_items(user_id, k) → [(item_id, score)]
```

## Architecture

Event stream → sequence store (within seconds) → online model reads the sequence at request time. Training joins sequences **as they were** at each past moment, or the model sees the future.

## Deep dive: what goes in a token

Item id and/or content embedding, action type (watched, skipped, shared), time gap since the previous event, dwell and surface. A skip is as informative as a like. Session boundaries help separate intent.

## Deep dive: using it

- As a **retrieval** source: the final hidden state is a user vector.
- As a **ranking** feature: attention between the candidate and past items, so a cooking video looks at past cooking behaviour.
- **Precompute** the user state asynchronously after each event and update incrementally, instead of re-encoding the whole history per request.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Event lag | stale intent | monitor stream delay |
| Training leakage | great offline, poor online | point-in-time sequences |
| Over-focus on last action | rabbit holes | diversity, long-term features |
| Bot or shared-device events | noisy taste | filtering, down-weight |
| New items unseen | never recommended | content-based tokens |

## Rollout, operations and cost

Offline: hit rate and NDCG on the next item, split by user history length. Online: A/B with session and long-term metrics. Roll out as an extra feature before replacing retrieval. Cost is sequence storage and encoder compute; incremental updates and truncation are the levers.

## Going deeper: large language models in recommendation

LLMs can generate item descriptions and embeddings offline, label interests, or re-rank a short list. Running one per request at feed scale is usually too slow and expensive; say where in the funnel it would sit and what it costs per thousand requests.

## Interview pacing

Baseline pooling, then attention, then how to serve it within latency, then generative retrieval as the forward-looking option with its problems.

## Worked serving path

On each event, an asynchronous consumer appends it to the user's sequence and recomputes the user state with the encoder, writing a vector to a cache. At request time retrieval reads that vector: no heavy model on the request path. Staleness is one event at most a few seconds old.

For ranking, attention between candidate and history must run at request time, so use only the most recent 100 or so events, or first select the history items similar to the candidate and attend over those.

## Evaluating honestly

Sampled-metric evaluation (ranking the true item against 100 random ones) can reorder which model looks best; rank against the full catalogue or a realistic candidate set. Compare against a simple popularity and last-item co-visitation baseline: they are surprisingly strong, and beating them is the bar.

## Debugging and monitoring

Sequence models can collapse in ways a feature-based ranker does not. The most common is repetition: the last few items dominate and the user is shown ten near-copies of what they just watched. Measure category diversity within a slate and across a session, and the share of recommendations similar to the last item. Another is popularity collapse in generative retrieval, where the model drifts towards a small set of frequent item codes; track catalogue coverage and the share of impressions going to the top one percent.

Check the sequence itself when quality drops. Events out of order, a client that stopped sending one event type, bot sessions thousands of items long, or a change in what counts as a view will all change the model's input without any code change on your side. Log the sequence actually used for a sample of requests so it can be compared with the training construction.

## Latency and state

Encoding a long history on every request is wasteful, since most of it has not changed. Cache the encoder state or a summary of older behaviour and extend it with new events, much as a language model reuses its key–value cache. The cache must be invalidated when the model version changes, and a user returning on a new device or after deleting history must not receive stale state.

Deletion is a requirement, not an edge case. If a user removes an item from their history, it must leave the online sequence, any cached state and future training data. Design the sequence store to support that, and say how long it takes to take effect.

Budget the model by the stage that uses it. A large sequence encoder may produce a user vector once per request for retrieval cheaply; scoring hundreds of candidates against the full sequence with cross-attention costs far more and usually belongs only in the final ranker, over a shortened or searched sub-sequence. Searching the long history for events related to the candidate, then attending only to those, keeps years of behaviour usable within a few tens of milliseconds.

## Rolling it out

Introduce the sequence model as one more source or one more feature before letting it replace anything. As a retrieval source it can be judged by how many engaged items it contributes that no other source found. As a ranking feature its value shows up in the existing model's metrics. Replacing several well-understood sources with one model simplifies the system and removes the fallbacks, so keep a simple co-occurrence source alive for when the model or its feature path fails.

## Arguing against it

A two-tower model with a few well-chosen aggregate features is cheaper, easier to serve and often close in quality, particularly where histories are short or preferences are stable. Sequence models earn their cost where intent shifts within a session (shopping, short video, music) and where histories are long enough to carry order. State the offline and online comparison you would run, including cost per thousand requests, before committing. Offline recall on next-item prediction is a weak proxy, because it rewards predicting what the old system already encouraged.

## Harder follow-ups, answered

**A user's taste changed completely last week. Does your model notice?** Attention over the recent sequence picks it up quickly, while long-term aggregates lag. Give recent events explicit time gaps, and blend short and long-term representations so that a brief detour does not erase years of preference.

**How do you train on sequences of very different lengths?** Truncate to a recent window, sample older events for long histories, and weight examples so that very active users do not dominate the loss. Evaluate separately for short and long histories.

**What is in the loss besides next item?** Predicting several future events reduces fixation on the immediate click, and weighting by satisfaction signals such as completion steers away from clickbait.

## The two-minute answer

"Averaging a user's history loses order and recency, so I model the sequence of events with attention, where each token carries the item, action type and time gap. It can produce a user vector for retrieval, predict item codes generatively, or enrich the ranker. Cost grows with sequence length, so I keep a short recent window in the request path, summarise or search older history, and cache encoder state between events. Deletions and privacy choices must reach the sequence and caches. I introduce it as one more source or feature, compare marginal contribution and cost, and keep simpler sources as fallback. I watch diversity and catalogue coverage because these models can narrow quickly. It is worth building where intent shifts within a session and histories are long; otherwise aggregates are close and far cheaper."

## Follow-up questions

**How far back should you look?** Test it; gains flatten, and cost does not.

**Cold-start users?** Few events: fall back to context and popularity, adapting after each action.

**Why not an RNN?** Attention handles long-range links and trains in parallel.
