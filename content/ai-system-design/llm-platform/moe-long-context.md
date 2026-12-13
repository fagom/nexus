## Questions to ask first

What context lengths do real requests have, how many are concurrent, what latency is acceptable, and does quality hold at the depths users need?

## Requirements

"Serve a large mixture-of-experts model with very long context." Two things that break the simple serving picture: most parameters are idle for any token, and the KV cache can exceed the weights.

## Mixture of experts in one page

Each layer's feed-forward block is replaced by many **experts** and a **router** that sends each token to a few of them. The Switch Transformer paper shows the point: parameter count can grow enormously while the compute per token stays roughly constant.

So: **memory scales with all experts; compute scales with the chosen ones.**

## Numbers

Imagine 600B total parameters, about 37B active per token. At one byte each (8-bit), weights need 600 GB: eight or more 80 GB GPUs just to hold them, though each token uses a fraction. Serving one request on that is absurdly wasteful; MoE only pays off with **large batches**, so many tokens keep many experts busy.

## Placing experts

- **Expert parallelism:** each GPU holds some experts. Tokens are sent to the GPU with their expert and back: an all-to-all exchange every layer.
- Combined with data parallelism for attention, and tensor parallelism within a node.

The interconnect becomes the bottleneck, so keep the expert group inside one high-bandwidth domain and overlap communication with computation.

**Load imbalance:** popular experts get more tokens and the step waits for the slowest GPU. Duplicate hot experts on several GPUs and rebalance from measured activation statistics. Training uses auxiliary losses to spread load, but serving traffic differs from training data.

## Long context

KV memory grows linearly with length:

`2 × layers × kv_heads × head_dim × bytes × tokens`

For a large model this can be hundreds of kilobytes per token: a 1M-token context is hundreds of gigabytes for **one** request.

Attention work over the context also grows: prefill cost rises with length, quadratically for naive attention.

## Techniques

| Technique | Saves | Costs |
|---|---|---|
| Grouped-query attention | KV memory | slight quality |
| 8-bit KV | half the memory | precision |
| Sliding-window or sparse layers | memory and compute | long-range recall |
| Prefix caching | repeated prefill | routing complexity |
| Offload to CPU or SSD | GPU memory | reload latency |
| Flash or FlashAttention-style kernels | memory traffic in prefill | none much |

Prefix caching matters most: a long document asked about repeatedly should be processed once.

## Architecture

Router aware of context length → pools by length class (short requests are not stuck behind million-token prefills) → prefill nodes (chunked, possibly spread across GPUs) → KV store tier → decode nodes with expert-parallel groups.

Price and limit by length: a long request consumes memory that could have served dozens of short ones.

## Should you use long context at all?

Retrieval plus a short prompt is usually cheaper and often more accurate, since models attend unevenly to very long inputs. Long context wins when the whole document matters (a codebase change, a contract), when retrieval would miss cross-references, and when the prefix is reused enough to amortise. Say the arithmetic: cost per request is roughly proportional to tokens read.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Hot expert | every step slows | replicate, rebalance |
| One GPU in the group fails | whole group down | spare group, fast reload |
| Huge request | memory starvation | length-class pools, limits |
| Cache eviction | repeated long prefill | pin popular prefixes |

The second row is important: spanning many GPUs means a larger failure domain and longer recovery.

## Rollout, operations and cost

Track expert load distribution, interconnect utilisation, KV memory per length class and cache hit rate. Evaluate quality after any memory-saving change, specifically on tasks that need long-range recall, where regressions hide.

Cost: MoE is cheaper per token than a dense model of similar quality **at high utilisation**, and more expensive at low traffic because all weights must be resident.

## Going deeper: routing and numerics in serving

Most MoE models send each token to a few experts and combine their outputs with router weights. Some training setups cap how many tokens an expert accepts, dropping or rerouting the overflow; serving must reproduce that behaviour or quality changes subtly with batch composition. Test that outputs for a prompt are stable whether it is batched alone or with others.

Quantising an MoE model needs calibration data that activates rarely used experts too, or those experts are quantised badly and fail only on unusual inputs. Include niche domains and languages in calibration and in the eval gate.

## Long-context economics

Price the request honestly: a 500k-token context read 20 times a day costs 10M input tokens daily for one user. Caching the prefix converts most of that into a much cheaper lookup if requests arrive before eviction. Offer explicit cache controls with a lifetime so users can pay to keep a document warm, and show the hit rate.

## Debugging quality at long context

A model advertised with a very long window may still miss a fact in the middle of it. Test with your own documents: place known facts at different depths and measure retrieval of one fact, of several that must be combined, and of the latest value when a fact is updated partway through. Results differ sharply between these. If quality falls with depth, restructure so that important material sits near the question, pre-select relevant sections, or split the task and combine the answers.

In mixture-of-experts serving, watch expert load. If a few experts receive most tokens, the devices holding them become the bottleneck and latency varies with the topic of the batch. Replicate hot experts, rebalance placement from observed traffic, and keep an eye on the all-to-all communication, which often limits throughput before arithmetic does.

## Failure modes particular to this design

Spreading experts across devices means one failed device breaks the whole serving group, so the unit of failure and of scaling is the group, not a single card. Plan spare capacity in group units and measure how long loading a replacement takes, because weights this large take minutes. Long requests occupy memory for a long time and can starve short ones; give them a separate pool or a concurrency cap, and admit them only when their whole memory need fits.

## Capacity in numbers

For long context, key–value cache memory often dominates: roughly two times layers times heads times head dimension times bytes, per token. Multiply by hundreds of thousands of tokens and by concurrent requests and the total can exceed the weights. That is why sharing cached prefixes, quantising the cache, and attention variants that keep less per token matter more here than raw compute. Do this estimate aloud before proposing hardware.

## Arguing the alternative

For a question over a large corpus, retrieval plus a modest window is cheaper and faster per question and keeps access control per document. A long window is better when the task needs the whole thing at once, such as understanding a code base or comparing sections of a contract, or when retrieval cannot tell what will be relevant. Prompt caching changes the arithmetic when many questions hit the same document. Present the choice as cost per question against measured accuracy, not as old against new.

## Operating the two together

Route by request shape. Short chat traffic goes to replicas tuned for low latency and large batches; long-document traffic goes to replicas with a smaller batch and more cache memory per request. A router that knows prompt length, and which replica already holds a prefix, avoids the worst interference between them.

## Harder follow-ups, answered

**Why does doubling context more than double the cost of a request?** Attention work during prefill grows with the square of length, and cache memory held reduces how many requests share the device.

**How would you price it?** Charge by input tokens with a higher rate beyond a threshold, discount cached prefixes, and cap concurrent very long requests.

## The two-minute answer

"Mixture of experts gives many parameters but activates a few per token, so compute per token stays low while memory stays high. Serving it means spreading experts over devices and exchanging tokens between them, which makes communication and load balance the bottlenecks, and the group the unit of failure. Long context raises prefill cost and cache memory per request, so I use prefix caching, chunked or disaggregated prefill, compact cache formats and a separate pool for very long requests. I test recall at different depths rather than trusting the advertised window, and compare with retrieval on cost per question. The decision rests on the memory estimate and measured accuracy, both of which I would produce before buying hardware."

## Follow-up questions

**When would you pick a dense model instead?** Low or spiky traffic, small fleet, or tight latency with tiny batches.

**How do you find context-length limits?** Measure memory and latency per length, then set tiers; also test accuracy at each length, not just that it runs.

**Can experts run on different hardware?** Offloading rare experts to slower memory is possible and makes tail latency unpredictable.
