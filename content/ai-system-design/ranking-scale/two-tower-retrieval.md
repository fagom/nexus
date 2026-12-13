## Questions to ask first

How large is the catalogue, how quickly do items appear and expire, how many candidates does the ranker want, and what signals exist for new users?

## Requirements

"Out of hundreds of millions of videos, return a few hundred candidates for this user in 20 ms." Retrieval is the first stage of every large recommender and search system.

**Functional:** personalised candidates; new items eligible quickly; several sources combined.

**Non-functional:** single-digit to tens of milliseconds; high recall; billions of requests a day.

## The model

Two neural networks: a **user tower** turns user and context features into a vector; an **item tower** turns item features into a vector. The score is their dot product.

The separation is the point. Item vectors are computed **offline** and indexed; at request time you compute one user vector and run approximate nearest-neighbour search. A model that looks at user and item together would be more accurate and would have to score every item.

## Training

Positive pairs are engagements. Negatives usually come from **other items in the same batch**, which is cheap. But popular items appear in batches far more often, so they are penalised too much as negatives. The YouTube paper on this corrects for sampling bias by estimating each item's frequency from the stream, and applies it to retrieval over tens of millions of videos.

In code, the correction subtracts the log of an item's sampling probability from its score before the softmax.

Add **hard negatives** (shown and ignored, or close but wrong) to sharpen the model, in moderation: too many and it learns that good items are bad.

## Numbers

500M items × 128 dimensions × 4 bytes = 256 GB of vectors; quantised to 32 bytes, 16 GB. At 100k requests/s, the index is replicated for throughput, not size.

## API and data model

```
retrieve(user_id, context, k) → [(item_id, score, source)]
item_vectors(item_id, vector, model_version)      index per model_version
```

## Architecture

Training job → export both towers → batch-embed all items → build the index → serve. New items are embedded by a streaming job and inserted within minutes. The user tower runs online with fresh behaviour features.

**Model and index versions must match.** A user vector from the new model searched in an index of old item vectors returns nonsense. Publish them together and switch atomically.

## Deep dive 1: one source is never enough

Combine two-tower with: recently trending, followed creators, co-engagement (people who watched this also watched), content similarity for new items, and re-engagement. Each gets a quota; the ranker sorts them out. Measure each source's **unique** contribution to what users finally engage with, and drop sources that add nothing.

## Deep dive 2: cold start

A new item has no engagement. Give the item tower content features (title, image, audio embeddings, creator) so it can place the item sensibly, and reserve a small share of impressions for exploration. Without exploration the system can never learn what it does not show.

## Deep dive 3: filtering

Remove seen, blocked, age-inappropriate and region-restricted items. Filtering after search shrinks the list, so ask for more, or filter inside the index when the filter is broad.

## Evaluating

Offline: recall@k on the next day's engagements, sliced by new and tail items. Online: A/B tests, since offline recall rewards predicting what the old system already showed.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Version mismatch | random candidates | atomic switch, sanity check |
| Popularity bias | same items for all | bias correction, diversity |
| Stale index | new content missing | streaming inserts, monitor lag |
| Feature skew | silent quality loss | log served features |
| Retrieval timeout | thin feed | fallback popular list |

## Rollout, operations and cost

Ship a new model by building its index beside the old, shadow it, compare candidate overlap and recall, then ramp. Watch latency, index freshness, source contribution and the share of impressions going to new items. Cost is mostly serving memory and the daily re-embedding.

## Going deeper: dot product and its limits

A single user vector struggles with someone who likes both cooking and motorsport: the average is near neither. Options: several interest vectors per user, searched separately, or generative retrieval that decodes item codes. Normalising vectors and tuning a temperature in the softmax strongly affect results, and are worth naming.

## Interview pacing

State the funnel, draw both towers, explain negatives and their bias, then serving and versioning.

## Worked design: a video app

For a catalogue of 500M videos and 100k requests a second, a reasonable first design is: two-tower retrieval returning 500, followed creators returning 300, trending-in-region 100 and similar-to-last-watched 200. After deduplication and filtering about 800 reach a light ranker, which keeps 200 for the heavy one.

Index serving: partition by item-id hash into shards small enough to fit in memory, search all shards in parallel, merge. Replicate for throughput. New uploads go to a small mutable index searched alongside, folded into the main one on the next build.

## Training data details

Use engagement with meaning (watched a good fraction) rather than raw clicks. Cap the number of examples per user so heavy users do not dominate. Split by time, not randomly, or the model is tested on the past. Keep the softmax temperature as a tuned value: too low and training chases a few hard negatives, too high and scores flatten.

## Debugging poor retrieval

Retrieval problems are invisible in the final ranking metrics, because the ranker can only order what it was given. Measure recall of the candidate set against items the user later engaged with, per source and per segment. When it drops, check in order: did item embeddings and the model come from the same version; is the approximate index returning what an exact search would (sample queries and compare); did filtering remove most candidates; and did the input features of either tower change.

A sign of a collapsed tower is that different users receive nearly the same list. Watch the overlap of results between random users and the spread of embedding norms. Causes include a missing correction for in-batch popularity, a temperature set badly, or user features arriving empty.

## Index operations

Rebuilding the index after each model version takes time, and during the switch the query vectors must match the index. Build the new index alongside the old, warm it, verify recall on a sample, and switch query model and index together with the ability to switch back. New items arrive continuously between rebuilds, so the index must accept inserts; graph indexes degrade under many deletions and need periodic rebuilding. State how many minutes pass between publishing an item and it becoming retrievable, because for news or short video that number is a product requirement.

## Cost and size

Memory is dimensions times bytes times items, plus index overhead. Halving the dimension or quantising to bytes can reduce cost several times for a small recall loss that reranking the top results with full vectors mostly recovers. Measure recall against memory at your scale rather than quoting defaults.

## Arguing other sources

A learned tower is one source among several. Co-occurrence ("people who watched this also watched") is precise for recent actions and needs no training. Content similarity serves brand-new items. Popularity by region is the fallback that always works. A blend with per-source quotas, adjusted by each source's marginal contribution, is more robust than one excellent model, and it degrades gracefully when the model or its index is unavailable. When an interviewer asks why not let the ranker score everything, answer with the arithmetic: millions of items times the ranker's cost per item is far beyond the latency and money available, which is the entire reason this stage exists.

## Harder follow-ups, answered

**Why can the towers not share features between user and item?** The item vector must be computed without knowing the user so it can be indexed. Any cross feature breaks that, and belongs in the ranker.

**Retrieval favours popular items. Fix it.** Correct in-batch sampling bias, add uniformly sampled negatives, cap popular items per slate and check recall on the long tail separately.

## The two-minute answer

"This stage turns millions of items into a few hundred candidates in milliseconds. One tower encodes the user and context, the other the item, and their similarity approximates engagement. Because the item side ignores the user, item vectors are computed in advance and searched with an approximate index. I train on logged positives with in-batch negatives, correct for popularity and mix in harder and random ones. Serving computes the user vector per request, queries the index, filters and merges with other sources such as co-occurrence, follows and trending, which also cover cold start. Model and index versions switch together. I measure recall per source and per segment, not only the final ranking metric, and watch for collapsed or popularity-heavy results. The honest limitation is that a dot product cannot express rich crosses, which is why a ranker follows."

## Follow-up questions

**Why not use the ranking model for retrieval?** It needs cross features and would have to run on every item.

**How often to retrain?** Daily or continuously; items change faster than users' long-term taste.

**What is logged for training?** Impressions with position, the features served, and later actions.
