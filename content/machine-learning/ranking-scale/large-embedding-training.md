## Questions to ask first

How many distinct ids are there and how fast do new ones appear? How fresh must the model be, what hardware exists, and how much accuracy are we willing to trade for memory?

## Requirements

"Train a recommendation model with billions of ids." These models invert the usual picture: the network is small and the **embedding tables are enormous**.

**Goals:** fit the tables, keep accelerators busy, update fresh, serve the same values.

## Numbers

2B ids × 64 dimensions × 4 bytes = **512 GB**, before optimiser state, which can double or triple it. One GPU has under 100 GB. So the tables are sharded or live in host memory and SSD.

The dense part might be a few hundred megabytes.

## The model shape

Sparse features → embedding lookups → interactions (dot products, cross layers) → dense network → task heads. **DLRM** is the reference description: model parallelism for the embedding tables and data parallelism for the dense layers.

## Placement strategies

| Strategy | How | Trade |
|---|---|---|
| Parameter servers | workers pull and push rows over the network | scales, network heavy, async |
| Sharded across GPUs | each holds part of tables; all-to-all exchange | fast, needs interconnect |
| Hot rows on GPU, rest in host/SSD | cache by frequency | cheap, complex |

Access is heavily skewed: a small fraction of ids gets most lookups, so caching works very well.

## Controlling the tables

- **Hashing** ids into a fixed number of rows bounds memory but collides unrelated ids.
- **Collisionless tables** with expiry and a minimum frequency before an id gets a row avoid collisions; the Monolith paper describes this.
- Smaller dimensions for rare features; quantised weights.

## Data and training

Trillions of examples from logs. Shuffle within time windows: recommendation data drifts, so **train in time order** and evaluate on the next hour or day. Continuous training from the stream keeps the model current.

## API and data model

```
example: {features: {name: [ids], dense: […]}, labels, ts}
checkpoint: dense weights + embedding shards + optimiser state + stream offset
serving: lookup(id) → vector   (parameter service with cache)
```

## Architecture

Log stream → feature processing → trainers ↔ embedding servers → checkpoints → serving parameter service, updated by **deltas** every few minutes rather than copying hundreds of gigabytes.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Embedding shard lost | training stalls | replicated or frequent checkpoints |
| Data loader slow | idle GPUs | more readers, columnar formats |
| Bad data window | model poisoned | guards, roll back checkpoint |
| Train/serve id mismatch | random vectors | shared hashing, versions |
| Table growth | out of memory | expiry, frequency filter |

## Rollout, operations and cost

Validate each new checkpoint on recent data for accuracy **and calibration** before pushing; block on regressions. Watch loss by feature group, table size, cache hit rate and push lag. Cost is memory and data processing more than arithmetic, often the data pipeline costs more than training.

## Going deeper: asynchronous updates

Parameter-server training is often asynchronous: workers use slightly stale values. It is tolerable for sparse rows that are rarely updated by two workers at once, and risky for dense weights, which are usually synchronised. Saying which parts are synchronous and why is a good staff answer.

## Interview pacing

Do the table arithmetic, then placement, then freshness and serving sync.

## Worked sizing

512 GB of rows plus two optimiser slots is about 1.5 TB. Eight nodes with 256 GB of host memory each hold it with replication headroom. If 1% of ids receive 90% of lookups, a 6 GB cache on each GPU serves most requests without crossing the network. Each step, a trainer gathers the unique ids in its batch, fetches rows, computes, and pushes gradients for those rows only; the all-to-all volume is proportional to unique ids, so deduplicate first.

## Pipeline bottlenecks

Reading, decoding and joining examples often limits throughput. Use columnar storage, filter and shuffle upstream, and run preprocessing on separate CPU machines feeding the trainers. Measure the share of time GPUs wait for data before buying more GPUs.

## Model size control in practice

Review table growth weekly, evict ids unseen for a set period, and test smaller dimensions on rare features offline before changing production.

## Debugging a model that got worse

Large recommendation models fail quietly. Offline loss looks normal and online engagement drops a few percent. Work from data to model. First compare the feature distributions of the latest training window with the previous one: a feature that started arriving empty, a changed unit, or a new id format is the most frequent cause. Then check the embedding tables: the fraction of lookups that hit a freshly initialised row, which jumps if ids were re-hashed or a table was evicted too aggressively. Then check label delay and join rate, since a broken join silently turns positives into negatives. Only after these is it worth suspecting the model architecture or the optimiser.

Keep the previous model deployable. Recommendation models are retrained continuously, so "roll back" means both the weights and the matching tables, versioned together. A checkpoint of dense weights paired with newer embedding tables behaves unpredictably.

## Checkpoints at this size

When tables reach hundreds of gigabytes or more, writing a full snapshot every hour is slow and expensive. Most rows do not change in an hour, so write incremental checkpoints containing only touched rows, with a periodic full one, and reconstruct by replaying. Snapshots must be consistent enough across shards that a restore does not mix very different points in training. Exact consistency is often unnecessary for sparse tables, which tolerate slight staleness; say that explicitly, because it is what makes asynchronous checkpointing acceptable.

A failed parameter server shard should not stop the job. Options are replication of hot shards, restoring the shard from its last checkpoint and accepting the lost updates, or restarting the whole job from the last consistent point. Choose by how often hosts fail and how costly a restart is.

## Serving what you trained

Training and serving have different needs. Serving wants low latency reads of a few hundred rows per request, with no optimiser state. Export strips the accumulators, which can be larger than the weights themselves, quantises rows where accuracy allows, and drops ids unseen for a long time. Updated rows can be streamed to serving every few minutes, which matters for new items: a freshly published video that has no useful embedding until the nightly export is invisible during the hours it is most relevant.

The risk in streaming updates is that a bad training step reaches users immediately. Gate the stream on health metrics (loss, calibration on a small recent sample, norm of updates) and stop automatically when they leave their normal range.

## Arguing the alternatives

Expect to be asked why not put everything on GPUs. Dense layers benefit; very large sparse tables are bounded by memory and communication, not arithmetic. Hosts with much memory, or GPUs with tables partitioned across their high-bandwidth memory and spill to host RAM, are both reasonable, and the answer depends on the ratio of table size to compute. Another alternative is shrinking the problem: hashing several ids into one row, lower dimensions for rare ids, and feature selection. These often save more money than any change to the hardware, at a measurable cost in accuracy that you should propose to quantify.

## Harder follow-ups, answered

**The id space keeps growing. How do you stop the table growing with it?** Admit a row only after an id has been seen a minimum number of times, evict ids unseen for a period, and hash the long tail into shared buckets. Each rule trades a little accuracy for bounded memory, so measure the loss on rare users and items specifically, where it concentrates.

**One parameter server is much hotter than the others. What now?** Popular ids are concentrated there. Cache hot rows on the workers with periodic synchronisation, replicate the hottest rows for reads, and re-partition by observed access frequency instead of by id hash alone. Combining duplicate ids within a batch before sending requests is a simple saving that often matters most.

**Does asynchronous training hurt accuracy?** Sparse updates rarely collide, since two workers seldom touch the same row at once, so staleness costs little there. Dense layers are touched by every example and are more sensitive, which is why many systems update dense parts synchronously and sparse parts asynchronously.

**How do you test a change to this system?** Replay a fixed slice of data through old and new pipelines, compare loss curves and table statistics, then shadow-serve the result before any traffic. A pipeline change that alters nothing should reproduce the baseline closely.

## The two-minute answer

"Tables are ids times dimension times bytes, plus optimiser state, which soon exceeds one machine. I shard them across parameter servers or across accelerator and host memory, keep dense layers on accelerators, deduplicate ids per batch and cache hot rows. Table growth is bounded by admission, eviction and hashing. Sparse updates can be asynchronous, dense ones synchronous. Incremental checkpoints and versioned export keep tables and weights matched, and streaming updates to serving are gated on health metrics. I test pipeline changes by replay, and watch new-row rate, lag and calibration."

## Follow-up questions

**Why not just bigger GPUs?** Tables grow with users and items; sharding is unavoidable.

**How does serving keep up?** Incremental updates of changed rows, with periodic full snapshots.

**What if you shrink dimensions?** Measure per feature; most rare features lose little.
